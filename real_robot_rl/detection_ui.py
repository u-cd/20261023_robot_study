"""Show existing manual controls with YOLO sponge boxes on the camera preview."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import threading
import time
import json
import re
import training_control

import cv2
import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
weights = ROOT / 'real_robot_rl/runs/sponge_yolo26n_320_20261125_232157/weights/best.pt'
if not weights.exists():
    weights = ROOT / 'act_project/models/detectors/yolov8n_sponge_coin_20261107.pt'
model = YOLO(weights)
lock = threading.Lock()
SUCCESS_LINE_RATIO = 0.5
SUCCESS_LINE_OFFSET = 50
HOLD_SECONDS = 0.5
contact_since = None
last_frame_at = None


class Handler(BaseHTTPRequestHandler):
    def relay(self):
        global contact_since, last_frame_at
        try:
            if self.path == '/training/status' and self.command == 'GET':
                self.respond(json.dumps(training_control.status()).encode(), 'application/json', 200)
                return
            if self.path in ('/training', '/shutdown') and self.command == 'POST':
                page = urlopen('http://127.0.0.1:8766', timeout=3).read().decode()
                token = re.search(r"'X-Arm-Token':'([^']+)'", page)[1]
                if self.headers.get('X-Arm-Token') != token:
                    self.respond(b'Forbidden', 'text/plain', 403)
                    return
                if self.path == '/shutdown':
                    training_control.stop_and_wait()
                    request = Request('http://127.0.0.1:8766/shutdown', b'{}',
                                      {'Content-Type': 'application/json', 'X-Arm-Token': token})
                    with urlopen(request, timeout=25) as response:
                        response.read()
                    self.respond(json.dumps({'message': '接続を閉じて終了しました。'}).encode(),
                                 'application/json', 200)
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                payload = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
                self.respond(json.dumps(training_control.command(payload['action'])).encode(), 'application/json', 200)
                return
            body = self.rfile.read(int(self.headers.get('Content-Length', 0))) if self.command == 'POST' else None
            headers = {key: self.headers[key] for key in ('Content-Type', 'X-Arm-Token') if key in self.headers}
            request = Request('http://127.0.0.1:8766' + self.path, data=body, headers=headers, method=self.command)
            with urlopen(request, timeout=10) as response:
                data, mime, status = response.read(), response.headers.get('Content-Type'), response.status
            if self.path == '/':
                legend = '<p style="padding:10px;background:#eee">持ち上げ判定（仮） 検出枠の下端が画像中央＋50pxの線より上を0.5秒維持で SUCCESS（成功）。HOLD は判定中、SEARCHING は未検出、NOT YET は上端未到達。現在の状態を表示し、条件から外れると解除します。</p>'
                token = re.search(r"'X-Arm-Token':'([^']+)'", data.decode())[1]
                controls = Path(__file__).with_name('training_controls.html').read_text().replace('__TOKEN__', token)
                data = legend.encode() + data + controls.encode()
            if self.path.startswith('/live.jpg'):
                frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                success_line = round(frame.shape[0] * SUCCESS_LINE_RATIO) + SUCCESS_LINE_OFFSET
                with lock:
                    result = model.predict(frame, device='cpu', verbose=False, conf=0.25, max_det=1)[0]
                    now = time.monotonic()
                    bottom = None
                    for candidate in result.boxes:
                        if 'sponge' in result.names[int(candidate.cls.item())].lower():
                            bottom = float(candidate.xyxy[0, 3])
                            break
                    if last_frame_at is None or now - last_frame_at > 1.0:
                        contact_since = None
                    last_frame_at = now
                    if bottom is not None and bottom <= success_line:
                        if contact_since is None:
                            contact_since = now
                        held = now - contact_since
                        label = 'SUCCESS' if held >= HOLD_SECONDS else f'HOLD {held:.1f}/{HOLD_SECONDS:.1f}s'
                    else:
                        contact_since = None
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
                data = cv2.imencode('.jpg', frame)[1].tobytes()
        except HTTPError as error:
            data, mime, status = error.read(), 'application/json', error.code
        except Exception as error:
            data, mime, status = str(error).encode(), 'text/plain; charset=utf-8', 502
        self.respond(data, mime, status)

    def respond(self, data, mime, status):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    do_GET = relay
    do_POST = relay


if __name__ == '__main__':
    print('Detection UI http://127.0.0.1:8767', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8767), Handler).serve_forever()
