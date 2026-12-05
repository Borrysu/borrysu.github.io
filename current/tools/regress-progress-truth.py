from pathlib import Path
import functools,http.server,threading,os,re
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
mock=(root/'js/mock.js').read_text().replace("jobs: [{ id: 'j1',", """jobs: [{id:'qa-review',agent:'大器', title:'未定狀態的海報交辦',status:'external_wait_review',updated_at:new Date().toISOString()},{ id: 'j1',""",1).replace("events: [{ id: 1,","""events: [{id:955,at:new Date().toISOString(),actor:'大器',summary:'等待場地回覆，未完成'},{ id: 1,""",1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1280):
  c=b.new_context(viewport={'width':w,'height':820},is_mobile=w==390,has_touch=w==390,service_workers='block')
  def route(r):
   if not r.request.url.startswith(url) or r.request.method!='GET':return r.abort()
   if '/js/mock.js?' in r.request.url:return r.fulfill(body=mock,content_type='application/javascript')
   return r.continue_()
  c.route('**/*',route)
  p=c.new_page();p.set_default_timeout(7000);p.goto(url+'?mock=1&tip=0')
  p.wait_for_function("window.__zl?.DB?.events.some(e=>e.id==='955')")
  p.get_by_role('button',name=re.compile('現在到哪')).click()
  s=p.locator('#sheet')
  if os.environ.get('BASELINE')=='1':
   expect(s.get_by_role('region',name='追蹤中的工作').get_by_text('未定狀態的海報',exact=False)).to_be_visible()
   expect(s.get_by_role('region',name='最近做完').get_by_text('等待場地回覆',exact=False)).to_have_count(1)
   print(f'BASE {w}: 未知狀態算追蹤中；等待回覆出現在做完',flush=True)
  else:
   expect(s.get_by_role('region',name='狀態待核對').get_by_text('未定狀態的海報',exact=False)).to_be_visible()
   expect(s.get_by_role('region',name='最近有紀錄').get_by_text('等待場地回覆',exact=False)).to_be_visible()
   s.get_by_role('region',name='狀態待核對').get_by_text('未定狀態的海報',exact=False).click()
   expect(s.get_by_text('狀態待確認，來源沒有可辨認的進度',exact=True)).to_be_visible()
   p.locator('#sClose').click()
   if not s.get_by_role('region',name='追蹤中的工作').is_visible():p.get_by_role('button',name=re.compile('現在到哪')).click()
   expect(s.get_by_role('region',name='追蹤中的工作').get_by_text('等 Mac 開機',exact=False).first).to_be_visible()
   s.get_by_role('region',name='最近有紀錄').get_by_text('等待場地回覆',exact=False).click()
   expect(s.get_by_text('工作紀錄',exact=True).first).to_be_visible()
   expect(s.get_by_text('已完成・工作紀錄',exact=True)).to_have_count(0)
   print(f'PASS {w}: 未知分層、保留已知狀態、關閉回入口、等待回覆不叫完成、原卡可查',flush=True)
  c.close()
 b.close()
