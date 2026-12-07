#!/usr/bin/env python3
"""朋朋待辦查找：長清單、備註、同名原卡與中文輸入；示範模式，不用真資料。"""
from pathlib import Path
import functools,http.server,os,threading
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def run(b,w,scheme):
    with b.new_context(viewport={'width':w,'height':800},color_scheme=scheme,has_touch=w<=390,service_workers='block') as c:
        bad=[]
        def route(r):
            if r.request.url.startswith(url) and r.request.method=='GET':r.continue_()
            else:r.abort()
        c.route('**/*',route)
        p=c.new_page();p.on('pageerror',lambda e:bad.append(str(e)))
        p.goto(url+'?mock=1&tip=0',wait_until='domcontentloaded')
        p.locator('#tabs [data-id=life]').click()
        p.locator('#view [data-id="life:todo"][aria-pressed]').click()
        p.wait_for_function('()=>__zl?.LV?.life?.items?.length>0')
        p.evaluate("""()=>{const {LV,paint}=__zl, a=LV.api, old=a.life.bind(a);window.writes=[];
            a.say=(...x)=>{writes.push(x);throw Error('unexpected write')};
            const extra=Array.from({length:24},(_,i)=>({id:'trial-find-'+i,kind:'todo',status:'active',name:i>21?'買轉接頭':'很長的工作清單 '+i,note:i===22?'工作室 HDMI 白色':i===23?'家裡 USB-C 黑色':'',created_at:new Date().toISOString()}));
            a.life=async()=>{const d=await old();return {...d,items:[...d.items,...extra]}};
            LV.life={...LV.life,items:[...LV.life.items,...extra]};LV.sig='';paint();}""")
        original=p.locator('#view .rowi[data-card="trial-find-22"]')
        expect(original).to_be_visible()
        expect(original).to_contain_text("工作室 HDMI 白色")
        p.evaluate('()=>getSelection().removeAllRanges()')
        draft=p.get_by_role('textbox',name='新增待辦')
        draft.fill('這份新增草稿不能被搜尋覆蓋')
        box=p.get_by_role('searchbox',name='找未完成的待辦')
        expect(box).to_be_visible(timeout=3000)
        box.fill('買轉接頭')
        expect(p.locator('#pengTodoFindStatus')).to_have_text('找到 2 項未完成的待辦。')
        box.fill('轉接頭 hdmi')
        expect(p.locator('#pengTodoFindStatus')).to_have_text('找到 1 項未完成的待辦。')
        expect(p.locator('#view .rowi[data-card="trial-find-23"]')).to_be_hidden()
        original.locator('button[data-act=sheet]').click()
        sheet=p.get_by_role('dialog',name='買轉接頭')
        expect(sheet).to_contain_text('工作室 HDMI 白色')
        sheet.get_by_role('button',name='關閉').click()
        expect(sheet).to_be_hidden();expect(box).to_have_value('轉接頭 hdmi')
        box.evaluate("""el=>{el.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));el.value='家裡';el.dispatchEvent(new InputEvent('input',{bubbles:true,isComposing:true}));}""")
        expect(original).to_be_visible()
        box.evaluate("""el=>el.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))""")
        expect(p.locator('#view .rowi[data-card="trial-find-23"]')).to_be_visible()
        box.fill('無此內容')
        expect(p.locator('#pengTodoFindStatus')).to_contain_text('沒有符合')
        p.get_by_role('button',name='清除搜尋').click()
        expect(box).to_be_focused();expect(box).to_have_value('')
        expect(original).to_be_visible()
        expect(draft).to_have_value('這份新增草稿不能被搜尋覆蓋')
        assert p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1 && writes.length===0') and not bad,bad
        print(f'PASS {w} {scheme}: 24 rows; local search; exact card; drafts; IME; empty; clear; no writes',flush=True)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('PW_CHROMIUM'))
        run(b,390,'light');run(b,1440,'dark');b.close()
finally:server.shutdown()
