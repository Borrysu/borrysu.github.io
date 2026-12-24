from pathlib import Path
import functools,http.server,threading,os,re
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
mock=(root/'js/mock.js').read_text().replace("base({ id: 'work-doing',", """base({id:'qa-project-a',status:'doing',title:'同名品牌案',progress_note:'A：訪談',progress_steps:[{name:'約訪談對象',status:'current',note:'〔負責：小藍〕'}],deadline:new Date(Date.now()+5*864e5).toISOString()}),
base({id:'qa-project-b',status:'doing',title:'同名品牌案',progress_note:'B：對字幕',progress_steps:[{name:'校對一版字幕',status:'current',note:'〔負責：小綠〕'}],deadline:new Date(Date.now()+8*864e5).toISOString()}),
base({id:'qa-project-only',status:'doing',title:'單一片尾字卡案',progress_note:'核最後一輪字卡',deadline:new Date(Date.now()+3*864e5).toISOString()}),
base({ id: 'work-doing',""",1).replace("jobs: [{ id: 'j1',", """jobs: [{id:'qa-amb',agent:'大器',project:'同名品牌案',title:'逐字稿需核對',status:'running',updated_at:new Date().toISOString()},
{id:'qa-unique',agent:'大器',project:'單一片尾字卡案',title:'跑片尾校對',status:'running',updated_at:new Date().toISOString()},
{id:'qa-partial',agent:'大器',project:'片尾字卡',title:'研究別的片尾',status:'running',updated_at:new Date().toISOString()},
{ id: 'j1',""",1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1280):
  c=b.new_context(viewport={'width':w,'height':838},is_mobile=w==390,has_touch=w==390,service_workers='block')
  def route(r):
   if not r.request.url.startswith(url) or r.request.method!='GET':return r.abort()
   if '/js/mock.js?' in r.request.url:return r.fulfill(body=mock,content_type='application/javascript')
   return r.continue_()
  c.route('**/*',route)
  p=c.new_page();p.set_default_timeout(5000);p.goto(url+'?mock=1&tip=0')
  p.wait_for_function("window.__zl?.DB?.proj.some(e=>e.id==='qa-project-b')")
  p.get_by_role('button',name=re.compile('現在到哪')).click()
  s=p.locator('#sheet')
  for job,owner in [('qa-amb',''),('qa-partial',''),('qa-unique','qa-project-only')]:
   s.locator(f'[data-id="hjob:{job}"]').click()
   if os.environ.get('BASELINE') and job=='qa-amb':
    expect(s.locator('[data-id="proj:qa-project-a"]')).to_have_count(1)
    print(f'BASE {w}: two same-named projects, the first project is silently chosen',flush=True)
   elif not os.environ.get('BASELINE'):
    if owner:expect(s.locator(f'[data-id="proj:{owner}"]')).to_have_count(1)
    else:
     expect(s.get_by_text('原案待核對',exact=True).first).to_be_visible()
     expect(s.locator('[data-id^="proj:qa-project-"]')).to_have_count(0)
   p.locator('#sClose').click()
   if not s.get_by_role('region',name='追蹤中的工作').is_visible():p.get_by_role('button',name=re.compile('現在到哪')).click()
  if not os.environ.get('BASELINE'):
   print(f'PASS {w}: unique exact project links; duplicate and partial matches do not guess')
   s.locator('#sClose').click()
   p.locator('#tabs [data-id=proj]').click()
   pairs=[('qa-project-a','約訪談對象','還有 5 天'),('qa-project-b','校對一版字幕','還有 8 天')]
   for jid,next_step,deadline in pairs:
    tile=p.locator(f'#view [data-card="{jid}"]').first
    expect(tile).to_contain_text(deadline)
    tile.get_by_role('button',name='同名品牌案').first.click()
    p.wait_for_function("id=>window.__zl?.S?.page==='proj:'+id",arg=jid)
    expect(p.locator('#page').get_by_text(next_step,exact=False).first).to_be_visible()
    p.locator('#pBack').click()
    expect(tile).to_be_visible()
   print(f'PASS {w}: same title cards retain their own deadline, next step and return route')
  c.close()
 b.close()
