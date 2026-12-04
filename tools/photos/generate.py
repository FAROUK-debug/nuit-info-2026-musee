# Photo-real exhibit images with Google's Nano Banana (Gemini image model).
# The key is read from ../gemini-key.txt next to the repo (never in the repo, never printed).
# Run from the repo root:  python tools/photos/generate.py [exhibit-id ...]
# Writes public/assets/exhibits/<id>.webp (1024x768) and prints each id.
import base64, io, json, os, sys, time, urllib.request
from PIL import Image

MODEL = 'gemini-3.1-flash-lite-image'
here = os.path.dirname(os.path.abspath(__file__))
key = open(os.path.join(here, '..', '..', '..', 'gemini-key.txt'), encoding='utf-8-sig').read().strip()
spec = json.load(open(os.path.join(here, 'prompts.json'), encoding='utf8'))
ids = sys.argv[1:] or list(spec['exhibits'])
out_dir = os.path.join('public', 'assets', 'exhibits')

for i in ids:
    prompt = spec['exhibits'][i][0] + ' ' + spec['style']
    body = json.dumps({'contents': [{'parts': [{'text': prompt}]}],
                       'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': '4:3'}}}).encode()
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent', body,
                                 {'x-goog-api-key': key, 'Content-Type': 'application/json'})
    for attempt in range(3):
        try:
            res = json.load(urllib.request.urlopen(req, timeout=180)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429, 500, 503) and attempt < 2: time.sleep(20); continue
            sys.exit(f'{i}: HTTP {e.code} {msg}')
    parts = res['candidates'][0]['content']['parts']
    data = next(p['inlineData']['data'] for p in parts if 'inlineData' in p)
    img = Image.open(io.BytesIO(base64.b64decode(data))).convert('RGB')
    w, h = img.size; t = min(w / 4, h / 3)  # crop to exactly 4:3, then 1024x768
    img = img.crop(((w - 4 * t) / 2, (h - 3 * t) / 2, (w + 4 * t) / 2, (h + 3 * t) / 2)).resize((1024, 768), Image.LANCZOS)
    img.save(os.path.join(out_dir, i + '.webp'), quality=82)
    print('GENERATED', i, flush=True)
