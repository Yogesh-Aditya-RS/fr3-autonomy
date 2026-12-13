"""Check real trajectory results and independent joint-state observations."""
import time
import math
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data
from control_msgs.action import FollowJointTrajectory as Follow
from trajectory_msgs.msg import JointTrajectoryPoint
from sensor_msgs.msg import JointState


def main():
    rclpy.init()
    node = rclpy.create_node('hand_check')
    client = ActionClient(node, Follow, '/hand/follow_joint_trajectory')
    fingers = ['fr3_finger_joint1', 'fr3_finger_joint2']
    positions = {}

    def observe(message):
        positions.update(zip(message.name, message.position))

    node.create_subscription(JointState, '/joint_states', observe, qos_profile_sensor_data)

    def wait(future):
        rclpy.spin_until_future_complete(node, future, timeout_sec=12)
        if not future.done():
            raise TimeoutError('trajectory action')
        return future.result()

    if not client.wait_for_server(timeout_sec=20):
        raise TimeoutError('hand controller')
    for target in (0.035, 0.005, 0.035):
        goal = Follow.Goal()
        goal.trajectory.joint_names = fingers[:1]
        point = JointTrajectoryPoint(positions=[target])
        point.time_from_start.sec = 2
        goal.trajectory.points = [point]
        handle = wait(client.send_goal_async(goal))
        if not handle.accepted:
            raise RuntimeError('rejected')
        result = wait(handle.get_result_async())
        if result.status != 4 or result.result.error_code != Follow.Result.SUCCESSFUL:
            raise RuntimeError(str(result))
        deadline = time.monotonic() + 4
        positions.clear()
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            if all(math.isclose(positions.get(j, math.nan), target, abs_tol=0.002)
                   for j in fingers):
                print('target', target, 'measured', [positions[j] for j in fingers])
                break
        else:
            raise RuntimeError(str(positions))
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
