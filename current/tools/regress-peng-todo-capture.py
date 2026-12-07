from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import functools,http.server,os,threading
root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
def make(p):
 p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl.LV.life")
 v=p.locator('#view');v.locator('[data-act=lifeCapture]').click()
 p.evaluate("""()=>{const a=__zl.LV.api,put=a.lifeSet.bind(a);window.captures=[];window.mode='lost';let seen='';
  const get=a.life.bind(a);
  a.life=async(...args)=>{if(window.breakRead){window.breakRead=false;throw Error('planned read failure')}return get(...args)};
  a.lifeSet=async(id,k,patch)=>{if(id||!['todo','rout'].includes(k))return put(id,k,patch);
   captures.push(patch.name);const scenario=mode;mode='normal';
   if(scenario==='none')throw Error('no response before write');
   if(scenario==='reject')throw Object.assign(Error('rejected'),{status:422});
   const row=await put(id,k,patch);window.lastID=row.id;
   if(scenario==='lost')throw Error('simulated missing reply after backend saved');
   if(scenario==='partial')return {id:row.id};
   return row
  };
 }""")
 return v
if __name__=='__main__':
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
  for w in (390,1440):
   with b.new_context(viewport={'width':w,'height':850},service_workers='block',timezone_id='Asia/Taipei') as ctx:
    ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
    p=ctx.new_page();v=make(p);x=v.locator('#ltIn');add=v.get_by_role('button',name='加進去',exact=True)
    box=v.get_by_role('region',name='查待辦儲存結果')
    x.fill('同名捕捉測試');add.click()
    expect(box).to_be_visible();expect(add).to_be_disabled();expect(x).to_have_value('同名捕捉測試')
    x.press('Enter');assert p.evaluate('captures.length')==1
    check=box.get_by_role('button',name='查待辦，不重送')
    x.fill('另一筆還沒送');check.click()
    expect(box.get_by_text('可能相符，還不能認定是這次新增')).to_be_visible()
    candidate=box.locator('[data-act=ltCaptureOpen]');candidate.click()
    p.wait_for_function("()=>__zl.S.sheet==='ltodo:'+lastID")
    p.locator('#sClose').click()
    box.get_by_role('button',name='結束核對，不重送').click();expect(x).to_have_value('另一筆還沒送')
    assert p.evaluate('captures.length')==1
    p.evaluate("mode='none'");x.fill('只有手動另存');add.click()
    check.click();alt=box.get_by_role('button',name='我確認要另存一筆');expect(alt).to_be_visible()
    assert p.evaluate('captures.length')==2
    alt.click();receipt=v.get_by_role('region',name='剛新增的待辦');expect(receipt).to_be_visible();expect(x).to_have_value('')
    receipt.get_by_role('button').click();p.wait_for_function("()=>__zl.S.sheet==='ltodo:'+lastID")
    p.locator('#sClose').click()
    p.evaluate("mode='partial'");x.fill('已有 ID 但資料還沒確認');add.click()
    check.click();expect(receipt.get_by_role('button')).to_contain_text('已有 ID 但資料還沒確認')
    expect(receipt.get_by_role('button')).to_have_attribute('data-id',p.evaluate('lastID'))
    assert p.evaluate('captures.length')==4
    p.evaluate("mode='lost'");x.fill('同名捕捉測試');add.click()
    expect(box).to_be_visible()
    p.evaluate('breakRead=true');check.click()
    expect(box.get_by_role('status')).to_contain_text('清單沒有讀回')
    expect(box.get_by_role('button',name='我確認要另存一筆')).to_have_count(0)
    check.click();expect(box.get_by_text('送出前就已存在')).to_be_visible()
    expect(box.get_by_text('可能相符，還不能認定是這次新增')).to_be_visible()
    assert box.locator('[data-act=ltCaptureOpen]').evaluate_all("(nodes)=>new Set(nodes.map(n=>n.dataset.id)).size") == 2
    box.get_by_role('button',name='結束核對，不重送').click()
    p.evaluate("mode='reject'");x.fill('明確拒絕保留原稿');add.click()
    expect(p.locator('#toastMsg')).to_contain_text('沒存上，原稿留著')
    expect(x).to_have_value('明確拒絕保留原稿');expect(box).to_have_count(0)
    assert p.evaluate('captures.length')==6
    print(f'PASS {w}: matched old/new IDs separately; read failure cannot retry; explicit rejection retains draft',flush=True)
  b.close()
 srv.shutdown()
