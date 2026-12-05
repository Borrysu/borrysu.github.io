"""Isolated UI navigation checks; all external requests and every write are blocked."""
from pathlib import Path
import functools, http.server, threading, os
from playwright.sync_api import sync_playwright, expect
app=Path(__file__).resolve().parents[1]
root=Path(os.environ.get('LINK_TEST_ROOT',app.parent));path=os.environ.get('LINK_TEST_PATH','current/')
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/{path}'
origin=f'http://127.0.0.1:{server.server_port}/'
def test(b,w):
 c=b.new_context(viewport={'width':w,'height':860},is_mobile=w==390,has_touch=w==390,service_workers='block')
 c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin) and r.request.method=='GET' else r.abort())
 p=c.new_page()
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 def go(q):p.goto(base+os.environ.get('LINK_TEST_FILE','index.html')+'?tip=0&mock=1&'+q)
 def expectRoom(v):expect(p.locator('html')).to_have_attribute('data-tab',v)
 go('tab=opp')
 if os.environ.get('BASELINE'):
  assert errors,errors;print('BASELINE',w,errors);c.close();return
 expectRoom('opp')
 go('tab=life&sub=life:todo');expectRoom('life');expect(p.locator('#ltIn')).to_be_visible()
 go('item=ltodo:l15');expectRoom('life');expect(p.locator('#sTitle')).to_contain_text('機車機油')
 p.locator('#sClose').click();expect(p.locator('#ltIn')).to_be_visible()
 go('item=work-doing')
 expect(p.locator('#page')).to_contain_text('某品牌形象短片')
 expectRoom('proj')
 go('item=opp:not-a-record&sheet=talk');expectRoom('opp')
 expect(p.locator('#toastMsg')).to_contain_text('目前打不開');expect(p.locator('#sheet')).to_be_hidden()
 go('item=https%3A%2F%2Fexample.com');expect(p.locator('#toastMsg')).to_contain_text('目前打不開')
 go('item=ltodo:l15&layout=3');expect(p.locator('#sTitle')).to_contain_text('機車機油')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),w
 assert not errors,errors
 print(f'PASS {w}: opp / life cold-open, raw project, typed todo, missing/invalid, compact layout, no errors',flush=True)
 c.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in [390,1440]:test(b,w)
