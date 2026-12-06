"""Exercise the existing Current task → merge picker via the local mock only."""
import functools
import http.server
import os
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
fixture=(root/'tools/merge-cap-fixture.js').read_text()
original=(root/'js/mock.js').read_text()
mark="if (!flags.has('empty')) rows = rows.concat(workRows());"
assert original.count(mark)==1
mock=original.replace(mark,mark+'\n'+fixture+"""
  const fixturePersisted=sessionStorage.getItem('merge-fixture-steps');
  const fixtureCase=sessionStorage.getItem('merge-fixture-case');
  const fixtureTarget=rows.find(r=>r.id==='work-doing');
  if(fixturePersisted)fixtureTarget.progress_steps=JSON.parse(fixturePersisted);
  else if(['retry-reopen','same-name'].includes(fixtureCase))fixtureTarget.progress_steps=mergeDemoSteps(28);
  if(fixtureCase==='same-name')rows.find(r=>r.id==='todo-4').title=rows.find(r=>r.id==='todo-1').title;
"""+'\n')
baseline=os.getenv('MERGE_BASE')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
title='整理片尾字幕（示意任務）'
open_mock=r"""(mode)=>{
 const z=window.__zl,api=z.LV.api, get=api.get.bind(api), act=api.act.bind(api);
 window.mergeCalls=[];window.mergeGet=get;window.mergeAct=act;let lostRead=false;
 api.get=async id=>{
   if(id==='work-doing'&&lostRead){lostRead=false;throw Error('合成讀回逾時');}
   const x=await get(id);
   if(mode==='late-full'&&id==='work-doing')x.progressSteps.push({name:'另一個人先加入',status:'pending'});
   return x;
 };
 api.act=async (id,cmd,o={})=>{
   mergeCalls.push({id,cmd,o:structuredClone(o)});
   if(cmd==='steps'){
     if(['timeout-committed','retry-reopen','retry-full'].includes(mode)&&!sessionStorage.getItem('merge-fixture-steps')){
       await act(id,cmd,o);sessionStorage.setItem('merge-fixture-steps',JSON.stringify(o.steps));
       lostRead=mode!=='timeout-committed';throw Error('合成寫入成功但回覆逾時');
     }
     if(mode==='write-fail')throw Error('合成儲存故障');
     if(mode==='unconfirmed')return get(id);
     if(mode==='fallback'){await act(id,cmd,o);return null;}
   }
   if(mode==='restore-fail'&&cmd==='restore')throw Error('合成復原故障');
   return act(id,cmd,o);
 };
 z.ACT.sheet('cview:todo:todo-1');
}"""
def case(browser,w,mode):
  with browser.new_context(viewport={'width':w,'height':880},is_mobile=w<700,has_touch=w<700,service_workers='block') as c:
    p=c.new_page();p.set_default_timeout(9000)
    errors=[];writes=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    def only_mock(r):
      req=r.request
      if req.method!='GET':writes.append(req.method);return r.abort()
      if not req.url.startswith(url):return r.abort()
      if '/js/mock.js?' in req.url:return r.fulfill(body=mock,content_type='application/javascript')
      if baseline and '/js/app.js?' in req.url:return r.fulfill(path=baseline,content_type='application/javascript')
      return r.continue_()
    c.route('**/*',only_mock)
    p.add_init_script(f"sessionStorage.setItem('merge-fixture-case', {mode!r})")
    p.goto(url+'?mock=1&tip=0')
    p.wait_for_function("window.__zl?.S?.st==='ok'")
    p.evaluate("window.__zl.ACT.tab('proj')")
    p.wait_for_function("window.__zl?.DB?.todo?.some(x=>x.id==='todo-1') && window.__zl?.DB?.proj?.some(x=>x.id==='work-need')")
    p.evaluate(open_mock,mode)
    sheet=p.locator('#sheet')
    expect(sheet).to_contain_text('整理片尾字幕')
    sheet.get_by_role('button',name='併到案子',exact=True).click()
    expect(sheet).to_contain_text('併到哪個案子')
    toast=p.locator('#toastMsg')
    if baseline and mode=='full':
      sheet.get_by_role('button',name='片尾案・已滿 30 步',exact=False).click()
      expect(toast).to_contain_text('當最後一步')
      calls=p.evaluate('mergeCalls')
      assert [x['cmd'] for x in calls]==['steps','deleted']
      assert len(calls[0]['o']['steps'])==30 and calls[0]['o']['steps'][-1]['name']!=title
      assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='dropped'
      print('BASE reproduced: false success and original task dropped',flush=True)
      return
    if mode in ('timeout-committed','retry-reopen','retry-full','same-name'):
      button=lambda:sheet.get_by_role('button',name='分鏡案・還可加 1 步',exact=False)
      button().click()
      if mode in ('retry-reopen','retry-full'):
        expect(toast).to_contain_text('原任務保留')
        assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='new'
        p.reload()
        p.wait_for_function("window.__zl?.S?.st==='ok'")
        p.evaluate("window.__zl.ACT.tab('proj')")
        p.wait_for_function("window.__zl?.DB?.todo?.some(x=>x.id==='todo-1') && window.__zl?.DB?.proj?.some(x=>x.id==='work-doing')")
        p.evaluate(open_mock,mode)
        sheet.get_by_role('button',name='併到案子',exact=True).click()
        if not baseline:expect(button()).to_contain_text('確認前一次併入')
        button().click()
      expect(toast).to_contain_text('最後一步')
      p.wait_for_function("__zl.S.page==='proj:work-doing'")
      data=p.evaluate("async()=> (await mergeGet('work-doing')).progressSteps")
      if baseline:
        assert len(data)==30 and sum(x['name']==title for x in data)==2
        print('BASE reproduced double append after timeout and reopening',flush=True)
        return
      assert len(data)==(29 if mode in ('retry-reopen','same-name') else 30)
      assert sum(x['name']==title for x in data)==1
      assert [x['cmd'] for x in p.evaluate('mergeCalls')]==(['deleted'] if mode in ('retry-reopen','retry-full') else ['steps','deleted'])
      if mode=='same-name':
        p.evaluate("__zl.ACT.sheet('cview:todo:todo-4')")
        sheet.get_by_role('button',name='併到案子',exact=True).click()
        button().click()
        p.wait_for_function("mergeCalls.some(x=>x.id==='todo-4'&&x.cmd==='deleted')")
        assert p.evaluate("async()=> (await mergeGet('work-doing')).progressSteps.filter(x=>x.name==='整理片尾字幕（示意任務）').length")==2
      assert not errors and not writes,(errors,writes)
      print('PASS',w,mode,flush=True)
      return
    full=sheet.locator('.rowi').filter(has_text='片尾案・已滿 30 步')
    expect(full).to_contain_text('無法再加')
    expect(full.get_by_role('button')).to_have_count(0)
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert not p.evaluate('mergeCalls')
    if mode=='full':
      p.evaluate("__zl.ACT.jmergeto('todo-1|work-need')")
      expect(toast).to_contain_text('原任務保留')
      assert not p.evaluate('mergeCalls')
      expect(sheet).to_contain_text('整理片尾字幕')
    else:
      sheet.get_by_role('button',name='分鏡案・還可加 1 步',exact=False).click()
      if mode in ('late-full','write-fail','unconfirmed'):
        expect(toast).to_contain_text('原任務保留')
        assert [x['cmd'] for x in p.evaluate('mergeCalls')]==([] if mode=='late-full' else ['steps'])
        assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='new'
      else:
        expect(toast).to_contain_text('的最後一步')
        p.wait_for_function("__zl.S.page==='proj:work-doing'")
        snap=p.evaluate("async()=> (await mergeGet('work-doing')).progressSteps")
        assert len(snap)==30 and snap[-1]['name']==title and snap[-1]['status']=='pending'
        assert snap[0]['result']=='原步驟成果' and snap[0]['result_link']=='https://example.com/result' and snap[0]['rel']=='todo-2'
        assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='dropped'
        if mode=='undo-conflict':
          p.evaluate("""async()=>{const c=await mergeGet('work-doing');c.progressSteps[0].note='剛才有人補上備註';await mergeAct(c.id,'steps',{steps:c.progressSteps})}""")
        p.locator('#toastUndo').click()
        expect(toast).to_contain_text({'undo-conflict':'先不覆蓋','restore-fail':'未移除案子步驟'}.get(mode,'原任務回來了'))
        if mode in ('undo-conflict','restore-fail'):
          assert p.evaluate("async()=> (await mergeGet('work-doing')).progressSteps.length")==30
          assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='dropped'
        else:
          assert p.evaluate("async()=> (await mergeGet('work-doing')).progressSteps.length")==29
          assert p.evaluate("async()=> (await mergeGet('todo-1')).status")=='new'
    assert not errors and not writes,(errors,writes)
    print('PASS',w,mode,flush=True)
with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('PW_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
  if baseline:case(b,390,os.getenv('MERGE_BASE_CASE','full'))
  else:
    for w in (390,1440):
      for mode in ('full','success','late-full','write-fail','unconfirmed','fallback','undo-conflict','restore-fail','timeout-committed','retry-reopen','retry-full','same-name'):
        case(b,w,mode)
server.shutdown()
