"""Collect raw camera snapshots from the existing manual operation server."""
import argparse
from datetime import datetime
from pathlib import Path
import time
from urllib.request import urlopen

parser = argparse.ArgumentParser()
parser.add_argument('--interval', type=float, default=1.0)
parser.add_argument('--seconds', type=float, default=300)
args = parser.parse_args()
if args.interval <= 0 or args.seconds <= 0:
    parser.error('interval and seconds must be positive')
output = Path(__file__).resolve().parent / 'data' / 'sponge_detection' / datetime.now().strftime('%Y%m%d_%H%M%S')
output.mkdir(parents=True)
print(f'Saving raw images to {output}', flush=True)
deadline = time.monotonic() + args.seconds
count = 0
try:
    while time.monotonic() < deadline:
        started = time.monotonic()
        with urlopen('http://127.0.0.1:8767/camera.jpg', timeout=5) as response:
            data = response.read()
            if not response.headers.get('Content-Type', '').startswith('image/jpeg'):
                raise RuntimeError('Camera endpoint did not return JPEG')
        if not data.startswith(b'\xff\xd8'):
            raise RuntimeError('Invalid JPEG response')
        (output / f'{count:06d}.jpg').write_bytes(data)
        count += 1
        time.sleep(max(0, args.interval - (time.monotonic() - started)))
finally:
    print(f'Saved {count} images to {output}', flush=True)
