#!/usr/bin/env python3
"""Real-time draft interaction in a completely fake data fixture."""
from pathlib import Path
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1440):
  with browser.new_context(viewport={'width':w,'height':850},is_mobile=w==390,has_touch=w==390,service_workers='block') as c:
   c.route('**/*',lambda r: r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   p=c.new_page();p.set_default_timeout(7000);p.goto(url+'?mock=1&tip=0')
   p.locator('#tabs [data-id=life]').click()
   p.locator('#view [data-id="life:wish"][aria-pressed]').click()
   card=p.locator('#view .card[data-card="lw15"] .wtop')
   card.click()
   p.locator('#sheet [data-act=wishfind]').first.click()
   box=p.locator('#pengReviewText')
   expect(box).to_have_value(__import__('re').compile('請比價'))
   expect(p.locator('#pengQuoteScope')).to_be_visible()
   assert '比價單：' not in box.input_value()
   text='新條件：只有一年以上保固，預算 1200'
   box.fill(text)
   p.evaluate("window.__zl.paint('keep')")
   expect(box).to_have_value(text)
   assert box.get_attribute('data-explicit-send')=='true'
   if w>700:
    box.press('Control+End')
    box.press('Enter')
    assert box.input_value()==text+'\n'
    text=box.input_value()
   p.wait_for_timeout(4500)
   expect(box).to_have_value(text)
   assert p.evaluate(r"""async()=>{const rows=await __zl.LV.api.msgs(null,'peng','all');return !rows.some(m=>m.body.includes(document.querySelector('#pengReviewText').value.split('\n')[0]))}"""), '先比價不能在沒按傳送時發訊'
   p.locator('#chat [data-act=chatsend]').click()
   expect(p.locator('#cErr')).to_be_hidden()
   p.locator('#cClose').click()
   p.wait_for_function("window.__zl.LV.monMsgs.some(m=>m.ctx==='wish:lw15'&&m.kind==='bot')")
   result=p.evaluate("async()=> (await __zl.LV.api.msgs(null,'peng','ctx:wish:lw15')).filter(m=>m.kind==='user')")
   assert len(result)==1 and '【比價單：' in result[0]['body'] and (text.strip() in result[0]['body']),result
   card.click()
   expect(p.locator('#sheet [data-act=wcsave]').first).to_be_visible()
   print(f'PASS {w} draft preserved, sent, price only on original card',flush=True)
 browser.close()
