#!/usr/bin/env python3
"""Synthetic quote cards: no price guessing, no external connections."""
import http.server, os, functools, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from shell_fixture import fixture_shell

root=Path(__file__).resolve().parents[1]
code=(root/'js/app.js').read_text()
marker='window.__zl=Object.assign(window.__zl||{},{LV,ACT,GL,DB,CAL,MZ,S,paint:d=>paint(d)});'
assert code.count(marker)==1
code=code.replace(marker,marker+'''
window.__totalTest=async(variant='')=>{
 const api=__zl.LV.api;
 const st=window.__totalTrace??={writes:[],life:api.lifeSet.bind(api),msgs:api.msgs.bind(api)};
 const {life,msgs}=st;
 const now=Date.now(),ctx='wish:lw15',ref='aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa';
 const header='【比價單：'+ref+'】\\n';
 const paragraphs=['delivery-note','unscoped-note'].includes(variant)?(
 [
 '方案：店家甲\\n價格：NT$ 800（含運）\\n運費：免運'+(variant==='delivery-note'?'\\n備註：此報價僅供門市自取。':''),
 '方案：店家乙\\n價格：NT$ 890（含運）'+(variant==='delivery-note'?'\\n備註：宅配另加 NT$100。':''),
 '方案：官網免運\\n價格：NT$ 1,010（含運）\\n運費：宅配免運\\n備註：宅配不另加運費。',
 '方案：品牌免運\\n價格：NT$ 1,150（含運）\\n運費：配送免運'
 ].join('\\n\\n')+(variant==='unscoped-note'?'\\n\\n備註：宅配另收 NT$150，適用的店家未確認。':'')
 ):variant==='conflict'?[
 '方案：電商配送\\n價格：NT$ 800（含運）\\n運費：宅配加收 NT$ 150',
 '方案：會員卡限用\\n價格：NT$ 800（含運）\\n配送費：免運\\n付款方式：限會員專用信用卡',
 '方案：重複說法\\n價格：NT$ 800（含運）\\n運費：免運\\n配送費：宅配加收 NT$ 150',
 '方案：一般配送\\n價格：NT$ 920（含運）\\n運費：免運'
 ].join('\\n\\n'):[
 '方案：尺寸未定\\n價格：NT$ 699–1,299\\n運費：待確認',
 '方案：會員優惠\\n價格：NT$ 800（含運，折價券後）\\n運費：免運',
 '方案：官網配送\\n價格：NT$ 1,010（含運）\\n運費：免運',
 '方案：實體店配送\\n價格：TWD 1,234.50\\n運費：配送免運'
 ].join('\\n\\n');
 st.rows=[{id:5001,kind:'user',ctx,bot:'peng',at:now-3000,body:header+'【請比價】'},{id:5002,kind:'bot',ctx,bot:'peng',at:now-1000,body:header+paragraphs}];
 api.msgs=async(...a)=>a[1]==='peng'&&['all','ctx:'+ctx].includes(a[2])?st.rows:msgs(...a);
 api.lifeSet=async(...a)=>{st.writes.push(a);return life(...a)};
 await loadMon();
};
''')
shell=fixture_shell(root,code)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
local=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for width in (320,390,1440):
  with b.new_context(viewport={'width':width,'height':910},service_workers='block') as c:
   def route(r):
    if not r.request.url.startswith(local) or r.request.method!='GET':return r.abort()
    if r.request.is_navigation_request():return r.fulfill(body=shell,content_type='text/html; charset=utf-8')
    if '/js/app.js?' in r.request.url:return r.fulfill(body=code,content_type='text/javascript')
    return r.continue_()
   c.route('**/*',route);page=c.new_page();errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
   page.goto(local+'?mock=1&tip=0')
   page.wait_for_function("()=>__zl?.S.st==='ok'")
   page.locator('#tabs [data-id=life]').click()
   page.wait_for_function("()=>__zl?.LV.life")
   page.locator('#view [data-id="life:wish"][aria-pressed]').click()
   page.evaluate("__totalTest()")
   page.locator('#view .card[data-card=lw15]').get_by_role('button',name='商品詳情').click()
   sheet=page.locator('#sheet')
   expect(sheet.get_by_label('報價核對')).to_contain_text('2 項總價待核對')
   expect(sheet.locator('.wc-sum')).to_contain_text('NT$ 1,010')
   expect(sheet.locator('.wc-card.cheap')).to_contain_text('官網配送')
   expect(sheet.locator('.wc-card.cheap')).not_to_contain_text('800')
   expect(sheet.locator('.wc-card')).to_have_count(4)
   geometry=sheet.locator('.wc-row').evaluate(r'''el=>({scroll:el.scrollWidth,client:el.clientWidth,cards:[...el.children].map(c=>{const b=c.getBoundingClientRect();return {x:b.x,y:b.y,h:b.height,w:b.width}})})''')
   print(f'OBS {width} quote list scrollWidth={geometry["scroll"]} clientWidth={geometry["client"]}',flush=True)
   if width<700:
    assert geometry['scroll']<=geometry['client']+1,geometry
    assert len(set(c['y'] for c in geometry['cards']))==4,geometry
   else:assert len(set(c['x'] for c in geometry['cards']))==2,geometry
   assert all(c['h']>=44 for c in geometry['cards'])
   selected=sheet.get_by_role('button',name=__import__('re').compile('尺寸未定 總價待核對'))
   selected.click()
   detail=sheet.get_by_role('region',name='尺寸未定的細節')
   expect(detail.get_by_role('heading',name='尺寸未定')).to_be_focused()
   detail.get_by_role('button',name='回比價清單').click()
   expect(detail).to_be_hidden()
   expect(selected).to_be_focused()
   assert page.evaluate('__totalTrace.writes.length')==0
   for title,raw in [('尺寸未定','699–1,299'),('會員優惠','折價券後')]:
    sheet.get_by_role('button',name=__import__('re').compile(title+' 總價待核對')).click()
    expect(sheet.locator('.wc-det')).to_contain_text(raw)
    expect(sheet.locator('[data-act=wcsave]')).to_have_count(0)
   page.evaluate("()=>__zl.ACT.wcsave('lw15|1|5002')")
   expect(page.locator('#toast')).to_contain_text('含運總價還沒核對')
   assert page.evaluate('__totalTrace.writes.length')==0
   sheet.get_by_role('button',name=__import__('re').compile('官網配送')).click()
   sheet.get_by_role('button',name='存這個含運價到這張卡').click()
   page.wait_for_function("()=>__totalTrace.writes.length===1")
   assert page.evaluate('__totalTrace.writes[0][2].price')==1010
   assert page.evaluate('__totalTrace.writes[0][0]')=='lw15'
   cells=[['US$ 12 (含運)','免運',None],['NT$ 0（含運）','免運',None],['NT$ 800 起','未定',None],['NT$ 800（含運）','另付運費',None],['NT$ 800（含運）','門市自取免運',None],['NT$ 800（含運）','免運',800],['台幣 1,234.50 元','宅配免運',1234.5],['NT$ 900','',None],['NT$ 1,0','免運',None]]
   result=page.evaluate("rows=>rows.map(([v,s])=>__zlWC.quoteAmount(v,s).amount)",cells)
   assert result==[row[2] for row in cells],result
   assert not errs,errs
   expect(sheet).to_be_hidden()
   page.evaluate("__totalTest('conflict')")
   page.locator('#view .card[data-card=lw15]').get_by_role('button',name='商品詳情').click()
   expect(sheet.get_by_label('報價核對')).to_contain_text('3 項總價待核對')
   expect(sheet.locator('.wc-sum')).to_contain_text('NT$ 920')
   expect(sheet.locator('.wc-card.cheap')).to_have_count(0)
   for name,proof in [('電商配送','宅配加收'),('會員卡限用','限會員專用信用卡'),('重複說法','免運／宅配加收')]:
    sheet.get_by_role('button',name=__import__('re').compile(name+' 總價待核對')).click()
    expect(sheet.locator('.wc-det')).to_contain_text(proof)
    expect(sheet.locator('[data-act=wcsave]')).to_have_count(0)
   page.evaluate("()=>__zl.ACT.wcsave('lw15|0|5002')")
   expect(page.locator('#toast')).to_contain_text('含運總價還沒核對')
   assert page.evaluate('__totalTrace.writes.length')==1
   matrix=[['宅配加收 NT$150','信用卡',None],['配送費須再支付 NT$220','信用卡',None],['超取免運，宅配 NT$160','信用卡',None],['免運','限會員專用信用卡',None],['免運','限信用卡付款',None],['總價已含宅配費 NT$150','信用卡',800],['配送費 NT$150 已含在總價','信用卡',800],['總價已含宅配費 NT$950','信用卡',None],['免運','信用卡、可分期3期',800]]
   values=page.evaluate("rows=>rows.map(([f,p])=>__zlWC.quoteAmount('NT$ 800（含運）',f,p).amount)",matrix)
   assert values==[row[2] for row in matrix],values
   assert not errs,errs
   sheet.locator('#sClose').click()
   expect(sheet).to_be_hidden()
   page.evaluate("__totalTest('delivery-note')")
   page.locator('#view .card[data-card=lw15]').get_by_role('button',name='商品詳情').click()
   expect(sheet.get_by_label('報價核對')).to_contain_text('2 項總價待核對',timeout=2500)
   expect(sheet.locator('.wc-card.cheap')).to_contain_text('官網免運')
   for i,name,proof in [(0,'店家甲','此報價僅供門市自取'),(1,'店家乙','宅配另加 NT$100')]:
    sheet.get_by_role('button',name=__import__('re').compile(name+' 總價待核對')).click()
    expect(sheet.locator('.wc-det')).to_contain_text(proof)
    expect(sheet.locator('[data-act=wcsave]')).to_have_count(0)
    page.evaluate("i=>__zl.ACT.wcsave('lw15|'+i+'|5002')",i)
    expect(page.locator('#toast')).to_contain_text('含運總價還沒核對')
    assert page.evaluate('__totalTrace.writes.length')==1
   sheet.get_by_role('button',name=__import__('re').compile('品牌免運')).click()
   sheet.get_by_role('button',name='存這個含運價到這張卡').click()
   page.wait_for_function("()=>__totalTrace.writes.length===2")
   assert page.evaluate('__totalTrace.writes[1][0]')=='lw15'
   assert page.evaluate('__totalTrace.writes[1][2].price')==1150
   expect(sheet).to_be_hidden()
   page.evaluate("__totalTest('unscoped-note')")
   page.locator('#view .card[data-card=lw15]').get_by_role('button',name='商品詳情').click()
   expect(sheet.get_by_label('報價核對')).to_contain_text('4 項總價待核對')
   expect(sheet.locator('.wc-card.cheap')).to_have_count(0)
   expect(sheet.locator('.wc-gen')).to_contain_text('適用的店家未確認')
   page.evaluate("()=>__zl.ACT.wcsave('lw15|2|5002')")
   expect(page.locator('#toast')).to_contain_text('含運總價還沒核對')
   assert page.evaluate('__totalTrace.writes.length')==2
   assert not errs,errs
   print(f'PASS {width}: own or unassigned delivery notes block false totals; clear free shipping controls rank and save',flush=True)
 b.close()
srv.shutdown()
