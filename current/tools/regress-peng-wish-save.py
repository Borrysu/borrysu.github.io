#!/usr/bin/env python3
from pathlib import Path
import functools,http.server,os,re,threading
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for w,theme in [(390,'dark'),(1440,'light')]:
  with browser.new_context(viewport={'width':w,'height':900},color_scheme=theme,timezone_id='Asia/Taipei',service_workers='block') as c:
   failures=[]
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   p=c.new_page();p.set_default_timeout(6000);p.on('pageerror',lambda e:failures.append(str(e)))
   p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click();p.wait_for_function("()=>!!__zl?.LV.life")
   p.locator('#view [data-act=pengSection][data-id="life:wish"]').click()
   p.evaluate("""async()=>{const {LV,paint}=__zl,a=LV.api,put=a.lifeSet.bind(a),get=a.life.bind(a);
     await put(null,'wish',{name:'同名測試耳機'}); LV.life=await get();LV.sig='';paint('keep');
     window.trace={save:'lost',read:false,writes:[],sends:0};
     a.say=()=>{trace.sends++;throw Error('unexpected send')};
     a.life=async()=>{if(trace.read){trace.read=false;throw Error('mock read failure')}return get()};
     a.lifeSet=async(id,kind,patch)=>{
      if(kind!=='wish'||id!==null)throw Error('unexpected write');
      trace.writes.push(patch);
      const mode=trace.save;trace.save='normal';
      if(mode==='none')throw Error('mock did not receive write');
      if(mode==='reject')throw Object.assign(Error('rejected'),{kind:'state',status:422});
      const r=await put(id,kind,patch);
      if(mode==='lost')throw Error('mock receipt lost after write');
      return r
     };
   }""")
   box=p.locator('#wishIn'); save=p.get_by_role('button',name='只存清單',exact=True)
   review=p.get_by_role('region',name='核對想買清單')
   check=review.get_by_role('button',name='查清單，不重送',exact=True)
   close=review.get_by_role('button',name='結束核對，不重送',exact=True)
   another=review.get_by_role('button',name='我確認要另存一筆',exact=True)
   box.fill('同名測試耳機');save.click();expect(review).to_be_visible()
   expect(save).to_be_disabled();expect(box).to_have_value('同名測試耳機')
   box.press('Enter');assert p.evaluate('()=>trace.writes.length===1')
   p.evaluate('()=>trace.read=true');check.click()
   expect(review.locator('#wishReviewStatus')).to_contain_text('清單沒有讀回')
   expect(another).to_have_count(0);assert p.evaluate('()=>trace.writes.length===1')
   box.fill('另一筆保留的草稿');check.click()
   expect(review.locator('#wishReviewStatus')).to_contain_text('不代表是這次')
   expect(review.get_by_text('送出前清單已經有')).to_be_visible()
   exact=review.get_by_role('button',name=re.compile(r'同名測試耳機\s*可能相符'))
   exact.click()
   expect(p.locator('#sheet')).to_contain_text('同名測試耳機')
   p.locator('#sClose').click()
   close.click();expect(box).to_have_value('另一筆保留的草稿')
   assert p.evaluate('()=>trace.writes.length===1')
   p.evaluate("()=>trace.save='none'")
   raw='https://example.invalid/'+'a'*100
   box.fill(raw);save.click();expect(review).to_be_visible()
   expect(review.get_by_text('剛才要存：'+raw,exact=True)).to_be_visible()
   check.click();expect(another).to_be_visible()
   assert p.evaluate('()=>trace.writes.length===2&&document.documentElement.scrollWidth<=innerWidth+1')
   another.click();expect(review).to_have_count(0);expect(box).to_have_value('')
   assert p.evaluate("()=>trace.writes.length===3&&trace.writes[1].url===trace.writes[2].url")
   p.evaluate("()=>trace.save='reject'")
   box.fill('明確拒絕');save.click()
   expect(p.locator('.peng-shop-hint')).to_contain_text('沒有存上')
   expect(box).to_have_value('明確拒絕');expect(save).to_be_enabled();expect(review).to_have_count(0)
   assert p.evaluate('()=>trace.writes.length===4&&trace.sends===0') and not failures,failures
   print(w,theme,'PASS: no duplicate resend; same names checked without claiming success, editable draft retained, manual new save only',flush=True)
 browser.close()
server.shutdown()
