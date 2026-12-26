#!/usr/bin/python3
from guard import Guard, Interrupted
import math
import numpy as np
import cv2
import rclpy
from action_msgs.msg import GoalStatus
from rclpy.action import ActionClient
from geometry_msgs.msg import Pose, Quaternion, Point
from moveit_msgs.action import MoveGroup
from moveit_msgs.srv import GetPositionIK, ApplyPlanningScene
from moveit_msgs.msg import CollisionObject, Constraints, JointConstraint
from shape_msgs.msg import SolidPrimitive
from control_msgs.action import FollowJointTrajectory as Follow
from trajectory_msgs.msg import JointTrajectoryPoint
from scipy.spatial.transform import Rotation
from observe import acquire


def pose(x,y,z,yaw=0.,down=False):
    q = Rotation.from_euler('xyz',[math.pi if down else 0.,0.,yaw]).as_quat()
    return Pose(position=Point(x=float(x),y=float(y),z=float(z)),
                orientation=Quaternion(x=q[0],y=q[1],z=q[2],w=q[3]))


def fit(points):
    (x,y),(a,b),angle = cv2.minAreaRect(points[:,:2].astype('float32'))
    if not np.isfinite(points).all() or not .015 < min(a,b) < .064 or max(a,b) > .075:
        raise ValueError("ungraspable footprint")
    _,_,axes=np.linalg.svd(points-points.mean(axis=0),full_matrices=False)
    if abs(axes[-1,2]) < math.cos(math.radians(5)):
        raise ValueError("top surface is tilted")
    contour=cv2.convexHull(points[:,:2].astype("float32"))
    circularity=4*math.pi*cv2.contourArea(contour)/cv2.arcLength(contour,True)**2
    if circularity>.89 and min(a,b)/max(a,b)>.88:
        (x,y),radius=cv2.minEnclosingCircle(contour)
        diameter=2*radius+.001
        print("cylinder diameter",diameter,flush=True)
        return x,y,float(np.median(points[:,2])),0.,diameter,diameter
    print("cuboid",a,b,flush=True)
    yaw = math.radians(angle)+(math.pi/2 if b>a else 0)
    return x,y,float(np.median(points[:,2])),(yaw+math.pi/2)%math.pi-math.pi/2,max(a,b)+.002,min(a,b)+.002


class Motion:
    def release(self,name):
        from moveit_msgs.msg import AttachedCollisionObject
        req=ApplyPlanningScene.Request()
        req.scene.is_diff=True
        req.scene.robot_state.is_diff=True
        req.scene.robot_state.attached_collision_objects=[AttachedCollisionObject(
            link_name='fr3_hand_tcp',object=CollisionObject(id=name,operation=CollisionObject.REMOVE))]
        if not self.wait(self.scene.call_async(req)).success:
            raise RuntimeError('release collision model')
        # Bin envelope covers its contents.
        req.scene.robot_state.attached_collision_objects=[]
        req.scene.world.collision_objects=[CollisionObject(id=name,operation=CollisionObject.REMOVE)]
        if not self.wait(self.scene.call_async(req)).success:
            raise RuntimeError('remove released proxy')

    def carry(self,name,a,b,h):
        # A planning-only volume. Gazebo receives only trajectory commands.
        from moveit_msgs.msg import AttachedCollisionObject
        request=ApplyPlanningScene.Request()
        scene=request.scene
        scene.is_diff=True
        scene.robot_state.is_diff=True
        proxy=AttachedCollisionObject(link_name='fr3_hand_tcp',
                                      touch_links=['fr3_leftfinger','fr3_rightfinger'])
        proxy.object.id=name
        proxy.object.header.frame_id=proxy.link_name
        proxy.object.primitives=[SolidPrimitive(type=SolidPrimitive.BOX,dimensions=[a,b,h])]
        proxy.object.primitive_poses=[pose(0,0,0)]
        scene.robot_state.attached_collision_objects=[proxy]
        if not self.wait(self.scene.call_async(request)).success:
            raise RuntimeError('payload collision model')

    def __init__(self,node):
        self.node = node
        self.guard=Guard(node)
        self.ik = node.create_client(GetPositionIK,'compute_ik')
        self.scene = node.create_client(ApplyPlanningScene,'apply_planning_scene')
        self.move = ActionClient(node,MoveGroup,'move_action')
        self.hand = ActionClient(node,Follow,'hand/follow_joint_trajectory')
        for client in (self.ik,self.scene):
            if not client.wait_for_service(timeout_sec=15):
                raise TimeoutError(client.srv_name)

    def wait(self,future,seconds=12):
        rclpy.spin_until_future_complete(self.node,future,timeout_sec=seconds)
        if not future.done():
            raise TimeoutError('ROS request')
        return future.result()

    def action(self,client,goal):
        if not client.wait_for_server(timeout_sec=5):
            raise TimeoutError('action unavailable')
        import time
        # Only allow retries after an authoritative terminal result.
        try:
            handle = self.wait(client.send_goal_async(goal))
            if not handle.accepted:
                raise TimeoutError('goal rejected')
            future=handle.get_result_async()
            deadline=time.monotonic()+45
            obstacle=False
            while not future.done():
                rclpy.spin_once(self.node,timeout_sec=.03)
                if future.done():
                    break
                obstacle=client is self.move and self.guard.changed()
                if obstacle or time.monotonic()>deadline:
                    # A cancel acknowledgement alone cannot establish a stop.
                    if not future.done():
                        handle.cancel_goal_async()
                    self.wait(future)
                    if not obstacle:
                        raise TimeoutError("execution deadline")
                    break
            result=future.result()
        except Exception as exc:
            raise TimeoutError('action unresolved or rejected, stopping task') from exc
        if result.status==GoalStatus.STATUS_CANCELED and obstacle:
            print("confirmed cancel",flush=True)
            raise Interrupted()
        if result.status not in (GoalStatus.STATUS_SUCCEEDED, GoalStatus.STATUS_ABORTED,
                                 GoalStatus.STATUS_CANCELED):
            raise TimeoutError('nonterminal action result')
        if result.status!=GoalStatus.STATUS_SUCCEEDED:
            raise RuntimeError(f"action status {result.status}, error {result.result.error_code}")
        return result.result

    def fingers(self,gap):
        if not 0<=gap<=.08:
            raise ValueError(gap)
        goal = Follow.Goal()
        goal.trajectory.joint_names=['fr3_finger_joint1']
        p = JointTrajectoryPoint(positions=[float(gap/2)])
        p.time_from_start.sec=1
        goal.trajectory.points=[p]
        if self.action(self.hand,goal).error_code!=0:
            raise RuntimeError('hand failure')

    def update(self,objects):
        request=ApplyPlanningScene.Request()
        request.scene.is_diff=True
        request.scene.robot_state.is_diff=True

        def box(name,x,y,z,a,b,c,yaw=0.):
            obj=CollisionObject(id=name)
            obj.header.frame_id='world'
            obj.primitives=[SolidPrimitive(type=SolidPrimitive.BOX,dimensions=list(map(float,[a,b,c])))]
            obj.primitive_poses=[pose(x,y,z,yaw)]
            request.scene.world.collision_objects.append(obj)

        box('table',.3,0,-.041,1.2,1.25,.08)
        for i,x in enumerate((.27,.65)):
            box('tray_x'+str(i),x,-.218,.009,.008,.368,.018)
        for i,y in enumerate((-.40,-.036)):
            box('tray_y'+str(i),.46,y,.009,.38,.008,.018)
        box('mast',-.25,.55,.665,.055,.055,1.33)
        box('mast_foot',-.25,.55,.015,.10,.10,.03)
        box('beam',.1,.55,1.333,.75,.045,.05)
        box('cross_beam',.45,.275,1.333,.045,.595,.05)
        box('camera',.45,0,1.283,.07,.16,.065)
        # Reserve the entire high camera accessory rail, including shutter travel.
        box('accessory_rail',.45,.08,1.15,.15,.38,.012)
        for i in range(3):
            box('bin'+str(i),.205+i*.18,.365,.043,.16,.16,.086)
        x,y,z=self.guard.reference
        box("barrier",x,y,z/2,.21,.21,z+.06)
        for name,(x,y,h,yaw,a,b) in objects.items():
            box(name,x,y,h/2,a,b,h,yaw)
        if not self.wait(self.scene.call_async(request)).success:
            raise RuntimeError('planning scene')

    def go(self,target):
        for attempt in range(3):
            if self.guard.changed():
                self.guard.refresh(self)
            try:
                return self.plan_execute(target)
            except Interrupted:
                self.guard.refresh(self)
                print("replan from current state",flush=True)
        raise RuntimeError("obstacle retry limit")

    def plan_execute(self,target):
        if target is None:
            return self.execute_joints(self.observation_state)
        print('IK',target.position,flush=True)
        req=GetPositionIK.Request()
        ik=req.ik_request
        ik.group_name='fr3_arm'
        ik.ik_link_name='fr3_hand_tcp'
        ik.pose_stamped.header.frame_id='world'
        ik.pose_stamped.pose=target
        ik.timeout.sec=2
        ik.avoid_collisions=True
        ik.robot_state.is_diff=True
        solution=self.wait(self.ik.call_async(req))
        if solution.error_code.val!=1:
            raise RuntimeError('collision-aware IK '+str(solution.error_code))
        self.execute_joints(solution.solution.joint_state)

    def execute_joints(self,state):
        goal=MoveGroup.Goal()
        goal.planning_options.planning_scene_diff.is_diff=True
        goal.planning_options.planning_scene_diff.robot_state.is_diff=True
        plan=goal.request
        plan.start_state.is_diff=True
        plan.group_name='fr3_arm'
        plan.planner_id='RRTConnectkConfigDefault'
        plan.pipeline_id='ompl'
        plan.allowed_planning_time=4.
        plan.num_planning_attempts=3
        plan.max_velocity_scaling_factor=.25
        plan.max_acceleration_scaling_factor=.25
        constraints=Constraints()
        for j,v in zip(state.name,state.position):
            if j.startswith('fr3_joint'):
                constraints.joint_constraints.append(JointConstraint(joint_name=j,position=v,
                    tolerance_above=.0005,tolerance_below=.0005,weight=1.))
        if len(constraints.joint_constraints)!=7:
            raise ValueError('invalid IK solution')
        plan.goal_constraints=[constraints]
        import time
        wall=time.monotonic()
        sim=self.node.get_clock().now().nanoseconds
        result=self.action(self.move,goal)
        if result.error_code.val!=1:
            raise RuntimeError(str(result.error_code))
        print('executed wall',time.monotonic()-wall,'sim',(self.node.get_clock().now().nanoseconds-sim)*1e-9,flush=True)


def main():
    rclpy.init()
    node=rclpy.create_node('pick')
    try:
        run(node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


def run(node):
    motion=Motion(node)
    motion.guard.refresh(motion)
    import time
    from sensor_msgs.msg import JointState
    from rclpy.wait_for_message import wait_for_message
    ok,motion.observation_state=wait_for_message(JointState,node,'joint_states',time_to_wait=4)
    if not ok:
        raise TimeoutError("observation posture")
    from feedback import Feedback,Lost
    import os
    feedback=Feedback(node)
    if os.getenv("CAPTURE")=="1":
        from pathlib import Path
        deadline=time.monotonic()+20
        while not all((Path("log/"+view+".times").exists() and Path("log/"+view+".times").stat().st_size>0) for view in ("overview","overhead","side")):
            rclpy.spin_once(node,timeout_sec=.1)
            if time.monotonic()>deadline: raise TimeoutError("camera recorder")
        start_stamp=node.get_clock().now().nanoseconds*1e-9
    colors=("red","green","blue")
    for index,name in enumerate(colors):
        for attempt in range(3):
            state='observe'
            carrying=False
            try:
                objects={key:fit(points) for key,points in acquire(node,colors[index:]).items()}
                print("fresh",objects,flush=True)
                motion.update(objects)
                x,y,h,yaw,a,b=objects[name]
                if attempt==1:
                    yaw+=math.pi
                if attempt==2:
                    yaw+=math.pi/2
                    a,b=b,a
                opening=b+.026
                if opening>.08 or h*.52<.016:
                    raise ValueError("jaw or table clearance")
                print('picking',name,attempt,flush=True)
                state='approach'
                motion.fingers(opening)
                motion.go(pose(x,y,h+.11,yaw,True))
                state='descend'
                motion.go(pose(x,y,h*.52,yaw,True))
                state='close'
                if not (os.getenv('TEST_MISS')=='1' and index==attempt==0):
                    motion.fingers(b-.005)
                motion.carry(name,a,b,h)
                carrying=True
                state='lift'
                motion.go(pose(x,y,h+.15,yaw,True))
                state='verify'
                if os.getenv('TEST_DROP')=='1' and index==attempt==0:
                    motion.fingers(.076)
                    time.sleep(.6)
                feedback.check(name,b)
                state='transfer'
                motion.go(pose(.205+index*.18,.365,.16,0.,True))
                state='check_drop'
                feedback.check(name,b)
                state='release'
                motion.fingers(.076)
                motion.release(name)
                carrying=False
                time.sleep(.5)
                if attempt:
                    print('recovered',name,flush=True)
                break
            except (RuntimeError,ValueError,TimeoutError) as error:
                print('failure',state,error,flush=True)
                if carrying:
                    if not isinstance(error,Lost) or feedback.counts.get(name,0)>=8:
                        raise
                    # Confirmed loss, including the last attempt.
                    motion.release(name)
                if attempt==2 or state=='release' or isinstance(error,TimeoutError):
                    raise
                if state in ('approach','descend','close','verify','check_drop'):
                    motion.fingers(.076)
                    motion.update(objects)
                    motion.go(None)
                print('reobserve',flush=True)
    if os.getenv("FR3_PARK")=="1":
        # Clear the bins before a subsequent in-place scene reset.
        motion.go(None)
        print("parked",flush=True)
    if os.getenv("CAPTURE")=="1":
        Path("log/interval").write_text(f"{start_stamp} {node.get_clock().now().nanoseconds*1e-9}")
    time.sleep(1)



if __name__=='__main__':
    main()
