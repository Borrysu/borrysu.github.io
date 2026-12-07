from pathlib import Path
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright,expect
import functools,http.server,os,threading
root=Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
fixtures=[
 ['due-earlier','年末清潔','2026-11-05',30],
 ['due-later','清理水瓶','2026-12-05',1],
 ['due-now','整理書桌','2026-12-02',5],
 ['due-tomorrow','換浴巾','2026-12-01',7],
 ['due-missing','陽台檢查',None,7],
 ['due-invalid','冰箱檢查','2026-11-31',7]
]
def setup(p):
 p.clock.set_fixed_time(datetime(2026,12,6,16,5,tzinfo=timezone.utc)) # Taipei 12/07 00:05
 p.goto(url+'?mock=1&tip=0')
 p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl.LV.life")
 p.evaluate("""args=>{
  const {LV,paint}=__zl,a=LV.api;
  const rows=args.map(([id,name,last_date,cycle_days])=>({id,kind:'rout',name,last_date,cycle_days,status:'active'}));
  const data={...LV.life,items:[...LV.life.items.filter(x=>x.kind!=='rout'),...rows]};a.life=async()=>data;LV.life=data;LV.sig='';paint('keep');
  a.lifeSet=()=>{window.wrongWrites++;throw Error('unexpected write')};window.wrongWrites=0;
 }""",fixtures)
 return p.locator('#view')
if __name__=='__main__':
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
  for w,z in [(390,'Asia/Taipei'),(1440,'America/Los_Angeles')]:
   with b.new_context(viewport={'width':w,'height':850},timezone_id=z,service_workers='block') as c:
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
    p=c.new_page();v=setup(p);card=v.get_by_role('region',name='該做的例行')
    expected=['2026-12-05','2026-12-06','2026-12-07']
    expect(card.locator('time')).to_have_count(3)
    assert card.locator('time').evaluate_all('(xs)=>xs.map(x=>x.dateTime)')==expected
    expect(card.locator('.peng-queue li').first).to_contain_text('年末清潔')
    expect(card.locator('.peng-queue li').first).to_contain_text('逾期 2 天')
    expect(card.locator('.peng-queue li').last).to_contain_text('今天到期')
    card.get_by_role('button',name='看全部到期（3）').click()
    pane=v.locator('#peng-care-list')
    expect(pane.locator('time')).to_have_count(3)
    expect(pane.locator('.bar')).to_have_count(0)
    assert pane.locator('time').evaluate_all('(xs)=>xs.map(x=>x.dateTime)')==expected
    pane.get_by_role('button',name='例行資料：年末清潔').click()
    expect(p.locator('#sheet time')).to_have_attribute('datetime','2026-12-05')
    expect(p.locator('#sheet input#rDate')).to_have_value('2026-11-05')
    p.locator('#sClose').click()
    v.locator('[data-act=careView][data-id=all]').click()
    expect(v.locator('[data-card=due-tomorrow] time')).to_have_attribute('datetime','2026-12-08')
    expect(v.locator('[data-card=due-tomorrow] .peng-rout-status')).to_have_text('明天到期')
    v.locator('[data-act=careView][data-id=missing]').click()
    expect(v.locator('#peng-care-list').get_by_role('button',name='例行資料：陽台檢查')).to_be_visible()
    expect(v.locator('#peng-care-list').get_by_role('button',name='例行資料：冰箱檢查')).to_be_visible()
    expect(v.locator('#peng-care-list time')).to_have_count(0)
    assert p.evaluate('wrongWrites===0&&document.documentElement.scrollWidth<=innerWidth+1')
    print(f'PASS {w}: calendar date ordering, Today and exact original date, future and unknown separate, no writes',flush=True)
  b.close()
 srv.shutdown()
