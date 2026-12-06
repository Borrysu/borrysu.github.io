#!/usr/bin/env python3
"""Read-only retry in Peng Todo itself after a lost write receipt."""
from pathlib import Path
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect
from shell_fixture import fixture_shell

root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'window.__fixtureReadTodo=()=>readLife();')
shell=fixture_shell(root,code)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,scheme in [(390,'dark'),(1440,'light')]:
  with b.new_context(viewport={'width':width,'height':900},color_scheme=scheme, service_workers='block') as c:
   def route(r):
    if not r.request.url.startswith(url) or r.request.method!='GET': return r.abort()
    if r.request.is_navigation_request(): return r.fulfill(body=shell,content_type='text/html; charset=utf-8')
    if '/js/app.js?' in r.request.url: return r.fulfill(body=code,content_type='application/javascript')
    return r.continue_()
   c.route('**/*',route)
   page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(9000)
   page.goto(url+'?mock=1&tip=0')
   page.locator('#tabs [data-id=life]').click()
   page.wait_for_function("()=>__zl?.LV.life")
   v=page.locator('#view')
   v.locator('[data-act=pengSection][data-id="life:todo"]').click()
   row=v.locator('.rowi[data-card]').filter(has_text='換機車機油').first
   tid=row.get_attribute('data-card')
   assert tid
   page.evaluate("""id=>{const api=__zl.LV.api,set=api.lifeSet.bind(api),life=api.life.bind(api);window.trace=[];window.mode='';
    api.life=async()=>{const d=await life();
     if(mode==='missing')return {...d,items:d.items.filter(x=>x.id!==id)};
     if(mode==='error')throw Error('read timeout');
     if(mode==='stale'){window.oldRead=()=>new Promise(resolve=>{window.finishOld=()=>resolve(d)});return oldRead()}
     return d;
    };
    api.lifeSet=async(i,k,p)=>{trace.push({id:i,status:p.status});if(i===id&&mode!=='confirmed'){window.last=()=>set(i,k,p);throw Error('offline receipt')}return set(i,k,p)};
   }""",tid)
   row.locator('[data-act=pengTodoDone]').click()
   check=row.locator('[data-act=pengTodoRead]');expect(check).to_be_visible()
   page.evaluate("()=>mode='error'")
   check.click();expect(check).to_be_visible()
   assert page.evaluate('()=>trace.length===1')
   page.evaluate("()=>mode='missing'")
   check.click()
   pending=v.get_by_role('region',name='待確認的操作')
   expect(pending).to_contain_text('完成尚未確認')
   expect(pending.locator('[data-act=pengTodoRead]')).to_be_visible()
   assert page.evaluate('()=>trace.length===1')
   page.evaluate("()=>mode='stale'")
   pending.locator('[data-act=pengTodoRead]').click()
   page.wait_for_function('()=>typeof finishOld==="function"')
   page.evaluate("async()=>{mode='missing';await __fixtureReadTodo();finishOld()}")
   expect(pending.locator('[data-act=pengTodoRead]')).to_be_visible()
   assert page.evaluate('()=>trace.length===1')
   page.evaluate("()=>mode=''")
   pending.locator('[data-act=pengTodoRead]').click()
   again=row.locator('[data-act=pengTodoDone]')
   expect(again).to_contain_text('再試完成')
   assert page.evaluate('()=>trace.length===1')
   page.evaluate("()=>mode='confirmed'")
   again.click()
   expect(row).to_have_count(0)
   done=v.locator('[data-act=open][data-id=ltdone]');done.click()
   undo=v.locator(f'[data-card="{tid}"] [data-act="pengTodoUndo"]')
   expect(undo).to_be_visible()
   page.evaluate("()=>mode=''")
   undo.click()
   expect(pending).to_contain_text('復原尚未確認')
   back=pending.locator('[data-act=pengTodoRead]');back.click()
   retry=pending.locator('[data-act=pengTodoUndo]')
   expect(pending).to_contain_text('清單仍是已完成')
   expect(retry).to_have_text('再試復原')
   assert page.evaluate('()=>trace.length===3')
   retry.click();expect(back).to_be_visible()
   assert page.evaluate('()=>trace.length===4')
   page.evaluate('()=>last()')
   back.click();expect(pending).to_have_count(0)
   expect(v.locator(f'[data-card="{tid}"] [data-act="pengTodoDone"]')).to_be_visible()
   assert page.evaluate('()=>trace.length===4&&document.documentElement.scrollWidth<=innerWidth+1')
   assert not errors,errors
   print(f'PASS {width} {scheme}: no data stays check; exact prior enables explicit retries; late success reads without resend',flush=True)
 b.close()
srv.shutdown()
