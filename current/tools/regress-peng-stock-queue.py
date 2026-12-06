#!/usr/bin/env python3
"""Restock shortcut and filters are read-only and keep exact stock records."""
from pathlib import Path
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,theme in [(390,'dark'),(1440,'light')]:
  with browser.new_context(viewport={'width':width,'height':900},color_scheme=theme,service_workers='block',timezone_id='Asia/Taipei') as c:
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   p=c.new_page();p.set_default_timeout(8000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl?.LV.life")
   p.evaluate("""()=>{const {LV,paint}=__zl, a=LV.api, life=a.life.bind(a), set=a.lifeSet.bind(a);
    const other={id:'double',kind:'sup',name:'防曬乳',cat:'工作室',need:false,status:'active',last_date:null};
    window.trace={writes:[],sends:0};
    a.life=async()=>{const d=await life();return {...d,items:[...d.items,other]}};
    a.lifeSet=async(id,kind,patch)=>{trace.writes.push({id,patch});if(id===other.id)throw Error('wrong item');return set(id,kind,patch)};
    a.say=async()=>{trace.sends++;throw Error('unexpected send')};
    LV.life={...LV.life,items:[...LV.life.items,other]};LV.sig='';paint('keep');
   }""")
   v=p.locator('#view');sheet=p.locator('#sheet');today=v.locator('[data-act=pengSection][data-id="life:overview"]')
   today.click()
   entry=v.get_by_role('region',name='快用完的備品').locator('[data-act=pengStockQueue]')
   expect(entry).to_have_text('看要補貨（2）')
   entry.click()
   filt=v.get_by_role('group',name='依備品狀態篩選')
   need=filt.locator('[data-id=need]');ready=filt.locator('[data-id=ready]');all_=filt.locator('[data-id=all]')
   expect(need).to_have_attribute('aria-pressed','true');expect(need).to_be_focused()
   expect(v.locator('[data-stock-part=ready]')).to_have_count(0)
   row=v.locator('[data-card=l4]')
   row.get_by_role('button',name='備品資料：防曬乳，保養').click()
   expect(sheet.locator('#le_cat')).to_have_value('保養')
   sheet.locator('#sClose').click()
   ready.click()
   expect(ready).to_have_attribute('aria-pressed','true')
   expect(v.locator('[data-stock-part=need]')).to_have_count(0)
   v.locator('[data-act=open][data-id="c工作室"]').click()
   other=v.locator('[data-card=double]')
   expect(other).to_contain_text('防曬乳')
   other.get_by_role('button',name='備品資料：防曬乳，工作室').click()
   expect(sheet.locator('#le_cat')).to_have_value('工作室')
   sheet.locator('#sClose').click()
   all_.click();expect(v.locator('[data-stock-part]')).to_have_count(2)
   ready.click();today.click();entry.click()
   expect(need).to_have_attribute('aria-pressed','true');expect(need).to_be_focused()
   assert p.evaluate('()=>trace.writes.length===0&&trace.sends===0')
   row.locator('[data-act=bought]').click()
   expect(row).to_have_count(0);expect(need).to_have_text('要補貨1')
   expect(need).to_have_attribute('aria-pressed','true')
   rec=v.get_by_role('region',name='備品操作紀錄')
   rec.locator('[data-act=supUndo][data-id=l4]').click()
   expect(row).to_be_visible();expect(need).to_have_text('要補貨2')
   assert p.evaluate("()=>trace.sends===0&&trace.writes.length===2&&trace.writes.every(w=>w.id==='l4')&&document.documentElement.scrollWidth<=innerWidth+1")
   assert not errors,errors
   print(f'PASS {width} {theme}: exact restock shortcut overrides previous filter; same-name cards stay separate; only manual changes write',flush=True)
 browser.close()
srv.shutdown()
