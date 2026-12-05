from pathlib import Path
import functools,http.server,threading,os
from datetime import datetime,timezone,timedelta
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(ROOT)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
mock=(ROOT/'js/mock.js').read_text()
start=mock.index("    async aiQuota()")
end=mock.index("    async get(id)",start)
mock=mock[:start]+"""    async aiQuota() {window.quotaReadCount++; if(window.quotaError)throw Error('offline fixture'); return structuredClone(window.quotaRows);},
"""+mock[end:]
now=datetime(2026,12,4,7,0,tzinfo=timezone.utc)
def scenario(rows='usual'):
 def at(hours):return (now+timedelta(hours=hours)).isoformat()
 def row(account,w,h,wr=24,hr=3,stamp=-0.25):
  return dict(account=account,wk_pct=w,h5_pct=h,wk_reset=at(wr) if wr is not None else None,h5_reset=at(hr) if hr is not None else None,fetched_at=at(stamp) if stamp is not None else None)
 data=[
  row('claude-b',20,90),
  row('codex',96,100,-1,-1),
  row('codex-p',24,87),
  row('agy-b',0,0,24,0.05),
  row('claude',999,-4),
  row('codex-s',0,0)
 ]
 if rows=='missing':data=[row('claude-b',None,None),row('codex',None,None)]
 if rows=='h5only':data[0]=row('claude-b',None,30,None,3)
 if rows=='partial':data[0]=row('claude-b',11,93,24,-1);data[2]=row('codex-p',4,None)
 return data
def run(browser,w,mode,skin,variant='usual',base=False):
 with browser.new_context(viewport={'width':w,'height':850},is_mobile=w<700,has_touch=w<700,color_scheme=mode,service_workers='block',timezone_id='Asia/Taipei',reduced_motion='reduce') as c:
  p=c.new_page();p.set_default_timeout(5000);errs=[];outs=[]
  p.on('pageerror',lambda e:errs.append(str(e)))
  def route(r):
   req=r.request
   if req.method!='GET':outs.append(req.method);return r.abort()
   if not req.url.startswith(url):return r.abort()
   if 'js/mock.js?' in req.url:return r.fulfill(body=mock,content_type='application/javascript')
   if base and 'js/bot_voice.js?' in req.url:return r.fulfill(path=ROOT/'before.js',content_type='application/javascript')
   return r.continue_()
  c.route('**/*',route)
  import json
  p.add_init_script('window.quotaRows='+json.dumps(scenario(variant))+'; window.quotaReadCount=0;window.quotaOut=[];window.quotaError='+str(variant=='failure').lower()+';')
  p.clock.set_fixed_time(now)
  p.goto(url+f'?mock=1&tip=0&skin={skin}')
  beats=p.locator('button.wide[data-act=sheet][data-id=beats]').first
  expect(beats).to_be_visible()
  expect(beats.locator('.aqin')).to_be_visible()
  if not base:
   if variant=='missing': expect(beats.locator('.aqin')).to_have_text('額度沒有資料')
   elif variant=='failure':expect(beats.locator('.aqin')).to_have_text('額度讀不到')
   elif variant in ('partial','h5only'):
    expect(beats.locator('.aqin')).to_have_text('額度部分待更新')
    expect(beats.locator('.aqin')).to_have_attribute('data-lv','unknown')
   else: expect(beats.locator('.aqin')).to_contain_text('剩 10%')
  beats.click()
  detail=p.get_by_role('region',name='AI 額度')
  expect(detail).to_be_visible()
  if not base and variant=='usual':
   expect(detail.locator('[data-account=codex]')).to_contain_text('待更新')
   expect(detail.locator('[data-account=agy-b] .quota-period').first).to_contain_text('剩 100%')
   expect(detail).to_contain_text('重置')
   expect(detail).not_to_contain_text('Sam')
   expect(detail.locator('[data-account=claude]')).to_contain_text('沒有資料')
   assert detail.evaluate('e=>e.scrollWidth <= e.clientWidth + 1')
   assert p.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
   card=detail.locator('[data-account=claude-b]')
   short=card.locator('.quota-period').first
   for label in ('5 小時','剩 10%','偏低','重置'):expect(short).to_contain_text(label)
   assert short.evaluate('e=>Array.from(e.children).every(c=>c.getBoundingClientRect().right<=e.closest(".quota-card").getBoundingClientRect().right)')
   assert card.evaluate('e=>e.clientWidth>=e.scrollWidth-1')
   if skin==4 and mode=='light':p.screenshot(path=str(ROOT.parent/f'額度卡-{w}.png'))
  if variant=='h5only':
   expect(detail.locator('[data-account=claude-b]')).to_contain_text('剩 70%')
   expect(detail.locator('[data-account=claude-b] .quota-period').last).to_contain_text('沒有資料')
  p.locator('#sClose').click()
  p.locator('#tabs [data-id=proj]').click()
  sel=p.locator('#view [data-act=babaask]:visible').first
  expect(sel).to_be_visible()
  p.evaluate("""()=>{const api=__zl.LV.api;for(const k of ['say','act','jobSet'])api[k]=async (...args)=>{quotaOut.push({k,args});return {};};}""")
  sel.click()
  chip=p.locator('#cBaba');expect(chip).to_be_visible()
  if base:
   expect(chip.locator('[data-aq=codex]')).to_contain_text('0%')
   print('BASE 過期的 Codex 已重置卻被推薦成 0%',flush=True)
   return
  if variant in ('missing','partial','h5only','failure'):
   expect(chip.locator('[data-aq]')).to_have_count(0)
  else:
   pick=chip.locator('[data-aq=agy-b]')
   expect(pick).to_be_visible(); expect(pick).to_contain_text('剩 100%')
   assert pick.bounding_box()['height']>=44
   expect(chip.locator('[data-aq]')).to_have_count(1)
   pick.click();expect(pick).to_have_attribute('aria-pressed','true')
   if variant=='success':
    chip.locator('button.pri').click()
    expect(p.locator('#toastMsg')).to_contain_text('交給霸霸了')
    assert p.evaluate("quotaOut.some(v=>v.k==='say'&&String(v.args[1]).includes('老大指定這件用 Gemini 個人'))")
   elif variant=='independent':
    key=sel.get_attribute('data-id')
    p.locator('#cClose').click()
    expect(chip).to_have_count(0)
    p.locator(f'#view [data-act=babaask]:visible:not([data-id="{key}"])').first.click()
    expect(chip.locator('[data-aq=agy-b]')).to_have_attribute('aria-pressed','false')
    chip.locator('button.pri').click()
    expect(p.locator('#toastMsg')).to_contain_text('交給霸霸了')
    assert p.evaluate("!quotaOut.some(v=>v.k==='say'&&String(v.args[1]).includes('老大指定這件用'))")
   else:
    # Cross reset with already-rendered button; do not send via the stale selection.
    p.locator('#cText').fill('還沒送出的模擬交代')
    p.clock.set_fixed_time(now+timedelta(minutes=4))
    chip.locator('button.pri').click()
    expect(p.locator('#toastMsg')).to_contain_text('這次沒送出')
    expect(p.locator('#cText')).to_have_value('還沒送出的模擬交代')
    assert p.evaluate("quotaOut.every(v=>v.k==='say'&&String(v.args[1]).includes('［前情｜'))")
    expect(chip.locator('[data-aq]')).to_have_count(0)
  assert not errs and not outs,(errs,outs)
  assert p.evaluate("quotaReadCount") == 1
  print('PASS',w,mode,skin,variant,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('PW_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])

 for w in (390,1280):
  for theme in ('light','dark'):
   run(b,w,theme,4)
 for skin in (1,6):
  for theme in ('light','dark'):run(b,390,theme,skin)
 for variant in ('missing','partial','h5only','failure','success','independent'):run(b,390,'light',4,variant)
srv.shutdown()
