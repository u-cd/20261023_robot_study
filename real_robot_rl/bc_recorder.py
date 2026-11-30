"""Record pre-action camera observations and one-degree teacher commands."""
from datetime import datetime
import json
from pathlib import Path
import shutil
import threading
import time

import numpy as np


class BCRecorder:
    def __init__(self, camera, send, config, root):
        self.camera, self.send, self.config = camera, send, config
        self.root = Path(root)
        self.lock = threading.RLock()
        self.folder = None
        self.recording = False
        self.samples = 0
        self.error = ''
        self.last_action_ns = 0

    def restore_pending(self):
        # UIの再起動でも未保存の実演を破棄しない。最新の未完了記録だけを再開候補にする。
        for folder in sorted(self.root.glob('*'), reverse=True):
            metadata_path = folder / 'episode.json'
            if not metadata_path.is_file():
                continue
            metadata = json.loads(metadata_path.read_text())
            if metadata.get('status') != 'recording':
                continue
            path = folder / 'samples.jsonl'
            rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
            self.folder = folder
            self.samples = len(rows)
            self.error = 'UI再起動前の未保存実演です。保存角度を確認して各関節を有効化してください。'
            if rows:
                angles = np.asarray(rows[-1]['angles']).copy()
                angles[[0, 1, 2, 4]] += rows[-1]['action']
                return angles.tolist()
            return None
        return None

    @staticmethod
    def angles(state, *, settled=True):
        joints = sorted(state.get('joints', []), key=lambda joint: joint['joint'])
        if (not state.get('connected') or len(joints) != 5
                or not all(j['active'] for j in joints)
                or (settled and not all(j['angle'] == j['target'] for j in joints))):
            raise ValueError('全関節を有効にし、停止・保持してから実演してください。')
        return np.array([j['angle'] for j in joints], dtype=float)

    def status(self):
        return dict(recording=self.recording, samples=self.samples,
                    folder=str(self.folder) if self.folder else None, error=self.error)

    def start(self):
        with self.lock:
            if self.folder is not None:
                raise ValueError('現在の実演を保存または破棄してください。')
            angles = self.angles(self.send({'action': 'status'}))
            if not np.array_equal(angles, self.config['initial_angles']):
                raise ValueError('初期姿勢へ戻してから実演を開始してください。')
            self.folder = self.root / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            (self.folder / 'frames').mkdir(parents=True)
            (self.folder / 'episode.json').write_text(json.dumps(
                dict(status='recording', config=self.config,
                     action_order=['base', 'shoulder', 'elbow', 'gripper']), indent=2))
            self.samples, self.error, self.last_action_ns = 0, '', 0
            self.recording = True

    def pause(self, error):
        with self.lock:
            if self.folder is not None:
                self.recording = False
                self.error = error

    def resume(self):
        with self.lock:
            if self.folder is None or self.recording:
                raise ValueError('一時停止中の実演がありません。')
            self.angles(self.send({'action': 'status'}))
            self.camera.snapshot()
            # 切断区間はサンプルにせず、新しい画像から記録を再開する。
            with (self.folder / 'interruptions.jsonl').open('a') as stream:
                stream.write(json.dumps(dict(resumed_ns=time.monotonic_ns(), error=self.error))+'\n')
            self.error = ''
            self.last_action_ns = time.monotonic_ns()
            self.recording = True

    def perform_step(self, command):
        try:
            return self._perform_step(command)
        except (RuntimeError, OSError) as error:
            self.pause(str(error))
            raise

    def _perform_step(self, command):
        with self.lock:
            if not self.recording:
                raise ValueError('実演の記録を開始してください。')
            action = np.zeros(4, dtype=np.float32)
            joint = command.get('joint')
            if joint not in [1, 2, 3, 5] or command.get('direction') not in ['+', '-']:
                raise ValueError('実演では手首以外の1度ステップを使ってください。')
            action[[1, 2, 3, 5].index(joint)] = 1 if command['direction'] == '+' else -1
            before = self.angles(self.send({'action': 'status'}))
            target = before.copy()
            target[joint-1] += action[[1, 2, 3, 5].index(joint)]
            limits = np.asarray(self.config['joint_limits'])
            boundary = np.asarray(self.config['shoulder_elbow_boundary'])
            required = np.interp(target[1], boundary[:, 0], boundary[:, 1]) + self.config['elbow_margin_deg']
            if (np.any(target < limits[:, 0]) or np.any(target > limits[:, 1])
                    or target[2] < required):
                raise ValueError('学習用の操作範囲から外れる指令です。')
            sequence, captured, jpg = self.camera.snapshot()
            deadline = time.monotonic() + 1
            while captured <= self.last_action_ns:
                if time.monotonic() >= deadline:
                    raise RuntimeError('動作後の新しいカメラ画像を取得できません。')
                time.sleep(.02)
                sequence, captured, jpg = self.camera.snapshot()
            try:
                state = self.send(command)
                deadline = time.monotonic() + 2
                while not np.array_equal(self.angles(state, settled=False), target):
                    if time.monotonic() >= deadline:
                        raise RuntimeError('実演の1度指令の完了を確認できません。')
                    time.sleep(.05)
                    state = self.send({'action': 'status'})
                self.last_action_ns = time.monotonic_ns()
                image = f'frames/{self.samples:06d}.jpg'
                (self.folder / image).write_bytes(jpg)
                with (self.folder / 'samples.jsonl').open('a') as stream:
                    stream.write(json.dumps(dict(image=image, angles=before.tolist(),
                                                 action=action.tolist(), frame_sequence=sequence,
                                                 frame_captured_ns=captured,
                                                 command_completed_ns=self.last_action_ns))+'\n')
                self.samples += 1
                return state
            except Exception as error:
                self.error = str(error)
                self.recording = False
                try:
                    self.send({'action': 'stop'})
                except Exception:
                    pass
                raise

    def finish(self, success):
        with self.lock:
            if self.folder is None:
                raise ValueError('記録中の実演がありません。')
            try:
                self.send({'action': 'stop'})
            except Exception:
                if success:
                    raise
            if success:
                if self.error or self.samples == 0:
                    raise ValueError('有効なサンプルがありません。実演を破棄してください。')
                path = self.folder / 'episode.json'
                metadata = json.loads(path.read_text())
                metadata.update(status='success', samples=self.samples)
                path.write_text(json.dumps(metadata, indent=2))
            else:
                shutil.rmtree(self.folder)
            self.recording = False
            self.folder = None
