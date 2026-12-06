#!/usr/bin/env python3
"""Check 日規劃 → 別漏了 with synthetic deadlines, mocking only reads and write receipts."""
import functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import Error, expect, sync_playwright

root=Path(__file__).resolve().parents[1]
hook="""
 window.dueTest={
   set(items,rows=[]){
     LV.api.tideLog=async()=>[];LV.api.tideLogAdd=async(kind,patch)=>{this.writes.push({kind,patch});return {ok:true}};
     LV.items=items;TL=rows;TLAT=Date.now();ckSwap()
   },writes:[]
 };
"""
src=(root/'js/app.js').read_text().replace(' let MISS={};',' let MISS={};'+hook)
from shell_fixture import fixture_shell
PATCHED_APP=src
PATCHED_SHELL=fixture_shell(root,PATCHED_APP)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
d='2026-12-02'; tm='2026-12-03'; long='整理工作台、確認拍攝清單，安排交接和剪輯 1h'
cards=[
 dict(id='both',title='短片 A',status='doing',deliveryDate=d,finalDue=d),
 dict(id='handed',title='短片 B',status='delivered',deliveryDate=d,finalDue=d),
 dict(id='paid',title='短片 C',status='paid',deliveryDate=d,finalDue=d),
 dict(id='split',title='短片 D',status='doing',deliveryDate=d,finalDue=tm),
 dict(id='dropped',title='短片 E',status='dropped',deliveryDate=d,finalDue=d),
 dict(id='closed',title='短片 F',status='closed',deliveryDate=d,finalDue=d),
 dict(id='repeat',title='短片 A',status='doing',deliveryDate=d,finalDue=''),
]
def row(id,text,src='',day=d,card=''):
 return dict(id=id,at=d+'T01:00:00Z',note=dict(type='want',day=day,src=src,text=text,card=card))
def run(b,w,mode):
 with b.new_context(viewport={'width':w,'height':850},color_scheme=mode,is_mobile=w<700,has_touch=w<700,service_workers='block') as ctx:
  external=[];errors=[]
  def route(r):
   u=r.request.url
   if not u.startswith(url) or r.request.method!='GET':
    if not u.startswith('https://fonts.googleapis.com/'):external.append(u)
    r.abort()
   elif r.request.is_navigation_request():r.fulfill(body=PATCHED_SHELL,content_type='text/html; charset=utf-8')
   elif '/js/app.js?' in u:r.fulfill(body=PATCHED_APP,content_type='text/javascript')
   else:r.continue_()
  ctx.route('**/*',route);p=ctx.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  p.clock.set_fixed_time(__import__('datetime').datetime.fromisoformat('2026-12-02T04:00:00+00:00'))
  p.goto(url+'?mock=1&tip=0',wait_until='domcontentloaded')
  box=p.locator('.ckbox');inp=box.locator('#ckIn')
  expect(inp).to_be_visible()
  # Let the demo's initial read settle before installing a synthetic snapshot.
  p.wait_for_timeout(800)
  def load(*rows):
   p.evaluate('([cards,rows])=>dueTest.set(cards,rows)',[cards,rows])
   inp.focus()
  def choice(k):return box.locator(f'#ckDD [data-id="card:{k}"]')
  load(row('long',long))
  expect(choice('delivery:both')).to_contain_text('交件：短片 A')
  expect(choice('balance:both')).to_contain_text('確認尾款：短片 A')
  expect(choice('balance:handed')).to_be_visible()
  for k in ['delivery:handed','delivery:paid','balance:paid','delivery:dropped','balance:dropped','delivery:closed','balance:closed','balance:split']:
   expect(choice(k)).to_have_count(0)
  expect(box.locator('.ck.want')).to_have_count(1)
  expect(box.get_by_role('button',name=f'改「{long}」')).to_be_visible()
  choice('delivery:both').click()
  p.wait_for_function('dueTest.writes.length===1')
  writes=p.evaluate('dueTest.writes')
  assert writes==[dict(kind='note',patch=dict(ref='card:delivery:both',source='面板',note=dict(type='want',text='交件：短片 A',day=d,src='card:delivery:both',card='both')))],writes
  load(row('delivery','交件：短片 A','card:delivery:both',card='both'),row('long',long))
  expect(choice('delivery:both')).to_have_count(0)
  expect(choice('delivery:repeat')).to_be_attached()
  expect(choice('balance:both')).to_be_attached()
  load(row('legacy','短片 A 交件','card:both',card='both'))
  expect(choice('delivery:both')).to_have_count(0)
  expect(choice('balance:both')).to_be_attached()
  load(row('legacy','短片 A 尾款到期','card:both',card='both'))
  expect(choice('delivery:both')).to_be_attached()
  expect(choice('balance:both')).to_have_count(0)
  load(row('legacy','已改寫的不透明舊標題','card:both',card='both'))
  expect(choice('delivery:both')).to_have_count(0)
  expect(choice('balance:both')).to_be_attached()
  box.locator('[data-act=ckday][data-id="1"]').click()
  inp.focus()
  expect(choice('balance:split')).to_contain_text('明天到期')
  expect(choice('delivery:split')).to_have_count(0)
  assert len(p.evaluate('dueTest.writes'))==1
  assert not errors, errors
  assert not external,external
  print(f'PASS 別漏了 {w}px {mode}: 同日並列／舊資料去重／結案狀態／隔日期限／手寫不動／只新增日規劃')

try:
 with sync_playwright() as p:
  path=os.getenv('PW_CHROMIUM')
  try:b=p.chromium.launch(executable_path=path) if path else p.chromium.launch()
  except Error:
   if path:raise
   b=p.chromium.launch(channel='chrome')
  run(b,375,'light');run(b,1280,'dark');b.close()
finally:
 server.shutdown()
