"""Typeset the complete 2025 and 2026 editions from their published sources.

Requires reportlab, pymupdf, Pillow and lxml. Sources are read-only; no browser
printing or screenshot text is used. Original article text and photographs are
preserved, with a separate layout for the printable editions.
"""
import argparse
import hashlib
from collections import defaultdict
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import fitz
from lxml import html, etree
from PIL import Image as PILImage, ImageOps
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, FrameBreak, Paragraph, Spacer, KeepTogether, Flowable

ROOT = Path(__file__).resolve().parents[1]
W, H = A4
MARGIN, GUTTER = 43, 22
COL = (W - 2*MARGIN - GUTTER)/2
INK = colors.HexColor('#172c40')
MUTED = colors.HexColor('#526578')
PALE = colors.HexColor('#e7eef4')
FONT_ROOT = Path('/usr/share/fonts/truetype/noto')
for alias, file in [('Sans','NotoSans-Regular.ttf'),('SansB','NotoSans-Bold.ttf'),('Serif','NotoSerif-Regular.ttf'),('SerifB','NotoSerif-Bold.ttf'),('SerifI','NotoSerif-Italic.ttf')]:
    pdfmetrics.registerFont(TTFont(alias,str(FONT_ROOT/file)))
pdfmetrics.registerFontFamily('Sans',normal='Sans',bold='SansB',italic='Sans',boldItalic='SansB')
pdfmetrics.registerFontFamily('Serif',normal='Serif',bold='SerifB',italic='SerifI',boldItalic='SerifB')

def plain(value):
    return re.sub(r'\s+', ' ', str(value).replace('\x02','-').replace('\u00ad','').replace('📄','')).strip()

def norm(value):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',value.lower()).encode('ascii','ignore').decode())

def safe(value):
    return escape(plain(value))

def source_sha(folder):
    return subprocess.check_output(['git','rev-parse','HEAD'],cwd=folder,text=True).strip()

def accent(year):
    return colors.HexColor('#652d78' if year==2025 else '#0b4f9f')

def secondary(year):
    return colors.HexColor('#12776c' if year==2025 else '#24784e')

def styles(year):
    base=dict(fontName='Serif',fontSize=10.2,leading=14.8,textColor=INK,spaceAfter=7.5,alignment=TA_JUSTIFY,allowWidows=0,allowOrphans=0,splitLongWords=True)
    body=ParagraphStyle('body',**base)
    return {
      'body':body,
      'heading':ParagraphStyle('heading',fontName='SansB',fontSize=11.2,leading=14.8,textColor=accent(year),spaceBefore=11,spaceAfter=6,keepWithNext=True),
      'title':ParagraphStyle('title',fontName='SerifB',fontSize=25,leading=30,textColor=accent(year),spaceAfter=12,splitLongWords=False),
      'byline':ParagraphStyle('byline',fontName='Sans',fontSize=9,leading=12.7,textColor=MUTED,spaceAfter=8),
      'caption':ParagraphStyle('caption',fontName='Sans',fontSize=8,leading=11,textColor=MUTED,spaceBefore=4,spaceAfter=9,alignment=TA_LEFT),
      'quote':ParagraphStyle('quote',parent=body,fontName='SerifI',textColor=secondary(year),leftIndent=10,rightIndent=7,borderPadding=6,spaceBefore=5,spaceAfter=10),
      'reference':ParagraphStyle('reference',parent=body,fontName='Sans',fontSize=8.4,leading=11.5,alignment=TA_LEFT,spaceAfter=5),
      'bullet':ParagraphStyle('bullet',parent=body,leftIndent=10,firstLineIndent=-8,bulletIndent=0),
    }

def cache_image(raw, target):
    target.parent.mkdir(parents=True,exist_ok=True)
    image=PILImage.open(BytesIO(raw)).convert('RGB')
    image.thumbnail((1500,1500),PILImage.Resampling.LANCZOS)
    image.save(target,'JPEG',quality=84,optimize=True)
    return str(target)

def join_spans(spans):
    text='';previous=None
    for span in spans:
        if previous is not None:
            gap=span['bbox'][0]-previous['bbox'][2]
            if gap>max(1,min(previous['size'],span['size'])*.15):text+=' '
        text+=span['text'];previous=span
    return text

def read_2026(manifest_path, work):
    catalog=json.loads((ROOT/'data/materias-2026.json').read_text())
    results=[]
    approved=json.loads(manifest_path.read_text())
    if isinstance(approved,dict):approved=approved['items']
    sources={x['slug']:x for x in approved}
    assert len(sources)==26 and set(sources)=={x['slug'] for x in catalog}, 'Incomplete protected source manifest'
    heading_names={'introducao':'Introdução','objetivos':'Objetivos','objetivo':'Objetivos','desenvolvimento':'Desenvolvimento','consideracoes':'Considerações finais','consideracoesfinais':'Considerações finais','referencias':'Referências'}
    for entry in catalog:
        source=sources[entry['slug']]
        assert entry.get('versao')=='publica-protegida'
        source_path=Path(source['sourceTextPdf'])
        if not source_path.is_absolute():source_path=manifest_path.parent/source_path
        # Text input must be the sanitized private derivative, not original source or stale cache.
        text_hash=source.get('sourceTextSha256') or source.get('sourceTextPdfSha256')
        if not text_hash:raise ValueError('Missing protected text hash: '+entry['slug'])
        assert hashlib.sha256(source_path.read_bytes()).hexdigest()==text_hash
        public_path=ROOT/entry['pdf']
        assert hashlib.sha256(public_path.read_bytes()).hexdigest()==source['sha256']
        doc=fitz.open(source_path);assert len(doc)==1;page=doc[0]
        fragments=[]
        for block in page.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
            if block['type']!=0:continue
            pieces=defaultdict(list)
            for line in block['lines']:
                columns=defaultdict(list)
                for span in line['spans']:
                    if plain(span['text']):columns[0 if span['bbox'][0]<page.rect.width*.49 else 1].append(span)
                for col,spans in columns.items():
                    pieces[col].append((join_spans(spans),min(s['bbox'][1] for s in spans),min(s['bbox'][0] for s in spans)))
            for col,lines in pieces.items():
                fragments.append({'col':col,'y':min(x[1] for x in lines),'x':min(x[2] for x in lines),'text':plain(' '.join(x[0] for x in lines))})
        heads=[x['y'] for x in fragments if norm(x['text'])=='introducao']
        cutoff=min(heads)-75 if heads else page.rect.height*.215
        body=[x for x in fragments if cutoff<=x['y']<page.rect.height*.947 and x['text'] and not (x['y']<min(heads or [cutoff])+30 and re.match(r'^(professor|segmento|escola|emei|em\b)',x['text'],re.I))]
        body.sort(key=lambda x:(x['col'],x['y'],x['x']))
        state='Introdução';sections=defaultdict(list);captions=[];seen=set()
        for item in body:
            text=item['text'];key=norm(text)
            if key=='finais':continue
            if key in heading_names:
                state=heading_names[key];continue
            if re.match(r'^Figuras?\s*\d',text,re.I):
                captions.append(text);continue
            if key in seen or key in ['guaxupe','2026'] or len(key)<3:continue
            seen.add(key);sections[state].append(text)
        protected_url='https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/'+entry['pdf']
        blocks=[{'type':'reference','text':'Baixar o banner público protegido', 'html':'<link href="'+escape(protected_url,quote=True)+'" color="#0b4f9f">Baixar o banner público protegido em PDF</link>'}]
        for name in ['Introdução','Objetivos','Desenvolvimento','Considerações finais','Referências']:
            if not sections[name]:continue
            blocks.append({'type':'heading','text':name})
            blocks.extend({'type':'reference' if name=='Referências' else 'paragraph','text':t} for t in sections[name])
        # Only explicitly reviewed safe object crops can be rendered; never extract a raw source image.
        # Omitted photographs remain marked in the protected poster, not repeated as placeholder pages.
        photos=[]
        safe_objs=source.get('safeObjects',[])
        for i,obj in enumerate(safe_objs):
            box=fitz.Rect(obj['bbox'])
            if not box.get_area() or box.intersect(page.rect).get_area()<.999*box.get_area():raise ValueError('Invalid reviewed object bounds')
            # Match physical rectangle and digest from the vetted, sanitized source.
            matches=[x for x in page.get_image_info(hashes=True,xrefs=True)
                     if fitz.Rect(x['bbox']).intersect(box).get_area()>=.98*box.get_area()
                     and abs(fitz.Rect(x['bbox']).get_area()-box.get_area())<=.02*box.get_area()
                     and x['digest'].hex()==obj['digest']]
            if len(matches)!=1:raise ValueError('Unverified reviewed object: '+entry['slug'])
            path=work/'images-2026'/f'{entry["slug"]}-{i+1:02}.jpg';path.parent.mkdir(parents=True,exist_ok=True)
            scale=min(2,1200/max(box.width,box.height))
            px=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=box.intersect(page.rect),alpha=False)
            PILImage.frombytes('RGB',(px.width,px.height),px.samples).save(path,'JPEG',quality=86,optimize=True)
            photos.append({'type':'photo','path':str(path),'caption':'Registro visual não identificador do trabalho.'})
        if photos or source.get('removedImages') or captions:
            blocks.append({'type':'heading','text':'Registros da experiência'})
            blocks.extend(photos)
            if source.get('removedImages'):
                blocks.append({'type':'paragraph','text':'Nota editorial: registros visuais foram protegidos nesta versão pública. Consulte também o banner protegido no portal.'})
            if captions:
                blocks.append({'type':'heading','text':'Legendas do material de origem'})
                blocks.extend({'type':'reference','text':t} for t in captions)
        article=dict(entry,blocks=blocks,byline=[entry['autor'],entry['escola'],entry['segmento']],section='Relatos de experiência',source=entry['pdf'],source_pdf=str(source_path))
        article['section_counts']={k:sum(len(t.split()) for t in v) for k,v in sections.items()}
        article['photos']=len(photos)
        results.append(article)
        print('2026',entry['fonte'],article['section_counts'],'photos',len(photos),flush=True)
    return results

def inline_html(element):
    def content(node):
        out=escape(node.text or '')
        for child in node:
            if not isinstance(child.tag,str):continue
            tag=child.tag.lower()
            inside=content(child)
            if tag in ['strong','b']:out+='<b>'+inside+'</b>'
            elif tag in ['em','i']:out+='<i>'+inside+'</i>'
            elif tag=='br':out+='<br/>'
            elif tag=='a' and child.get('href','').startswith(('https://','http://','mailto:')):
                out+='<link href="'+escape(child.get('href'),quote=True)+'" color="#0b4f9f">'+inside+'</link>'
            elif tag in ['sup','sub']:out+='<'+tag+'>'+inside+'</'+tag+'>'
            else:out+=inside
            out+=escape(child.tail or '')
        return out
    return re.sub(r'\s+',' ',content(element)).replace('📄','').strip()

def read_html_article(repo,relative,section):
    path=repo/relative;document=html.fromstring(path.read_text())
    title=plain(document.xpath('//h1')[0].text_content())
    author_nodes=document.xpath('//*[contains(@class,"autoria") or contains(@class,"dados-autora") or @class="autora"]')
    byline=[]
    if author_nodes:
        node=etree.fromstring(etree.tostring(author_nodes[0]))
        for br in node.xpath('.//br'):br.tail='\n'+(br.tail or '')
        for line in ''.join(node.itertext()).splitlines():
            t=plain(line)
            if t and t not in ['Email do autor','E-mail do autor']:byline.append(t)
    if not byline:byline=['Secretaria Municipal de Educação de Guaxupé']
    blocks=[];attachments=[];photos=[]
    def walk(node):
        if not isinstance(node.tag,str):return
        tag=node.tag.lower();cls=node.get('class','')
        if tag in ['style','script','nav','footer','h1'] or node in author_nodes or cls in ['voltar','back-link','breadcrumb','autora','autoria','dados-autora']:return
        if tag in ['h2','h3','h4']:
            t=plain(node.text_content())
            if t and not ('PDF' in t or t=='Apresentação'):blocks.append({'type':'heading','text':t})
        elif tag in ['p','blockquote']:
            t=plain(node.text_content())
            if not t:return
            if t in ['Objetivo','Desenvolvimento','Conclusões','Referências bibliográficas']:
                blocks.append({'type':'heading','text':t})
            else:blocks.append({'type':'quote' if tag=='blockquote' else 'paragraph','text':t,'html':inline_html(node)})
        elif tag in ['ul','ol']:
            for i,li in enumerate(node.xpath('./li')):
                t=plain(li.text_content())
                if t:blocks.append({'type':'bullet','text':t,'prefix':f'{i+1}.' if tag=='ol' else '•'})
        elif tag=='figure':
            image=node.xpath('.//img')
            if image:
                captions=node.xpath('.//figcaption');add_photo(image[0],plain(captions[0].text_content()) if captions else '')
        elif tag=='img':add_photo(node,'')
        elif tag=='iframe':
            src=node.get('src','')
            if '.pdf' in src:
                target=(path.parent/src.split('#')[0]).resolve()
                if str(target) not in attachments:attachments.append(str(target))
        elif tag=='a':
            href=node.get('href','')
            if '.pdf' in href and not href.startswith('http'):
                target=(path.parent/href.split('#')[0]).resolve()
                if str(target) not in attachments:attachments.append(str(target))
        else:
            for child in node:walk(child)
    def add_photo(node,caption):
        src=node.get('src','')
        if src.startswith('http'):return
        target=(path.parent/src).resolve()
        if not target.is_file():raise FileNotFoundError(target)
        caption=caption or node.get('alt','')
        if caption=='Legenda futura':caption='Registro do editorial. Acervo da Secretaria Municipal de Educação.'
        data={'type':'photo','path':str(target),'caption':caption}
        photos.append(data)
        # Photographic galleries in the news are typeset on their own pages.
        if not relative.startswith('materias/'):blocks.append(data)
    body=document.xpath('//body')[0];walk(body)
    return {'titulo':title,'byline':byline,'blocks':blocks,'photos_data':photos,'attachments':attachments,'section':section,'source':'https://samueleducacao.github.io/revista-educacao-em-acao-2025/'+relative,'relative':relative}

class Photo(Flowable):
    def __init__(self,path,caption,year,width=COL,max_height=210):
        super().__init__();self.path=path;self.width=width;self.styles=styles(year)
        with PILImage.open(path) as im:iw,ih=im.size
        scale=min(width/iw,max_height/ih)
        self.iw,self.ih=iw*scale,ih*scale
        self.caption=Paragraph(safe(caption),self.styles['caption']) if caption else None
        self.ch=self.caption.wrap(width,100)[1] if self.caption else 0
        self.height=self.ih+self.ch+13
    def draw(self):
        self.canv.drawImage(self.path,(self.width-self.iw)/2,self.height-self.ih,self.iw,self.ih,preserveAspectRatio=True,mask='auto')
        if self.caption:self.caption.drawOn(self.canv,0,6)

def running_page(c,doc,year,title):
    c.setStrokeColor(accent(year));c.setLineWidth(.8);c.line(MARGIN,H-28,W-MARGIN,H-28)
    c.setFillColor(accent(year));c.setFont('SansB',8);c.drawString(MARGIN,H-22,'EDUCAÇÃO EM AÇÃO')
    c.setFillColor(MUTED);c.setFont('Sans',7.5);c.drawRightString(W-MARGIN,H-22,str(year))
    c.setStrokeColor(PALE);c.line(MARGIN,31,W-MARGIN,31)
    c.setFont('Sans',7);c.setFillColor(MUTED);c.drawString(MARGIN,19,'Secretaria Municipal de Educação de Guaxupé')

def article_pdf(entry,year,target,one_column=False):
    sty=styles(year)
    top=[Paragraph(safe(entry.get('section','')),ParagraphStyle('eyebrow',fontName='SansB',fontSize=8.5,leading=12,textColor=secondary(year),spaceAfter=10)),Paragraph(safe(entry['titulo']),sty['title'])]
    top.extend(Paragraph(safe(t),sty['byline']) for t in entry.get('byline',[]))
    title_height=sum(flow.wrap(W-2*MARGIN,H)[1]+flow.getSpaceAfter()+flow.getSpaceBefore() for flow in top)+15
    title_height=min(title_height,300)
    body_top=H-51-title_height
    title_frame=Frame(MARGIN,body_top,W-2*MARGIN,title_height,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id='title')
    if one_column:
        first_frames=[title_frame,Frame(MARGIN,48,W-2*MARGIN,body_top-62,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id='full')]
        rest_frames=[Frame(MARGIN,48,W-2*MARGIN,H-99,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id='full')]
    else:
        first_frames=[title_frame]+[Frame(MARGIN+i*(COL+GUTTER),48,COL,body_top-62,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id=f'col{i}') for i in range(2)]
        rest_frames=[Frame(MARGIN+i*(COL+GUTTER),48,COL,H-99,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id=f'col{i}') for i in range(2)]
    doc=BaseDocTemplate(str(target),pagesize=A4,pageCompression=1,title=entry['titulo'],author='Secretaria Municipal de Educação de Guaxupé')
    callback=lambda c,d:running_page(c,d,year,entry['titulo'])
    doc.addPageTemplates([PageTemplate(id='start',frames=first_frames,onPage=callback,autoNextPageTemplate='rest'),PageTemplate(id='rest',frames=rest_frames,onPage=callback)])
    story=top+[FrameBreak()]
    for block in entry['blocks']:
        kind=block['type'];text=(block.get('html') or safe(block.get('text',''))).replace('📄','')
        if kind=='heading':story.append(Paragraph(text,sty['heading']))
        elif kind=='photo':story.append(Photo(block['path'],block.get('caption',''),year,width=W-2*MARGIN if one_column else COL,max_height=240 if one_column else (180 if year==2026 else 205)))
        elif kind=='bullet':story.append(Paragraph(safe(block.get('prefix','•'))+' '+text,sty['bullet']))
        else:story.append(Paragraph(text,sty.get(kind,sty['body'])))
    doc.build(story)
    return target

def editorial_pdf_2026(entry,target):
    """One-page editorial with the authorized portrait, original text unchanged."""
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
    running_page(c,None,2026,entry['titulo'])
    sty=styles(2026)
    eyebrow=ParagraphStyle('editorial-label',fontName='SansB',fontSize=8.5,leading=12,textColor=secondary(2026))
    title=ParagraphStyle('editorial-title',parent=sty['title'],fontSize=24,leading=29)
    top=draw_paragraph(c,'Editorial',MARGIN,H-51,310,eyebrow)-10
    top=draw_paragraph(c,safe(entry['titulo']),MARGIN,top,335,title)-9
    for line in entry['byline']:
        top=draw_paragraph(c,safe(line),MARGIN,top,335,sty['byline'])-6
    photo=ROOT/'assets/img/aline-monteiro-editorial.jpg'
    with PILImage.open(photo) as im:iw,ih=im.size
    dw=160;dh=dw*ih/iw;photo_top=H-50
    c.drawImage(str(photo),W-MARGIN-dw,photo_top-dh,width=dw,height=dh,mask='auto')
    c.setFont('Sans',7);c.setFillColor(MUTED)
    c.drawString(W-MARGIN-dw,photo_top-dh-10,'Aline Monteiro Melo Ribeiro')
    top=min(top,photo_top-dh-28,H-215)
    for block in entry['blocks']:
        top=draw_paragraph(c,block.get('html') or safe(block['text']),MARGIN,top,W-2*MARGIN,sty['body'])-7.5
    note=safe((ROOT/'content/nota-protecao-dados.txt').read_text().strip())
    note=note.replace('Lei nº 13.709/2018 – LGPD','<link href="https://planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm" color="#0b4f9f">Lei nº 13.709/2018 – LGPD</link>').replace('Lei nº 8.069/1990 – ECA','<link href="https://www.planalto.gov.br/ccivil_03/leis/l8069compilado.htm" color="#0b4f9f">Lei nº 8.069/1990 – ECA</link>')
    ns=ParagraphStyle('privacy-note',fontName='Sans',fontSize=8.0,leading=11,textColor=MUTED,alignment=TA_LEFT)
    top-=8
    c.setStrokeColor(secondary(2026));c.setLineWidth(1);c.line(MARGIN,top,W-MARGIN,top)
    top=draw_paragraph(c,note,MARGIN,top-7,W-2*MARGIN,ns)
    assert top>45, 'Editorial would overflow the single page'
    c.showPage();c.save()
    return target

def gallery_pdf(entry,year,target):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
    photos=entry['photos_data'];rows=2;gap=18;cellw=(W-2*MARGIN-gap)/2;cellh=320
    for start in range(0,len(photos),4):
        running_page(c,None,year,entry['titulo'])
        p=Paragraph('Registros fotográficos',styles(year)['heading']);ph=p.wrap(W-2*MARGIN,60)[1];p.drawOn(c,MARGIN,H-50-ph)
        c.setFont('Sans',8);c.setFillColor(MUTED);c.drawString(MARGIN,H-82,'Educação em Movimento • '+str(year))
        for i,photo in enumerate(photos[start:start+4]):
            x=MARGIN+(i%2)*(cellw+gap);top=H-105-(i//2)*(cellh+18)
            flow=Photo(photo['path'],photo.get('caption',''),year,width=cellw,max_height=cellh-35)
            flow.drawOn(c,x,top-flow.height)
        c.showPage()
    c.save();return target

def draw_paragraph(c,text,x,top,width,style):
    p=Paragraph(text,style);height=p.wrap(width,H)[1];p.drawOn(c,x,top-height);return top-height

def cover_pdf(year,target,photo,logo):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
    bg=colors.HexColor('#f9d54b' if year==2025 else '#e5f1ed')
    c.setFillColor(bg);c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(accent(year));c.rect(0,H-18,W,18,fill=1,stroke=0)
    c.setFillColor(secondary(year));c.rect(W-28,0,28,H,fill=1,stroke=0)
    c.setFillColor(accent(year));c.setFont('SansB',10)
    c.drawString(43,H-56,'REVISTA DA REDE MUNICIPAL DE GUAXUPÉ')
    c.setFont('SerifB',58);c.drawString(40,H-144,'EDUCAÇÃO')
    c.setFont('SerifI',54);c.drawString(43,H-205,'em Ação')
    c.setFont('SansB',18);c.drawString(46,H-243,'Volume 6 • 2025' if year==2025 else 'Volume 7 • 2026')
    if year==2026:
        x,y,bw,bh=43,260,W-96,285
        c.setFillColor(colors.white);c.roundRect(x-6,y-6,bw+12,bh+12,8,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#e5f1ed'));c.roundRect(x+12,y+12,bw-24,bh-24,10,fill=1,stroke=0)
        # Original geometric composition: open book, growing leaf, and discovery marks.
        c.setFillColor(colors.HexColor('#bedecf'));c.circle(x+bw*.76,y+bh*.70,64,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#c5def2'));c.circle(x+bw*.25,y+bh*.37,60,fill=1,stroke=0)
        cx=x+bw/2;by=y+48
        c.setStrokeColor(accent(year));c.setLineWidth(7);c.setLineCap(1)
        c.line(cx,by+12,cx,by+156)
        for side in [-1,1]:
            path=c.beginPath();path.moveTo(cx,by+12);path.curveTo(cx+side*50,by+56,cx+side*100,by+6,cx+side*136,by+26)
            path.lineTo(cx+side*136,by+148);path.curveTo(cx+side*88,by+130,cx+side*48,by+185,cx,by+156)
            path.close();c.setFillColor(colors.white);c.drawPath(path,fill=1,stroke=1)
            for i in range(3):
                yy=by+48+i*29;c.setStrokeColor(colors.HexColor('#87b0d6'));c.setLineWidth(2.5)
                c.line(cx+side*25,yy+14,cx+side*105,yy+4)
        c.setStrokeColor(secondary(year));c.setLineWidth(5);c.line(cx,by+160,cx,by+213)
        for side in [-1,1]:
            path=c.beginPath();path.moveTo(cx,by+182);path.curveTo(cx+side*12,by+221,cx+side*62,by+228,cx+side*74,by+219)
            path.curveTo(cx+side*67,by+196,cx+side*25,by+180,cx,by+182);path.close()
            c.setFillColor(secondary(year));c.drawPath(path,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#e1ad48'))
        for dx,dy,r in [(-184,185,10),(180,62,7),(-174,80,5),(160,210,8)]:c.circle(cx+dx,by+dy,r,fill=1,stroke=0)
    else:
        # A real photograph from the edition, contained rather than distorted.
        with PILImage.open(photo) as im:iw,ih=im.size
        area=(43,260,W-96,285);scale=min(area[2]/iw,area[3]/ih)
        c.setFillColor(colors.white);c.roundRect(area[0]-6,area[1]-6,area[2]+12,area[3]+12,8,fill=1,stroke=0)
        c.drawImage(photo,area[0]+(area[2]-iw*scale)/2,area[1]+(area[3]-ih*scale)/2,iw*scale,ih*scale,mask='auto')
    c.setFillColor(INK);c.setFont('SansB',13)
    c.drawString(45,218,'Encontros, experiências e saberes da nossa rede')
    c.setFont('Sans',10.5)
    c.drawString(45,194,'Comunicação, infância e aprendizagem' if year==2025 else 'Brincar, investigar, criar e cuidar')
    c.setFont('Sans',9);c.drawString(45,172,'Oito relatos • Educação em Movimento • Registros fotográficos' if year==2025 else '26 trabalhos completos • Editorial • Memória pedagógica')
    c.setFillColor(colors.white);c.roundRect(43,51,W-96,78,7,fill=1,stroke=0)
    c.drawImage(str(logo),58,65,width=355,height=50,preserveAspectRatio=True,anchor='c',mask='auto')
    c.setFillColor(INK);c.setFont('Sans',8.5);c.drawString(46,30,'Secretaria Municipal de Educação • Guaxupé / MG')
    c.showPage();c.save();return target

def credits_pdf(year,target,source_commit):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1);running_page(c,None,year,'Expediente')
    top=H-72;sty=styles(year)
    top=draw_paragraph(c,'Expediente',MARGIN,top,W-2*MARGIN,sty['title'])-20
    entries=[('Realização','Prefeitura de Guaxupé<br/>Secretaria Municipal de Educação'),('Editorial','Aline Monteiro Melo Ribeiro<br/>Secretária Municipal de Educação de Guaxupé'),('Textos, imagens e relatos','Profissionais e equipes identificados em cada trabalho. A autoria e a organização do conteúdo da edição digital foram preservadas.'),('Edição em PDF','Consolidação dos conteúdos publicados na edição digital de '+str(year)+'. Diagramação em páginas A4 e sumário navegável. Versão pública com proteção dos dados das crianças quando aplicável.'),('Versão consolidada','1º de dezembro de 2026. '+('Volume 6, originalmente publicado como edição digital de dezembro de 2025.' if year==2025 else 'Esta versão reúne os 26 trabalhos, com autoria mantida e proteção dos elementos identificadores de crianças. Novas matérias poderão compor as próximas atualizações.')),('Como compartilhar','Ao reproduzir textos, imagens ou experiências, mantenha os créditos de autoria e da unidade escolar. Os conteúdos dos trabalhos são de responsabilidade de seus autores.')]
    for label,text in entries:
        top=draw_paragraph(c,safe(label.upper()),MARGIN,top,W-2*MARGIN,sty['heading'])
        top=draw_paragraph(c,text,MARGIN,top,W-2*MARGIN,sty['body'])-14
    c.setFillColor(MUTED);c.setFont('Sans',7.5)
    c.drawString(MARGIN,64,'Fonte da consolidação: edição digital e materiais publicados pelos autores.')
    c.drawString(MARGIN,51,'Registro da fonte: '+source_commit[:12])
    c.showPage();c.save();return target

def chapter_pdf(year,title,description,target,count=None):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
    c.setFillColor(accent(year));c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(secondary(year));c.rect(0,0,29,H,fill=1,stroke=0)
    c.setFillColor(colors.white);c.setFont('SansB',9);c.drawString(55,H-70,'EDUCAÇÃO EM AÇÃO • '+str(year))
    white=ParagraphStyle('chapter',fontName='SerifB',fontSize=39,leading=46,textColor=colors.white)
    top=draw_paragraph(c,safe(title),55,H-240,W-110,white)-30
    style=ParagraphStyle('chapter-lead',fontName='Sans',fontSize=13,leading=20,textColor=colors.white)
    draw_paragraph(c,safe(description),55,top,W-120,style)
    if count:
        c.setFont('SansB',16);c.drawString(55,122,str(count)+' trabalhos')
    c.setFont('Sans',9);c.drawString(55,64,'Conhecimento que se constrói e se compartilha em rede.')
    c.showPage();c.save();return target

def slides_pdf(paths,title,year,target):
    # Poppler preserves presentation patterns reliably; the original slide pixels
    # are placed two per page while the article bodies remain searchable text.
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1);origin_pages=0
    for path in paths:
        source=fitz.open(path);total=len(source);origin_pages+=total
        rendered=target.parent/('slides-'+Path(path).stem);rendered.mkdir(exist_ok=True)
        images=list(rendered.glob('page-*.jpg'))
        if len(images)!=total:
            subprocess.run(['pdftoppm','-jpeg','-jpegopt','quality=87,optimize=y','-scale-to','1900',str(path),str(rendered/'page')],check=True,stdout=subprocess.DEVNULL)
            images=list(rendered.glob('page-*.jpg'))
        images.sort(key=lambda p:int(p.stem.rsplit('-',1)[1]))
        assert len(images)==total
        for start in range(0,total,2):
            running_page(c,None,year,title)
            draw_paragraph(c,safe(title),MARGIN,H-48,W-2*MARGIN,styles(year)['caption'])
            for position,i in enumerate(range(start,min(start+2,total))):
                x=MARGIN;top=H-94-position*352;boxw=W-2*MARGIN;boxh=318
                with PILImage.open(images[i]) as im:iw,ih=im.size
                scale=min(boxw/iw,boxh/ih);dw,dh=iw*scale,ih*scale
                c.drawImage(str(images[i]),x+(boxw-dw)/2,top-dh,dw,dh,mask='auto')
                c.setFont('Sans',7);c.setFillColor(MUTED)
                c.drawString(MARGIN,top-boxh-13,f'Apresentação original • página {i+1} de {total}')
            c.showPage()
    c.save();return target,origin_pages

def back_pdf(year,target):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1);running_page(c,None,year,'Acervo')
    top=H-76;sty=styles(year)
    top=draw_paragraph(c,'Uma história que continua',MARGIN,top,W-2*MARGIN,sty['title'])-18
    top=draw_paragraph(c,'A revista Educação em Ação preserva práticas, encontros e aprendizagens da rede municipal. Consulte também as outras edições e acompanhe os novos conteúdos nos portais digitais.',MARGIN,top,W-2*MARGIN,sty['body'])-25
    volumes=json.loads((ROOT/'data/volumes-anteriores.json').read_text())
    links=[(x['ano']+' • '+x['volume'],x['link']) for x in volumes if x['ano'] not in ('2025','2026')]+[
      ('2025 • Volume 6 • PDF completo','https://samueleducacao.github.io/revista-educacao-em-acao-2025/pdfs/Revista_Educacao_em_Acao_2025.pdf'),
      ('2026 • Volume 7 • PDF completo','https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/downloads/Revista_Educacao_em_Acao_2026.pdf')]
    for label,url in links:
        top=draw_paragraph(c,'<link href="'+escape(url,quote=True)+'" color="#0b4f9f">'+safe(label)+'</link>',MARGIN,top,W-2*MARGIN,sty['heading'])-15
    top-=20
    for label,url in [('Portal da edição 2025','https://samueleducacao.github.io/revista-educacao-em-acao-2025/'),('Portal da edição 2026','https://samueleducacao.github.io/Revista-Educa-o-em-A-o-2026/index.html')]:
        top=draw_paragraph(c,'<link href="'+url+'" color="#0b4f9f">'+label+'</link>',MARGIN,top,W-2*MARGIN,sty['body'])-10
    c.setFont('Sans',9);c.setFillColor(MUTED);c.drawString(MARGIN,75,'Secretaria Municipal de Educação de Guaxupé • Minas Gerais')
    c.showPage();c.save();return target

def toc_pdf(parts,year,target,assumed_pages):
    c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1);sty=styles(year)
    top=H-66;page_no=0;links=[];offset=2+assumed_pages
    def start():
        nonlocal top
        running_page(c,None,year,'Sumário')
        top=draw_paragraph(c,'Sumário',MARGIN,H-64,W-2*MARGIN,sty['title'])-12
        top=draw_paragraph(c,'Clique nos títulos para ir diretamente às páginas.',MARGIN,top,W-2*MARGIN,sty['caption'])-12
    start()
    for index,part in enumerate(parts):
        title=part['title'];byline=part.get('byline','');level=part.get('level',1)
        style=ParagraphStyle('toc-item',fontName='SansB' if level==1 else 'Sans',fontSize=10.5,leading=14,textColor=accent(year) if level==1 else INK)
        text=safe(title)+(('<br/><font size="8" color="#526578">'+safe(byline)+'</font>') if byline else '')
        p=Paragraph(text,style);height=p.wrap(W-2*MARGIN-52,H)[1]
        gap=16 if level==1 else 10
        if top-height-gap<55:
            c.showPage();page_no+=1;start()
        p.drawOn(c,MARGIN,top-height)
        c.setFont('SansB',10.5);c.setFillColor(accent(year));c.drawRightString(W-MARGIN,top-11,str(offset+1))
        links.append({'toc_page':page_no,'rect':[MARGIN,H-top,W-MARGIN,H-top+height+4],'part':index})
        c.setStrokeColor(PALE);c.line(MARGIN,top-height-5,W-MARGIN,top-height-5)
        top-=height+gap;offset+=len(fitz.open(part['file']))
    c.showPage();c.save();return len(fitz.open(target)),links

def assemble(year,parts,cover,credits,target,work):
    toc=work/f'toc-{year}.pdf';assumed=2
    for _ in range(4):
        actual,links=toc_pdf(parts,year,toc,assumed)
        if actual==assumed:break
        assumed=actual
    assert actual==assumed
    doc=fitz.open()
    for p in [cover,credits,toc]:doc.insert_pdf(fitz.open(p))
    outlines=[[1,'Capa',1],[1,'Expediente',2],[1,'Sumário',3]];starts=[]
    for part in parts:
        starts.append(len(doc));outlines.append([part.get('level',1),part['title'],len(doc)+1]);doc.insert_pdf(fitz.open(part['file']))
    for entry in links:
        doc[2+entry['toc_page']].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(entry['rect']),'page':starts[entry['part']],'to':fitz.Point(0,0)})
    doc.set_toc(outlines)
    for i,page in enumerate(doc):
        if not i:continue
        page.insert_textbox(fitz.Rect(W-85,H-29,W-43,H-10),str(i+1).zfill(2),fontsize=8,fontname='hebo',align=2,color=(.15,.25,.35))
    doc.set_metadata({'title':f'Educação em Ação — Volume {6 if year==2025 else 7} • {year} — revista completa','author':'Secretaria Municipal de Educação de Guaxupé','subject':'Edição integral em PDF','creator':'Consolidação editorial da edição digital','keywords':f'Guaxupé, educação, revista, Volume {6 if year==2025 else 7}, {year}'})
    target.parent.mkdir(parents=True,exist_ok=True)
    doc.rewrite_images(dpi_threshold=205,dpi_target=160,quality=82)
    doc.save(target,garbage=4,deflate=True,clean=True)
    if target.stat().st_size>24_500_000:
        reduced=fitz.open(target);reduced.rewrite_images(dpi_threshold=170,dpi_target=135,quality=78);temporary=target.with_suffix('.compressed.pdf');reduced.save(temporary,garbage=4,deflate=True);reduced.close();temporary.replace(target)
    assert target.stat().st_size<25_000_000,'PDF exceeds the GitHub browser upload limit'
    return {'year':year,'pages':len(doc),'bytes':target.stat().st_size,'file':str(target),'parts':[dict(title=p['title'],start=starts[i]+1,pages=len(fitz.open(p['file'])),type=p.get('type','article')) for i,p in enumerate(parts)],'toc_pages':actual,'toc_links':len(links)}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--edition',choices=['2025','2026','both'],default='2026')
    parser.add_argument('--source-2025',type=Path)
    parser.add_argument('--protected-text-manifest',type=Path,help='Private manifest of reviewed, sanitized text derivatives.')
    parser.add_argument('--work',type=Path,required=True)
    args=parser.parse_args();work=args.work;work.mkdir(parents=True,exist_ok=True)
    editions=[]
    if args.edition in ('2025','both'):
        if not args.source_2025:parser.error('--source-2025 is required for 2025')
        entries25=[read_html_article(args.source_2025,'editorial.html','Editorial')]+[read_html_article(args.source_2025,f'artigos/artigo-{i:02}.html','Relatos de experiência') for i in range(1,9)]+[read_html_article(args.source_2025,p,'Educação em Movimento') for p in ['materias/semana-da-crianca.html','materias/formacao-em-rede-professores-em-movimento.html']]
        editions.append((2025,entries25))
    if args.edition in ('2026','both'):
        if not args.protected_text_manifest:parser.error('--protected-text-manifest is required for 2026')
        entries26=read_2026(args.protected_text_manifest,work)
        editions.append((2026,entries26))
    results=[];source_counts=[]
    for year,entries in editions:
        parts=[]
        def add(title,file,level=1,byline='',type='article'):
            parts.append({'title':title,'file':str(file),'level':level,'byline':byline,'type':type})
        if year==2025:
            editorial=entries[0];editorial_path=article_pdf(editorial,year,work/'editorial-2025.pdf',True);add(editorial['titulo'],editorial_path)
            chapter=chapter_pdf(year,'Relatos de experiência','Oito práticas que integram o índice da edição digital de 2025, com os textos, registros e referências de seus autores.',work/'relatos-2025.pdf',8);add('Relatos de experiência',chapter,type='section')
            for i,entry in enumerate(entries[1:9]):
                out=article_pdf(entry,year,work/f'article-2025-{i+1}.pdf');add(entry['titulo'],out,2,entry['byline'][0]);source_counts.append({'year':year,'title':entry['titulo'],'words':sum(len(b.get('text','').split()) for b in entry['blocks']),'photos':len(entry['photos_data'])})
            add('Educação em Movimento',chapter_pdf(year,'Educação em Movimento','Ações e projetos da rede: a Semana da Criança e a formação em rede, acompanhadas pelos registros fotográficos publicados no portal.',work/'movimento-2025.pdf'),type='section')
            for i,entry in enumerate(entries[9:]):
                out=article_pdf(entry,year,work/f'news-2025-{i}.pdf');add(entry['titulo'],out,2)
                if entry['photos_data']:add('Registros • '+entry['titulo'],gallery_pdf(entry,year,work/f'gallery-2025-{i}.pdf'),2,type='gallery')
            appendices=[x for x in entries if x.get('attachments')]
            add('Apresentações dos trabalhos',chapter_pdf(year,'Apresentações dos trabalhos','As três apresentações disponíveis nos artigos da edição digital são reproduzidas integralmente a seguir, com duas páginas originais por folha.',work/'appendices-2025.pdf'),type='section')
            for i,entry in enumerate(appendices):
                out,original_pages=slides_pdf(entry['attachments'],entry['titulo'],year,work/f'attachment-2025-{i}.pdf');add('Apresentação • '+entry['titulo'],out,2,type='presentation');source_counts.append({'year':year,'title':entry['titulo'],'presentation_pages':original_pages})
            cover_photo=args.source_2025/'imagens/Artigo-02/Figura 3 - City tour por Guaxupé.jpg'
        else:
            fragment=html.fromstring((ROOT/'content/editorial.html').read_text())
            editorial={'titulo':'Educação que cuida, conecta e transforma','byline':['Aline Monteiro Melo Ribeiro','Secretária Municipal de Educação de Guaxupé'],'section':'Editorial','blocks':[{'type':'paragraph','text':plain(x.text_content()),'html':inline_html(x)} for x in fragment.xpath('self::p|.//p')]}
            add('Editorial',editorial_pdf_2026(editorial,work/'editorial-2026.pdf'))
            fragment_file=work/'institutional-source.html';fragment_file.write_text('<html><body><h1>Secretaria Municipal de Educação</h1>'+(ROOT/'content/secretaria.html').read_text()+'</body></html>')
            institution=read_html_article(work,fragment_file.name,'Institucional');add(institution['titulo'],article_pdf(institution,year,work/'institution-2026.pdf'))
            themes=['Brincar e pertencer','Investigar e descobrir','Arte, música e leitura','Alimentação e cuidado','Documentação e formação']
            descriptions=['Brincadeiras, convivência, diversidade e pertencimento nas experiências da rede.','Perguntas, hipóteses e descobertas que nascem da curiosidade dos estudantes.','Linguagens artísticas, histórias e experiências que ampliam o repertório cultural.','Vivências que aproximam alimentação, aprendizagem, cuidado e participação coletiva.','O registro das aprendizagens e a reflexão sobre o trabalho educativo.']
            for t,description in zip(themes,descriptions):
                group=[x for x in entries if x['categoria']==t];slug=str(themes.index(t))
                add(t,chapter_pdf(year,t,description,work/f'chapter-2026-{slug}.pdf',len(group)),type='section')
                for entry in group:
                    out=article_pdf(entry,year,work/f"article-2026-{entry['slug']}.pdf");add(entry['titulo'],out,2,entry['autor']);source_counts.append({'year':year,'title':entry['titulo'],'sections':entry['section_counts'],'photos':entry['photos']})
            reports=json.loads((ROOT/'data/reportagens-2026.json').read_text())
            if reports:
                add('Educação em Movimento',chapter_pdf(year,'Educação em Movimento','Novas reportagens, projetos e registros que ampliam a edição.',work/'movimento-2026.pdf'),type='section')
                for report in reports:
                    blocks=[]
                    for block in report['blocos']:
                        if block['tipo']=='imagem':blocks.append({'type':'photo','path':str(ROOT/block['src']),'caption':block.get('legenda','')})
                        else:blocks.append({'type':'heading' if block['tipo']=='titulo' else 'paragraph','text':block['texto']})
                    entry={'titulo':report['titulo'],'byline':[report['autor']],'section':'Educação em Movimento','blocks':[{'type':'paragraph','text':report['resumo']}]+blocks}
                    add(report['titulo'],article_pdf(entry,year,work/f"report-2026-{report['slug']}.pdf"),2,report['autor'])
            cover_photo=None
        add('Acervo e continuidade',back_pdf(year,work/f'back-{year}.pdf'),type='archive')
        logo=ROOT/'logo edu.png'
        cover=cover_pdf(year,work/f'cover-{year}.pdf',cover_photo,logo)
        if year==2026:
            with fitz.open(cover) as cover_doc:
                px=cover_doc[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
                PILImage.frombytes('RGB',(px.width,px.height),px.samples).save(ROOT/'assets/img/capa-volume-7-2026.jpg',quality=90,optimize=True,progressive=True)
        credits=credits_pdf(year,work/f'credits-{year}.pdf',source_sha(args.source_2025 if year==2025 else ROOT))
        target=(args.source_2025/'pdfs/Revista_Educacao_em_Acao_2025.pdf') if year==2025 else ROOT/'downloads/Revista_Educacao_em_Acao_2026.pdf'
        result=assemble(year,parts,cover,credits,target,work);results.append(result);print('BUILT',json.dumps(result,ensure_ascii=False),flush=True)
    manifest={'consolidated_on':'2026-12-01','sources':{str(year):source_sha(args.source_2025 if year==2025 else ROOT) for year,_ in editions},'editions':results,'coverage':source_counts,'notes':['2025: oito artigos do índice e duas matérias de Educação em Movimento; 50 páginas de apresentações integrais.','Textos e fotografias extraídos dos materiais publicados. Não incluídos rascunhos sem vínculo na navegação pública.','2026: 26 trabalhos organizados nos cinco temas do portal; futuras reportagens poderão ser acrescentadas à edição digital e ao PDF regenerado.']}
    (work/'magazine-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
