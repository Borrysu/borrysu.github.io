from pathlib import Path
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
mock=(root/'js/mock.js').read_text().replace("    { id: 'lw15', kind: 'wish'", """    {id:'qa-lw15',kind:'wish',name:'示意藍牙耳機',note:'另一份原卡僅工作用',price:1280,shop:'示意商城',status:'active',created_at:new Date(Date.now()-5*864e5).toISOString()},
    { id: 'lw15', kind: 'wish'""",1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'],args=['--no-sandbox'])
 for w in (390,1440):
  with b.new_context(viewport={'width':w,'height':900},is_mobile=w==390,has_touch=w==390,service_workers='block',reduced_motion='reduce') as c:
   blocked=[]
   def route(r):
    if not r.request.url.startswith(url) or r.request.method!='GET':return r.abort()
    if '/js/mock.js?' in r.request.url:return r.fulfill(body=mock,content_type='text/javascript')
    return r.continue_()
   c.route('**/*',route)
   p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
   p.goto(url+'?mock=1&tip=0');p.locator('#tabs [data-id=life]').click()
   nav=p.get_by_role('group',name='生活分類')
   shop=nav.get_by_role('button',name='購物',exact=True)
   if shop.count():shop.click()
   else:nav.locator('[data-id="life:wish"]').click()
   v=p.locator('#view');card=v.locator('[data-card=lw15]');second=v.locator('[data-card=qa-lw15]')
   expect(card).to_be_visible();expect(second).to_be_visible()
   if os.environ.get('BASELINE'):
    faces=card.locator('.bm').count()
    assert faces>=3,faces
    print(f'BASE {w}: {faces} faces, actions={card.locator("button[data-act]").evaluate_all("es=>es.map(e=>[e.dataset.act,e.dataset.id,e.getAttribute(\'aria-label\')])")}',flush=True)
    p.screenshot(path=str(root.parent/f'朋朋購物原卡-{w}.png'),animations='disabled')
    continue
   expect(card.locator('.bm[data-b=peng]')).to_have_count(1)
   expect(second.locator('.bm[data-b=peng]')).to_have_count(1)
   expect(card.locator('.bm:not([data-b=peng])')).to_have_count(0)
   expect(card).to_contain_text('還沒有價格')
   expect(second).to_contain_text('1,280')
   columns=v.locator('.wish-card-grid').evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length")
   assert columns==(1 if w==390 else 2),columns
   p.screenshot(path=str(root.parent/f'朋朋購物新版-{w}.png'),animations='disabled')
   second.get_by_role('button',name='看商品詳情').click()
   s=p.locator('#sheet');expect(s).to_contain_text('1,280')
   p.locator('#sClose').click()
   expect(second.get_by_role('button',name='看商品詳情')).to_be_focused()
   card.get_by_role('button',name='先比價').click()
   box=p.locator('#cText');expect(box).to_have_value(__import__('re').compile('比價單'))
   p.wait_for_timeout(1100)
   expect(box).to_have_value(__import__('re').compile('比價單'))
   p.locator('#cClose').click()
   assert p.evaluate("""async()=>!(await __zl.LV.api.msgs(null,'peng','all')).some(m=>m.kind==='user'&&m.ctx==='wish:lw15'&&m.body.includes('【比價單：'))"""),'關閉不能送出'
   card.get_by_role('button',name='看商品詳情').click();expect(s).to_contain_text('還沒有價格')
   p.locator('#sClose').click()
   expect(card.get_by_role('button',name='看商品詳情')).to_be_focused()
   card.get_by_role('button',name='購物對話').click()
   card.get_by_role('button',name='問塔塔付款資訊').click()
   expect(p.locator('#chat')).to_contain_text('塔塔')
   expect(p.locator('#cText')).to_have_value('')
   assert p.evaluate("()=>__zl.S.chat.ctx==='wish:lw15'")
   p.locator('#cClose').click()
   assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
   assert not errors,errors
   print(f'PASS {w}: single face, correct columns, exact same-name card, return focus, unsent quote cancelled',flush=True)
 b.close()
