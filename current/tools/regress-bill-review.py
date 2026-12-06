#!/usr/bin/env python3
"""金金的帳單確認：真前端、假授權介面；封鎖外部網路、不用帳號。"""
import datetime, functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = Path(os.environ.get('PAY_TEST_APP', ROOT / 'js/app.js')).read_text()
HOOK = """
Object.assign(window.__zl,{
 reviewTest:{
  writes:[], cancels:[], notes:[],
  install(){
   LV.mode='live';
   LV.api.moneyOverview=async()=>LV.mo;
   LV.api.payAuthorize=async s=>{this.writes.push(s);return {id:'review-1',status:'authorized',amount_text:s.amountText,payee:s.payee,assignee:'tata'}};
   LV.api.payCancel=async id=>{this.cancels.push(id);return {ok:true}};
   LV.api.say=async (id,body)=>{this.notes.push(body);return {}};
  },
  bill(opts,renderIt=true){
   LV.mo={bills:opts===null?[]:[{id:12991,name:'場地租金（測試）',amount:1200,account:'場地 A',due_date:'2026-12-04',days:2,kind:'expense',...opts}]};
   if(renderIt)paint('keep');
  }
 }
});
"""
from shell_fixture import fixture_shell
a,z=APP.rsplit('})();',1);
PATCHED_APP=a+HOOK+'})();'+z
PATCHED_SHELL=fixture_shell(ROOT,PATCHED_APP)
server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
def exercise(b,w,scheme):
    with b.new_context(viewport={'width':w,'height':812},color_scheme=scheme,service_workers='block',reduced_motion='reduce',is_mobile=w<500,has_touch=w<500,timezone_id='Asia/Taipei') as c:
        external_writes=[];errors=[]
        def route(r):
            u=r.request.url
            if not u.startswith(base) or r.request.method!='GET':
                if r.request.method!='GET': external_writes.append(u)
                return r.abort()
            if r.request.is_navigation_request():
                return r.fulfill(body=PATCHED_SHELL,content_type='text/html; charset=utf-8')
            if '/js/app.js?' in u:
                return r.fulfill(body=PATCHED_APP,content_type='text/javascript')
            r.continue_()
        c.route('**/*',route)
        p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
        p.clock.install(time=datetime.datetime(2026,12,2,3,tzinfo=datetime.timezone.utc))
        p.goto(base+'?mock=1&tip=0')
        p.locator('nav button[data-act=tab][data-id=money]').first.click()
        p.wait_for_function("__zl.LV.mo?.bills?.length > 0")
        p.evaluate('()=>{__zl.reviewTest.install();__zl.reviewTest.bill({})}')
        row=p.locator('#secDue [data-card=b12991]')
        button=row.locator('[data-act=pay]')
        countdown=row.locator('.pcount')
        cancel=row.locator('[data-act=paycancel]')
        def bill(v,redraw=True): p.evaluate('([v,r])=>__zl.reviewTest.bill(v,r)',[v,redraw])
        def writes(): return p.evaluate('__zl.reviewTest.writes')
        expect(button).to_contain_text('NT$ 1,200')
        bill({'amount':1500})
        expect(row.locator('.amt')).to_have_text('NT$ 1,500')
        expect(button).to_contain_text('NT$ 1,500')
        button.click()
        expect(countdown).to_contain_text('NT$ 1,500 給 場地 A')
        expect(cancel).to_be_focused()
        cancel.click()
        p.clock.run_for(5100)
        assert writes()==[]
        # Latest view data was refreshed, but the browser had not yet repainted the button.
        bill({'amount':1550},False)
        button.click()
        expect(countdown).to_have_count(0)
        expect(button).to_contain_text('NT$ 1,550')
        for change in ({'amount':1600},{'account':'場地 B'},{'due_date':'2026-12-06'},
                       {'paid':True},{'auto':True},{'days':None},None):
            bill({'amount':1550})
            button.click()
            p.clock.run_for(4000)
            expect(countdown).to_contain_text('1 秒後')
            bill(change, 'amount' not in (change or {}))
            p.clock.run_for(1500)
            expect(countdown).to_have_count(0)
            assert writes()==[],change
        bill({'amount':'缺少金額'})
        expect(row).to_have_count(0)
        expect(p.locator('#secBillCheck')).to_contain_text('金額未確認')
        bill({'account':None})
        expect(button).to_be_disabled()
        bill({'amount':1600,'account':'場地 B'})
        button.click()
        expect(countdown).to_contain_text('NT$ 1,600 給 場地 B')
        p.clock.run_for(5100)
        assert len(writes())==1 and writes()[0]['amount']==1600 and writes()[0]['amountText']=='NT$ 1,600' and writes()[0]['payee']=='場地 B',writes()
        bill({'amount':1800,'account':'場地 C'})
        expect(row.locator('.amt')).to_have_text('NT$ 1,800')
        expect(row.locator('.pst')).to_contain_text('NT$ 1,600 給 場地 B')
        row.get_by_role('button',name='看授權紀錄').click()
        expect(row.locator('dl')).to_contain_text('NT$ 1,600')
        row.get_by_role('button',name='撤回授權').click()
        expect(button).to_contain_text('NT$ 1,800 給 場地 C')
        assert p.evaluate("__zl.reviewTest.cancels[0]==='review-1' && __zl.reviewTest.notes[0].includes('NT$ 1,600 給 場地 B')")
        assert not errors and not external_writes,(errors,external_writes)
        print(f'PASS {w}/{scheme}: refresh, stale button, 5s cancel, seven countdown changes, invalid terms, exact authorization and immutable history; no external writes',flush=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('PW_CHROMIUM'),args=['--no-sandbox'])
    for w in (375,1280):
        for scheme in ('light','dark'):
            exercise(b,w,scheme)
    b.close()
