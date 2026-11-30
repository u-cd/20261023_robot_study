"""PC-side motion tests with a fake V4 board; no robot is moved."""
from collections import deque
import time
import unittest
from ui.arm import ArmConnection


class Board:
    def __init__(self):
        self.angles = [90]*5
        self.lines = deque()
        self.writes = []
        self.closed = False
        self.fail = False

    def write(self, data):
        if self.fail:
            raise OSError('USB lost')
        self.writes.append(data)
        words = data.decode().split()
        if words[0] == 'STATUS':
            for index, angle in enumerate(self.angles):
                self.lines.append(f'{index+1} ON commanded={angle}\n'.encode())
        elif words[0] in ('ANGLE', 'START'):
            self.angles[int(words[1])-1] = int(words[2])
        self.lines.append(b'DONE\n')

    def readline(self):
        return self.lines.popleft() if self.lines else b''

    def close(self):
        self.closed = True


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.arm = ArmConnection()
        self.board = Board()
        self.arm.port = self.board
        self.arm.status()

    def tearDown(self):
        self.arm.close()
        thread = self.arm.motion_thread
        if thread:
            thread.join(timeout=1)

    def wait_for(self, condition):
        deadline = time.monotonic()+2
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(.005)
        self.fail('motion did not finish')

    def test_step_sends_absolute_angle_without_dropping_fast_commands(self):
        self.arm.action(dict(action='step', joint=3, direction='+'))
        self.arm.action(dict(action='step', joint=3, direction='+'))
        self.assertEqual(self.board.angles[2], 92)
        self.assertIn(b'ANGLE 3 91\n', self.board.writes)
        self.assertIn(b'ANGLE 3 92\n', self.board.writes)
        self.assertFalse(any(w.startswith(b'STEP') for w in self.board.writes))

    def test_move_interpolates_then_stops_at_target(self):
        self.arm.command('SPEED 2 100')
        self.arm.command('MOVE 2 93')
        self.wait_for(lambda:self.arm.motion_thread is None)
        self.assertEqual(self.board.angles[1], 93)
        self.assertEqual([w for w in self.board.writes if w.startswith(b'ANGLE')],
                         [b'ANGLE 2 91\n', b'ANGLE 2 92\n', b'ANGLE 2 93\n'])

    def test_batch_stop_cancels_pending_motion(self):
        self.arm.move_batch([100]*5)
        self.arm.command('STOP')
        stopped = self.board.angles.copy()
        time.sleep(.1)
        self.assertEqual(self.board.angles, stopped)
        self.assertEqual(self.arm.targets, stopped)
        self.assertNotIn(b'STOP\n', self.board.writes)

    def test_stop_and_close_send_no_serial_stop(self):
        before = self.board.writes.copy()
        self.arm.action(dict(action='stop'))
        self.assertEqual(self.board.writes[len(before):], [b'STATUS\n'])
        before = self.board.writes.copy()
        self.arm.close()
        self.assertEqual(self.board.writes, before)
        self.assertTrue(self.board.closed)

    def test_jog_expires_without_browser_refresh(self):
        self.arm.command('JOG 1 +')
        self.wait_for(lambda:self.arm.motion_thread is None)
        stopped = self.board.angles.copy()
        time.sleep(.1)
        self.assertEqual(stopped, self.board.angles)
        self.assertGreater(stopped[0], 90)
        self.assertIsNone(self.arm.jog_joint)

    def test_worker_usb_failure_is_not_retried(self):
        with self.arm.lock:
            self.arm.command('MOVE 2 100')
            self.board.fail = True
        self.wait_for(lambda:self.arm.motion_thread is None)
        self.assertIsNone(self.arm.port)
        self.assertTrue(self.board.closed)
        self.assertIn('USB lost', self.arm.motion_error)

    def test_bad_batch_does_not_change_targets(self):
        before = self.arm.targets.copy()
        with self.assertRaises(ValueError):
            self.arm.move_batch([100,100,200,100,100])
        self.assertEqual(self.arm.targets, before)
        self.assertFalse(any(w.startswith(b'ANGLE') for w in self.board.writes))
