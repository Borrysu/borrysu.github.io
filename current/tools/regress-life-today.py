from pathlib import Path
import functools,http.server,threading,os,json,datetime
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{server.server_port}/'
now=datetime.datetime(2026,12,5,17,10,tzinfo=datetime.timezone.utc) # 12/6 in Taiwan, 12/5 in California
at=(now-datetime.timedelta(minutes=1)).isoformat()
fixtures=[('qa-today','帶道具確認','2026/12/6（日） 10:00～11:00'),('qa-future','下週領片','2026/12/8（二） 14:00～15:00'),('qa-past','上次未完成','2026/12/5（六） 10:00～11:00'),('qa-none','整理收納箱',None),('qa-proposed','先比時段',None),('qa-invalid','日期未核','2026/2/31（二） 15:00～16:00')]
mock=(ROOT/'js/mock.js').read_text()
life=[dict(id=i,kind='todo',name=n,status='active',created_at=at) for i,n,_ in fixtures]
messages=[]
for n,(i,title,date) in enumerate(fixtures):
 if not date and i!='qa-proposed':continue
 ref=f'{n+1:08d}-aaaa-4aaa-aaaa-aaaaaaaaaaaa'
 head='【時段單：'+ref+'】\n'
 def msg(k,body):
  return dict(id=3000+len(messages),ctx='lt:'+i,bot='peng',kind=k,author='示範',body=head+body,created_at=at)
 messages.append(msg('user','【逐流時段：確認】\n就這個時段：'+date if date else '【逐流時段：安排】\n【請朋朋安排】'))
 if not date: messages.append(msg('bot','時段：2026/12/6 10:00～11:00'))
mock=mock.replace('  msgs.push({ id: 90', '  msgs.push(...'+json.dumps(messages,ensure_ascii=False)+');\n  msgs.push({ id: 90',1)
mock=mock.replace("    { id: 'l15', kind: 'todo'", '    ...'+json.dumps(life,ensure_ascii=False)+",\n    { id: 'l15', kind: 'todo'",1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in [390,1440]:
  offline='OFFLINE' in os.environ
  c=b.new_context(viewport={'width':w,'height':850},timezone_id='America/Los_Angeles',is_mobile=w==390,has_touch=w==390,service_workers='block')
  def intercept(r):
   if not r.request.url.startswith(URL) or r.request.method!='GET':return r.abort()
   if '/js/mock.js?' in r.request.url:return r.fulfill(body=mock,content_type='application/javascript')
   return r.continue_()
  c.route('**/*',intercept)
  p=c.new_page(); errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.clock.set_fixed_time(now)
  p.goto(URL+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click()
  if os.environ.get('BASELINE'):
   a=p.get_by_role('article',name='還沒做的事');expect(a).to_contain_text('8 項')
   print(f'BASE {w}: today mixed 8 items including undated or future',flush=True);c.close();continue
  expect(p.locator('#lifeTodayCount')).to_have_text('已選今天時段 1 項')
  expect(p.locator('#view [data-id="ltodo:qa-today"]')).to_contain_text('已選，預約未核實')
  expect(p.get_by_role('region',name='之後已選時段')).to_contain_text('下週領片')
  expect(p.get_by_role('region',name='先前已選時段')).to_contain_text('上次未完成')
  toggle=p.locator('#lifeUndatedToggle')
  expect(toggle).to_have_attribute('aria-expanded','false')
  expect(p.locator('#view [data-id="ltodo:qa-none"]')).to_have_count(0)
  toggle.click()
  expect(toggle).to_have_attribute('aria-expanded','true')
  expect(p.locator('#lifeTodayCount')).to_have_text('已選今天時段 1 項')
  for key in ('qa-none','qa-proposed','qa-invalid'):
   expect(p.locator(f'#lifeUndatedRows [data-id="ltodo:{key}"]')).to_be_visible()
  p.locator('#lifeUndatedRows [data-id="ltodo:qa-none"]').click()
  expect(p.locator('#sheet')).to_contain_text('整理收納箱')
  p.locator('#sClose').click();expect(toggle).to_have_attribute('aria-expanded','true')
  p.evaluate("()=>{__zl.S.st='offline';__zl.paint('keep')}")
  expect(p.locator('#view')).to_contain_text('離線，以下是上次可核對的資料')
  expect(p.locator('#lifeTodayCount')).to_have_text('已選今天時段 1 項')
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),'no horizontal scroll'
  assert not errs,errs
  print(f'PASS {w}: Taipei today count, future/past separate, no date collapsed, original card, offline snapshot',flush=True)
  c.close()
 b.close()
