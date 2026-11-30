"""Single HTTP server for arm control, camera, detection and PPO training."""
import argparse
import json
from pathlib import Path
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np
from ultralytics import YOLO

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'act_project'))
from ui.arm import ReturnToInitial
from arm_recovery import RecoverableArmConnection
import training_control
from bc_recorder import BCRecorder

ROOT = Path(__file__).resolve().parents[1] / 'act_project'


class SpongeDetector:
    def __init__(self, weights):
        self.model = YOLO(weights)
        self.lock = threading.Lock()
        self.line_ratio = .5
        self.line_offset = 50
        self.hold_seconds = .5
        self.contact_since = None
        self.last_frame_at = None

    def annotate(self, jpg):
        frame = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
        success_line = round(frame.shape[0] * self.line_ratio) + self.line_offset
        with self.lock:
            result = self.model.predict(frame, device='cpu', verbose=False, conf=0.25, max_det=1)[0]
            now = time.monotonic()
            bottom = None
            for candidate in result.boxes:
                if 'sponge' in result.names[int(candidate.cls.item())].lower():
                    bottom = float(candidate.xyxy[0, 3])
                    break
            if self.last_frame_at is None or now - self.last_frame_at > 1.0:
                self.contact_since = None
            self.last_frame_at = now
            if bottom is not None and bottom <= success_line:
                if self.contact_since is None:
                    self.contact_since = now
                held = now - self.contact_since
                label = 'SUCCESS' if held >= self.hold_seconds else f'HOLD {held:.1f}/{self.hold_seconds:.1f}s'
            else:
                self.contact_since = None
                label = 'SEARCHING' if bottom is None else 'NOT YET'
        for box in result.boxes:
            name = result.names[int(box.cls.item())]
            if 'sponge' not in name.lower():
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, f'{name} {box.conf.item():.2f} bottom={y2}px',
                        (x1, max(18, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 0), 1)
        color = (0, 255, 0) if label == 'SUCCESS' else (0, 200, 255)
        cv2.line(frame, (0, success_line), (frame.shape[1]-1, success_line), color, 2)
        cv2.rectangle(frame, (0, frame.shape[0]-36), (frame.shape[1], frame.shape[0]), (0, 0, 0), -1)
        cv2.putText(frame, f'{label} | bottom <= {success_line}px for 0.5s', (10, frame.shape[0]-12),
                    cv2.FONT_HERSHEY_SIMPLEX, .65, color, 2)
        return cv2.imencode('.jpg', frame)[1].tobytes()


class Camera:
    def __init__(self, source, size):
        self.lock = threading.Lock()
        self.latest = None
        self.error = ''
        self.done = threading.Event()
        self.cap = cv2.VideoCapture(source, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not self.cap.isOpened():
            raise RuntimeError('Webカメラを開けません。ほかのカメラアプリを閉じてください。')
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        sequence = 0
        while not self.done.is_set():
            ok, frame = self.cap.read()
            captured = time.monotonic_ns()
            if not ok:
                self.error = 'カメラの画像取得に失敗しました。'
                self.done.wait(.05)
                continue
            ok, jpg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if ok:
                with self.lock:
                    sequence += 1
                    self.latest = (sequence, captured, jpg.tobytes())
                    self.error = ''

    def snapshot(self):
        with self.lock:
            if self.latest is None or time.monotonic_ns() - self.latest[1] > 500_000_000:
                raise RuntimeError(self.error or 'カメラ画像が古いか、まだ取得できていません。')
            return self.latest

    def close(self):
        self.done.set()
        self.thread.join(timeout=2)
        self.cap.release()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--http-port', type=int, default=8767)
    args = parser.parse_args()
    training_control.ui_url = f'http://127.0.0.1:{args.http_port}'
    config = json.loads((ROOT / 'configs/demonstration.json').read_text())
    rl_config = json.loads(Path(__file__).with_name('ppo_config.json').read_text())
    config['initial_angles_deg'] = rl_config['initial_angles']
    cam_config = json.loads((ROOT / 'configs/camera.json').read_text())
    arm = RecoverableArmConnection()
    camera = Camera(cam_config['camera'], cam_config['image_size'])
    returner = ReturnToInitial(arm.action, config['initial_angles_deg'], arm.lock)
    bc = BCRecorder(camera, arm.action, rl_config, Path(__file__).parent/'data/bc_demonstrations')
    saved_angles = bc.restore_pending()
    if saved_angles is not None:
        arm.recovery_angles = saved_angles
    transition_lock = threading.RLock()
    token = secrets.token_urlsafe(32)
    page = (Path(__file__).with_name('arm.html')).read_text().replace('__TOKEN__', token)
    page = page.replace('const defaultAngles=[90,0,0,80,90];', 'const defaultAngles='+json.dumps(config['initial_angles_deg'])+';')
    extra = (Path(__file__).with_name('collect.html')).read_text().replace('__TOKEN__', token)
    page = page.replace('<!-- WORKSPACE_START -->', '<div class="collect-workspace"><div class="collect-controls">')
    page = page.replace('<!-- WORKSPACE_END -->', '</div><aside class="collect-preview">'+extra+'</aside></div>')
    legend = '<p style="padding:10px;background:#eee">持ち上げ判定（仮） 検出枠の下端が画像中央＋50pxの線より上を0.5秒維持で成功。カメラ映像上に判定を表示します。</p>'
    page = page.replace('<!-- DETECTION_LEGEND -->', legend, 1)
    page += Path(__file__).with_name('bc_controls.html').read_text().replace('__TOKEN__', token)
    page += Path(__file__).with_name('training_controls.html').read_text().replace('__TOKEN__', token)
    page += "<script>request({action:'status'}).catch(e=>show(e.message,true));</script>"

    class Handler(BaseHTTPRequestHandler):
        def reply(self, value, mime='application/json', code=200):
            body = value if isinstance(value, bytes) else (json.dumps(value, ensure_ascii=False).encode() if mime=='application/json' else value.encode())
            self.send_response(code)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            try:
                if self.path == '/': self.reply(page, 'text/html; charset=utf-8')
                elif self.path.startswith('/live.jpg'):
                    self.reply(detector.annotate(camera.snapshot()[2]), 'image/jpeg')
                elif self.path.startswith('/camera.jpg'):
                    self.reply(camera.snapshot()[2], 'image/jpeg')
                elif self.path == '/bc/status':
                    self.reply(bc.status())
                elif self.path == '/training/status':
                    self.reply(training_control.status())
                elif self.path == '/home/status':
                    self.reply(returner.status())
                else: self.reply({}, code=404)
            except Exception as error:
                self.reply({'error': str(error)}, code=400)

        def do_POST(self):
            if self.headers.get('X-Arm-Token') != token:
                self.reply({}, code=403);return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 2048: raise ValueError('不正な入力です。')
                data = json.loads(self.rfile.read(size))
                if self.path == '/bc':
                    with transition_lock:
                        if training_control.status()['running'] or returner.status()['active']:
                            raise ValueError('学習・初期姿勢への移動を停止してください。')
                        action = data['action']
                        if action == 'start':
                            bc.resume() if bc.folder is not None else bc.start()
                        elif action in ('save', 'discard'):
                            bc.finish(action == 'save')
                        else:
                            raise ValueError('未知の実演操作です。')
                        self.reply(bc.status())
                elif self.path == '/training':
                    with transition_lock:
                        if data.get('action') in ('start', 'start_test', 'pretrain_bc', 'evaluate_bc'):
                            if returner.status()['active'] or bc.folder is not None:
                                raise ValueError('復帰動作と記録を停止してから学習を開始してください。')
                        self.reply(training_control.command(data['action']))
                elif self.path == '/shutdown':
                    training_control.stop_and_wait()
                    with transition_lock:
                        returner.cancel()
                        if returner.thread:
                            returner.thread.join(timeout=5)
                        try:
                            arm.action({'action': 'stop'})
                        except Exception:
                            pass
                        arm.action({'action': 'disconnect'})
                    self.reply({'message': 'カメラとアームの接続を閉じて終了します。'})
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                elif self.path == '/home':
                    with transition_lock:
                        if data.get('action') == 'start':
                            if bc.folder is not None or training_control.status()['running']:
                                raise ValueError('実演記録・学習を終了してから初期姿勢へ戻してください。')
                            returner.start()
                        elif data.get('action') == 'stop':
                            returner.cancel()
                            arm.action({'action':'stop'})
                        else:
                            raise ValueError('未知の復帰操作です。')
                    self.reply(returner.status())
                elif self.path == '/api':
                    with transition_lock:
                        if data.get('action') == 'stop':
                            returner.cancel()
                        elif returner.status()['active'] and data.get('action') != 'status':
                            raise ValueError('開始姿勢への移動中です。停止してから手動操作してください。')
                        if bc.folder is not None and not bc.recording and data.get('action') in ('step', 'jog'):
                            raise ValueError('再接続して保存角度で有効化し、実演の記録を再開してください。')
                        if bc.recording and data.get('action') not in ('step', 'status', 'stop'):
                            raise ValueError('実演記録中は1度ステップ操作を使ってください。')
                        if bc.recording and data.get('action') == 'step':
                            result = bc.perform_step(data)
                        else:
                            result = arm.action(data)
                        self.reply(result)
                else: self.reply({}, code=404)
            except Exception as error:
                if arm.port is None:
                    bc.pause(str(error))
                self.reply({'error': str(error), 'connected': arm.port is not None}, code=400)

        def log_message(self, *args): pass

    server = None
    try:
        detector = SpongeDetector(Path(__file__).parent / rl_config['detector_weights'])
        server = ThreadingHTTPServer(('127.0.0.1', args.http_port), Handler)
        training_control.ui_url = f'http://127.0.0.1:{server.server_address[1]}'
        print(f'実機RL UI {training_control.ui_url} / 起動時のアーム操作なし。', flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            training_control.stop_and_wait()
        finally:
            returner.cancel()
            if returner.thread:
                returner.thread.join(timeout=5)
            try:
                arm.close()
            finally:
                camera.close()
                if server is not None:
                    server.server_close()


if __name__ == '__main__':
    main()
