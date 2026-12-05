from pathlib import Path
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def main(b,w):
 c=b.new_context(viewport={'width':w,'height':850},is_mobile=w==390,has_touch=w==390,service_workers='block',reduced_motion='reduce')
 def block(r):
  if not r.request.url.startswith(url) or r.request.method!='GET':return r.abort()
  return r.continue_()
 c.route('**/*',block)
 p=c.new_page();errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
 p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click()
 nav=p.get_by_role('group',name='生活分類',exact=True)
 if os.environ.get('BASELINE'):
  expect(nav.get_by_role('button')).to_have_count(6)
  print(f'BASE {w}: existing 6 destinations at the same level');c.close();return
 expect(nav.get_by_role('button')).to_have_text(['今天','用藥','購物','例行與備品'])
 for button in nav.get_by_role('button').all():
  r=button.bounding_box();assert r['height']>=44 and r['width']>=44 and r['y']+r['height']<=850,r
 expect(nav.get_by_role('button',name='今天',exact=True)).to_have_attribute('aria-pressed','true')
 p.screenshot(path=str(root.parent/f'朋朋四入口-{w}.png'),animations='disabled')
 p.get_by_role('group',name='今天子頁').get_by_role('button',name='所有待辦').click()
 expect(p.locator('#ltIn')).to_be_visible()
 expect(nav.get_by_role('button',name='今天',exact=True)).to_have_attribute('aria-pressed','true')
 nav.get_by_role('button',name='用藥',exact=True).click()
 med=p.get_by_role('region',name='用藥',exact=True)
 expect(med.get_by_role('heading',name='還沒接用藥紀錄')).to_be_visible()
 expect(med.get_by_role('button')).to_have_count(0)
 expect(nav.get_by_role('button',name='用藥',exact=True)).to_have_attribute('aria-pressed','true')
 nav.get_by_role('button',name='購物',exact=True).click()
 p.locator('#view [data-card=lw15] .wtop').click()
 expect(p.locator('#sheet')).to_contain_text('藍牙耳機')
 p.locator('#sClose').click()
 purchase=p.get_by_role('group',name='購物子頁')
 purchase.get_by_role('button',name='訂單',exact=True).click()
 expect(purchase.get_by_role('button',name='訂單',exact=True)).to_have_attribute('aria-pressed','true')
 expect(nav.get_by_role('button',name='購物',exact=True)).to_have_attribute('aria-pressed','true')
 nav.get_by_role('button',name='例行與備品',exact=True).click()
 pair=p.get_by_role('group',name='例行與備品子頁')
 expect(pair.get_by_role('button',name='例行',exact=True)).to_have_attribute('aria-pressed','true')
 pair.get_by_role('button',name='備品',exact=True).click()
 expect(pair.get_by_role('button',name='備品',exact=True)).to_have_attribute('aria-pressed','true')
 expect(nav.get_by_role('button',name='例行與備品',exact=True)).to_have_attribute('aria-pressed','true')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.goto(url+'?mock=1&tip=0&sub=life:ord')
 p.locator('#tabs [data-id=life]').click()
 expect(p.get_by_role('group',name='購物子頁').get_by_role('button',name='訂單',exact=True)).to_have_attribute('aria-pressed','true')
 assert not errs,errs
 print(f'PASS {w}: 4 primary controls, all child routes, original shopping card, no actions in meds, old URL preserved',flush=True)
 c.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1440):main(b,w)
 b.close()
