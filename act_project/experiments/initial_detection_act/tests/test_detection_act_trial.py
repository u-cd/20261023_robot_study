import sys
from pathlib import Path
import threading
import tempfile
import json
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_detection_act import bounded_targets, Trial


class TrialTest(unittest.TestCase):
    def test_next_trial_preserves_logs_and_invalidates_detections(self):
        with tempfile.TemporaryDirectory() as folder:
            trial=Trial.__new__(Trial)
            trial.session_output=trial.output=Path(folder)
            (trial.output/'metadata.json').write_text('{}')
            previous=trial.output/'steps.jsonl';previous.write_text('{"index":1}\n')
            trial.trial_number=1;trial.completed_steps=10;trial.misses=3
            trial.last_state=[];trial.worker=None
            trial.returner=type('Returner',(),{'active':False})()
            trial.frozen=np.ones((2,6));trial.boxes=np.ones((2,5));trial.last_prediction=[1]*5
            trial.next_trial()
            self.assertEqual(previous.read_text(),'{"index":1}\n')
            self.assertEqual(trial.output.name,'trial_002')
            self.assertIsNone(trial.frozen);self.assertIsNone(trial.last_prediction)
            self.assertEqual(trial.completed_steps,0)
            self.assertEqual(json.loads((Path(folder)/'trial_summary.json').read_text())['steps'],10)
            trial.returner.active=True
            with self.assertRaises(ValueError):trial.next_trial()

    def test_limits_delta_and_wrist(self):
        current=np.array([1,179,40,80,149])
        result=bounded_targets([-300,900,50,12,300],current)
        np.testing.assert_equal(result,[0,180,42,80,150])
        self.assertLessEqual(np.abs(result-current).max(),2)
        for invalid in ([1,2],[1,2,3,float('nan'),5],[1,2,3,float('inf'),5]):
            with self.assertRaises(ValueError):bounded_targets(invalid,current)

    def test_motion_uses_shared_connection(self):
        from unittest.mock import Mock
        trial=Trial.__new__(Trial)
        trial.arm=Mock()
        target=[70,113,43,80,90]
        trial.move_batch(target)
        trial.arm.move_batch.assert_called_once_with(target)


if __name__=='__main__':unittest.main()
