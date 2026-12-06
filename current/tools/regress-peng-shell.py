#!/usr/bin/env python3
"""Local-only PWA upgrade matrix. Set OLD_CURRENT_ROOT to an exact legacy Current checkout."""
from pathlib import Path
import http.server, os, socket, threading, urllib.parse
from playwright.sync_api import sync_playwright, expect
current=Path(__file__).resolve().parents[1]
old=Path(os.environ['OLD_CURRENT_ROOT']).resolve()
assert "ignoreSearch: true" in (old/'sw.js').read_text()
assert "js/bot_voice.js?v262" in (old/'index.html').read_text()
phase={'shell':'old','code':'old','blocked':False,'blockapp':False}

class Fixture(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  u=urllib.parse.urlsplit(self.path)
  if u.path=='/control':
   self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<!doctype html><title>Local PWA fixture</title>')
   return
  if not u.path.startswith('/current/'):
   self.send_error(404);return
  f=u.path.removeprefix('/current/') or 'index.html'
  if (f=='js/bot_voice.js' and phase['blocked']) or (f=='js/app.js' and phase['blockapp']):
   self.connection.shutdown(socket.SHUT_RDWR);self.connection.close();return
  if f=='sw.js':
   base=(old if 'generation=old' in u.query or ('generation=new' not in u.query and phase['shell']=='old') else current)
  else:
   base=(old if phase['shell' if f=='index.html' else 'code']=='old' else current)
  resource=(base/f).resolve()
  if base not in resource.parents or not resource.is_file():
   self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',self.guess_type(resource))
  self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(resource.read_bytes())

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Fixture)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for state,width in [('old-shell-old-voice',390),('new-shell-rejects-old-voice',1440),('new-worker-offline-voice',390)]:
  phase.update(shell='old',code='old',blocked=False,blockapp=False)
  with browser.new_context(viewport={'width':width,'height':930},service_workers='allow') as c:
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') and r.request.method=='GET' else r.abort())
   p=c.new_page();p.set_default_timeout(15000)
   p.goto(url+'/control')
   p.evaluate("()=>navigator.serviceWorker.register('/current/sw.js?generation=old',{scope:'/current/'})")
   p.goto(url+'/current/index.html?mock=1&tip=0')
   p.wait_for_function("()=>navigator.serviceWorker.controller?.scriptURL.includes('generation=old')")
   assert p.evaluate("async()=> (await caches.open('opp-shell-v262-20261204')).keys().then(ks=>ks.some(k=>k.url.endsWith('js/bot_voice.js?v262')))")
   phase.update(shell='old' if state=='old-shell-old-voice' else 'new',code='new')
   if state=='new-worker-offline-voice':
    p.evaluate("()=>navigator.serviceWorker.register('/current/sw.js?generation=new',{scope:'/current/'})")
    p.wait_for_function("()=>navigator.serviceWorker.controller?.scriptURL.includes('generation=new')")
   phase['blocked']=True
   p.reload()
   p.wait_for_function("()=>window.__zl?.LV?.mode==='mock'&&window.__zl?.S.st==='ok'")
   compatible=p.evaluate("()=>typeof window.__bvKick==='function'")
   if state=='new-shell-rejects-old-voice':
    assert not compatible,'SRI must reject old voice even if the legacy worker serves it'
   else:
    assert compatible,'legacy or exact cached release voice should be loaded'
   served=p.evaluate("""async()=>{const u=document.querySelector('script[src*="bot_voice.js"]').src;return (await (await fetch(u)).text()).includes('Review-only compose')}""")
   assert served==(state=='new-worker-offline-voice'),(state,served)
   p.evaluate("""()=>{
    const api=__zl.LV.api,say=api.say.bind(api);
    window.__testSends=[];
    api.say=(...args)=>{window.__testSends.push(args);return say(...args)};
   }""")
   p.locator('#tabs [data-id=life]').click()
   p.locator('#view [data-id="life:wish"][aria-pressed]').click()
   card=p.locator('#view .card[data-card=lw15]')
   card.get_by_role('button',name='看購買選項').click()
   p.locator('#sheet').get_by_role('button',name='開啟這項的朋朋對話').click()
   field=p.locator('#pengReviewText')
   expect(field).to_be_visible()
   expect(p.locator('#cText')).to_have_count(0)
   field.fill('只看有一年保固，不要下單')
   field.press('Enter')
   p.wait_for_timeout(5200)
   assert p.evaluate('__testSends.length')==0,state
   assert field.input_value().strip()=='只看有一年保固，不要下單'
   p.locator('#chat [data-act=chatsend]').click()
   p.wait_for_function("()=>__testSends.length===1")
   assert p.evaluate("__testSends[0].at(-1)")== 'wish:lw15'
   p.wait_for_timeout(500)
   assert p.evaluate('__testSends.length')==1
   p.locator('#cClose').click()
   expect(p.locator('#chat')).to_be_hidden()
   p.locator('#view [data-id="life:rout"][aria-pressed]').click()
   p.locator('#view [data-act="pengSub"][data-id="sup"][aria-pressed]').click()
   p.locator('#view').get_by_role('button',name='查看本次補貨清單').click()
   p.locator('#sheet').get_by_role('button',name='開朋朋對話，先放入草稿').click()
   expect(field).to_have_value(__import__('re').compile('不要進行後續動作'))
   before=field.input_value()
   p.wait_for_timeout(5200)
   assert field.input_value()==before and p.evaluate('__testSends.length')==1,state
   p.locator('#chat [data-act=chatsend]').click()
   p.wait_for_function("()=>__testSends.length===2")
   assert p.evaluate("__testSends[1].at(-1)")=='sup:cart'
   print(f'PASS {state} {width}: both Peng drafts stay intact, zero auto-sends; manual sends retain exact scopes',flush=True)
 phase.update(shell='old',code='old',blocked=False,blockapp=False)
 with browser.new_context(viewport={'width':390,'height':930},service_workers='allow') as c:
  c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') and r.request.method=='GET' else r.abort())
  p=c.new_page()
  p.goto(url+'/control')
  p.evaluate("()=>navigator.serviceWorker.register('/current/sw.js?generation=old',{scope:'/current/'})")
  p.goto(url+'/current/index.html?mock=1&tip=0')
  p.wait_for_function("()=>navigator.serviceWorker.controller?.scriptURL.includes('generation=old')")
  phase.update(shell='new',code='new',blocked=True,blockapp=True)
  p.reload()
  expect(p.locator('#stamp')).to_have_text('畫面版本未載完，請重新開啟')
  assert p.evaluate("()=>!window.__zl?.LV?.api"),'old app must not execute under the exact new HTML'
  print('PASS new-shell-rejects-old-app: incompletely loaded screen shows recovery text and cannot send',flush=True)
 browser.close()
server.shutdown()
