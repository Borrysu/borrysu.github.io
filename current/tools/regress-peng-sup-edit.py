from pathlib import Path
import functools,http.server,os,threading
from playwright.sync_api import sync_playwright,expect
here=Path(__file__).resolve().parent
root=here.parents[0]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{srv.server_port}/'
fixed=True
with sync_playwright() as api:
 b=api.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for w in [390,1440]:
  with b.new_context(viewport={'width':w,'height':900},timezone_id='Asia/Taipei',service_workers='block') as c:
   p=c.new_page();p.set_default_timeout(6000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) and r.request.method=='GET' else r.abort())
   p.goto(base+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl?.LV.life");p.locator('#view [data-act=pengSection][data-id="life:rout"]').click();p.locator('#view [data-act=pengSub][data-id=sup]').click()
   p.evaluate("""()=>{const a=__zl.LV.api,get=a.life.bind(a),put=a.lifeSet.bind(a);window.trace={writes:[],hold:null,needsHold:false,drop:false};
   a.life=async()=>{if(trace.needsHold){trace.needsHold=false;await new Promise(r=>trace.hold=r)}return get()};
   a.lifeSet=async(id,k,patch)=>{trace.writes.push({id,k,patch});if(trace.drop){trace.drop=false;throw Error('mock did not receive edit')}const r=await put(id,k,patch);if(id==='l4'&&Object.hasOwn(patch,'need')&&trace.writes.length===1)trace.needsHold=true;return r}}""")
   v=p.locator('#view'); sh=p.locator('#sheet')
   v.locator('[data-act=bought][data-id=l4]').click()
   p.wait_for_function('()=>!!trace.hold')
   p.evaluate("()=>__zl.ACT.ledit('l4')")
   expect(sh.locator('#le_cat')).to_have_value('保養')
   sh.locator('#le_cat').fill('浴室')
   sh.locator('[data-act=lsave]').click()
   if not fixed:
    p.wait_for_function('()=>trace.writes.length===2')
    assert p.evaluate("()=>trace.writes.every(x=>x.id==='l4')")
    p.evaluate('()=>trace.hold()')
    print(w,'REPRO same stock row accepts a second write before buy mark confirmation',flush=True)
   else:
    expect(sh.locator('#le_cat')).to_have_value('浴室')
    assert p.evaluate('()=>trace.writes.length===1')
    sh.locator('[data-act=ldel]').focus();p.keyboard.down('Enter');p.wait_for_timeout(950);p.keyboard.up('Enter');assert p.evaluate('()=>trace.writes.length===1')
    p.evaluate('()=>trace.hold()')
    expect(v.get_by_role('region',name='備品操作紀錄')).to_contain_text('已記為買好')
    expect(sh.locator('#le_cat')).to_have_value('浴室')
    sh.locator('[data-act=lsave]').click()
    expect(sh).to_be_hidden()
    assert p.evaluate("()=>trace.writes.length===2&&trace.writes[1].id==='l4'&&JSON.stringify(trace.writes[1].patch)===JSON.stringify({cat:'浴室'})")
    p.evaluate("()=>__zl.ACT.ledit('l4')")
    expect(sh.locator('#le_cat')).to_have_value('浴室')
    assert p.evaluate("()=>{const x=__zl.LV.life.items.find(x=>x.id==='l4');return !x.need&&x.last_date!==null}")
    p.evaluate("()=>trace.drop=true")
    sh.locator('#le_note').fill('編輯沒存到應保留')
    sh.locator('[data-act=lsave]').click()
    check=sh.locator('[data-act=supEditRead]');expect(check).to_be_visible()
    expect(sh.locator('#le_note')).to_have_value('編輯沒存到應保留')
    p.evaluate("()=>__zl.ACT.supUndo('l4')")
    assert p.evaluate("()=>trace.writes.length===3")
    check.click();expect(sh.get_by_role('region',name='備品編輯狀態')).to_have_count(0)
    expect(sh.locator('#le_note')).to_have_value('編輯沒存到應保留')
    assert p.evaluate("()=>trace.writes.length===3")
    sh.locator('[data-act=lsave]').click();expect(sh).to_be_hidden()
    assert p.evaluate("()=>trace.writes.length===4&&trace.writes[3].patch.note==='編輯沒存到應保留'")
    p.evaluate("()=>__zl.ACT.ledit('l4')")
    sh.locator('[data-act=ldel]').focus();p.keyboard.down('Enter');p.wait_for_timeout(950);p.keyboard.up('Enter');expect(sh).to_be_hidden()
    expect(v.locator('[data-card=l4]')).to_have_count(0)
    p.evaluate("()=>__zl.ACT.lrestore('l4')")
    p.wait_for_function("()=>!!__zl.LV.life.items.find(x=>x.id==='l4'&&x.status==='active')")
    assert p.evaluate("()=>trace.writes.length===6&&trace.writes[4].patch.status==='dropped'&&trace.writes[5].patch.status==='active'")
    assert not errors,errors
    print(w,'PASS same row waits with draft, then saves only edited category',flush=True)
 b.close()
srv.shutdown()
