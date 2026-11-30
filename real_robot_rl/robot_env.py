"""Gymnasium adapter for the existing manual arm HTTP server."""
import json
import os
import re
import time
from urllib.request import Request, urlopen

import cv2
import gymnasium as gym
import numpy as np
from ultralytics import YOLO


class RobotEnv(gym.Env):
    def __init__(self, config, directory):
        super().__init__()
        config = dict(config)
        # UIから起動した場合は、アームと生画像を同じ統合サーバーから取得する。
        if os.environ.get('ROBOT_UI_URL'):
            config['arm_url'] = os.environ['ROBOT_UI_URL']
            config['camera_url'] = config['arm_url'] + '/camera.jpg'
        self.config = config
        if config['initial_angles'] is None or any(value is None for value in config['initial_angles']):
            raise ValueError('Confirm and set initial_angles before running the robot.')
        self.initial = np.asarray(config['initial_angles'], dtype=float)
        self.limits = np.asarray(config['joint_limits'], dtype=float)
        self.boundary = np.asarray(config['shoulder_elbow_boundary'])
        if self.initial.shape != (5,) or not self.allowed(self.initial, resetting=True):
            raise ValueError('Reset pose is outside the configured movement limits.')
        self.image_size = int(config.get('image_size', 84))
        self.action_space = gym.spaces.Box(-1, 1, (4,), dtype=np.float32)
        self.observation_space = gym.spaces.Dict({
            'image': gym.spaces.Box(0, 255, (3, self.image_size, self.image_size), dtype=np.uint8),
            'angles': gym.spaces.Box(0, 1, (5,), dtype=np.float32),
        })
        self.detector = YOLO(directory / config['detector_weights'])
        page = urlopen(config['arm_url'], timeout=3).read().decode()
        self.token = re.search(r"'X-Arm-Token':'([^']+)'", page)[1]
        self.steps = 0
        self.contact_since = None


    def allowed(self, angles, *, resetting=False):
        shoulder = angles[1]
        # Measured angles indicate table contact, not safe target poses.
        # Outside the measured shoulder interval, np.interp uses an unverified endpoint.
        minimum = np.interp(shoulder, self.boundary[:, 0], self.boundary[:, 1])
        limits = self.limits.copy()
        if resetting:
            limits[4, 0] = min(limits[4, 0], self.initial[4])
        return (np.all(np.isfinite(angles))
                and np.all(angles >= limits[:, 0])
                and np.all(angles <= limits[:, 1])
                and angles[2] >= minimum + self.config['elbow_margin_deg'])

    def send(self, data):
        request = Request(self.config['arm_url']+'/api', json.dumps(data).encode(),
                          {'Content-Type': 'application/json', 'X-Arm-Token': self.token})
        with urlopen(request, timeout=5) as response:
            state = json.load(response)
        joints = sorted(state.get('joints', []), key=lambda j: j['joint'])
        if not state.get('connected') or len(joints) != 5 or not all(j['active'] for j in joints):
            raise RuntimeError('Arm must be connected with all joints holding.')
        return np.asarray([j['angle'] for j in joints], dtype=float)

    def observe(self):
        with urlopen(self.config['camera_url'], timeout=3) as response:
            frame = cv2.imdecode(np.frombuffer(response.read(), np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            raise RuntimeError('Camera image unavailable.')
        angles = self.send({'action': 'status'})
        if not self.allowed(angles, resetting=True) or angles[3] != self.initial[3]:
            minimum_elbow = max(self.limits[2, 0], np.interp(
                angles[1], self.boundary[:, 0], self.boundary[:, 1])
                + self.config['elbow_margin_deg'])
            raise RuntimeError(
                f'Current pose is outside limits: angles={angles.tolist()}; '
                f'at shoulder={angles[1]:g}, elbow must be >= {minimum_elbow:.1f}; '
                f'wrist must be {self.initial[3]:g}. '
                'Use the manual UI to restore the configured initial pose before starting.')
        image = cv2.cvtColor(cv2.resize(frame, (self.image_size, self.image_size)), cv2.COLOR_BGR2RGB)
        return {'image': image.transpose(2, 0, 1),
                'angles': (angles/180).astype(np.float32)}, frame, angles

    def move_one_degree(self, angles, joint, direction, *, resetting=False):
        target = angles.copy()
        target[joint] += direction
        # Permit closing from the open reset pose toward the learning range.
        entering_range = joint == 4 and direction > 0 and angles[4] < self.limits[4, 0]
        if resetting:
            # Recovery may start outside the limits. Each command must reduce
            # the violation or remain inside the permitted region.
            def violation(pose):
                limits = self.limits.copy()
                limits[4, 0] = min(limits[4, 0], self.initial[4])
                required = np.interp(pose[1], self.boundary[:, 0], self.boundary[:, 1])
                required += self.config['elbow_margin_deg']
                return (np.maximum(limits[:, 0]-pose, 0).sum()
                        + np.maximum(pose-limits[:, 1], 0).sum()
                        + max(0, required-pose[2])
                        + abs(pose[3]-self.initial[3]))
            if not self.allowed(target, resetting=True) and violation(target) >= violation(angles):
                return angles
        elif not self.allowed(target, resetting=entering_range):
            return angles
        state = self.send({'action': 'step', 'joint': joint+1,
                           'direction': '+' if direction > 0 else '-'})
        deadline = time.monotonic() + 2
        while state[joint] != target[joint]:
            if time.monotonic() >= deadline:
                raise RuntimeError('Joint did not reach its commanded angle.')
            time.sleep(.05)
            state = self.send({'action': 'status'})
        return state

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        angles = self.send({'action': 'stop'})
        shoulder_interval = sorted([angles[1], self.initial[1]])
        shoulders = [shoulder_interval[0], shoulder_interval[1]]
        shoulders.extend(self.boundary[
            (self.boundary[:, 0] >= shoulder_interval[0])
            & (self.boundary[:, 0] <= shoulder_interval[1]), 0])
        required = np.interp(shoulders, self.boundary[:, 0], self.boundary[:, 1])
        clearance_elbow = float(np.ceil(max(
            self.initial[2], required.max()+self.config['elbow_margin_deg'],
            min(angles[2], self.limits[2, 1]))))
        if clearance_elbow > self.limits[2, 1]:
            raise RuntimeError('Reset path requires an elbow angle beyond its maximum.')
        # Raise the elbow before moving the shoulder through the return path.
        for joint, target in [(2, clearance_elbow), (3, self.initial[3]),
                              (4, self.initial[4]), (1, self.initial[1]),
                              (0, self.initial[0]), (2, self.initial[2])]:
            for _ in range(180):
                if angles[joint] == target:
                    break
                previous = angles.copy()
                angles = self.move_one_degree(angles, joint, int(np.sign(target-angles[joint])), resetting=True)
                if np.array_equal(previous, angles):
                    raise RuntimeError('Reset path blocked; manually restore the reset pose.')
            if joint == 4:
                time.sleep(self.config['settle_seconds'])
        self.steps = 0
        self.contact_since = None
        return self.observe()[0], {}

    def step(self, action):
        if not self.action_space.contains(np.asarray(action, dtype=np.float32)):
            raise ValueError('Invalid action.')
        try:
            angles = self.send({'action': 'status'})
            for joint, delta in zip([0, 1, 2, 4], action):
                if abs(delta) >= .33:
                    angles = self.move_one_degree(angles, joint, int(np.sign(delta)))
            observation, frame, _ = self.observe()
            result = self.detector.predict(frame, imgsz=320, conf=.25, max_det=1,
                                           device='cpu', verbose=False)[0]
            touching = len(result.boxes) > 0 and float(result.boxes.xyxy[0, 3]) <= frame.shape[0] * .5 + 50
            now = time.monotonic()
            if touching:
                if self.contact_since is None:
                    self.contact_since = now
            else:
                self.contact_since = None
            success = self.contact_since is not None and now-self.contact_since >= .5
            self.steps += 1
            return observation, float(success), success, self.steps >= self.config['episode_steps'] and not success, {'is_success': success}
        except Exception:
            self.close()
            raise

    def close(self):
        try:
            self.send({'action': 'stop'})
        except Exception:
            pass
