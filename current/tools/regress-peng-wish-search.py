from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import functools,http.server,os,threading
here=Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(here)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['PW_CHROMIUM'])
 for w in (390,1440):
  with b.new_context(viewport={'width':w,'height':850},service_workers='block') as c:
   c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and r.request.method=='GET' else r.abort())
   p=c.new_page();p.goto(url+'?mock=1&tip=0')
   p.locator('#tabs [data-id=life]').click(); v=p.locator('#view')
   p.wait_for_function("()=>!!__zl.LV.life")
   v.locator('[data-act=pengSection][data-id="life:wish"]').click()
   active=v.get_by_role('region',name='待買清單')
   expect(active).to_be_visible()
   expect(v.get_by_role('heading',name='藍牙耳機',exact=True)).to_be_visible()
   search=v.get_by_role('searchbox',name='找清單裡的東西')
   draft=v.locator('#wishIn');draft.fill('留著的新增草稿')
   p.evaluate("()=>{const a=__zl.LV.api,f=a.lifeSet.bind(a);window.nWrites=0;a.lifeSet=(...x)=>{window.nWrites++;return f(...x)}}")
   search.fill('藍牙耳機')
   expect(active.get_by_role('heading',name='藍牙耳機',exact=True)).to_be_visible()
   expect(active.locator('.stack [data-card]:visible')).to_have_count(1)
   expect(v.locator('#pengWishFindStatus')).to_contain_text('想買 1 項')
   search.press('Enter');expect(draft).to_have_value('留著的新增草稿')
   search.fill('不可能存在北風一二三')
   expect(v.locator('#pengWishFindStatus')).to_contain_text('沒有符合')
   expect(active.locator('.stack [data-card]:visible')).to_have_count(0)
   v.locator('[data-act=pengSub][data-id=ord]').click()
   expect(v.get_by_role('heading',name='目前不能查訂單進度')).to_be_visible()
   expect(search).to_have_count(0)
   v.locator('[data-act=pengSub][data-id=wish]').first.click()
   expect(search).to_have_value('不可能存在北風一二三')
   v.get_by_role('button',name='清除搜尋').click();expect(search).to_be_focused();expect(search).to_have_value('')
   expect(active.get_by_role('heading',name='藍牙耳機',exact=True)).to_be_visible()
   expect(draft).to_have_value('留著的新增草稿')
   assert p.evaluate('nWrites')==0
   search.evaluate('''el=>{
     el.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true,data:'ㄌ'}));
     el.value='ㄌ';el.dispatchEvent(new InputEvent('input',{bubbles:true,isComposing:true,data:'ㄌ'}));
   }''')
   expect(active.locator('.stack [data-card]:visible')).to_have_count(3)
   search.evaluate('''el=>{el.value='藍牙';el.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true,data:'藍牙'}));}''')
   expect(active.locator('.stack [data-card]:visible')).to_have_count(1)
   exact=active.locator('.stack [data-card]:visible')
   expect(exact).to_have_attribute('data-card','lw15')
   exact.get_by_role('heading',name='藍牙耳機',exact=True).click()
   p.wait_for_function("()=>__zl.S.sheet==='wdet:lw15'")
   p.locator('#sClose').click()
   p.wait_for_function("()=>!__zl.S.sheet && !document.querySelector('#view').inert")
   expect(search).to_have_value('藍牙')
   assert p.evaluate('nWrites')==0
   p.evaluate("()=>__zl.ACT.wishmark('lw15')") # Setup: manually marked in mock, not a search action.
   shelf=v.locator('#pengWishBought')
   expect(v.locator('#pengWishFindStatus')).to_contain_text('想買 0 項；自己標成已買 1 項')
   expect(shelf.get_by_text('這是清單上的記號，不是付款、訂單或到貨證明。')).to_be_visible()
   marked=shelf.locator('[data-wish-find=lw15] [data-act=sheet]')
   expect(marked).to_have_attribute('data-id','ledit:lw15')
   marked.click();p.wait_for_function("()=>__zl.S.sheet==='ledit:lw15'")
   assert p.evaluate('nWrites')==1
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
   p.locator('#sClose').click();p.wait_for_function("()=>!__zl.S.sheet")
   p.evaluate('''()=>{
    const {LV,paint}=__zl,api=LV.api;
    const seed=(id,note)=>({id,kind:'wish',name:'測試同名茶杯',status:'active',note,created_at:new Date().toISOString()});
    window.searchWrites=0;window.searchSends=0;window.sameIds=['same-search-a','same-search-b'];
    LV.life={...LV.life,items:[...LV.life.items,seed(sameIds[0],'廚房'),seed(sameIds[1],'攝影棚')]};
    LV.sig='';paint('keep');
    api.lifeSet=()=>{searchWrites++;throw Error('unexpected write')};
    api.say=()=>{searchSends++;throw Error('unexpected send')};
   }''')
   expect(search).to_have_value('藍牙')
   search.fill('測試同名茶杯')
   expect(active.locator('.stack [data-card]:visible')).to_have_count(2)
   for item_id in p.evaluate('sameIds'):
    active.locator(f'.stack [data-card="{item_id}"]').get_by_role('heading',name='測試同名茶杯').click()
    p.wait_for_function('(id)=>__zl.S.sheet==="wdet:"+id',arg=item_id)
    p.locator('#sClose').click();p.wait_for_function("()=>!__zl.S.sheet")
   expect(draft).to_have_value('留著的新增草稿')
   expect(search).to_have_value('測試同名茶杯')
   p.evaluate("()=>{window.oldLife=__zl.LV.life;__zl.LV.life=null;__zl.LV.sig='';__zl.paint('keep')}")
   expect(v.get_by_role('heading',name='目前讀不到購物清單')).to_be_visible()
   expect(search).to_have_count(0)
   expect(v.locator('#pengWishFindStatus')).to_have_count(0)
   p.evaluate("()=>{__zl.LV.life=window.oldLife;__zl.LV.sig='';__zl.paint('keep')}")
   expect(search).to_have_value('測試同名茶杯');expect(active.locator('.stack [data-card]:visible')).to_have_count(2)
   assert p.evaluate('searchWrites===0&&searchSends===0')
   print(f'PASS {w}: refresh preserves query, same-name IDs open distinct originals, unavailable source never shows zero, zero writes/sends while searching',flush=True)
 b.close()
srv.shutdown()
