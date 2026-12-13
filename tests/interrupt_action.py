"""Cancel a real active controller goal once in a private simulation domain."""
import sys
import time
import rclpy
from action_msgs.msg import GoalStatusArray, GoalStatus
from action_msgs.srv import CancelGoal
from rclpy.qos import qos_profile_action_status_default

controller=sys.argv[1]
if controller not in ('arm','hand'):
    raise ValueError(controller)
rclpy.init()
node=rclpy.create_node('test_controller_interruption')
prefix=f'/{controller}/follow_joint_trajectory/_action'
client=node.create_client(CancelGoal,prefix+'/cancel_goal')
seen={}


def observe(msg):
    for goal in msg.status_list:
        if goal.status==GoalStatus.STATUS_EXECUTING:
            seen[bytes(goal.goal_info.goal_id.uuid)]=goal.goal_info


node.create_subscription(GoalStatusArray,prefix+'/status',observe,qos_profile_action_status_default)
deadline=time.monotonic()+45
target=1 if controller=='arm' else 2
while len(seen)<target:
    if time.monotonic()>deadline:
        raise TimeoutError('no executing goal')
    rclpy.spin_once(node,timeout_sec=.05)
request=CancelGoal.Request()
request.goal_info.goal_id=list(seen.values())[-1].goal_id
time.sleep(.15)
future=client.call_async(request)
rclpy.spin_until_future_complete(node,future,timeout_sec=4)
if not future.done() or not future.result().goals_canceling:
    raise RuntimeError('interruption not confirmed')
print('interrupted',controller,target,flush=True)
node.destroy_node()
rclpy.shutdown()
