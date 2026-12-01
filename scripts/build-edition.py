"""Generate a buildless, accessible edition from the single article catalog."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / 'data/materias-2026.json').read_text())
VOLUMES = json.loads((ROOT / 'data/volumes-anteriores.json').read_text())
REPORTS = json.loads((ROOT / 'data/reportagens-2026.json').read_text())
PDF_2026 = 'downloads/Revista_Educacao_em_Acao_2026.pdf'
THEMES = ['Brincar e pertencer', 'Investigar e descobrir', 'Arte, música e leitura', 'Alimentação e cuidado', 'Documentação e formação']
OFFICIAL = 'https://www.guaxupe.mg.gov.br/secretaria/6/secretaria-de-educacao'
BASE = 'https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/'

def esc(value):
    return escape(str(value), quote=True)

def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.lower()) if not unicodedata.combining(c))

def safejson(value):
    return json.dumps(value, ensure_ascii=False).replace('</', '<\\/')

def theme_class(item):
    return f'theme-{THEMES.index(item["categoria"])}'

def article_href(item, prefix=''):
    return f'{prefix}artigos/{item["slug"]}.html'

def drive_id(item):
    return re.search(r'/d/([^/]+)', item['pdf']).group(1)

def header(active, prefix=''):
    links = [('Início','index.html'), ('Editorial','editorial.html'), ('Edição 2026','edicao-2026.html'), ('Matérias','materias.html'), ('Acervo','volumes-anteriores.html'), ('Galeria','galeria.html'), ('Secretaria','secretaria.html'), ('Contato','contato.html')]
    nav = ''.join(f'<a href="{prefix}{file}"'+(' class="active" aria-current="page"' if file == active else '')+f'>{name}</a>' for name,file in links)
    return f'''<a class="skip-link" href="#conteudo">Pular para o conteúdo</a>
<header class="site-header"><div class="container nav-wrap">
  <a class="brand" href="{prefix}index.html"><span>Educação em Ação</span><span class="brand-year">2026</span></a>
  <button id="menu-toggle" class="menu-toggle" aria-expanded="false" aria-controls="menu" type="button">Menu</button>
  <nav id="menu" class="site-nav" aria-label="Menu principal">{nav}</nav>
  <button id="theme-toggle" class="theme-toggle" aria-label="Ativar tema escuro" aria-pressed="false" type="button"><span aria-hidden="true">◐</span></button>
</div></header>'''

def footer(prefix=''):
    return f'''<footer class="site-footer"><div class="container footer-grid">
  <div><a class="footer-brand" href="{prefix}index.html">Educação em Ação <span>2026</span></a><p>Práticas, encontros e aprendizagens da rede municipal.</p></div>
  <div><p class="footer-label">Uma publicação da</p><p>Secretaria Municipal de Educação de Guaxupé</p><a href="{OFFICIAL}" target="_blank" rel="noopener">Portal da Secretaria</a></div>
  <div><a href="{prefix}contato.html">Contato e créditos</a><a href="{prefix}edicao-2026.html">Ler a edição</a><p class="footer-copy">© 2026 • Guaxupé, Minas Gerais</p></div>
</div></footer>'''

def page(file, title, description, main, active=None, prefix='', extra_script='', extra_head=''):
    path = ROOT / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} | Educação em Ação 2026</title>
  <meta name="description" content="{esc(description)}">
  <meta name="theme-color" content="#0b4f9f">
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="canonical" href="{BASE}{file}">
  <meta property="og:title" content="{esc(title)} | Educação em Ação 2026">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:type" content="{'article' if prefix else 'website'}">
  <meta property="og:url" content="{BASE}{file}">
  <meta property="og:image" content="{BASE}logo%20edu.png">
  <link rel="stylesheet" href="{prefix}css/reset.css?v=20261201-pdf">
  <link rel="stylesheet" href="{prefix}css/layout.css?v=20261201-pdf">
  <link rel="stylesheet" href="{prefix}css/components.css?v=20261201-pdf">
  <link rel="stylesheet" href="{prefix}css/revista.css?v=20261201-pdf">
{extra_head}
</head>
<body>
{header(active or file, prefix)}
{main}
{footer(prefix)}
<script src="{prefix}js/menu.js?v=20261201-pdf" defer></script>
<script src="{prefix}js/ui.js?v=20261201-pdf" defer></script>
{extra_script}
</body>
</html>
''')

def heading(eyebrow, title, description):
    return f'<header class="page-heading"><p class="eyebrow">{eyebrow}</p><h1>{title}</h1><p class="lead">{description}</p></header>'

def card(item):
    search = norm(' '.join(item[k] for k in ['titulo','autor','escola','segmento','categoria','descricao']))
    return f'''<article class="article-card {theme_class(item)}" data-article data-search="{esc(search)}" data-theme-filter="{esc(item['categoria'])}" data-stage="{esc(item['etapa'])}">
  <a class="article-card-link" href="{article_href(item)}">
    <div class="article-card-visual"><img src="{item['banner']}" alt="" loading="lazy" width="780" height="1100"><span class="visual-caption">Banner do trabalho</span></div>
    <div class="article-card-body"><span class="topic-tag">{esc(item['categoria'])}</span><h2>{esc(item['titulo'])}</h2><p class="card-authors">{esc(item['autor'])}</p><p class="card-context">{esc(item['escola'])}</p><p class="card-summary">{esc(item['descricao'])}</p><span class="card-read">Ler trabalho<span class="sr-only">: {esc(item['titulo'])}</span></span></div>
  </a>
</article>'''

def filters(gallery=False):
    buttons = '<button type="button" class="filter-btn active" data-filter="" aria-pressed="true">Todos</button>' + ''.join(f'<button type="button" class="filter-btn" data-filter="{esc(t)}" aria-pressed="false">{esc(t)}</button>' for t in THEMES)
    return f'''<section class="catalog-tools" aria-label="Buscar e filtrar trabalhos">
<div class="search-row"><div class="search-field"><label for="article-search">Buscar por título, autoria ou escola</label><input id="article-search" type="search" placeholder="O que você quer descobrir?" autocomplete="off"></div>
<div class="stage-field"><label for="article-stage">Etapa de ensino</label><select id="article-stage"><option value="">Todas as etapas</option><option>Educação Infantil</option><option>Ensino Fundamental</option><option>Projetos transversais</option></select></div></div>
<div class="filters" role="group" aria-label="Temas da edição">{buttons}</div>
<div class="results-row"><p id="results-count" role="status" aria-live="polite">26 trabalhos</p><button type="button" id="clear-filters" class="text-button" hidden>Limpar filtros</button></div>
</section>'''

# Home: preserve the original institutional logo, blue/green palette and entry points.
first = next(x for x in ITEMS if x['slug'] == 'pequenos-cozinheiros-grandes-descobertas')
science = next(x for x in ITEMS if x['slug'] == 'a-jornada-do-arco-iris')
reading = next(x for x in ITEMS if x['slug'] == 'familias-que-contam-historias-que-encantam')
mosaic = ''.join(f'<a class="showcase-poster poster-{i}" href="{article_href(x)}" aria-label="Ler {esc(x["titulo"])}"><img src="{x["banner"]}" alt="" width="780" height="1100" {"loading=lazy" if i else ""}></a>' for i,x in enumerate([science,first,reading]))
theme_counts = Counter(x['categoria'] for x in ITEMS)
theme_links = ''.join(f'<a class="theme-link theme-{i}" href="edicao-2026.html?tema={esc(t)}"><span class="theme-symbol" aria-hidden="true">{["✦","◎","♫","❋","▤"][i]}</span><span><strong>{t}</strong><small>{theme_counts[t]} trabalhos</small></span></a>' for i,t in enumerate(THEMES))
home = f'''<main id="conteudo">
<section class="hero"><div class="container hero-grid"><div class="home-intro">
  <div class="institutional-logo"><img src="logo edu.png" alt="Secretaria de Educação e Prefeitura de Guaxupé" width="340" height="90"></div>
  <p class="eyebrow">Revista da rede municipal • Guaxupé / MG</p>
  <h1>Educação em Ação <span>2026</span></h1>
  <p class="hero-description">Histórias que nascem na escola.<br>Práticas que inspiram toda a rede.</p>
  <p class="hero-support">Uma edição para conhecer, compartilhar e valorizar os saberes construídos por nossos profissionais e estudantes.</p>
  <div class="hero-actions"><a class="btn" href="edicao-2026.html">Ler a edição 2026</a><a class="btn btn-secondary" href="editorial.html">Ler o editorial</a><a class="btn btn-secondary" href="{PDF_2026}" download>Baixar revista em PDF</a></div>
</div><aside class="issue-showcase" aria-label="Trabalhos da edição 2026"><div class="showcase-posters">{mosaic}</div><div class="issue-note"><span class="edition-mark">2026</span><div><strong>26 experiências da nossa rede</strong><p>Infâncias, descobertas e novas formas de ensinar.</p></div></div></aside></div></section>
<section class="container section-block"><div class="section-heading"><div><p class="eyebrow">Percursos desta edição</p><h2>Muitas formas de aprender</h2></div><p>Escolha um tema e encontre práticas para conhecer mais de perto.</p></div><div class="theme-grid">{theme_links}</div></section>
<section class="editorial-band"><div class="container editorial-band-grid"><div><p class="eyebrow">Palavra da Secretaria</p><h2>Uma rede que aprende com a própria prática.</h2></div><div><p>O editorial abre esta edição com um convite à escuta, à memória e à valorização do trabalho que acontece todos os dias nas escolas.</p><p class="byline">Aline Monteiro Melo Ribeiro<br><span>Secretária Municipal de Educação</span></p><a class="btn btn-secondary" href="editorial.html">Ler o editorial completo</a></div></div></section>
<section class="container section-block"><div class="section-heading"><div><p class="eyebrow">Encontros com a prática</p><h2>Conheça os trabalhos</h2></div><a class="text-link" href="edicao-2026.html">Ver os 26 trabalhos</a></div><div class="card-grid home-articles">{''.join(card(x) for x in [first,science,reading])}</div></section>
<section class="container section-block newsroom-invitation" aria-labelledby="novas-materias"><div><p class="eyebrow">Educação em Movimento</p><h2 id="novas-materias">Mais histórias da nossa rede</h2><p>Um espaço para acrescentar novas reportagens, projetos e registros à edição de 2026.</p></div><a class="btn btn-secondary" href="materias.html">Acessar as matérias</a></section>
<section class="container quick-links"><a class="quick-card" href="volumes-anteriores.html"><span class="eyebrow">Nossa memória</span><h2>Volumes anteriores</h2><p>Revisite as edições de 2022 a 2025.</p><span class="text-link">Conhecer o acervo</span></a><a class="quick-card" href="galeria.html"><span class="eyebrow">Acervo visual</span><h2>Galeria de trabalhos</h2><p>Veja os 26 banners que compõem a edição.</p><span class="text-link">Explorar a galeria</span></a><a class="quick-card" href="secretaria.html"><span class="eyebrow">Quem faz acontecer</span><h2>Secretaria de Educação</h2><p>Conheça a atuação da Secretaria na rede municipal.</p><span class="text-link">Saiba mais</span></a></section>
</main>'''
page('index.html','Início','26 experiências pedagógicas da rede municipal de Guaxupé: conheça os trabalhos da Educação em Ação 2026.',home)

catalog = f'''<main id="conteudo" class="container page-content">
{heading('Educação em Ação • 2026', 'Experiências que fazem a educação acontecer', '26 trabalhos da rede municipal, reunidos por tema. Conheça cada experiência e leia o material original.')}<div class="edition-download"><a class="btn" href="{PDF_2026}" download>Baixar revista completa em PDF</a><a class="text-link" href="materias.html">Educação em Movimento</a></div>
{filters()}<section id="materias-grid" class="card-grid" aria-label="Trabalhos da edição 2026">{''.join(card(x) for x in ITEMS)}</section>
<div id="no-results" class="empty-state" hidden><h2>Nenhum trabalho encontrado</h2><p>Tente outro nome, escola ou tema. Você também pode limpar os filtros para ver a edição completa.</p><button type="button" class="btn" data-reset-filters>Ver todos os trabalhos</button></div>
</main>'''
page('edicao-2026.html','Edição 2026','Explore os 26 trabalhos por tema, escola, autoria e etapa de ensino.',catalog)

for index,item in enumerate(ITEMS):
    sid = drive_id(item)
    previous = ITEMS[index - 1] if index else None
    following = ITEMS[index + 1] if index < len(ITEMS) - 1 else None
    nav = ''.join(f'<a class="article-nav-button" href="{x["slug"]}.html"><span>{label}</span><strong>{esc(x["titulo"])}</strong></a>' if x else '<div></div>' for x,label in [(previous,'Trabalho anterior'),(following,'Próximo trabalho')])
    main = f'''<main id="conteudo" class="container page-content article-page {theme_class(item)}">
<nav class="breadcrumb" aria-label="Localização"><a href="../index.html">Início</a><span aria-hidden="true">/</span><a href="../edicao-2026.html">Edição 2026</a></nav>
<article><header class="article-header"><a class="topic-tag" href="../edicao-2026.html?tema={esc(item['categoria'])}">{esc(item['categoria'])}</a><h1>{esc(item['titulo'])}</h1><p class="article-authors">{esc(item['autor'])}</p><p class="article-school">{esc(item['escola'])}<br><span>{esc(item['segmento'])}</span></p></header>
<div class="article-overview"><div><h2>Sobre a experiência</h2><p class="article-summary">{esc(item['descricao'])}</p><div class="article-actions"><a class="btn" href="{item['pdf']}" target="_blank" rel="noopener">Abrir PDF original</a><a class="btn btn-secondary" href="https://drive.google.com/uc?export=download&amp;id={sid}" target="_blank" rel="noopener">Baixar PDF</a><button class="text-button" type="button" data-share>Copiar link</button></div><p class="share-status" role="status" aria-live="polite"></p><p class="source-note">Edição 2026 • Material original de autoria dos profissionais da rede. Algumas experiências registram ações desenvolvidas em 2025.</p></div><a class="article-poster" href="../{item['banner']}" target="_blank" rel="noopener" aria-label="Ampliar banner de {esc(item['titulo'])}"><img src="../{item['banner']}" alt="Banner do trabalho {esc(item['titulo'])}. O conteúdo completo está no PDF original." width="780" height="1100"><span>Ampliar o banner</span></a></div>
<section class="pdf-section" aria-label="Leitura do material original"><details class="pdf-reader"><summary>Ler PDF nesta página</summary><div class="pdf-frame-wrap"><iframe class="pdf-embed" data-pdf-src="https://drive.google.com/file/d/{sid}/preview" title="PDF original: {esc(item['titulo'])}" loading="lazy" allow="fullscreen"></iframe></div><p>Se o leitor não abrir no seu navegador, use <a href="{item['pdf']}" target="_blank" rel="noopener">Abrir PDF original</a> ou <a href="https://drive.google.com/uc?export=download&amp;id={sid}" target="_blank" rel="noopener">Baixar PDF</a>.</p></details></section>
</article><div class="article-bottom"><p>Trabalho {index+1} de {len(ITEMS)} • Ordem alfabética de autoria</p><a class="text-link" href="../edicao-2026.html">Voltar ao sumário da edição</a></div><nav class="article-sequential-nav" aria-label="Navegação entre trabalhos">{nav}</nav>
</main>'''
    ld = {'@context':'https://schema.org','@type':'Article','headline':item['titulo'],'author':{'@type':'Person','name':item['autor']},'description':item['descricao'],'isPartOf':{'@type':'CreativeWork','name':'Educação em Ação 2026'},'url':BASE+article_href(item)}
    page(article_href(item),item['titulo'],item['descricao'],main,active='edicao-2026.html',prefix='../',extra_head='<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('</','<\\/')+'</script>')

# A visual gallery of the same verified source material, without unrelated photos.
gallery_items = []
for i,item in enumerate(ITEMS):
    search = norm(' '.join(item[k] for k in ['titulo','autor','escola','segmento','categoria']))
    gallery_items.append(f'''<article class="gallery-card {theme_class(item)}" data-article data-search="{esc(search)}" data-theme-filter="{esc(item['categoria'])}" data-stage="{esc(item['etapa'])}"><button type="button" class="gallery-open" data-gallery-index="{i}" aria-label="Ampliar banner de {esc(item['titulo'])}"><img src="{item['banner']}" alt="Banner de {esc(item['titulo'])}" width="780" height="1100" loading="lazy"><span class="gallery-zoom">Ampliar</span></button><div class="gallery-caption"><span class="topic-tag">{esc(item['categoria'])}</span><h2><a href="{article_href(item)}">{esc(item['titulo'])}</a></h2><p>{esc(item['autor'])}</p></div></article>''')
gallery_data = [{'title':x['titulo'],'author':x['autor'],'image':x['banner'],'href':article_href(x)} for x in ITEMS]
main = f'''<main id="conteudo" class="container page-content">{heading('Acervo visual • 2026','Galeria de trabalhos','Os banners originais das 26 experiências desta edição. Amplie para observar os registros ou abra o trabalho para ler seu PDF.')}{filters(True)}<section id="galeria-grid" class="gallery-grid" aria-label="Banners da edição 2026">{''.join(gallery_items)}</section><div id="no-results" class="empty-state" hidden><h2>Nenhum banner encontrado</h2><p>Tente outra busca ou limpe os filtros.</p><button type="button" class="btn" data-reset-filters>Ver todos os banners</button></div>
<dialog id="gallery-dialog" aria-labelledby="gallery-title"><div class="gallery-dialog-top"><p id="gallery-position"></p><button id="gallery-close" class="btn btn-secondary" type="button">Fechar</button></div><div class="gallery-dialog-image"><img id="gallery-image" alt=""></div><div class="gallery-dialog-caption"><h2 id="gallery-title"></h2><p id="gallery-author"></p><a id="gallery-read" class="text-link">Ler este trabalho</a></div><div class="gallery-dialog-controls"><button id="gallery-previous" type="button" class="btn btn-secondary">Anterior</button><button id="gallery-next" type="button" class="btn btn-secondary">Próximo</button></div></dialog><script id="gallery-data" type="application/json">{safejson(gallery_data)}</script></main>'''
page('galeria.html','Galeria','Conheça e amplie os banners originais das 26 experiências da edição 2026.',main,extra_script='<script src="js/galeria.js?v=20261201-pdf" defer></script>')
(ROOT/'data/galeria.json').write_text(json.dumps(gallery_data, ensure_ascii=False, indent=2)+'\n')
(ROOT/'data/volumes.json').write_text(json.dumps(VOLUMES, ensure_ascii=False, indent=2)+'\n')

editorial = (ROOT/'content/editorial.html').read_text()
main = f'''<main id="conteudo" class="container page-content editorial-page"><div class="editorial-layout"><aside class="editorial-aside"><p class="eyebrow">Palavra da Secretaria</p><p class="edition-display">2026</p><p>Educação em Ação<br>Guaxupé / MG</p><a class="text-link" href="edicao-2026.html">Conhecer os trabalhos</a></aside><article class="editorial-article"><header class="editorial-header"><h1>Educação que cuida, conecta e transforma</h1><p class="editorial-author">Aline Monteiro Melo Ribeiro</p><p class="editorial-role">Secretária Municipal de Educação de Guaxupé</p></header><div class="prose editorial-content">{editorial}</div><div class="editorial-signature"><strong>Aline Monteiro Melo Ribeiro</strong><span>Secretária Municipal de Educação de Guaxupé</span></div></article></div></main>'''
page('editorial.html','Editorial','Editorial de Aline Monteiro Melo Ribeiro para a Educação em Ação 2026.',main)

volume_cards = []
for item in reversed(VOLUMES):
    pdf = item.get('pdf') or (item['link'] if item['tipo']=='pdf' else None)
    actions = ''
    if item['tipo']=='site':
        actions += f'<a class="btn btn-secondary" href="{esc(item["link"])}" target="_blank" rel="noopener">Abrir edição digital</a>'
    if pdf:
        actions += f'<a class="btn" href="{esc(pdf)}" download>Baixar PDF completo</a>'
    volume_cards.append(f'<article class="volume-card"><div class="volume-cover"><span>EDUCAÇÃO<br>EM AÇÃO</span><strong>{item["ano"]}</strong><span>{esc(item["volume"])}</span></div><div class="volume-body"><p class="eyebrow">{"Site e PDF" if item.get("pdf") else "Publicação em PDF"}</p><h2>{esc(item["volume"])} • {item["ano"]}</h2><p>{esc(item["descricao"])}</p><div class="volume-actions">{actions}</div></div></article>')
main = f'''<main id="conteudo" class="container page-content">{heading('Memória da rede','Acervo de edições','Uma história de práticas, registros e aprendizagens. Encontre as revistas de 2022 a 2026 e as versões completas em PDF.')}<div class="archive-current"><div><span class="eyebrow">Edição 2026</span><h2>Uma revista inteira para levar com você.</h2></div><a class="btn" href="{PDF_2026}" download>Baixar a edição 2026</a></div><section class="volumes-grid" aria-label="Acervo de 2022 a 2026">{''.join(volume_cards)}</section></main>'''
page('volumes-anteriores.html','Acervo','Acesse as edições de 2022 a 2026 e baixe as revistas completas em PDF.',main)

report_cards=[]
for report in REPORTS:
    blocks=[]
    for block in report['blocos']:
        if block['tipo']=='titulo': blocks.append(f'<h2>{esc(block["texto"])}</h2>')
        elif block['tipo']=='imagem': blocks.append(f'<figure><img src="../{esc(block["src"])}" alt="{esc(block.get("alt",""))}" loading="lazy"><figcaption>{esc(block.get("legenda",""))}</figcaption></figure>')
        else: blocks.append(f'<p>{esc(block["texto"])}</p>')
    report_main=f'<main id="conteudo" class="container page-content report-page"><a class="text-link" href="../materias.html">Educação em Movimento</a><header class="article-header"><p class="eyebrow">Matérias • Edição 2026</p><h1>{esc(report["titulo"])}</h1><p class="article-authors">{esc(report["autor"])}</p><p class="lead">{esc(report["resumo"])}</p></header><article class="prose report-content">{"".join(blocks)}</article></main>'
    page(f'materias/{report["slug"]}.html',report['titulo'],report['resumo'],report_main,active='materias.html',prefix='../')
    report_cards.append(f'<article class="quick-card"><p class="eyebrow">Educação em Movimento</p><h2>{esc(report["titulo"])}</h2><p>{esc(report["resumo"])}</p><a class="text-link" href="materias/{report["slug"]}.html">Ler a matéria</a></article>')
report_content='<section class="card-grid" aria-label="Matérias de 2026">'+''.join(report_cards)+'</section>' if REPORTS else '<section class="news-empty"><span class="news-symbol" aria-hidden="true">✦</span><h2>Novas histórias têm lugar aqui</h2><p>As próximas reportagens, projetos e registros da rede serão reunidos neste espaço, complementando os trabalhos já publicados na edição de 2026.</p><a class="btn btn-secondary" href="edicao-2026.html">Conhecer os 26 trabalhos</a></section>'
main=f'<main id="conteudo" class="container page-content">{heading("Um espaço para continuar • 2026","Educação em Movimento","Reportagens, projetos e registros que ampliam as histórias da nossa rede municipal.")}{report_content}<aside class="pdf-callout"><div><h2>A revista completa, em um só arquivo</h2><p>Editorial, trabalhos e registros na versão em PDF desta edição.</p></div><a class="btn" href="{PDF_2026}" download>Baixar a revista 2026</a></aside></main>'
page('materias.html','Educação em Movimento','Espaço para novas reportagens, projetos e registros da edição 2026.',main)

institutional = (ROOT/'content/secretaria.html').read_text()
main = f'''<main id="conteudo" class="container page-content">{heading('Prefeitura de Guaxupé','Secretaria Municipal de Educação','Uma rede que acolhe, ensina e compartilha saberes.')}<div class="institutional-layout"><article class="prose institutional-content">{institutional}</article><aside class="institutional-aside"><img class="aside-logo" src="logo edu.png" alt="Secretaria de Educação e Prefeitura de Guaxupé" width="340" height="90"><h2>Educação em Ação</h2><p>A revista reúne experiências dos profissionais da rede municipal e dá visibilidade aos percursos de aprendizagem construídos nas escolas.</p><a class="btn" href="edicao-2026.html">Conhecer os trabalhos</a><a class="text-link" href="{OFFICIAL}" target="_blank" rel="noopener">Secretaria no portal da Prefeitura</a><a class="text-link" href="contato.html">Canais de atendimento</a></aside></div></main>'''
page('secretaria.html','Secretaria','Conheça a Secretaria Municipal de Educação de Guaxupé e sua atuação na rede municipal.',main)

main = f'''<main id="conteudo" class="container page-content">{heading('Vamos conversar','Contato e créditos','Canais institucionais para informações sobre a revista e as experiências da rede municipal.')}<div class="contact-layout"><section class="contact-card"><h2>Secretaria Municipal de Educação</h2><dl class="contact-details"><div><dt>E-mail institucional</dt><dd><a href="mailto:alinemonteiro@guaxupe.mg.gov.br">alinemonteiro@guaxupe.mg.gov.br</a></dd></div><div><dt>Telefone</dt><dd><a href="tel:+553535591003">(35) 3559-1003</a></dd></div><div><dt>Endereço</dt><dd>Avenida Felipe Elias Zeitune, 300 – Centro<br>Guaxupé – MG</dd></div><div><dt>Atendimento</dt><dd>Segunda a sexta-feira, das 9h às 15h</dd></div></dl><a class="btn" href="mailto:alinemonteiro@guaxupe.mg.gov.br?subject=Revista%20Educa%C3%A7%C3%A3o%20em%20A%C3%A7%C3%A3o%202026">Escrever para a Secretaria</a><p class="source-note">Canais conferidos no <a href="{OFFICIAL}" target="_blank" rel="noopener">portal oficial da Prefeitura</a> em 1º de dezembro de 2026.</p></section><section class="credits-card"><p class="eyebrow">Expediente • Edição 2026</p><h2>Uma publicação feita em rede</h2><dl class="contact-details"><div><dt>Realização</dt><dd>Prefeitura de Guaxupé<br>Secretaria Municipal de Educação</dd></div><div><dt>Editorial</dt><dd>Aline Monteiro Melo Ribeiro<br>Secretária Municipal de Educação</dd></div><div><dt>Autoria dos trabalhos</dt><dd>Profissionais da rede municipal, identificados em cada publicação.</dd></div><div><dt>Acervo desta edição</dt><dd>26 trabalhos com resumo de apresentação, banner e acesso ao PDF original.</dd></div></dl><p>Os textos e registros dos trabalhos são de responsabilidade de seus autores. Ao compartilhar uma experiência, preserve a identificação de autoria e da escola.</p></section></div></main>'''
page('contato.html','Contato e créditos','Entre em contato com a Secretaria Municipal de Educação de Guaxupé e conheça os créditos da revista.',main)

(ROOT/'assets/favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0b4f9f"/><path d="M13 17h15l4 4 4-4h15v30H36l-4 4-4-4H13z" fill="white"/><path d="M32 24v21" stroke="#2f8c57" stroke-width="3"/></svg>\n')
(ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{p.relative_to(ROOT).as_posix()}</loc></url>\n' for p in sorted(ROOT.glob('*.html')) if p.name != '404.html')+''.join(f'<url><loc>{BASE}{article_href(x)}</loc></url>\n' for x in ITEMS)+''.join(f'<url><loc>{BASE}materias/{x["slug"]}.html</loc></url>\n' for x in REPORTS)+'</urlset>\n')
page('404.html','Página não encontrada','Encontre a edição 2026 e os trabalhos da revista Educação em Ação.',f'<main id="conteudo" class="container page-content empty-state"><p class="eyebrow">Educação em Ação • 2026</p><h1>Vamos encontrar seu caminho</h1><p>Este endereço não corresponde a uma página da revista.</p><div class="hero-actions"><a class="btn" href="{BASE}index.html">Ir para o início</a><a class="btn btn-secondary" href="{BASE}edicao-2026.html">Ver todos os trabalhos</a></div></main>',prefix=BASE)
page('materias/educacao-em-movimento.html','Edição 2026','Acesse os trabalhos da edição 2026.', '<main id="conteudo" class="container page-content"><h1>Edição 2026</h1><p>Acesse o sumário para encontrar os trabalhos da revista.</p><a class="btn" href="../edicao-2026.html">Ver os trabalhos</a></main>',active='edicao-2026.html',prefix='../',extra_head='<meta http-equiv="refresh" content="0; url=../edicao-2026.html">')
print(f'Generated home, catalog, gallery, institutional pages and {len(ITEMS)} article pages.')
