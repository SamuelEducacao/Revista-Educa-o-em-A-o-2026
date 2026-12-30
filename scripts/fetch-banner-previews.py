"""Render previews from the locally protected public copies, never the source Drive."""
import argparse, concurrent.futures, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--cache',type=Path,help='Deprecated; protected copies are always local.')
args=parser.parse_args()
items=json.loads((ROOT/'data/materias-2026.json').read_text())
def render(item):
    expected=f'downloads/trabalhos/{item["slug"]}.pdf'
    if item.get('versao')!='publica-protegida' or item['pdf']!=expected:
        raise ValueError('Cópia protegida ausente: '+item['slug'])
    pdf=ROOT/expected
    if not pdf.read_bytes().startswith(b'%PDF-'): raise ValueError('PDF protegido inválido')
    target=ROOT/item['banner']
    target.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['pdftoppm','-f','1','-singlefile','-scale-to','1100','-jpeg','-jpegopt','quality=84',str(pdf),str(target.with_suffix(''))],check=True,capture_output=True)
    return item['slug'],target.stat().st_size
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for name,size in pool.map(render,items): print(f'{name}: {size:,} bytes',flush=True)
