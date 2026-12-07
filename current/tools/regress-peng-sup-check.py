#!/usr/bin/env python3
from pathlib import Path
import functools,http.server,os,threading
from playwright.sync_api import sync_playwright,expect
from shell_fixture import fixture_shell
root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'window.__fixtureReadStock=()=>readLife();')
shell=fixture_shell(root,code)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for w,theme in [(390,'dark'),(1440,'light')]:
  with browser.new_context(viewport={'width':w,'height':900},color_scheme=theme,timezone_id='Asia/Taipei',service_workers='block') as c:
   def route(r):
    if not r.request.url.startswith(base) or r.request.method!='GET': return r.abort()
    if r.request.is_navigation_request(): return r.fulfill(body=shell,content_type='text/html; charset=utf-8')
    if '/js/app.js?' in r.request.url: return r.fulfill(body=code,content_type='application/javascript')
    return r.continue_()
   c.route('**/*',route)
   p=c.new_page();p.set_default_timeout(6500);err=[];p.on('pageerror',lambda e:err.append(str(e)))
   p.goto(base+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click()
   p.wait_for_function("()=>!!__zl?.LV.life")
   p.locator('#view [data-act=pengSection][data-id="life:rout"]').click()
   p.locator('#view [data-act=pengSub][data-id=sup]').click()
   p.evaluate("""()=>{const a=__zl.LV.api,put=a.lifeSet.bind(a),get=a.life.bind(a);window.t={writes:[],late:null,read:'',save:'lost',resume:null};
    a.life=async()=>{const mode=t.read;t.read='';if(mode==='fail')throw Error('failed read');const d=await get();
      if(mode==='missing')return {...d,items:d.items.filter(x=>x.id!=='l4')};
      if(mode==='hold')await new Promise(r=>t.resume=r);return d};
    a.lifeSet=async(id,k,p)=>{t.writes.push({id,k,p});const mode=t.save;t.save='normal';if(mode==='lost')throw Error('uncertain write not made');
      if(mode==='late'){t.late=()=>put(id,k,p);throw Error('uncertain late write')};return put(id,k,p)};
   }""")
   v=p.locator('#view');n=v.get_by_role('region',name='備品操作紀錄')
   check=n.locator('[data-act=supRead][data-id=l4]')
   retry=n.locator('[data-act=supTry][data-id=l4]')
   count=lambda: p.evaluate('()=>t.writes.length')
   v.locator('[data-act=bought][data-id=l4]').click()
   expect(check).to_be_visible();assert count()==1
   for m in ['fail','missing']:
    p.evaluate('(m)=>t.read=m',m);check.click()
    expect(check).to_have_text('查結果');expect(retry).to_have_count(0);assert count()==1
   p.evaluate("()=>t.read='hold'");check.click()
   p.wait_for_function('()=>!!t.resume')
   expect(check).to_have_attribute('aria-disabled','true')
   p.evaluate("()=>__zl.ACT.supRead('l4')")
   p.evaluate("()=>window.__fixtureReadStock()")
   p.evaluate("()=>t.resume()")
   expect(check).to_have_text('查結果');expect(retry).to_have_count(0);assert count()==1
   check.click();expect(retry).to_have_text('再試標為買好');expect(retry).to_be_focused()
   assert count()==1
   retry.click()
   expect(n.locator('[data-act=supUndo][data-id=l4]')).to_be_visible();assert count()==2
   p.evaluate("()=>t.save='lost'")
   n.locator('[data-act=supUndo][data-id=l4]').click()
   expect(check).to_be_visible();check.click()
   expect(retry).to_have_text('再試復原');assert count()==3
   retry.click();expect(v.locator('[data-act=bought][data-id=l4]')).to_be_enabled();assert count()==4
   p.evaluate("()=>t.save='late'")
   v.locator('[data-act=bought][data-id=l4]').click()
   expect(check).to_be_visible();assert count()==5
   p.evaluate('()=>t.late()');check.click()
   expect(n.locator('[data-act=supUndo][data-id=l4]')).to_be_visible();expect(retry).to_have_count(0);assert count()==5
   bought=v.locator('[data-card=l4] [data-act=buy]')
   expect(bought).to_be_visible()
   p.evaluate("()=>t.save='lost'");bought.click()
   expect(check).to_be_visible();check.click()
   expect(retry).to_have_text('再標快用完');assert count()==6
   retry.click();expect(v.locator('[data-act=bought][data-id=l4]')).to_be_enabled();assert count()==7
   assert p.evaluate("()=>t.writes.every(x=>x.id==='l4')&&document.documentElement.scrollWidth<=innerWidth+1")
   assert not err,err
   print(w,theme,'PASS: failed, missing and stale stay blocked; bought, undo and low retry once manually; late success does not resend',flush=True)
 browser.close()
srv.shutdown()
