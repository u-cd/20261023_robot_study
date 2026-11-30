"""Local single-class sponge bounding box annotation UI."""
import json
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'data/sponge_detection'
parser = argparse.ArgumentParser()
parser.add_argument('--selection', type=Path)
args = parser.parse_args()
images = sorted(ROOT.glob('*/*.jpg'))
if args.selection:
    selected = json.loads(args.selection.read_text())['selected']
    images = [Path(__file__).resolve().parent / path for path in selected]
PAGE = """<!doctype html><meta charset="utf-8"><title>スポンジのアノテーション</title>
<style>body{font:18px sans-serif;margin:20px}canvas{width:960px;max-width:100%;touch-action:none;border:1px solid #888}button{font-size:18px;margin:8px}</style>
<p>スポンジをドラッグで囲み、四辺・四隅をドラッグして調整できます。枠の内側は移動、矢印キーは1px移動です。画像外にはみ出す部分は画像の端まで囲みます。</p>
<button onclick="load(index-1)">前へ</button><button onclick="save(false)">枠を保存して次へ</button><button onclick="save(true)">スポンジなしで保存して次へ</button><span id="status"></span><br>
<canvas id="c"></canvas>
<script>
let index=0,box=null,start=null,original=null,mode=null,img=new Image(),items=[];
const c=document.getElementById('c'),ctx=c.getContext('2d'),status=document.getElementById('status');
function draw(){ctx.drawImage(img,0,0);if(box){ctx.strokeStyle='#00ff00';ctx.lineWidth=2;ctx.strokeRect(...box);ctx.fillStyle='#00ff00';const [x,y,w,h]=box;for(const [a,b] of [[x,y],[x+w/2,y],[x+w,y],[x,y+h/2],[x+w,y+h/2],[x,y+h],[x+w/2,y+h],[x+w,y+h]])ctx.fillRect(a-3,b-3,6,6)}}
async function load(i){if(i<0||i>=items.length)return;index=i;box=null;const r=await fetch('/label/'+i);box=await r.json();img.onload=()=>{c.width=img.width;c.height=img.height;draw()};img.src='/image/'+i;status.textContent=(i+1)+' / '+items.length+' '+items[i]}
function pos(e){const r=c.getBoundingClientRect();return [Math.max(0,Math.min(c.width,(e.clientX-r.left)*c.width/r.width)),Math.max(0,Math.min(c.height,(e.clientY-r.top)*c.height/r.height))]}
function hit(p){if(!box)return 'new';const [x,y,w,h]=box,t=9*c.width/c.getBoundingClientRect().width;let edge='';
if(p[1]>=y-t&&p[1]<=y+h+t){if(Math.abs(p[0]-x)<=t)edge+='l';else if(Math.abs(p[0]-x-w)<=t)edge+='r'}
if(p[0]>=x-t&&p[0]<=x+w+t){if(Math.abs(p[1]-y)<=t)edge+='t';else if(Math.abs(p[1]-y-h)<=t)edge+='b'}
return edge||(p[0]>x&&p[0]<x+w&&p[1]>y&&p[1]<y+h?'move':'new')}
c.onpointerdown=e=>{start=pos(e);mode=hit(start);original=box?[...box]:null;c.setPointerCapture(e.pointerId);e.preventDefault()};
c.onpointermove=e=>{const p=pos(e);if(!start){const m=hit(p);c.style.cursor=m==='move'?'move':m==='new'?'crosshair':m.length===1?(m==='l'||m==='r'?'ew-resize':'ns-resize'):(m==='lt'||m==='rb'?'nwse-resize':'nesw-resize');return}
const dx=p[0]-start[0],dy=p[1]-start[1];
if(mode==='new')box=[Math.min(start[0],p[0]),Math.min(start[1],p[1]),Math.abs(dx),Math.abs(dy)];
else if(mode==='move')box=[Math.max(0,Math.min(c.width-original[2],original[0]+dx)),Math.max(0,Math.min(c.height-original[3],original[1]+dy)),original[2],original[3]];
else{let [l,t,w,h]=original,r=l+w,b=t+h;if(mode.includes('l'))l=Math.min(p[0],r-1);if(mode.includes('r'))r=Math.max(p[0],l+1);if(mode.includes('t'))t=Math.min(p[1],b-1);if(mode.includes('b'))b=Math.max(p[1],t+1);box=[l,t,r-l,b-t]}draw()};
c.onpointerup=c.onpointercancel=()=>{start=null};
document.addEventListener('keydown',e=>{if(!box)return;const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(!delta)return;e.preventDefault();box[0]=Math.max(0,Math.min(c.width-box[2],box[0]+delta[0]));box[1]=Math.max(0,Math.min(c.height-box[3],box[1]+delta[1]));draw()});
async function save(empty){if(!empty&&(!box||box[2]<2||box[3]<2)){alert('スポンジを囲んでください');return}
const r=await fetch('/label/'+index,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({box:empty?null:box,width:c.width,height:c.height})});
if(!r.ok){alert('保存失敗');return}if(index+1<items.length)load(index+1);else status.textContent='最後の画像を保存しました'}
fetch('/items').then(r=>r.json()).then(v=>{items=v;load(0)});
</script>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, mime):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/':
            self.reply(PAGE.encode(), 'text/html; charset=utf-8')
        elif self.path == '/items':
            self.reply(json.dumps([str(p.relative_to(ROOT)) for p in images]).encode(), 'application/json')
        elif self.path.startswith('/image/'):
            self.reply(images[int(self.path.split('/')[-1])].read_bytes(), 'image/jpeg')
        elif self.path.startswith('/label/'):
            label = images[int(self.path.split('/')[-1])].with_suffix('.json')
            box = json.loads(label.read_text())['box'] if label.exists() else None
            self.reply(json.dumps(box).encode(), 'application/json')
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.path.startswith('/label/'):
            self.send_error(404)
            return
        record = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        path = images[int(self.path.split('/')[-1])]
        path.with_suffix('.json').write_text(json.dumps(record))
        box = record['box']
        text = ''
        if box:
            x, y, w, h = box
            width, height = record['width'], record['height']
            text = f'0 {(x+w/2)/width:.6f} {(y+h/2)/height:.6f} {w/width:.6f} {h/height:.6f}\n'
        path.with_suffix('.txt').write_text(text)
        self.reply(b'{}', 'application/json')


if __name__ == '__main__':
    print(f'{len(images)} images: http://127.0.0.1:8768', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8768), Handler).serve_forever()
