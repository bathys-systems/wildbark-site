import threading, http.server, functools
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8779),functools.partial(Q,directory='site')); threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:8779/'
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    for name,w,h in [('d',1440,900),('m',390,844)]:
        pg=b.new_page(viewport={'width':w,'height':h}); pg.on('pageerror',lambda e: errs.append(name+': '+str(e)))
        pg.goto(U+'index.html'); pg.wait_for_timeout(1200)
        def at(y,tag,wait=1000):
            pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(wait); pg.screenshot(path=f'shots/{name}-{tag}.png')
        at(0,'01hero')
        top=lambda s: pg.evaluate(f"document.querySelector('{s}').getBoundingClientRect().top+scrollY")
        ph=top('#idea'); at(ph+int(h*.35),'02idea')
        ig=top('#stack'); span=pg.evaluate("document.querySelector('#stack').offsetHeight")-h
        for tag,f in [('03intro',0.15),('04chap1',0.26),('05chap3',0.6)]: at(ig+int(span*f),tag,1400)
        sl=top('#seltzers'); at(sl,'06selt')
        if name=='d':
            pg.hover('.can-name[data-can=fl]'); pg.mouse.move(980,520); pg.wait_for_timeout(1400); pg.screenshot(path=f'shots/{name}-07hover.png')
        st=top('#studio'); at(st+10,'08studio'); at(st+int(h*0.9),'09studio2')
        pg.evaluate('window.scrollTo(0,document.documentElement.scrollHeight)'); pg.wait_for_timeout(1200); pg.screenshot(path=f'shots/{name}-10footer.png')
        pg.evaluate(f'window.scrollTo(0,{sl})'); pg.wait_for_timeout(600)
        pg.click('.can-name[data-can=fl]'); pg.wait_for_timeout(1000); pg.screenshot(path=f'shots/{name}-11panel.png')
        pg.click('#stage .th[data-i="1"]'); pg.wait_for_timeout(1000); pg.screenshot(path=f'shots/{name}-12serve.png')
        pg.evaluate("document.querySelector('#canPanel .pcard').scrollTop=9999"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{name}-13pnav.png')
        pg.click('#pNav button:last-child'); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/{name}-14next.png')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        pg.evaluate(f'window.scrollTo(0,{sl})'); pg.wait_for_timeout(500)
        if name=='d':
            pg.click('#menuBtn'); pg.wait_for_timeout(700); pg.screenshot(path=f'shots/{name}-15menu.png')
            pg.mouse.move(50,800); pg.wait_for_timeout(2000); print('menu open after leaving:', pg.evaluate("document.querySelector('#pill').classList.contains('open')"))
        pg.goto(U+'system.html'); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/{name}-20sys.png')
        for i,s in enumerate(['#drift','#how','#kit','.sys-cta']):
            y=pg.evaluate(f"document.querySelector('{s}').getBoundingClientRect().top+scrollY"); pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(600); pg.screenshot(path=f'shots/{name}-2{i+1}sys.png')
        print(name,'overflowX',pg.evaluate('document.documentElement.scrollWidth>innerWidth'))
    print('errors',errs); b.close()
srv.shutdown()
