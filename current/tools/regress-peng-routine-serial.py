#!/usr/bin/env python3
"""Same-client routine actions cannot overwrite another pending action on one ID."""
from pathlib import Path
import datetime, functools, http.server, os, threading
from playwright.sync_api import sync_playwright, expect
from shell_fixture import fixture_shell

root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'''
window.installRoutineSerial=()=>{
 const {LV,ACT,paint}=__zl, api=LV.api;
 const original=api.life.bind(api), lifeSet=api.lifeSet.bind(api), lifeGone=api.lifeGone.bind(api);
 const fx=[{id:'ct-other',kind:'rout',name:'洗冷氣濾網',cat:'工作室',cycle_days:8,last_date:'2026-11-05',status:'active'}];
 const s=window.rt={trace:[],holdRead:false,holdWrite:false,noCommit:false,failReads:false};
 api.life=async()=>{
  if(s.failReads)throw Error('read failed');
  const base=await original();
  const snapshot=JSON.parse(JSON.stringify({...base,items:[...base.items,...fx.filter(x=>x.status!=='dropped')]}));
  if(s.holdRead){s.holdRead=false;await new Promise(ok=>s.releaseRead=ok)}
  return snapshot
 };
 api.lifeSet=async(id,kind,patch)=>{
  s.trace.push({id,kind,patch:{...patch}});
  if(s.noCommit&&id==='l2'){s.noCommit=false;s.failReads=true;throw Error('unconfirmed')}
  if(s.holdWrite&&id==='l2'){s.holdWrite=false;await new Promise(ok=>s.releaseWrite=ok)}
  const x=fx.find(r=>r.id===id);
  return x?{...Object.assign(x,patch)}:lifeSet(id,kind,patch)
 };
 api.lifeGone=async()=>[...(await lifeGone()),...fx.filter(x=>x.status==='dropped')];
 LV.life={...LV.life,items:[...LV.life.items,...fx]};LV.sig='';
 ACT.pengSub('rout');paint('keep')
};
''')
shell=fixture_shell(root,code)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'

with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,theme in [(390,'dark'),(1440,'light')]:
  for mode in ['done-edit','edit-done','unconfirmed']:
   with browser.new_context(viewport={'width':width,'height':930},color_scheme=theme,service_workers='block',timezone_id='Asia/Taipei') as c:
    def route(r):
     if not r.request.url.startswith(url) or r.request.method!='GET': return r.abort()
     if r.request.is_navigation_request(): return r.fulfill(body=shell,content_type='text/html; charset=utf-8')
     if '/js/app.js?' in r.request.url: return r.fulfill(body=code,content_type='application/javascript')
     return r.continue_()
    c.route('**/*',route)
    p=c.new_page();p.set_default_timeout(8000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.clock.set_fixed_time(datetime.datetime(2026,12,6,8,15,tzinfo=datetime.timezone.utc))
    p.goto(url+'?mock=1&tip=0')
    p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>__zl?.LV.life")
    p.evaluate("()=>installRoutineSerial()")
    v=p.locator('#view');sheet=p.locator('#sheet');toast=p.locator('#toast')
    filters=v.get_by_role('group',name='按例行狀態篩選')
    filters.get_by_role('button',name='到期').click()
    row=v.locator('[data-card=l2]');done=row.locator('[data-act=done]')
    def open_edit():
     row.locator('[data-act=mine]').click()
     sheet.locator('[data-act=ledit]').click()
     expect(sheet.locator('#le_last_date')).to_be_visible()
     return sheet.locator('#le_last_date')
    save=sheet.locator('[data-act=lsave]')
    manual='2026-12-04'
    if mode=='done-edit':
     p.evaluate('()=>rt.holdRead=true');done.click()
     p.wait_for_function("()=>!!rt.releaseRead")
     date=open_edit();date.fill(manual);save.click()
     expect(toast).to_contain_text('你填的內容還在');expect(date).to_have_value(manual)
     p.evaluate("()=>__zl.ACT.ldel('l2')");expect(toast).to_contain_text('先等這筆完成')
     assert p.evaluate('()=>rt.trace.length')==0
     p.evaluate('()=>rt.releaseRead()')
     expect(toast).to_contain_text('已記今天做完');expect(date).to_have_value(manual)
     assert p.evaluate("()=>rt.trace.map(x=>x.patch)")==[{'last_date':'2026-12-06'}]
     save.click();expect(toast).to_contain_text('存好了')
     p.wait_for_function("()=>__zl.LV.life.items.find(x=>x.id==='l2').last_date==='2026-12-04'")
     assert p.evaluate("()=>rt.trace.map(x=>x.patch)")==[{'last_date':'2026-12-06'},{'last_date':manual}]
    elif mode=='edit-done':
     date=open_edit();date.fill(manual);p.evaluate('()=>rt.holdWrite=true');save.click()
     p.wait_for_function("()=>!!rt.releaseWrite")
     p.evaluate("()=>{__zl.ACT.done('l2');__zl.ACT.routdel('l2');__zl.ACT.ldel('l2');__zl.ACT.done('ct-other')}")
     expect(toast).to_contain_text('正在儲存')
     p.wait_for_function("()=>rt.trace.some(x=>x.id==='ct-other')")
     assert p.evaluate("()=>rt.trace.filter(x=>x.id==='l2').length") == 1
     p.wait_for_function("()=>__zl.LV.life.items.find(x=>x.id==='ct-other').last_date==='2026-12-06'")
     expect(date).to_have_value(manual);p.evaluate('()=>rt.releaseWrite()')
     p.wait_for_function("()=>__zl.LV.life.items.find(x=>x.id==='l2').last_date==='2026-12-04'")
     assert p.evaluate("()=>rt.trace.filter(x=>x.id==='l2').length") == 1
     expect(toast).to_contain_text('存好了')
     p.evaluate("()=>__zl.ACT.ldel('l2')")
     expect(toast).to_contain_text('刪掉了')
     p.wait_for_function("()=>!__zl.LV.life.items.some(x=>x.id==='l2')")
     p.evaluate("()=>__zl.ACT.lrestore('l2')")
     p.wait_for_function("()=>__zl.LV.life.items.find(x=>x.id==='l2').last_date==='2026-12-04'")
    else:
     date=open_edit();date.fill(manual);p.evaluate('()=>rt.noCommit=true');save.click()
     read=sheet.locator('[data-act=routEditRead]')
     expect(read).to_be_visible();expect(date).to_have_value(manual)
     read.click();expect(read).to_be_visible()
     assert p.evaluate('()=>rt.trace.length')==1
     p.evaluate('()=>rt.failReads=false')
     read.click();expect(toast).to_contain_text('草稿保留，可手動再存')
     expect(date).to_have_value(manual)
     assert p.evaluate('()=>rt.trace.length')==1
     save.click();expect(toast).to_contain_text('存好了')
     assert p.evaluate('()=>rt.trace.length')==2
    assert not errors,errors
    assert p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1')
    print(f'PASS {width} {theme} {mode}: exact routine operations serialized and editor retained',flush=True)
 browser.close()
srv.shutdown()
