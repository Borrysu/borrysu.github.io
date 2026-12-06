#!/usr/bin/env python3
"""Read-only retry in Peng Todo itself after a lost write receipt."""
from pathlib import Path
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,scheme in [(390,'dark'),(1440,'light')]:
  with b.new_context(viewport={'width':width,'height':900},color_scheme=scheme, service_workers='block') as c:
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(9000)
   page.goto(url+'?mock=1&tip=0')
   page.locator('#tabs [data-id=life]').click()
   page.wait_for_function("()=>__zl?.LV.life")
   v=page.locator('#view')
   v.locator('[data-act=pengSection][data-id="life:todo"]').click()
   row=v.locator('.rowi[data-card]').filter(has_text='換機車機油').first
   tid=row.get_attribute('data-card')
   assert tid
   page.evaluate("""id=>{const api=__zl.LV.api,o=api.lifeSet.bind(api);window.trace=[];
    api.lifeSet=async(i,k,p)=>{trace.push({id:i,status:p.status});if(i===id){window.last=()=>o(i,k,p);throw Error('offline receipt')}return o(i,k,p)}
   }""",tid)
   row.locator('[data-act=pengTodoDone]').click()
   check=row.locator('[data-act=pengTodoRead]');expect(check).to_be_visible()
   check.click();expect(check).to_be_visible()
   assert page.evaluate('()=>trace.length===1')
   page.evaluate('()=>last()')
   check.click();expect(v.locator('[data-act=pengTodoRead]')).to_have_count(0)
   done=v.locator('[data-act=open][data-id=ltdone]');done.click()
   undo=v.locator(f'[data-card="{tid}"] [data-act="pengTodoUndo"]')
   expect(undo).to_be_visible()
   undo.click()
   section=v.get_by_role('region',name='待確認的操作')
   expect(section).to_contain_text('復原尚未確認')
   back=section.locator('[data-act=pengTodoRead]');back.click();expect(back).to_be_visible()
   assert page.evaluate('()=>trace.length===2')
   page.evaluate('()=>last()')
   back.click();expect(section).to_have_count(0)
   expect(v.locator(f'[data-card="{tid}"] [data-act="pengTodoDone"]')).to_be_visible()
   assert page.evaluate('()=>trace.length===2&&document.documentElement.scrollWidth<=innerWidth+1')
   assert not errors,errors
   print(f'PASS {width} {scheme}: uncertain done/undo stay in Todo; retries read only; exact row restored',flush=True)
 b.close()
srv.shutdown()
