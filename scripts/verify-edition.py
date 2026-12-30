"""Check catalog identity, generated pages, local links and image assets."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
items = json.loads((ROOT / 'data/materias-2026.json').read_text())
errors = []
reports=json.loads((ROOT/'data/reportagens-2026.json').read_text())
assert len({x['slug'] for x in reports})==len(reports), 'Duplicate news address'
for report in reports:
    assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',report['slug']), 'Invalid news address'
    assert all(report.get(k) for k in ['titulo','autor','resumo','blocos']), 'Incomplete news entry'
    assert (ROOT/'materias'/f"{report['slug']}.html").is_file(), 'Missing published news page'
    for block in report['blocos']:
        assert block['tipo'] in ['titulo','paragrafo','imagem'], 'Unsupported news block'
        if block['tipo']=='imagem':assert (ROOT/block['src']).is_file() and block.get('alt'), 'Missing news image or description'
assert (ROOT/'downloads/Revista_Educacao_em_Acao_2026.pdf').read_bytes().startswith(b'%PDF-'), 'Missing complete PDF'

assert len({x['slug'] for x in items}) == len(items), 'Duplicate article address'
assert len({x['pdf'] for x in items}) == len(items), 'Duplicate protected PDF'
assert all(x.get('versao')=='publica-protegida' and x['pdf']==f'downloads/trabalhos/{x["slug"]}.pdf' for x in items), 'Missing protected copy mapping'
assert all((ROOT/x['pdf']).read_bytes().startswith(b'%PDF-') for x in items), 'Missing protected PDF'

class Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.h1, self.duplicate_ids = [], set(), 0, []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'h1': self.h1 += 1
        if a.get('id'):
            if a['id'] in self.ids: self.duplicate_ids.append(a['id'])
            self.ids.add(a['id'])
        for key in ['href','src','data-pdf-src']:
            if a.get(key): self.links.append(a[key])
        if tag == 'img' and 'alt' not in a:
            errors.append('Image without alternative text')

html_files = [*ROOT.glob('*.html'), *ROOT.glob('artigos/*.html'), *ROOT.glob('materias/*.html')]
scans = {}
for path in html_files:
    scan = Scan(); scan.feed(path.read_text()); scans[path] = scan
    if scan.h1 != 1: errors.append(f'{path.name}: expected one main heading')
    if scan.duplicate_ids: errors.append(f'{path.name}: duplicate ids {scan.duplicate_ids}')
for path, scan in scans.items():
    for value in scan.links:
        url = urlsplit(value)
        if url.scheme or url.netloc: continue
        target = (path.parent / unquote(url.path)).resolve() if url.path else path
        if not target.is_file(): errors.append(f'{path.relative_to(ROOT)}: missing {value}')
        elif url.fragment and target in scans and unquote(url.fragment) not in scans[target].ids:
            errors.append(f'{path.relative_to(ROOT)}: missing anchor {value}')
for item in items:
    page = ROOT / 'artigos' / (item['slug']+'.html')
    image = ROOT / item['banner']
    if not page.is_file() or ('../'+item['pdf']) not in page.read_text(): errors.append(f'Article/source mismatch: {item["titulo"]}')
    if not image.is_file() or not image.read_bytes().startswith(b'\xff\xd8'): errors.append(f'Missing JPEG: {item["titulo"]}')
    if item['slug'] not in (ROOT/'edicao-2026.html').read_text(): errors.append(f'Unlisted article: {item["titulo"]}')
    if item['slug'] not in (ROOT/'galeria.html').read_text(): errors.append(f'Unlisted gallery source: {item["titulo"]}')
assert len(json.loads((ROOT/'data/galeria.json').read_text())) == len(items), 'Gallery/catalog counts differ'
for path in html_files:
    text = path.read_text()
    for placeholder in ['revista.codex2026@', '(00) 3333-0000', 'Enviar (estático)', 'Carregando artigo...']:
        if placeholder in text: errors.append(f'{path.name}: leftover placeholder {placeholder}')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PASS: {len(items)} distinct PDFs, {len(items)} article pages and previews, {len(html_files)} HTML pages, local links and gallery.')
