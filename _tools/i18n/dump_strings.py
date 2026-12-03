import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8799), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()

JS = """() => {
  const out={text:[],attrs:[]};
  const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,{acceptNode(n){
    const p=n.parentNode; if(!p) return NodeFilter.FILTER_REJECT;
    if(['SCRIPT','STYLE','NOSCRIPT','TEXTAREA'].includes(p.nodeName)) return NodeFilter.FILTER_REJECT;
    return NodeFilter.FILTER_ACCEPT;}});
  let n; const seen=new Set();
  while(n=w.nextNode()){const t=n.nodeValue.replace(/\\s+/g,' ').trim(); if(t && !seen.has(t)){seen.add(t); out.text.push(t);} }
  document.querySelectorAll('[placeholder],[aria-label],[alt]').forEach(el=>{
    ['placeholder','aria-label','alt'].forEach(a=>{ if(el.hasAttribute(a)){const v=el.getAttribute(a).trim(); out.attrs.push(a+'='+v);} });
  });
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    for path, name in [("/", "index"), ("/recruit/", "recruit"), ("/blog/", "blog"), ("/thanks.html", "thanks"), ("/recruit/thanks.html", "recruit_thanks")]:
        pg.goto("http://127.0.0.1:8799" + path, wait_until="networkidle")
        d = pg.evaluate(JS)
        print("=====", name, len(d["text"]), "texts")
        for t in d["text"]:
            print(json.dumps(t, ensure_ascii=False))
        print("---", len(d["attrs"]), "attrs")
        for a in d["attrs"]:
            print(json.dumps(a, ensure_ascii=False))
    b.close()
