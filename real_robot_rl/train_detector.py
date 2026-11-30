"""Train a single-class sponge detector on manually labeled camera images."""
import argparse
from pathlib import Path
from datetime import datetime
from ultralytics import YOLO
import ultralytics.utils.torch_utils as torch_utils
torch_utils.NUM_THREADS = 2

parser = argparse.ArgumentParser()
parser.add_argument('--imgsz', type=int, choices=[320, 640], default=320)
parser.add_argument('--model', required=True, help='Official model name or checkpoint path')
parser.add_argument('--data', type=Path, required=True, help='Dataset YAML path')
parser.add_argument('--epochs', type=int, default=20)
args = parser.parse_args()

ROOT = Path(__file__).resolve().parent
run_name = 'sponge_' + Path(args.model).stem + '_' + str(args.imgsz) + '_' + datetime.now().strftime('%Y%m%d_%H%M%S')
dataset = args.data.expanduser().resolve()
if not dataset.is_file():
    parser.error(f'Dataset YAML does not exist: {dataset}')
model = YOLO(args.model)
model.train(data=str(dataset), epochs=args.epochs, imgsz=args.imgsz, batch=8,
            device='cpu', workers=2, project=str(ROOT/'runs'), name=run_name,
            exist_ok=False, seed=0, cache=True, plots=True)
