import threading, http.server, functools, sys, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8781),functools.partial(Q,directory='site')); threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:8781/playbook/'
pages=sys.argv[1].split(',') if len(sys.argv)>1 else ['index']
widths=[(1440,900),(390,844)]
import os; os.makedirs('shots/pb',exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]; over=[]
    for w,h in widths:
        for pgn in pages:
            pg=b.new_page(viewport={'width':w,'height':h}); pg.on('pageerror',lambda e: errs.append(f'{pgn}@{w}: {e}'))
            pg.on('console',lambda m: errs.append(f'{pgn}@{w} console: {m.text}') if m.type=='error' else None)
            pg.goto(U+pgn+'.html'); pg.wait_for_timeout(900)
            pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')"); pg.wait_for_timeout(800)
            ow=pg.evaluate("[document.documentElement.scrollWidth, innerWidth, [...document.querySelectorAll('main *')].filter(e=>{const r=e.getBoundingClientRect();return r.right>innerWidth+1&&r.width>0&&getComputedStyle(e).position!='fixed'&&!e.closest('.side,.misuse .wmwrap,.mosaic')}).slice(0,5).map(e=>e.tagName+'.'+e.className)]")
            if ow[0]>ow[1] or ow[2]: over.append((pgn,w,ow))
            pg.screenshot(path=f'shots/pb/{pgn}-{w}.png',full_page=True)
            pg.close()
    print('errors',errs[:10]); print('overflow',over)
