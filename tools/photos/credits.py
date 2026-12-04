# Writes public/credits.html: who made each exhibit image (CC BY / CC BY-SA require it). Run after changing images:
#   python tools/photos/credits.py
import html, json
d = json.load(open('content/exhibits.json', encoding='utf8'))
rows = ''.join(f'<li><strong>{html.escape(e["title"])}</strong> : '
               + (f'<a href="{html.escape(e["credit"]["url"])}">{html.escape(e["credit"]["text"])}</a>' if e['credit'].get('url') else html.escape(e['credit']['text']))
               + '</li>\n' for e in d['exhibits'] if e.get('credit'))
# Floors, walls, plants and bust in the 3D rooms: photographed textures and scanned models (Poly Haven, CC0)
SCANS = [('herringbone_parquet', 'Parquet des salles'), ('marble_01', 'Marbre du hall'), ('white_stucco', 'Murs et plafonds'),
         ('beige_wall_001', 'Murs du hall'), ('potted_plant_02', 'Plantes'), ('marble_bust_01', 'Buste en marbre'), ('sculpture_exhibition', 'Reflets : photo 360° d’une galerie de sculptures (Oliksiy Yakovlyev)')]
scans = ''.join(f'<li><strong>{t}</strong> : <a href="https://polyhaven.com/a/{i}">{i}, Poly Haven, CC0</a></li>' for i, t in SCANS)
open('public/credits.html', 'w', encoding='utf8').write(f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Crédits des images — Musée 2046</title>
<style>body{{font:1rem/1.6 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;background:#12161c;color:#eee}}a{{color:#f2c46f}}</style></head>
<body><nav><a href="./">← Retour au musée</a></nav><main><h1>Crédits des images</h1>
<h2>Les œuvres</h2>
<ul>
{rows}</ul>
<h2>Les salles en 3D</h2>
<ul>
{scans}</ul></main></body></html>
''')
print('credits.html written')
