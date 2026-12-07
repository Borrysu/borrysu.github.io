#!/usr/bin/env python3
"""逐流生活：兩筆待辦的提案不能串線。只用示範與合成回覆，封鎖所有對外網路。"""
import datetime, functools, http.server, os, threading
from playwright.sync_api import Error as PlaywrightError
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'js/app.js').read_text()
HOOK = """
window.pengTest={
 set(rows){this.rows=rows;return lpLoad(true)},
 clock(at){return (new Date(at)).getTime()},
 slots:ltSlots,
 lookup:id=>ltSt2(LT(id)),
 act:(key,value)=>ACT[key](value),
 writes:[],
 rows:[],
 armRead(){
  const api=LV.api, original=api.msgs;
  api.msgs=async(...args)=>{
   api.msgs=original;
   await new Promise(resolve=>{this.release=resolve});
   return original(...args)
  }
 },
 armSend(){
  const api=LV.api, original=api.say;
  api.say=async(...args)=>{
   this.writes.push(args);
   await new Promise(resolve=>{this.releaseSend=resolve});
   api.say=original;
   return {ok:true}
  }
 },
 install(){
  LV.api.msgs=async (id,bot,scope)=>bot==='peng'?(scope==='all'?this.rows:this.rows.filter(m=>'ctx:'+m.ctx===scope)):[];
  LV.api.say=async (...args)=>{this.writes.push(args);return {ok:true}};
 }
};
"""
from shell_fixture import fixture_shell
a,z=APP.rsplit('})();',1);
PATCHED_APP=a+HOOK+'})();'+z
PATCHED_SHELL=fixture_shell(ROOT,PATCHED_APP)
server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
now=datetime.datetime(2026,12,2,3,0,tzinfo=datetime.timezone.utc)
at=int(now.timestamp()*1000)
A='aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
B='bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'
C='cccccccc-cccc-cccc-cccc-cccccccccccc'
D='dddddddd-dddd-dddd-dddd-dddddddddddd'
def msg(n, todo, ref, body, kind='bot'):
    return dict(id=n,ctx='lt:'+todo if todo else '',at=at-(100-n)*1000,kind=kind,body=(f'【時段單：{ref}】\n' if ref else '')+body)
def ask(n,todo,ref):
    return msg(n,todo,ref,'【請朋朋安排】【逐流時段：安排】','user')
def fixture(p,ctx):
    return p.evaluate('(rows)=>pengTest.set(rows)',ctx)
def test_browser(browser,w,h,mode):
    with browser.new_context(viewport={'width':w,'height':h},color_scheme=mode,is_mobile=w<700,has_touch=w<700,service_workers='block',timezone_id='America/Los_Angeles') as ctx:
        external=[];errs=[]
        def handle(r):
            u=r.request.url
            if not u.startswith(url) or r.request.method!='GET':
                if not u.startswith('https://fonts.googleapis.com/'): external.append(u)
                r.abort()
            elif r.request.is_navigation_request():
                r.fulfill(content_type='text/html; charset=utf-8',body=PATCHED_SHELL)
            elif '/js/app.js?' in u:
                r.fulfill(content_type='text/javascript',body=PATCHED_APP)
            else:r.continue_()
        ctx.route('**/*',handle)
        p=ctx.new_page();p.on('pageerror',lambda e:errs.append(str(e)))
        p.clock.install(time=now)
        p.goto(url+'?mock=1&tip=0',wait_until='domcontentloaded')
        p.locator('#tabs [data-id=life]').click()
        p.locator('#view [data-id="life:todo"][aria-pressed]').click()
        a=p.locator('#view .rowi[data-card=l7]')
        b=p.locator('#view .rowi[data-card=l15]')
        expect(a.locator('[data-act=ltplan]')).to_be_hidden()
        expect(b.locator('[data-act=ltplan]')).to_be_hidden()
        a.locator('[data-act=ltScheduleToggle]').click()
        expect(a.locator('[data-act=ltplan]')).to_be_visible()
        expect(b.locator('[data-act=ltplan]')).to_be_hidden()
        # Disclosure is per original card; expanding and closing never sends.
        a.locator('[data-act=ltownt]').click()
        x=a.get_by_role('textbox',name='希望的時間')
        x.fill('只屬於待辦 A 的草稿')
        a.locator('[data-act=ltScheduleToggle]').click()
        expect(x).to_be_hidden()
        b.locator('[data-act=ltScheduleToggle]').click()
        b.locator('[data-act=ltownt]').click()
        b.get_by_role('textbox',name='希望的時間').fill('只屬於待辦 B')
        b.locator('[data-act=ltScheduleToggle]').click()
        a.locator('[data-act=ltScheduleToggle]').click()
        expect(x).to_have_value('只屬於待辦 A 的草稿')
        x.evaluate('''el=>{
          el.focus();
          el.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
          el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,keyCode:13,bubbles:true,cancelable:true}));
          el.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}));
          const event=new KeyboardEvent('keydown',{key:'Enter',isComposing:false,keyCode:229,bubbles:true,cancelable:true});
          if(event.keyCode!==229)Object.defineProperty(event,'keyCode',{value:229});
          el.dispatchEvent(event);
        }''')
        assert p.evaluate("pengTest.lookup('l7')===null"), 'Selecting Chinese text must not submit a scheduling request.'
        expect(x).to_have_value('只屬於待辦 A 的草稿')
        expect(x).to_be_focused()
        b.locator('[data-act=ltScheduleToggle]').click()
        expect(b.get_by_role('textbox',name='希望的時間')).to_have_value('只屬於待辦 B')
        b.locator('[data-act=ltScheduleToggle]').click()
        assert p.evaluate("pengTest.lookup('l7')===null&&pengTest.lookup('l15')===null")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert a.locator('[data-act=ltScheduleToggle]').bounding_box()['height']>=44
        # Real demo adapter: both ask and reply inherit the thread. No fixture write override yet.
        if w<700:
            a.locator('[data-act=ltplan]').click()
            expect(a.locator('[data-act=ltSlotReview]')).to_have_count(3,timeout=15000)
            expect(b.locator('[data-act=ltSlotReview]')).to_have_count(0)
            a.locator('[data-act=ltSlotReview]').first.click()
            review=p.locator('#sheet')
            expect(review).to_contain_text('預約牙醫洗牙')
            expect(review).to_contain_text('台灣時間')
            expect(a).not_to_contain_text('已把 2026/12/4')
            review.get_by_role('button',name='先不送').click()
            expect(review).to_be_hidden()
            a.locator('[data-act=ltSlotReview]').first.click()
            review.get_by_role('button',name='確認交給朋朋').click()
            expect(a).to_contain_text('已把 2026/12/4',timeout=8000)
            print('PASS mock adapter request, reply and selection',flush=True)
            p.reload(wait_until='domcontentloaded')
            p.evaluate("localStorage.removeItem('zl_lt_ask');localStorage.removeItem('zl_lt_pick')")
            p.reload(wait_until='domcontentloaded')
            p.locator('#tabs [data-id=life]').click()
            p.locator('#view [data-id="life:todo"][aria-pressed]').click()
            expect(a.locator('[data-act=ltplan]')).to_be_hidden()
            a.locator('[data-act=ltScheduleToggle]').click()
            expect(a.locator('[data-act=ltplan]')).to_be_visible()
        p.evaluate('pengTest.install()')
        base=[ask(1,'l7',A),ask(2,'l15',B)]
        rb=msg(3,'l15',B,'時段：2026/12/04 14:00～15:00')
        fixture(p,base+[rb,msg(4,'l7',B,rb['body']),msg(5,None,A,'時段：12/4 10:00～11:00'),msg(6,'l7',None,f'引述【時段單：{A}】\n時段：12/4 11:00～12:00')])
        expect(a.locator('[data-act=ltSlotReview]')).to_have_count(0)
        expect(b.locator('[data-act=ltSlotReview]')).to_have_text('2026/12/4（五） 14:00～15:00')
        b.locator('[data-act=ltSlotReview]').click()
        review=p.locator('#sheet')
        expect(review).to_contain_text('換機車機油')
        expect(review).to_contain_text('14:00～15:00')
        stale=review.locator('[data-act=ltslot]').get_attribute('data-id')
        ra=msg(7,'l7',A,'時段：12/4（五） 10:00～11:00')
        rb2=msg(8,'l15',B,'時段：2026/12/05 09:00～10:00')
        fixture(p,base+[rb,ra,rb2])
        p.evaluate('(stale)=>pengTest.act("ltslot",stale)',stale)
        assert p.evaluate('pengTest.writes.length')==0
        expect(review).to_contain_text('這個時段已更新')
        expect(review.locator('[data-act=ltslot]')).to_have_count(0)
        review.get_by_role('button',name='回待辦').click()
        expect(a.locator('[data-act=ltSlotReview]')).to_have_text('2026/12/4（五） 10:00～11:00')
        expect(b.locator('[data-act=ltSlotReview]')).to_have_text('2026/12/5（六） 09:00～10:00')
        # A started again; its older proposal arrives after the new request.
        fixture(p,base+[rb,ask(6,'l7',C),ra])
        expect(a.locator('[data-act=ltSlotReview]')).to_have_count(0)
        b.locator('[data-act=ltSlotReview]').click()
        expect(review).to_contain_text('換機車機油')
        assert p.evaluate('pengTest.writes.length')==0
        p.evaluate('pengTest.armRead()')
        review.get_by_role('button',name='確認交給朋朋').click()
        p.wait_for_function('()=>typeof pengTest.release==="function"')
        review.get_by_role('button',name='先不送').click()
        expect(review).to_be_hidden()
        expect(b.locator('[data-act=ltSlotReview]')).to_be_focused()
        p.evaluate('pengTest.release()')
        assert p.evaluate('pengTest.writes.length')==0
        b.locator('[data-act=ltSlotReview]').click()
        token=review.locator('[data-act=ltslot]').get_attribute('data-id')
        p.evaluate('pengTest.armSend()')
        review.get_by_role('button',name='確認交給朋朋').click()
        p.wait_for_function('()=>typeof pengTest.releaseSend==="function"')
        expect(review.get_by_role('status')).to_contain_text('正在交給朋朋')
        expect(review.get_by_role('button',name='先不送')).to_have_count(0)
        expect(review.locator('[data-act=ltslot]')).to_have_count(0)
        expect(b).to_contain_text('等待送出結果')
        expect(a).not_to_contain_text('等待送出結果')
        p.evaluate('(id)=>pengTest.act("ltslot",id)',token)
        review.get_by_role('button',name='回待辦等結果').click()
        expect(review).to_be_hidden()
        expect(b.locator('[data-lt-slot-pending]')).to_be_focused()
        assert p.evaluate('pengTest.writes.length')==1
        assert not b.locator('[data-act=ltSlotReview]').count()
        p.evaluate('pengTest.releaseSend()')
        expect(b).to_contain_text('已把 2026/12/4')
        writes=p.evaluate('pengTest.writes')
        assert len(writes)==1 and writes[0][2:] == ['peng','lt:l15']
        assert '待辦編號 l15' in writes[0][1] and '14:00～15:00' in writes[0][1] and '付款授權單' in writes[0][1]
        # A's follow-up must not appear under B's confirmed slot.
        confirmed=msg(9,'l15',D,'【逐流時段：確認】\n就這個時段：2026/12/4（五） 14:00～15:00','user')
        fixture(p,base+[rb,ra,confirmed,msg(10,'l7',D,'另一筆不應顯示')])
        expect(b).not_to_contain_text('另一筆不應顯示')
        fixture(p,base+[rb,ra,confirmed,msg(11,'l15',D,'尚未訂成，等確認')])
        expect(b).to_contain_text('尚未訂成，等確認')
        # No server-proven scoped match, no old single-call choice.
        fixture(p,[msg(1,None,None,'【請朋朋安排】待辦「舊的」（待辦編號 l7）','user'),msg(2,None,None,'時段：12/4 10:00～11:00')])
        expect(a.locator('[data-act=ltSlotReview]')).to_have_count(0)
        expect(a.locator('[data-act=ltlegacy]')).to_be_visible()
        assert p.evaluate(r"""at=>pengTest.slots(
          ['時段：2/31 15:00～16:00','時段：12/4 15:99～16:00','時段：12/4 16:00～15:00',
           '時段：12/1 09:00～10:00','時段：12/2 10:30～11:30','時段：12/31 09:00～10:00',
           '時段：2026/12/4 10:00～11:00','時段：2026/12/4 10:00～11:00'].join('\n'),at)""",at)==['2026/12/4（五） 10:00～11:00']
        assert p.evaluate("""()=>pengTest.slots('時段：01/03 09:00～10:00', Date.parse('2026-12-30T12:00:00Z'),Date.parse('2026-12-31T00:00:00Z'))""")==['2027/1/3（日） 09:00～10:00']
        assert not errs, errs
        assert not external, external
        print(f'PASS {w} {mode}: scope+ref interleaving / stale tap / re-ask / correct relay payload / result / legacy / time',flush=True)
try:
    with sync_playwright() as p:
        path=os.getenv('PW_CHROMIUM')
        try:
            browser=p.chromium.launch(executable_path=path) if path else p.chromium.launch()
        except PlaywrightError:
            if path: raise
            browser=p.chromium.launch(channel='chrome')
        test_browser(browser,375,812,'light')
        test_browser(browser,1280,900,'dark')
        browser.close()
finally:
    server.shutdown()
