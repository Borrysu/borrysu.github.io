#!/usr/bin/env python3
"""Browser acceptance for card-scoped quotes. Synthetic messages, no external requests."""
import functools, http.server, os, threading
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/'js/app.js').read_text()
OUT=ROOT.parent
HOOK=r"""
window.qtest={
 init(){
  if(!W('l1')||!W('lw15'))throw Error('missing demo wishes');
  const old=LV.api.msgs.bind(LV.api);
  LV.api.msgs=async (...a)=>a[1]==='peng'&&a[2]==='all'&&this.rows?this.rows:(a[1]==='peng'&&a[2]?.startsWith('ctx:')&&this.scoped?this.scoped.filter(m=>m.ctx===a[2].slice(4)):old(...a));
  return DB.sup.length;
 },
 async set(rows){this.rows=rows;LV.monKey='';await loadMon()},
 setScoped(rows){this.scoped=rows},
 reply(id){return wfReply({id})},
 plans(id){return wcPlans(W(id)).ps.map(p=>[p.name,p.n,!!p.saved])},
 sup(id){return supCmp({id,name:'測試備品'})},
 change:v=>ACT.wcsave(v),
 action:(a,b)=>ACT[a](b), refresh:loadMon, raw:()=>LV.api.msgs(null,'peng','ctx:wish:lw15')
};
"""
CHANGED= 'function quoteMatch' in APP
from shell_fixture import fixture_shell
a,z=APP.rsplit('})();',1);
PATCHED_APP=a+HOOK+'})();'+z
PATCHED_SHELL=fixture_shell(ROOT,PATCHED_APP)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
now=datetime(2026,12,5,14,10,tzinfo=timezone.utc); stamp=int(now.timestamp()*1000)
def message(i,ctx,key='',kind='bot',price=0,label='',bot='peng'):
    header=f'【比價單：{key}】\n' if key else ''
    sid=ctx.split(':',1)[1] if ':' in ctx else ''
    ask=('【請比價】（'+('備品編號 ' if ctx.startswith('sup') else '想買編號 ')+sid+'）')
    return dict(id=i,ctx=ctx,kind=kind,bot=bot,at=stamp-100000+i*10,body=header+(ask if kind=='user' else f'方案：{label}\n價格：NT$ {price}（含運）\n連結：https://example.test/{i}'))
A='aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa'
B='bbbbbbbb-bbbb-4bbb-bbbb-bbbbbbbbbbbb'
C='cccccccc-cccc-4ccc-cccc-cccccccccccc'
D='dddddddd-dddd-4ddd-dddd-dddddddddddd'
SUP='11111111-1111-4111-1111-111111111111'
S2='22222222-2222-4222-2222-222222222222'
def check(w,browser):
    with browser.new_context(viewport={'width':w,'height':850},is_mobile=w<700,has_touch=w<700,service_workers='block') as c:
        def route(r):
            if not r.request.url.startswith(url) or r.request.method!='GET':return r.abort()
            if r.request.is_navigation_request():
                return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=PATCHED_SHELL)
            if '/js/app.js?' not in r.request.url:return r.continue_()
            r.fulfill(status=200,content_type='text/javascript',body=PATCHED_APP)
        c.route('**/*',route)
        p=c.new_page(); p.set_default_timeout(6500); errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.clock.install(time=now)
        p.goto(url+'?mock=1&tip=0',wait_until='domcontentloaded')
        p.locator('#tabs [data-id=life]').click()
        p.wait_for_function('window.__zl?.LV?.life && window.__zl?.DB?.wish?.length')
        if w<700:
            p.locator('#view [data-id="life:wish"][aria-pressed]').click()
            p.locator('#view .card[data-card="lw15"] .wtop').click(timeout=8000)
            p.locator('#sheet [data-act=wishfind]').first.click()
            assert '【請比價】' in p.locator('#pengReviewText').input_value()
            assert '【比價單：' not in p.locator('#pengReviewText').input_value()
            p.locator('#pengReviewText').fill('只找保固一年的耳機')
            assert not p.evaluate('qtest.reply("lw15")'), '草稿不等於已送出'
            p.locator('#chat [data-act=chatsend]').click()
            p.locator('#cClose').click()
            p.wait_for_timeout(4300)
            p.evaluate('qtest.refresh()')
            v=p.evaluate('qtest.reply("lw15")')
            assert v and v.get('msg',{}).get('body','').startswith('【比價單：'), (v,p.evaluate('qtest.raw()'),errors)
            print('PASS mock adapter: 先比價按鈕經真正模擬對話回同一張卡')
        p.evaluate('qtest.init()')
        base=[message(1,'wish:l1',A,'user'),message(2,'wish:lw15',B,'user')]
        send=lambda rows:p.evaluate('x=>qtest.set(x)',rows)
        ra=message(3,'wish:l1',A,price=777,label='過時 A')
        rb=message(4,'wish:lw15',B,price=222,label='只回 B')
        send(base+[rb])
        a=p.evaluate('qtest.plans("l1")')
        assert a==[['示意商城',1280,True]],('其他卡不能替 A 填價或提供覆蓋',a)
        assert p.evaluate('qtest.plans("lw15")')==[['只回 B',222,False]]
        send(base+[ra,rb,message(5,'wish:l1',C,'user'),message(6,'wish:l1',A,price=777,label='延遲舊回覆'),message(7,'wish:l1','',price=333,label='沒請求號'),message(8,'wish:lw15',C,price=444,label='正確請求號但錯卡'),message(9,'wish:l1',C,price=123,label='錯助理',bot='mon')])
        assert p.evaluate('qtest.plans("l1")')==[['示意商城',1280,True]]
        p.locator('#view [data-id="life:wish"][aria-pressed]').click()
        p.locator('#view .card[data-card="l1"]').get_by_role('button',name='商品詳情').click()
        expect(p.locator('#sheet .wd2-st')).to_contain_text('價格沒有帶進卡片')
        expect(p.locator('#sheet [data-act=wcsave]')).to_have_count(0)
        p.locator('#sClose').click()
        print(f'PASS {w}: A/B 交錯、舊回覆、無請求號、錯卡、錯助理不污染 A；定案原值保留')
        ss=[message(10,'sup:qa-S',SUP,'user'),message(11,'sup:qa-T',S2,'user'),message(12,'sup:qa-T',S2,price=345,label='只回第二筆備品')]
        send(base+[rb]+ss)
        assert p.evaluate('qtest.sup("qa-S")')['run']==1
        assert '只回第二筆備品' in p.evaluate('qtest.sup("qa-T")')['t']
        print(f'PASS {w}: 備品只接回自己的回覆')
        p.locator('#view [data-id="life:wish"][aria-pressed]').click()
        p.locator('#view .card[data-card="lw15"] [data-act="sheet"]').first.click()
        expect(p.locator('#view .card[data-card="lw15"] .amt').first).to_contain_text('還沒有價格')
        expect(p.locator('#sheet .wc-card').first).to_contain_text('只回 B')
        expect(p.locator('#sheet [data-act=wcsave]').first).to_be_visible()
        p.screenshot(path=str(OUT/f'朋朋比價-{w}.png'))
        old=p.locator('#sheet [data-act=wcsave]').first.get_attribute('data-id')
        later=base+[rb,message(13,'wish:lw15',D,'user')]
        p.evaluate('rows=>qtest.setScoped(rows)',later)
        p.evaluate('v=>qtest.change(v)',old)
        assert p.locator('#sheet').is_visible(), '只在伺服端變成新一輪：不得存或關閉'
        expect(p.locator('#toast')).to_contain_text('原卡沒有變更')
        send(later)
        p.evaluate('v=>qtest.change(v)',old)
        assert p.evaluate('qtest.plans("lw15")')==[], '舊畫面不能寫回新一輪'
        assert p.locator('#sheet').is_visible()
        print(f'PASS {w}: 真面板打開 B 原卡，過時的儲存動作被擋')
        assert not errors,errors
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('PW_CHROMIUM','/usr/bin/chromium'))
    for w in [390,1440]:check(w,browser)
    browser.close()
