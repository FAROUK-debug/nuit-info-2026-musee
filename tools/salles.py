"""Blender panoramas → the web: public/assets/salles/<room>/stop-<i>.webp + content/salles.json.
  python3 tools/salles.py <render_dir>   (render_dir = where blender/museum_rooms.py wrote <room>/stop-*.png)
"""
import json, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1]
out = {}
for room in sorted(os.listdir(src)):
    hs = os.path.join(src, room, 'hotspots.json')
    if not os.path.exists(hs):
        continue
    meta = json.load(open(hs))
    pngs = [os.path.join(src, room, f'stop-{i}.png') for i in range(len(meta['stops']))]
    if not all(os.path.exists(p) for p in pngs):
        print('skip (not all stops rendered):', room); continue
    dst = os.path.join(ROOT, 'public', 'assets', 'salles', room)
    os.makedirs(dst, exist_ok=True)
    for i, p in enumerate(pngs):
        # 2560×1280 webp q78: ~300 KB a stop, sharp enough on a phone (measured by eye 04-12)
        Image.open(p).convert('RGB').save(os.path.join(dst, f'stop-{i}.webp'), quality=78, method=5)
    out[room] = {'stops': meta['stops'], 'hotspots': meta['hotspots']}
    print('ok', room, sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst)) // 1024, 'KB')
json.dump(out, open(os.path.join(ROOT, 'content', 'salles.json'), 'w'), ensure_ascii=False, indent=1)
