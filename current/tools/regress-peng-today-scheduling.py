#!/usr/bin/env python3
"""朋朋今天的時段狀態。使用本機示範對話，封鎖外部存取。"""
import datetime,functools,http.server,os,threading
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
proof=root.parents[1]/'proof';proof.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)))
threading.Thread(target=s.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{s.server_port}/'
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
  for w in [390,1440]:
   with b.new_context(viewport={'width':w,'height':850},service_workers='block',timezone_id='Asia/Taipei') as c:
    errors=[]
    c.route('**/*',lambda r:r.continue_() if r.request.method=='GET' and r.request.url.startswith(url) else r.abort())
    p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
    p.clock.install(time=datetime.datetime(2026,12,7,3,tzinfo=datetime.timezone.utc))
    p.goto(url+'?mock=1&tip=0')
    p.locator('#tabs [data-id=life]').click()
    p.locator('#view [data-id="life:todo"][aria-pressed]').click()
    row=p.locator('#view .rowi[data-card=l7]')
    p.get_by_role('searchbox',name='找未完成的待辦').fill('')
    p.get_by_role('textbox',name='新增待辦').fill('留著我的新增草稿')
    row.get_by_role('button',name='安排時間：預約牙醫洗牙').click()
    p.evaluate("""()=>{const a=__zl.LV.api,original=a.say.bind(a);window.writes=[];a.say=(...x)=>{writes.push(x);return original(...x)}}""")
    row.get_by_role('button',name='請朋朋排時間').click()
    expect(row.locator('[data-act=ltSlotReview]').first).to_be_visible(timeout=15000)
    q=p.get_by_role('searchbox',name='找未完成的待辦')
    another=p.locator('#pengTodoList .rowi[data-card=l15]')
    q.fill('機車')
    expect(row).to_be_hidden();expect(another).to_be_visible()
    p.get_by_role('navigation',name='朋朋房間入口').get_by_role('button',name='今天').click()
    original=p.locator('.peng-work-todo [data-id="ltodo:l7"]')
    expect(original).to_be_visible()
    print(f'OBS {w}: {original.inner_text()}',flush=True)
    action=p.get_by_role('button',name='看可選時段：預約牙醫洗牙')
    expect(action).to_be_visible(timeout=3000)
    assert action.bounding_box()['height']>=44
    assert p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1')
    expect(p.get_by_role('button',name='看可選時段：換機車機油')).to_have_count(0)
    p.screenshot(path=str(proof/f'{w}-today.png'),animations='disabled')
    action.click()
    expect(row.locator('[data-act=ltSlotReview]').first).to_be_focused()
    expect(q).to_have_value('機車')
    expect(p.locator('#pengTodoFindStatus')).to_contain_text('找到 1 項未完成')
    expect(p.locator('#pengTodoShortcutNotice')).to_contain_text('預約牙醫洗牙')
    expect(another).to_be_visible()
    assert p.evaluate('()=>writes.length===1') and not errors,errors
    p.go_back()
    expect(action).to_be_focused()
    p.go_forward()
    expect(row).to_be_visible();expect(q).to_have_value('機車')
    p.go_back()
    expect(action).to_be_focused()
    p.get_by_role('navigation',name='朋朋房間入口').get_by_role('button',name='待辦').click()
    expect(q).to_have_value('機車')
    expect(another).to_be_visible();expect(row).to_be_hidden()
    expect(p.locator('#pengTodoShortcutNotice')).to_be_hidden()
    p.get_by_role('navigation',name='朋朋房間入口').get_by_role('button',name='今天').click()
    action.click()
    expect(p.get_by_role('textbox',name='新增待辦')).to_have_value('留著我的新增草稿')
    row.locator('[data-act=ltSlotReview]').first.click()
    dialog=p.get_by_role('dialog',name='確認交給朋朋')
    expect(dialog).to_contain_text('預約牙醫洗牙')
    expect(dialog).to_contain_text('台灣時間')
    assert p.evaluate('()=>writes.length===1')
    dialog.get_by_role('button',name='確認交給朋朋').click()
    expect(row).to_contain_text('交給朋朋')
    p.get_by_role('navigation',name='朋朋房間入口').get_by_role('button',name='今天').click()
    expect(action).to_have_count(0)
    expect(p.locator('.peng-work-todo .peng-schedule-note')).to_contain_text('朋朋')
    assert p.evaluate('()=>writes.length===2&&writes[1][3]==="lt:l7"') and not errors,errors
    print(f'PASS {w}: exact same task focus, confirmed state, back, drafts, and no automatic send',flush=True)
  b.close()
finally:s.shutdown()
