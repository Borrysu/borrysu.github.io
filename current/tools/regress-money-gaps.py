#!/usr/bin/env python3
"""逐流金金：以真前端展示合成帳單與現金流；對外 GET/POST 全封鎖。"""
import functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
APP=Path(os.environ.get('MONEY_TEST_APP',ROOT/'js/app.js')).read_text()
HOOK="""
Object.assign(window.__zl,{gapTest:{
 set(m,subs=[]){LV.api.moneyOverview=async()=>m;LV.mo=m;LV.money={items:subs};paint('keep');},
 forecast:()=>mzSim(false),
 suggest:()=>fin({price:20000}),
 home:()=>zsum('money'),
 a:()=>mzSlideA(mzSim(false),mzSim(true)),
 b:()=>mzSlideB(mzSim(false),mzSim(true)),
 calc:()=>{S.open.mzcalc=true;return mzCalc(mzSim(false),mzSim(true))},
 missing:()=>manualDue(7).map(d=>d.id)
}});
"""
from shell_fixture import fixture_shell
a,z=APP.rsplit('})();',1);
PATCHED_APP=a+HOOK+'})();'+z
PATCHED_SHELL=fixture_shell(ROOT,PATCHED_APP)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def run(b,w,scheme):
 with b.new_context(viewport={'width':w,'height':812},color_scheme=scheme,service_workers='block',reduced_motion='reduce',is_mobile=w<500,has_touch=w<500,timezone_id='Asia/Taipei') as c:
  def route(r):
   if not r.request.url.startswith(url) or r.request.method!='GET': return r.abort()
   if r.request.is_navigation_request():
    return r.fulfill(body=PATCHED_SHELL,content_type='text/html; charset=utf-8')
   if '/js/app.js?' in r.request.url:
    return r.fulfill(content_type='text/javascript',body=PATCHED_APP)
   return r.continue_()
  c.route('**/*',route);p=c.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
  p.goto(url+'?mock=1&tip=0')
  p.locator('nav button[data-act=tab][data-id=money]').first.click()
  p.wait_for_function('__zl.LV.mo?.bills?.length>0')
  def data(cash,burn,bills=[],subs=[]):
   p.evaluate('([cash,burn,bills,subs])=>__zl.gapTest.set({cash,burn,bills},subs)',[cash,burn,bills,subs])
  def read():
   return p.evaluate('()=>{const t=__zl.gapTest;return [t.forecast(),t.suggest(),t.home(),t.a(),t.b(),t.calc()]}')
  data(30000,None)
  a,f,h,ma,mb,calc=read()
  if os.environ.get('MONEY_BASELINE'):
   assert a['txt']=='12+' and f['t']=='買得起',(a,f)
   data(30000,8000)
   a,f,*_=read();assert a['txt']=='3.8' and f['t']=='會低於安全線',(a,f)
   q=dict(account='合成帳戶',kind='expense',auto=False,paid=False)
   data(30000,8000,[dict(q,id=710,name='活動設備待核對',amount=None,days=None,due_date=None)])
   expect(p.locator('#secDue [data-card=b710]')).to_contain_text('今天要繳')
   assert 'NT$ 0' in p.locator('#secDue [data-card=b710]').inner_text()
   print('BASELINE REPRODUCTION: 缺支出誤估 12+ 個月／買得起，缺帳單資料誤列今天與零元',flush=True)
   return
  assert a['mo'] is None and a['txt']=='—' and f['k']=='unknown' and h['n']=='—'
  assert all('缺近三期平均支出' in x for x in [ma,mb,calc])
  for name in ('撐多久','這三個月'):
   p.get_by_role('button',name='切到'+name,exact=True).click()
   current=p.locator('.mzv[data-cv=money] .mzs[aria-hidden=false]')
   expect(current).to_contain_text('缺近三期平均支出')
   expect(current).not_to_contain_text('12+')
  if os.environ.get('MONEY_QA_SCREEN_DIR'):
   p.locator('.zh[data-z=money]').screenshot(path=str(Path(os.environ['MONEY_QA_SCREEN_DIR'])/f'{w}-{scheme}-forecast.png'))
  data(30000,None,subs=[{'id':91,'name':'合成自付訂閱','payer':'self','monthly':1000,'amount':1000,'days':12}])
  a,f,h,ma,mb,calc=read()
  assert a['mo'] is None and f['k']=='unknown' and 'NT$ 1,000' not in calc
  data(None,8000)
  a,f,h,ma,mb,calc=read(); assert a['mo'] is None and '缺可動用現金' in ma and '未讀到' in calc
  data(0,8000)
  a,f,h,ma,mb,calc=read(); assert a['txt']=='0.0' and 'NT$ 0' in calc and f['k']=='over'
  data(30000,0)
  a,f,h,ma,mb,calc=read(); assert a['mo'] is None and '支出為 0' in ma and 'NT$ 0' in calc and f['k']=='unknown'
  data('30000','8000')
  a,f,h,ma,mb,calc=read(); assert a['txt']=='3.8' and f['t']=='會低於安全線'
  q=dict(account='合成帳戶',kind='expense',auto=False,paid=False)
  data(30000,8000,[
   dict(q,id=710,name='活動設備待核對',amount=None,days=None,due_date=None),
   dict(q,id=711,name='會場今天到期',amount=1250,days=0,due_date='2026-12-02'),
   dict(q,id=712,name='支出金額待補',amount='',days=0,due_date='2026-12-02'),
   dict(q,id=713,name='日期待核對',amount=1250,days=0,due_date='2026-02-31'),
   dict(q,id=714,name='本期確定零元',amount=0,days=0,due_date='2026-12-02'),
   dict(q,id=715,name='未讀到天數',amount=1250,days=None,due_date='2026-12-02')])
  expect(p.locator('#secDue [data-card=b711]')).to_contain_text('今天要繳')
  expect(p.locator('#secDue [data-card=b711]')).to_contain_text('NT$ 1,250')
  expect(p.locator('#secDue [data-card]')).to_have_count(1)
  expect(p.locator('#secBillCheck')).to_contain_text('活動設備待核對：金額未確認・到期未確認')
  expect(p.locator('#secBillCheck')).to_contain_text('日期待核對：NT$ 1,250・到期未確認')
  expect(p.locator('#secBillCheck')).to_contain_text('未讀到天數')
  expect(p.locator('#secBillCheck')).not_to_contain_text('本期確定零元')
  expect(p.locator('#secLedger a')).to_have_attribute('href','https://borrysu.github.io/kakeibo/')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1') and not errs,errs
  if os.environ.get('MONEY_QA_SCREEN_DIR'):
   p.locator('#secBillCheck').screenshot(path=str(Path(os.environ['MONEY_QA_SCREEN_DIR'])/f'{w}-{scheme}-bills.png'))
  print(f'PASS {w}/{scheme}: 缺值／訂閱不代替現金流、真零保留、已確認照原本計算、帳單資料待核對分列',flush=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w,scheme in ([(375,'light')] if os.environ.get('MONEY_BASELINE') else [(375,'light'),(375,'dark'),(1280,'light'),(1280,'dark')]):
  run(b,w,scheme)
 b.close()
