#!/usr/bin/env python3
"""Private/mock Today shortcuts, browser Go Back, and explicit return."""
from pathlib import Path
import functools,http.server,os,threading
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for w,h in [(390,750),(1440,850)]:
  with b.new_context(viewport={'width':w,'height':h},service_workers='block',reduced_motion='reduce',timezone_id='Asia/Taipei') as ctx:
   ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   p=ctx.new_page();p.set_default_timeout(7000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click()
   p.wait_for_function("()=>!!__zl?.LV.life")
   p.evaluate("async ()=>{await document.fonts.ready;window.originY=0;document.addEventListener('click',e=>{if(e.target.closest('[data-act=pengStockQueue],[data-act=pengCareQueue],[data-act=pengTodayTodo]'))window.originY=window.scrollY},true)}")
   p.evaluate("()=>{const a=__zl.LV.api,f=a.lifeSet.bind(a);window.lifeWrites=0;a.lifeSet=(...args)=>{lifeWrites++;return f(...args)}}")
   v=p.locator('#view')
   def heading(name):
    expect(v.locator('#peng-room-heading')).to_have_text(name,timeout=5000)
   def restored(origin,y):
    heading('今天');expect(origin).to_be_focused()
    expected=p.evaluate('Math.min(originY,document.documentElement.scrollHeight-innerHeight)');assert abs(p.evaluate('scrollY')-expected)<5,(w,expected,p.evaluate('scrollY'))
    expect(origin).to_be_in_viewport()
   back=v.get_by_role('button',name='回朋朋今天',exact=True)
   for act,name,scope,row in [
    ('[data-act=pengStockQueue]','備品','#pengStockScope [data-id=need]','#peng-stock-list button[aria-label^="備品資料"]'),
    ('[data-act=pengCareQueue][data-id=due]','例行','[data-act=careView][data-id=due]','[data-act=sheet][data-id^="rout:"]'),
   ]:
    origin=v.locator(act);origin.scroll_into_view_if_needed();y=p.evaluate('scrollY');origin.click()
    heading(name); expect(v.locator(scope)).to_have_attribute('aria-pressed','true')
    item=v.locator(row).first; item_id=item.get_attribute('data-id');item.click()
    p.wait_for_function("()=>!!__zl.S.sheet")
    original=p.evaluate('__zl.S.sheet');assert original.endswith(item_id),(original,item_id)
    p.go_back();p.wait_for_function("()=>!__zl.S.sheet");heading(name);expect(v.locator(scope)).to_have_attribute('aria-pressed','true')
    p.go_back();restored(origin,y)
    p.go_forward();heading(name);expect(v.locator(scope)).to_have_attribute('aria-pressed','true')
    p.go_forward();p.wait_for_function("()=>!!__zl.S.sheet");assert p.evaluate('__zl.S.sheet')==original
    p.go_back();heading(name)
    back.click();restored(origin,y)
   origin=v.locator('[data-act=pengTodayTodo]');origin.scroll_into_view_if_needed();y=p.evaluate('scrollY')
   origin.click();heading('待辦'); v.locator('[data-act=pengSection][data-id="life:wish"]').click();heading('想買清單')
   v.locator('[data-act=pengSection][data-id="life:overview"]').click();restored(origin,y)
   v.locator('[data-act=lifeCapture]').click();heading('待辦');expect(v.locator('#ltIn')).to_be_focused()
   back.click();heading('今天');expect(v.locator('[data-act=lifeCapture]')).to_be_focused()
   p.go_back();p.wait_for_function("()=>__zl.S.tab==='today'")
   assert p.evaluate('lifeWrites')==0 and not errors,errors
   print(f'PASS {w}: original stock and due card, nested Back/Forward, scroll and focus, room tabs, capture, exits only on next Back, no writes',flush=True)
 b.close()
server.shutdown()
