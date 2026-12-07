#!/usr/bin/env python3
"""Find exact stock records without changing inventory or sending anything."""
from pathlib import Path
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright,expect
here=Path(__file__).resolve().parent
root=here.parent
class Q(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
u=f'http://127.0.0.1:{server.server_port}/'
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
  for w in [320,390,1440]:
   with b.new_context(viewport={'width':w,'height':850},service_workers='block',timezone_id='Asia/Taipei') as c:
    c.route('**/*',lambda r:r.continue_() if r.request.method=='GET' and r.request.url.startswith(u) else r.abort())
    errors=[];p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(u+'?mock=1&tip=0')
    p.locator('#tabs [data-id=life]').click();p.wait_for_function('()=>!!__zl?.LV.life')
    p.evaluate("""()=>{const {LV,paint,ACT}=__zl,a=LV.api;
    window.writes=0; a.lifeSet=async()=>{writes++;throw Error('write')}; a.say=async()=>{writes++;throw Error('send')}; LV.life={...LV.life,items:[...LV.life.items,...Array.from({length:24},(_,i)=>({id:'demo'+i,kind:'sup',name:i<2?'防曬乳':'試用品 '+i,cat:i===0?'工作室':'分類 '+i,need:false,status:'active',last_date:null,note:i===0?'臨時外景防水':'家用'}))]};
    LV.sig='';paint('keep');ACT.pengSection('life:sup');}""")
    v=p.locator('#view')
    group=v.get_by_role('group',name='依備品狀態篩選')
    expect(group.get_by_role('button',name='全部',exact=False)).to_be_visible()
    search=v.get_by_role('searchbox',name='找備品')
    matches=v.get_by_role('region',name='符合的備品')
    status=v.locator('#pengStockFindStatus')
    nav=v.get_by_role('navigation',name='朋朋房間入口')
    search.fill('防曬乳')
    expect(matches.get_by_role('button')).to_have_count(3)
    search.fill('防曬乳 防水')
    expect(matches.get_by_role('button')).to_have_count(1)
    orig=matches.get_by_role('button',name='備品資料：防曬乳，工作室')
    orig.click()
    expect(p.locator('#sheet #le_cat')).to_have_value('工作室')
    p.locator('#sheet #sClose').click()
    expect(orig).to_be_focused()
    expect(search).to_have_value('防曬乳 防水')
    group.get_by_role('button',name='要補貨',exact=False).click()
    expect(status).to_contain_text('沒有符合')
    group.get_by_role('button',name='全部',exact=False).click()
    expect(orig).to_be_visible()
    ready=group.get_by_role('button',name='家裡還有',exact=False);need=group.get_by_role('button',name='要補貨',exact=False)
    ready.click()
    expect(orig).to_be_visible()
    nav.get_by_role('button',name='今天').click()
    action=v.get_by_role('region',name='快用完的備品').locator('[data-act=pengStockQueue]')
    action.click()
    expect(need).to_have_attribute('aria-pressed','true')
    expect(search).to_have_value('防曬乳 防水')
    expect(status).to_contain_text('原關鍵字還在')
    expect(v.locator('[data-stock-part=need] [data-card=l4]')).to_be_visible()
    p.go_back();expect(action).to_be_focused()
    p.go_forward();expect(need).to_have_attribute('aria-pressed','true')
    expect(v.locator('[data-stock-part=need] [data-card=l4]')).to_be_visible()
    p.go_back();expect(action).to_be_focused()
    nav.get_by_role('button',name='例行與備品').click()
    expect(ready).to_have_attribute('aria-pressed','true',timeout=2500)
    expect(orig).to_be_visible()
    nav.get_by_role('button',name='今天').click();action.click()
    v.get_by_role('button',name='用原關鍵字篩選').click()
    expect(ready).to_have_attribute('aria-pressed','true')
    expect(orig).to_be_visible()
    expect(search).to_be_focused()
    nav.get_by_role('button',name='今天').click();action.click()
    search.fill('保養')
    expect(need).to_have_attribute('aria-pressed','true')
    expect(matches.get_by_role('button',name='備品資料：防曬乳，保養')).to_be_visible()
    p.go_back();expect(action).to_be_focused()
    nav.get_by_role('button',name='例行與備品').click()
    expect(need).to_have_attribute('aria-pressed','true')
    expect(search).to_have_value('保養')
    group.get_by_role('button',name='全部',exact=False).click()
    search.fill('防曬乳 防水')
    expect(orig).to_be_visible()
    search.evaluate("""e=>{
      e.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
      e.value='不存在';
      e.dispatchEvent(new InputEvent('input',{isComposing:true,bubbles:true}));
    }""")
    expect(orig).to_be_visible()
    search.evaluate("""e=>e.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))""")
    expect(status).to_contain_text('沒有符合')
    v.get_by_role('button',name='清除搜尋').click()
    expect(search).to_have_value('')
    expect(search).to_be_focused()
    expect(v.locator('[data-stock-part=ready]')).to_be_visible()
    search.fill('防水')
    expect(orig).to_be_visible()
    p.evaluate("""()=>{__zl.LV.net='offline';__zl.LV.sig='';__zl.paint('keep')}""")
    expect(status).to_contain_text('上次讀到的備品')
    expect(orig).to_be_visible()
    assert not errors,errors
    assert p.evaluate('()=>writes===0&&document.documentElement.scrollWidth<=innerWidth+1')
    print(f'PASS {w}: stock search, same-name original, saved scope and focus, Today full queue, IME, no writes.',flush=True)
  b.close()
finally: server.shutdown()
