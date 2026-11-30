"""Compare CPU detector latency with preloaded identical images."""
from pathlib import Path
import json
import time
import cv2
import numpy as np
import torch
from ultralytics import YOLO
import ultralytics.utils.torch_utils as torch_utils

torch_utils.NUM_THREADS = 2
torch.set_num_threads(2)
cv2.setNumThreads(1)
root = Path(__file__).resolve().parent
paths = sorted((root/'data/sponge_additional_20261125_214850/images/val').glob('*.jpg'))[::4]
images = [cv2.imread(str(p)) for p in paths]
results = {}
for name, run in [
    ('YOLOv8n', 'sponge_yolov8n_320_20261125_222823'),
    ('YOLO11n', 'sponge_yolo11n_320_20261125_225242'),
    ('YOLO26n', 'sponge_yolo26n_320_20261125_232157'),
]:
    model = YOLO(root/'runs'/run/'weights/best.pt')
    def predict(frame):
        return model.predict(frame, imgsz=320, device='cpu', conf=.25, max_det=1, verbose=False)[0]
    for _ in range(10):
        predict(images[0])
    elapsed = []
    forward = []
    for _ in range(3):
        for frame in images:
            start = time.perf_counter()
            prediction = predict(frame)
            elapsed.append((time.perf_counter()-start)*1000)
            forward.append(prediction.speed['inference'])
    results[name] = dict(samples=len(elapsed), median_ms=float(np.median(elapsed)),
                         mean_ms=float(np.mean(elapsed)), p95_ms=float(np.percentile(elapsed,95)),
                         forward_median_ms=float(np.median(forward)))
    print(name, results[name], flush=True)
output = root/'runs/detector_speed_comparison.json'
output.write_text(json.dumps(dict(imgsz=320, batch=1, threads=2, confidence=.25,
                                 max_detections=1, warmup=10, results=results), indent=2))
