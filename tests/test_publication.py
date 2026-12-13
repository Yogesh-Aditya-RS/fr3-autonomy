"""Run from the project root after sourcing scripts/env.sh."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/fr3_sort'))
import observe
import pick
from fixture_contacts import TOPICS, task_coverage, unintended
from action_msgs.msg import GoalStatus


class Actions(unittest.TestCase):
    def setUp(self):
        self.motion = pick.Motion.__new__(pick.Motion)
        self.motion.node = Mock()
        self.motion.guard = Mock()
        self.motion.move = Mock()
        self.handle = Mock(accepted=True)
        self.future = self.handle.get_result_async.return_value
        self.future.result.return_value.status = GoalStatus.STATUS_SUCCEEDED
        self.motion.wait = Mock(side_effect=[self.handle, self.future.result.return_value])
        spin = patch.object(pick.rclpy, 'spin_once')
        spin.start()
        self.addCleanup(spin.stop)

    def execute(self):
        return self.motion.action(self.motion.move, Mock())

    def test_completed_during_spin(self):
        self.future.done.side_effect = [False, True]
        self.execute()
        self.handle.cancel_goal_async.assert_not_called()

    def test_success_wins_cancel_race(self):
        self.future.done.return_value = False
        self.execute()
        self.handle.cancel_goal_async.assert_called_once()
        self.motion.wait.assert_called_with(self.future)

    def test_obstacle_requires_terminal_cancel(self):
        self.future.done.return_value = False
        self.future.result.return_value.status = GoalStatus.STATUS_CANCELED
        with self.assertRaises(pick.Interrupted):
            self.execute()
        self.motion.wait.assert_called_with(self.future)

    def test_cancel_timeout_stops_task(self):
        self.future.done.return_value = False
        self.motion.wait.side_effect = [self.handle, TimeoutError()]
        with self.assertRaises(TimeoutError):
            self.execute()
        self.handle.cancel_goal_async.assert_called_once()

    def test_execution_deadline_waits_for_stop(self):
        self.future.done.return_value = False
        self.motion.guard.changed.return_value = False
        with patch('time.monotonic', side_effect=[0, 46]), self.assertRaises(TimeoutError):
            self.execute()
        self.motion.wait.assert_called_with(self.future)


class Recovery(unittest.TestCase):
    def test_transfer_loss_returns_home_and_cleans_last_proxy(self):
        from feedback import Lost
        with patch('pick.Motion') as motion, patch('feedback.Feedback') as feedback, \
                patch('rclpy.wait_for_message.wait_for_message', return_value=(True, Mock())), \
                patch('pick.acquire', return_value={'red': Mock()}), \
                patch('pick.fit', return_value=(.4, -.2, .04, 0., .04, .04)), \
                patch.dict('os.environ', CAPTURE='0', TEST_DROP='0', TEST_MISS='0'):
            feedback.return_value.counts = {'red': 0}
            feedback.return_value.check.side_effect = [None, Lost()] * 3
            with self.assertRaises(Lost):
                pick.run(Mock())
            self.assertEqual(motion.return_value.release.call_count, 3)
            homes = [c for c in motion.return_value.go.call_args_list if c.args == (None,)]
            self.assertEqual(len(homes), 2)


class Perception(unittest.TestCase):
    def test_projection(self):
        rgb = np.full((10, 10, 3), [255, 0, 0], dtype=np.uint8)
        depth = np.full((10, 10), .04)
        tf = Mock()
        tf.translation.x = tf.translation.y = tf.translation.z = 0.
        tf.rotation.x = tf.rotation.y = tf.rotation.z = 0.
        tf.rotation.w = 1.
        k = [100., 0, 5, 0, 100., 5, 0, 0, 1]
        self.assertEqual(len(list(observe.detect(rgb, depth, k, tf))), 1)
        for idx, value in [(0, 0), (4, -1), (2, np.nan)]:
            bad = k.copy()
            bad[idx] = value
            self.assertFalse(list(observe.detect(rgb, depth, bad, tf)))
        tf.translation.x = np.inf
        self.assertFalse(list(observe.detect(rgb, depth, k, tf)))

    def test_timeout_cleanup(self):
        node = Mock()
        with patch.object(observe, 'Buffer'), patch.object(observe, 'TransformListener') as listener, \
                patch.object(observe.mf, 'Subscriber'), patch.object(observe, 'collect', side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                observe.acquire(node)
            listener.return_value.unregister.assert_called_once()
            self.assertEqual(node.destroy_subscription.call_count, 3)


class Contacts(unittest.TestCase):
    def test_missing_topic_or_silent_table(self):
        counts = dict.fromkeys(TOPICS, 1)
        data = dict(frames=18, by_topic=counts)
        self.assertTrue(task_coverage(data))
        table = next(t for t in counts if '/table/' in t)
        counts[table] = 0
        data['frames'] -= 1
        self.assertFalse(task_coverage(data))
        del counts[table]
        self.assertFalse(task_coverage(data))

    def test_mount_and_part_exclusions(self):
        self.assertFalse(unintended(('table::top', 'fr3::fr3_link0::base')))
        self.assertFalse(unintended(('block0::solid', 'bin0::base')))
        self.assertTrue(unintended(('table::top', 'fr3::finger::left')))


if __name__ == '__main__':
    unittest.main()
