"""Select low-confidence or missed sponge frames for annotation."""
from pathlib import Path
import json
import torch
from ultralytics import YOLO
import ultralytics.utils.torch_utils as torch_utils
torch_utils.NUM_THREADS = 2

ROOT = Path(__file__).resolve().parent
source = ROOT / 'data/sponge_detection/20261125_203330'
torch.set_num_threads(2)
model = YOLO(ROOT/'runs/sponge_only_320_fast/weights/best.pt')
selected = []
rows = []
for result in model.predict(source=str(source), stream=True, imgsz=640, device='cpu',
                            conf=0.01, max_det=1, verbose=False):
    confidence = float(result.boxes.conf.max()) if len(result.boxes) else 0.0
    # Match the live UI threshold when identifying undetected frames.
    reason = 'undetected' if confidence < 0.25 else 'low_confidence' if confidence < 0.75 else 'detected'
    path = str(Path(result.path).relative_to(ROOT))
    rows.append(dict(image=path, confidence=confidence, reason=reason))
    if reason != 'detected':
        selected.append(path)
output = source / 'selection.json'
output.write_text(json.dumps(dict(threshold=0.75, undetected_threshold=0.25,
                                 selected=selected, results=rows), indent=2))
print(json.dumps(dict(total=len(rows), selected=len(selected),
                     undetected=sum(r['reason']=='undetected' for r in rows),
                     low_confidence=sum(r['reason']=='low_confidence' for r in rows))))
