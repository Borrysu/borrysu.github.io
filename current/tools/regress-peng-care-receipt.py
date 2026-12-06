#!/usr/bin/env python3
from pathlib import Path
import functools,http.server,os,threading
from playwright.sync_api import sync_playwright,expect
from shell_fixture import fixture_shell
root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'window.__fixtureCareRead=()=>readLife();')
shell=fixture_shell(root,code)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as api:
 b=api.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width,theme in [(390,'dark'),(1440,'light')]:
  for k in ('rout','sup'):
   with b.new_context(viewport={'width':width,'height':900},color_scheme=theme,timezone_id='Asia/Taipei',service_workers='block') as c:
    def route(r):
     if not r.request.url.startswith(base) or r.request.method!='GET': return r.abort()
     if r.request.is_navigation_request():return r.fulfill(body=shell,content_type='text/html; charset=utf-8')
     if '/js/app.js?' in r.request.url:return r.fulfill(body=code,content_type='application/javascript')
     return r.continue_()
    c.route('**/*',route)
    p=c.new_page();p.set_default_timeout(7000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(base+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl?.LV.life")
    p.locator('#view [data-act=pengSection][data-id="life:rout"]').click()
    if k=='sup':p.locator('#view [data-act=pengSub][data-id=sup]').click()
    p.evaluate("""async k=>{const {LV,paint}=__zl,a=LV.api,put=a.lifeSet.bind(a),get=a.life.bind(a);window.t={writes:0,save:'lost',read:'',resume:null,id:null,fix:null};
     await put(null,k,{name:'核對同名項',...(k==='sup'?{cat:'工作室'}:{cycle_days:90})});
     LV.life=await get();LV.sig='';paint('keep');
     a.life=async()=>{const mode=t.read;t.read='';if(mode==='fail')throw Error('read missing');
       const d=await get();if(mode==='hold')await new Promise(r=>t.resume=r);return d};
     a.lifeSet=async(id,kind,p)=>{t.writes++;const mode=t.save;t.save='good';
      if(mode==='none')throw Error('not sent');
      if(mode==='reject')return {ok:false};
      const patch=mode==='mismatch'?{...p,...(kind==='sup'?{cat:'不同分類'}:{cycle_days:98})}:p;
      const d=await put(id,kind,patch);
      t.id=d.id;
      if(mode==='lost')throw Error('saved, lost receipt');
      if(mode==='mismatch')t.fix=()=>put(d.id,kind,p);
      return d
     };
    }""",k)
    v=p.locator('#view');form=v.locator('#pengCareForm')
    label='浴室' if k=='sup' else '14'
    add=v.locator('#careAdd')
    submit=form.locator('button[type=submit]')
    check=form.locator('[data-act=careRead]')
    possible=form.locator('[data-act=careCandidate]')
    finish=form.locator('[data-act=careFinish]')
    retry=form.locator('[data-act=careBeginAgain]')
    count=lambda: p.evaluate('()=>t.writes')
    add.click();form.locator('#careName').fill('核對同名項');form.locator('#careExtra').fill(label);submit.click()
    expect(check).to_be_visible();assert count()==1
    p.evaluate("()=>t.read='fail'");check.click()
    expect(form.locator('#careError')).to_contain_text('清單現在讀不到')
    expect(possible).to_have_count(0);assert count()==1
    p.evaluate("()=>t.read='hold'");check.click();p.wait_for_function('()=>!!t.resume')
    p.evaluate("()=>__fixtureCareRead()");p.evaluate("()=>t.resume()")
    expect(form.locator('#careError')).to_contain_text('沒讀到最新清單');expect(possible).to_have_count(0)
    check.click();expect(possible).to_have_count(2)
    expect(form.get_by_text('送出前已有',exact=False)).to_be_visible()
    exact=possible.filter(has_text='可能相符，尚不能確認是本次')
    expect(exact).to_contain_text(label)
    exact.click();expect(p.locator('#sheet')).to_contain_text('核對同名項')
    if k=='sup':expect(p.locator('#sheet #le_cat')).to_have_value('浴室')
    else:expect(p.locator('#sheet #rCyc')).to_have_value('14')
    p.locator('#sClose').click()
    form.locator('[data-act=careDismiss]').click()
    expect(add).to_have_text('繼續核對'+('備品' if k=='sup' else '例行'));add.click()
    expect(form.locator('#careName')).to_have_value('核對同名項');expect(form.locator('#careExtra')).to_have_value(label)
    finish.click();expect(form).to_have_count(0);assert count()==1
    p.evaluate("()=>t.save='mismatch'")
    add.click();form.locator('#careName').fill('已知編號');form.locator('#careExtra').fill(label)
    submit.click();expect(check).to_be_visible();expect(form.locator('#careError')).to_contain_text('不同' if k=='sup' else '不一致')
    p.evaluate('()=>t.fix()');check.click();expect(form).to_have_count(0)
    expect(v.locator('[data-act=careSaved]')).to_be_visible();assert count()==2
    p.evaluate("()=>t.save='none'");add.click();form.locator('#careName').fill('沒存到的單筆');submit.click()
    expect(check).to_be_visible();check.click();expect(retry).to_be_visible();retry.click()
    expect(form.locator('#careName')).to_have_value('沒存到的單筆');assert count()==3
    p.evaluate("()=>t.save='reject'");submit.click()
    expect(form.locator('#careError')).to_contain_text('沒有存上');expect(check).to_have_count(0)
    expect(form.locator('#careName')).to_have_value('沒存到的單筆');assert count()==4
    assert p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1') and not errors,errors
    print(width,theme,k,'PASS original fields kept; stale reads and lookup never resubmit; same-name originals split; known mismatched fields not accepted',flush=True)
 b.close()
srv.shutdown()
