"""Build-time SEO generator: per-case pages /work/<id>/, OG images, sitemap.xml, robots.txt.
Run from repo root: python3 deploy/build.py  (needs node + playwright). deploy/ is not deployed."""
import json,subprocess,os,html,re,asyncio,datetime
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
SITE='https://okstudio.com.ua'
s=open('index.html',encoding='utf-8').read()
a=s.index('var P=['); b=s.index('\n];',a)+3
js="var A='assets/';"+s[a:b]+"\nconsole.log(JSON.stringify(P.map(function(p){return {id:p.id,title:p.title,short:p.short,lead:p.lead,poster:p.poster,img:p.img||null,year:p.year,disc:p.disc}})))"
open('/tmp/_p.js','w').write(js); P=json.loads(subprocess.check_output(['node','/tmp/_p.js']))
EYE='<svg viewBox="0 0 150 150" width="46" height="46"><path d="M10 75 Q75 -29 140 75 Q75 179 10 75 Z" fill="none" stroke="#efebe4" stroke-width="13" stroke-linejoin="round"/><circle cx="80" cy="75" r="24" fill="#ff4b2b"/></svg>'
CSS='@font-face{font-family:U;src:url(file:///tmp/u600.woff2)}@font-face{font-family:M;src:url(file:///tmp/m400.woff2)}body{margin:0;width:1200px;height:630px;overflow:hidden;background:#0c0c0d;color:#efebe4;font-family:U}.m{font:400 15px M;letter-spacing:.14em;text-transform:uppercase}'
def og_case(p):
    bg='file://'+os.path.abspath(p['img'] or p['poster'])
    return f'''<html><head><style>{CSS}</style></head><body><div style="position:absolute;inset:0;background:url('{bg}') center/cover"></div><div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(12,12,13,.15) 30%,rgba(12,12,13,.92))"></div>
<div style="position:absolute;left:56px;top:48px;display:flex;align-items:center;gap:14px">{EYE}<span class="m">OK Studio</span></div>
<div style="position:absolute;left:56px;right:56px;bottom:52px"><div class="m" style="color:#ff4b2b;margin-bottom:18px">{html.escape(p['short']['en'])}</div><div style="font:600 62px/1 U;letter-spacing:-.05em">{html.escape(p['title']['en'])}</div></div></body></html>'''
def og_page(title,sub,accent):
    return f'''<html><head><style>{CSS}</style></head><body><div style="position:absolute;right:-160px;top:-160px;width:620px;height:620px;border-radius:50%;background:{accent};opacity:.95"></div>
<div style="position:absolute;left:56px;top:48px;display:flex;align-items:center;gap:14px">{EYE}<span class="m">OK Studio · okstudio.com.ua</span></div>
<div style="position:absolute;left:56px;right:300px;bottom:56px"><div class="m" style="color:#ff4b2b;margin-bottom:22px">{sub}</div><div style="font:600 70px/1 U;letter-spacing:-.05em">{title}</div></div></body></html>'''
async def shots(jobs):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b=await pw.chromium.launch(); pg=await b.new_page(viewport={'width':1200,'height':630})
        for out,h in jobs:
            open('/tmp/_og.html','w').write(h); await pg.goto('file:///tmp/_og.html'); await pg.wait_for_timeout(250)
            await pg.screenshot(path=out,type='jpeg',quality=86)
        await b.close()
os.makedirs('assets/og',exist_ok=True)
jobs=[(f'assets/og/{p["id"]}.jpg',og_case(p)) for p in P]
jobs+=[('assets/og/home.jpg',og_page('Design, film &amp; web that get seen','NGOs · donor-funded projects · business','#ff4b2b')),
       ('assets/og/for-organizations.jpg',og_page('Communication for social impact','GESI · NVC · Do No Harm · donor visibility','#5b6cff')),
       ('assets/og/for-business.jpg',og_page('Design that sells','Conversion · brand · performance','#ff4b2b'))]
if not os.environ.get('SKIP_OG'): asyncio.run(shots(jobs))
# ---------- prerender static text per language ----------
SKIP_OG=os.environ.get('SKIP_OG')
TARGET_IDS=['heroTitle','manifesto','pchips','prc','svc','steps','rows','workCount']
async def prerender():
    import http.server,threading,functools
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',8766),functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=ROOT,**{}))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    from playwright.async_api import async_playwright
    out={}
    async with async_playwright() as pw:
        br=await pw.chromium.launch()
        for lg in ('en','uk'):
            pg=await br.new_page(viewport={'width':1440,'height':900})
            await pg.add_init_script(f"window.PAGE_LANG='{lg}'")
            await pg.goto('http://127.0.0.1:8766/index.html'); await pg.wait_for_timeout(1500)
            out[lg]=await pg.evaluate("""(ids)=>{var d={i:{},id:{}};document.querySelectorAll('[data-i]').forEach(function(e){var k=e.getAttribute('data-i');if(!(k in d.i))d.i[k]=e.innerHTML});
              ids.forEach(function(x){var e=document.getElementById(x);if(e)d.id[x]=e.innerHTML});return d}""",TARGET_IDS)
            await pg.close()
        await br.close()
    srv.shutdown(); return out
def fill(h,d):
    for k,v in d['i'].items():
        h=re.sub(r'(<(\w+)\b[^>]*\sdata-i="'+re.escape(k)+r'"[^>]*>)(.*?)(</\2>)',lambda m:m.group(1)+v+m.group(4),h,flags=re.S)
    for k,v in d['id'].items():
        h=re.sub(r'(<(\w+)\b[^>]*\sid="'+re.escape(k)+r'"[^>]*>)(.*?)(</\2>)',lambda m:m.group(1)+v+m.group(4),h,count=1,flags=re.S)
    return h
PR=asyncio.run(prerender())
s=fill(s,PR['en']); open('index.html','w',encoding='utf-8').write(s)   # root = English, prerendered

def esc(t): return html.escape(t,quote=True)
def clip(t):
    t=re.sub(r'<[^>]+>','',re.sub(r'\s+',' ',t)).strip()
    return t if len(t)<=158 else t[:155].rsplit(' ',1)[0]+'…'
HOME={'en':(re.search(r'<title>(.*?)</title>',s).group(1).replace('&amp;','&'),re.search(r'<meta name="description" content="([^"]*)">',s).group(1)),
      'uk':('OK Studio — студія дизайну, відео та вебу для ГО та бізнесу','Студія дизайну, відео та вебу (USA / Ukraine). Сайти, брендинг, рекламні кампанії, 2D/3D та ШІ-відео для ГО, донорських проєктів і бізнесу. 25+ проєктів, 20 млн переглядів.')}
def U(lg,path): return SITE+('/ua' if lg=='uk' else '')+path
def page(lg,path,title,desc,img,start=None):
    h=fill(s,PR[lg])
    h=h.replace('<html lang="en">',f'<html lang="{lg}">',1)
    h=re.sub(r'<title>.*?</title>',f'<title>{esc(title)}</title>',h,count=1,flags=re.S)
    h=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{esc(desc)}">',h,count=1)
    h=re.sub(r'<link rel="canonical" href="[^"]*">',f'<link rel="canonical" href="{U(lg,path)}">',h,count=1)
    h=re.sub(r'<link rel="alternate" hreflang="en"[^>]*><link rel="alternate" hreflang="uk"[^>]*><link rel="alternate" hreflang="x-default"[^>]*>',
      f'<link rel="alternate" hreflang="en" href="{U("en",path)}"><link rel="alternate" hreflang="uk" href="{U("uk",path)}"><link rel="alternate" hreflang="x-default" href="{U("en",path)}">',h,count=1)
    h=re.sub(r'<meta property="og:locale" content="[^"]*">',f'<meta property="og:locale" content="{"uk_UA" if lg=="uk" else "en_US"}"><meta property="og:locale:alternate" content="{"en_US" if lg=="uk" else "uk_UA"}">',h,count=1)
    h=re.sub(r'<meta property="og:title" content="[^"]*">',f'<meta property="og:title" content="{esc(title)}">',h,count=1)
    h=re.sub(r'<meta property="og:description" content="[^"]*">',f'<meta property="og:description" content="{esc(desc)}">',h,count=1)
    h=re.sub(r'<meta property="og:url" content="[^"]*">',f'<meta property="og:url" content="{U(lg,path)}">',h,count=1)
    h=h.replace('https://okstudio.com.ua/assets/og/home.jpg',img)
    inj=f"<script>window.PAGE_LANG='{lg}'"+(';window.START_CASE='+json.dumps(start) if start else '')+'</script>'
    h=h.replace('<meta charset="utf-8">','<meta charset="utf-8">\n'+inj,1)
    h=h.replace('"assets/','"/assets/').replace("'assets/'","'/assets/'")
    if lg=='uk':
        for a in ('/for-organizations/','/for-business/'): h=h.replace(f'href="{a}"',f'href="/ua{a}"')
    return h
def write(p,h):
    os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8').write(h)
write('ua/index.html',page('uk','/',*HOME['uk'],SITE+'/assets/og/home.jpg'))
for p in P:
    for lg in ('en','uk'):
        sub=p['short'][lg] if p['short'][lg].strip().lower()!=p['title'][lg].strip().lower() else (p['disc'][lg] if isinstance(p['disc'],dict) else p['disc'])
        t=f"{p['title'][lg]} — {sub} | OK Studio"
        write(('ua/' if lg=='uk' else '')+f"work/{p['id']}/index.html",page(lg,f"/work/{p['id']}/",t,clip(p['lead'][lg]),f"{SITE}/assets/og/{p['id']}.jpg",p['id']))
today=datetime.date.today().isoformat()
paths=[('/','1.0'),('/for-organizations/','0.9'),('/for-business/','0.9')]+[(f"/work/{p['id']}/",'0.8') for p in P]
def urlx(lg,path,pr):
    alt=''.join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{U(l,path)}"/>' for h,l in (('en','en'),('uk','uk'),('x-default','en')))
    return f'  <url><loc>{U(lg,path)}</loc><lastmod>{today}</lastmod><priority>{pr}</priority>{alt}</url>\n'
open('sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'+''.join(urlx(lg,pa,pr) for pa,pr in paths for lg in ('en','uk'))+'</urlset>\n')
open('robots.txt','w').write(f'User-agent: *\nAllow: /\nDisallow: /_deploy/\nDisallow: /wp-admin/\n\nSitemap: {SITE}/sitemap.xml\n')
print('ok',len(P),'cases')
