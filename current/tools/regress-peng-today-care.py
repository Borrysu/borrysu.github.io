#!/usr/bin/env python3
"""Today→exact routine queues with a local mock and no external calls."""
from pathlib import Path
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,timezone in [(390,'Asia/Taipei'),(1440,'America/Los_Angeles')]:
  with b.new_context(viewport={'width':width,'height':920},timezone_id=timezone,service_workers='block') as c:
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(9000)
   page.goto(url+'?mock=1&tip=0')
   page.locator('#tabs [data-id=life]').click()
   page.wait_for_function("()=>__zl?.LV.life")
   v=page.locator('#view')
   today=v.get_by_role('navigation',name='朋朋房間入口').get_by_role('button',name=__import__('re').compile('今天'))
   old=v.locator('[data-act=pengSection][data-id="life:rout"]')
   old.click()
   v.get_by_role('button',name='＋ 新增例行').click()
   form=v.locator('#pengCareForm')
   form.get_by_role('textbox',name='名稱',exact=True).fill('新盆栽澆水')
   form.get_by_role('button',name='儲存例行').click()
   expect(v.get_by_role('button',name='例行資料：新盆栽澆水')).to_be_visible()
   page.evaluate("()=>{const a=__zl.LV.api,f=a.lifeSet.bind(a);window.careWrites=0;a.lifeSet=(...args)=>{careWrites++;return f(...args)}}")
   filters=v.get_by_role('group',name='按例行狀態篩選')
   pending=filters.get_by_role('button',name='待補資料')
   due=filters.get_by_role('button',name='到期')
   pending.click()
   expect(pending).to_have_attribute('aria-pressed','true')
   today.click()
   work=v.get_by_role('region',name='該做的例行')
   expect(work).to_contain_text('另有 1 項缺日期或週期，不列入到期')
   expect(work).not_to_contain_text('新盆栽澆水')
   work.get_by_role('button',name=__import__('re').compile('看全部到期')).click()
   expect(due).to_have_attribute('aria-pressed','true');expect(due).to_be_focused()
   expect(v.get_by_role('button',name='例行資料：新盆栽澆水')).to_have_count(0)
   today.click()
   work.get_by_role('button',name='看待補資料（1）').click()
   expect(pending).to_have_attribute('aria-pressed','true');expect(pending).to_be_focused()
   v.get_by_role('button',name='例行資料：新盆栽澆水').click()
   expect(page.locator('#sheet #sTitle')).to_have_text('新盆栽澆水')
   expect(page.locator('#sheet #rDate')).to_have_value('')
   assert page.evaluate("()=>careWrites===0&&document.documentElement.scrollWidth<=innerWidth+1")
   assert not errors,errors
   print(f'PASS {width}: Today overrides prior care filter only through its exact shortcut; missing stays off due, original item opens, zero writes',flush=True)
 b.close()
server.shutdown()
