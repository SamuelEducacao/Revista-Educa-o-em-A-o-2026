"""Render the first page of each public source PDF without copying PDFs into the site."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--cache', type=Path)
args = parser.parse_args()
cache = args.cache or Path(tempfile.mkdtemp(prefix='revista-2026-'))
cache.mkdir(parents=True, exist_ok=True)
items = json.loads((ROOT / 'data/materias-2026.json').read_text())

def render(item):
    sid = re.search(r'/d/([^/]+)', item['pdf']).group(1)
    pdf = cache / f'{sid}.pdf'
    if not pdf.exists():
        with urllib.request.urlopen(f'https://drive.google.com/uc?export=download&id={sid}', timeout=60) as response:
            data = response.read()
        if not data.startswith(b'%PDF-'):
            raise ValueError(f"Source did not return a public PDF: {item['fonte']}")
        pdf.write_bytes(data)
    target = ROOT / item['banner']
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['pdftoppm', '-f', '1', '-singlefile', '-scale-to', '1100', '-jpeg', '-jpegopt', 'quality=84', str(pdf), str(target.with_suffix(''))], check=True, capture_output=True)
    return item['fonte'], target.stat().st_size

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for name, size in pool.map(render, items):
        print(f'{name}: {size:,} bytes', flush=True)
print(f'Rendered {len(items)} source previews.', flush=True)
