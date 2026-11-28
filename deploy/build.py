"""Build-time SEO generator: per-case pages /work/<id>/, OG images, sitemap.xml, robots.txt.
Run from repo root: python3 deploy/build.py  (needs node + playwright). deploy/ is not deployed."""
import json,subprocess,os,html,re,asyncio,datetime
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
SITE='https://okstudio.com.ua'
s=open('index.html',encoding='utf-8').read()
a=s.index('var P=['); b=s.index('\n];',a)+3
js="var A='assets/';"+s[a:b]+"\nconsole.log(JSON.stringify(P.map(function(p){return {id:p.id,title:p.title,short:p.short,lead:p.lead,poster:p.poster,img:p.img||null,year:p.year}})))"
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
asyncio.run(shots(jobs))
# per-case pages
def esc(t): return html.escape(t,quote=True)
for p in P:
    t=f"{p['title']['en']} — {p['short']['en']} | OK Studio"
    d=re.sub(r'\s+',' ',p['lead']['en']).strip()
    if len(d)>158: d=d[:155].rsplit(' ',1)[0]+'…'
    u=f"{SITE}/work/{p['id']}/"; img=f"{SITE}/assets/og/{p['id']}.jpg"
    h=s
    h=re.sub(r'<title>.*?</title>',f'<title>{esc(t)}</title>',h,count=1,flags=re.S)
    h=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{esc(d)}">',h,count=1)
    h=h.replace('<link rel="canonical" href="https://okstudio.com.ua/">',f'<link rel="canonical" href="{u}">',1)
    h=re.sub(r'<meta property="og:title" content="[^"]*">',f'<meta property="og:title" content="{esc(t)}">',h,count=1)
    h=re.sub(r'<meta property="og:description" content="[^"]*">',f'<meta property="og:description" content="{esc(d)}">',h,count=1)
    h=h.replace('<meta property="og:url" content="https://okstudio.com.ua/">',f'<meta property="og:url" content="{u}">',1)
    h=h.replace('https://okstudio.com.ua/assets/og/home.jpg',img)
    h=h.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<base href="/">\n<script>window.START_CASE='+json.dumps(p['id'])+'</script>',1)
    os.makedirs(f"work/{p['id']}",exist_ok=True); open(f"work/{p['id']}/index.html",'w',encoding='utf-8').write(h)
today=datetime.date.today().isoformat()
urls=[(SITE+'/','1.0'),(SITE+'/for-organizations/','0.9'),(SITE+'/for-business/','0.9')]+[(f"{SITE}/work/{p['id']}/",'0.8') for p in P]
open('sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{u}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>\n' for u,pr in urls)+'</urlset>\n')
open('robots.txt','w').write(f'User-agent: *\nAllow: /\nDisallow: /_deploy/\nDisallow: /wp-admin/\n\nSitemap: {SITE}/sitemap.xml\n')
print('ok',len(P),'cases')
