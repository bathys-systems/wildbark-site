"""Responsive test: every key section at eight widths, with checks."""
from playwright.sync_api import sync_playwright
import pathlib, json
SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
W = [(320,640),(375,812),(390,844),(768,1024),(1024,768),(1280,800),(1440,900),(1920,1080)]
CHECK = r"""() => {
 const out={overflowX: document.documentElement.scrollWidth>innerWidth+1, clipped:[], wraps:[], offscreen:[]};
 for (const el of document.querySelectorAll('h1,h2,h3,p,a,button,.cn,.flink,.label,dt,dd,summary')) {
   const cs=getComputedStyle(el); if(cs.display==='none'||cs.visibility==='hidden'||!el.offsetParent&&cs.position!=='fixed') continue;
   if(el.closest('dialog:not([open])')||el.closest('.navigation-03[data-open="false"] .menu-content')||el.closest('.sr')) continue;
   if((cs.overflow==='hidden'||cs.textOverflow==='ellipsis')&&el.scrollWidth>el.clientWidth+2) out.clipped.push((el.className||el.tagName)+': '+el.textContent.trim().slice(0,30));
 }
 if(innerWidth>760) for (const cn of document.querySelectorAll('.cn')) { const lh=parseFloat(getComputedStyle(cn).lineHeight); if(cn.getBoundingClientRect().height>lh*1.5) out.wraps.push(cn.textContent);
   const cr=cn.getBoundingClientRect(); if(cr.left<0||cr.right>innerWidth) out.offscreen.push(cn.textContent+' name off screen');
   const b=cn.closest('.can-name').getBoundingClientRect(); if(b.right+170>innerWidth) out.offscreen.push(cn.textContent+' explore room '+Math.round(innerWidth-b.right)); }
 return out; }"""
errs=[]; report={}
with sync_playwright() as p:
  b=p.chromium.launch()
  for w,h in W:
    pg=b.new_page(viewport={'width':w,'height':h}); pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.goto((SITE/'index.html').as_uri()); pg.wait_for_timeout(1400)
    r={}
    def at(sel,name,extra=0):
      y=pg.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top+scrollY+{extra}"); pg.evaluate(f'scrollTo(0,{y})'); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/r/{w}-{name}.png')
    pg.screenshot(path=f'shots/r/{w}-1hero.png'); r['hero']=pg.evaluate(CHECK)
    at('#idea','2idea'); at('.ph.two','3idea2'); at('#stack','4stack',h*0.6)
    at('#seltzers','5selt'); r['selt']=pg.evaluate(CHECK)
    if w>760:
      for k in (1,3):
        pg.hover(f'#seltzers li:nth-child({k+1}) .cn'); pg.wait_for_timeout(700); pg.screenshot(path=f'shots/r/{w}-5selt-hover{k}.png')
      pg.mouse.move(5,5)
    at('#questions','6faq'); r['faq']=pg.evaluate(CHECK)
    pg.evaluate('scrollTo(0,document.documentElement.scrollHeight)'); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/r/{w}-7footer.png'); r['footer']=pg.evaluate(CHECK)
    at('#idea','x',0); pg.wait_for_timeout(500)
    pg.click('[data-nav-toggle]'); pg.wait_for_timeout(1600); pg.screenshot(path=f'shots/r/{w}-8menu.png'); r['menu']=pg.evaluate(CHECK)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('.can-name').click()"); pg.wait_for_timeout(1200); pg.screenshot(path=f'shots/r/{w}-9panel.png'); r['panel']=pg.evaluate(CHECK)
    pg.goto((SITE/'system.html').as_uri()); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/r/{w}-Asystem.png'); r['system']=pg.evaluate(CHECK)
    report[w]={k:v for k,v in r.items() if v['overflowX'] or v['clipped'] or v['wraps'] or v['offscreen']}
    pg.close()
  b.close()
print(json.dumps(report,indent=1)); print('errors',sorted(set(errs)))
