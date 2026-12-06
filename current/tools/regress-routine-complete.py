from pathlib import Path
import functools, http.server, threading, datetime, os
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'''
window.__routineTest=()=>{
 const api=__zl.LV.api, old=api.life.bind(api), st=window.__trace={calls:[],sent:0,mode:''};
 const fx=[
  {id:'home',kind:'rout',name:'洗濾網',cat:'住家',cycle_days:30,last_date:'2026-10-19'},
  {id:'studio',kind:'rout',name:'洗濾網',cat:'工作室',cycle_days:28,last_date:'2026-10-20'},
  {id:'unknown',kind:'rout',name:'澆新盆栽',cat:'陽台',cycle_days:3,last_date:null}
 ].map(x=>({...x,status:'active'}));
 st.fx=fx;
 api.life=async()=>{
  if(st.mode==='read-fail')throw Error('清單暫時讀不到');
  const d=await old();
  return {...d,items:[...d.items,...fx.map(x=>({...x}))]}
 };
 api.lifeSet=async(id,kind,p)=>{
  st.calls.push([id,kind,p]);
  if(st.mode==='reject')return {ok:false};
  if(st.mode==='no-apply'){st.mode='';throw Error('no receipt or commit')}
  const x=fx.find(x=>x.id===id);if(!x)throw Error('unexpected ID');
  await new Promise(r=>setTimeout(r,260));
  Object.assign(x,p);
  if(st.mode==='lose-read')st.mode='read-fail';
  if(st.mode==='response-lost'){st.mode='';throw Error('no reply')}
  return {...x}
 };
 api.say=async()=>{st.sent++;return {ok:true}};
 __zl.LV.life={...__zl.LV.life,items:[...__zl.LV.life.items,...fx.map(x=>({...x}))]};
 __zl.LV.sig='';__zl.ACT.pengSub('rout');__zl.paint('keep')
};''')
from shell_fixture import fixture_shell
PATCHED_APP=code
PATCHED_SHELL=fixture_shell(root,PATCHED_APP)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=s.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{s.server_port}'
with sync_playwright() as api:
 b=api.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,tz in [(390,'Asia/Taipei'),(1440,'America/Los_Angeles')]:
  for mode in ['normal','reject','lost','read-once','older-undo','blank-undo','no-apply']:
   with b.new_context(viewport={'width':width,'height':910},service_workers='block',timezone_id=tz) as c:
    errors=[];bad=[]
    def route(r):
     if r.request.method!='GET':bad.append(r.request.url);return r.abort()
     if not r.request.url.startswith(base+'/'):return r.abort()
     if r.request.is_navigation_request():
      return r.fulfill(body=PATCHED_SHELL,content_type='text/html; charset=utf-8')
     if 'app.js?' in r.request.url:return r.fulfill(body=PATCHED_APP,content_type='text/javascript')
     return r.continue_()
    c.route('**/*',route);p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(5500)
    p.clock.set_fixed_time(datetime.datetime(2026,12,6,16,5,tzinfo=datetime.timezone.utc))
    p.goto(base+'/?mock=1&tip=0');p.wait_for_function("window.__zl?.S.st==='ok'")
    p.get_by_role('button',name='生活',exact=False).last.click()
    p.wait_for_function("window.__zl?.LV?.life")
    p.evaluate('__routineTest()');v=p.locator('#view')
    filters=v.get_by_role('group',name='按例行狀態篩選')
    filters.get_by_role('button',name='待補資料' if mode=='blank-undo' else '到期').click()
    selected='unknown' if mode=='blank-undo' else 'home'
    room=v.locator(f'[data-card={selected}]')
    action=room.get_by_role('button',name='記為今天做完',exact=False)
    recent=v.get_by_role('region',name='例行完成紀錄')
    undo=recent.get_by_role('button',name='復原完成',exact=False)
    check=recent.get_by_role('button',name='查結果',exact=False)
    if mode=='reject':
     p.evaluate("__trace.mode='reject'");action.click()
     expect(p.locator('#toast')).to_contain_text('沒存上')
     expect(action).to_be_visible();expect(recent).to_have_count(0)
     assert p.evaluate('__trace.calls.length')==1
    elif mode=='no-apply':
     p.evaluate("__trace.mode='no-apply'");action.click()
     expect(check).to_be_visible();expect(room).to_be_visible()
     check.click();expect(p.locator('#toast')).to_contain_text('清單仍是原日期')
     expect(action).to_be_enabled();assert p.evaluate('__trace.calls.length')==1
    else:
     if mode=='lost':p.evaluate("__trace.mode='response-lost'")
     if mode=='read-once':p.evaluate("__trace.mode='lose-read'")
     if mode=='normal':
      p.evaluate("__zl.ACT.done('home'); __zl.ACT.done('home')")
     else:action.click()
     if mode=='read-once':
      expect(check).to_be_visible();expect(room).to_be_visible()
      check.click();expect(check).to_be_visible();assert p.evaluate('__trace.calls.length')==1
      p.evaluate("__trace.mode=''");check.click()
     expect(undo).to_be_visible();expect(room).to_have_count(0)
     assert p.evaluate('__trace.calls')==[[selected,'rout',{'last_date':'2026-12-07'}]]
     if mode=='older-undo':
      p.evaluate("__trace.fx.find(r=>r.id==='home').last_date='2026-11-06'")
      undo.click();expect(p.locator('#toast')).to_contain_text('原卡已有新日期')
      assert p.evaluate('__trace.calls.length')==1
     else:
      if mode=='normal':expect(v.locator('[data-card=studio]').get_by_role('button',name='記為今天做完',exact=False)).to_be_visible()
      undo.click();expect(action).to_be_visible()
      assert p.evaluate('__trace.calls[1]')==[selected,'rout',{'last_date':None if mode=='blank-undo' else '2026-10-19'}]
      if mode=='blank-undo':expect(room).to_contain_text('未記上次完成日期')
    assert not errors and not bad and p.evaluate('__trace.sent')==0,(errors,bad,p.evaluate('__trace'))
    print(f'{width} {tz} {mode} pass',flush=True)
 b.close()
