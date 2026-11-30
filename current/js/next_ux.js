/* 新逐流・降低門檻（只動畫面層）
   1. 整列都能點：老大原話「一定要點到字他才會跳出來」。點在列的空白處，轉給這一列的主要按鈕（.tx），列裡其他按鈕照舊。 */
(function(){
  document.addEventListener('click',function(e){
    var t=e.target; if(!t||!t.closest) return;
    if(t.closest('.nact')) return;
    if(t.closest('button,a,input,select,textarea,label,summary,[data-act],[contenteditable]')) return;
    var row=t.closest('.rowb,.cardx'); if(!row) return;   // v245：節奏清單（.cklist）不套，維持 v244
    var main=row.querySelector('.tx,[data-act="sheet"]'); if(main){ e.preventDefault(); main.click(); }
  },true);
})();

/* 2. 要你做事或拍板的地方，一律有三顆按鈕：好／退回／交派（老大 11/26 12:32）
   測試版不寫入：按下去只記在這支裝置（zlnext:zl_asks），畫面顯示「已回」並可復原。
   正式接線（寫到哪、怎麼通知對方）由通通決定，見 交接單_通通.md。
   正式版 v245（皮皮 11/30）：後端還沒接，先關著，免得按了「好」卻沒送出。通通接好 hub_ask_reply 後，
   把 window.__ZL_ASKBAR 設 true（或網址加 ?askbar=1 預覽）就會出現。 */
(function(){
  // v250 d10（皮皮 11/30 22:44）：要你做、同意題的回覆列改由 app.js 接 hub_ask_reply；案子、機會、帳單、生活不放回覆列。這段本機版只在 ?ask10=0 且 ?askbar=1 時才出現（舊版對照用）
  if(window.__ZL_ASK10!==false&&!/[?&]ask10=0(&|$)/.test(location.search))return;
  if(!window.__ZL_ASKBAR&&!/[?&]askbar=1(&|$)/.test(location.search))return;
  var BOTS={daqi:'大器',baba:'霸霸',din:'定定',jiji:'集集',tata:'塔塔',peng:'朋朋'};
  function rhy(){return window.__ZL_RHY||/(?!)/}   // v251：跟 app.js 共用同一個節奏關鍵字（含張弛）
  // 哪些是「要你做事或拍板」：依類型列，kind 寫進交接單
  var RULES=[
    {k:'dec', sel:'.dslide.dcx,.dcard'},
    {k:'todo',sel:'.rowi:not(.sw):not(.mzr)', test:function(e,t){return inAskSec(e)||/▲ 等你|等你：|等你看|等你拍板|要你|回一句/.test(t)||!!e.querySelector('[data-act="yddone"]')}}
  ];
  var ASKH=/要你做|要你看|要你按|等你拍板|拍板後續/;
  function inAskSec(e){var b=e.closest('.rows,.stack');if(!b)return false;var p=b.previousElementSibling;for(var i=0;p&&i<2;i++,p=p.previousElementSibling){if(ASKH.test(p.textContent||''))return true}var s=b.closest('section');var h=s&&s.querySelector('h2,h3,.sh');return !!(h&&ASKH.test(h.textContent))}
  function store(){try{return JSON.parse(localStorage.getItem('zl_asks')||'{}')}catch(e){return {}}}
  function save(o){try{localStorage.setItem('zl_asks',JSON.stringify(o))}catch(e){}}
  function keyOf(e,k){return k+':'+(e.dataset.card||e.dataset.id||(e.textContent||'').trim().slice(0,24))}
  function defaults(e,t,k){return (k==='tide'||e.closest('.ckbox,#fov')||rhy().test(t))?['din']:['daqi','baba']}
  function bar(e,k){
    var t=(e.textContent||'').replace(/\s+/g,' '),key=keyOf(e,k),done=store()[key];
    var d=document.createElement('div');d.className='nact';d.dataset.ask=key;d.dataset.kind=k;
    d.dataset.pri=defaults(e,t,k).join(',');
    d.innerHTML=done?doneHTML(done):barHTML();
    return d;
  }
  function barHTML(){return '<div class="nact-row" role="group" aria-label="回覆這件"><button type="button" class="nab nab-ok" data-na="ok"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7"/></svg>好</button><button type="button" class="nab" data-na="back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 7L4 12l5 5M4 12h11a5 5 0 010 10h-2"/></svg>退回</button><button type="button" class="nab" data-na="give"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h12M13 7l5 5-5 5"/></svg>交派</button></div>'}
  function doneHTML(r){var w=r.v==='ok'?'好':r.v==='back'?'退回':'交派給 '+(BOTS[r.to]||r.to);return '<div class="nact-done" role="status"><span class="nadot nadot-'+r.v+'" aria-hidden="true"></span><span>已回：<b>'+w+'</b>'+(r.why?'・'+esc(r.why):'')+'<small class="nro">只記在這台裝置，還沒送出</small></span><button type="button" class="nab nab-sm" data-na="undo">復原</button></div>'}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function backHTML(){return '<form class="nact-form" data-nf="back"><label class="nlab">退回的理由（一句就好，可以空白）</label><input name="why" maxlength="80" placeholder="例如：先等客戶回" autocomplete="off"><div class="nact-row"><button type="button" class="nab" data-na="cancel">取消</button><button type="submit" class="nab nab-ok">送出退回</button></div></form>'}
  function giveHTML(pri){var all=Object.keys(BOTS),sec=all.filter(function(b){return pri.indexOf(b)<0});
    var chip=function(b,on){return '<button type="button" class="nwho'+(on?' on':'')+'" data-nwho="'+b+'" aria-pressed="'+(on?'true':'false')+'">'+BOTS[b]+'</button>'};
    return '<form class="nact-form" data-nf="give"><label class="nlab">交給誰</label><div class="nwhos">'+pri.map(function(b,i){return chip(b,i===0)}).join('')+'</div><p class="nlab">其他隻</p><div class="nwhos">'+sec.map(function(b){return chip(b,false)}).join('')+'</div><input name="why" maxlength="80" placeholder="補一句要他做什麼（可以空白）" autocomplete="off"><div class="nact-row"><button type="button" class="nab" data-na="cancel">取消</button><button type="submit" class="nab nab-ok">交出去</button></div></form>'}
  function toast(m){var t=document.getElementById('nToast');if(!t){t=document.createElement('div');t.id='nToast';t.setAttribute('role','status');document.body.appendChild(t)}t.textContent=m;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(function(){t.classList.remove('on')},2600)}
  function record(d,r){var o=store();r.at=Date.now();r.kind=d.dataset.kind;o[d.dataset.ask]=r;save(o);d.innerHTML=doneHTML(r);
    var f=d.querySelector('[data-na=undo]');if(f)f.focus({preventScroll:true})}
  function decorate(){
    RULES.forEach(function(R){document.querySelectorAll(R.sel).forEach(function(e){
      if(e.querySelector(':scope > .nact')||e.closest('.nact'))return;
      var t=(e.textContent||'').replace(/\s+/g,' ');
      if(R.test&&!R.test(e,t))return;
      if(/已完成|已收款/.test(t.slice(0,30))&&R.k==='proj')return;
      e.classList.add('nask');e.appendChild(bar(e,R.k));
    })});
  }
  var q=0;new MutationObserver(function(){if(q)return;q=requestAnimationFrame(function(){q=0;decorate()})}).observe(document.documentElement,{childList:true,subtree:true});
  document.addEventListener('DOMContentLoaded',decorate);
  document.addEventListener('click',function(ev){
    var b=ev.target.closest&&ev.target.closest('[data-na],[data-nwho]');if(!b)return;
    var d=b.closest('.nact');if(!d)return;ev.preventDefault();ev.stopPropagation();
    if(b.dataset.nwho){b.parentNode.closest('form').querySelectorAll('.nwho').forEach(function(x){x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b?'true':'false')});return}
    var a=b.dataset.na;
    if(a==='ok')return record(d,{v:'ok'});
    if(a==='back'){d.innerHTML=backHTML();d.querySelector('input').focus();return}
    if(a==='give'){d.innerHTML=giveHTML(d.dataset.pri.split(','));return}
    if(a==='cancel'){d.innerHTML=barHTML();return}
    if(a==='undo'){var o=store();delete o[d.dataset.ask];save(o);d.innerHTML=barHTML();return}
  },true);
  document.addEventListener('submit',function(ev){
    var f=ev.target;if(!f.closest||!f.closest('.nact'))return;ev.preventDefault();ev.stopPropagation();
    var d=f.closest('.nact'),why=(f.elements.why&&f.elements.why.value||'').trim();
    if(f.dataset.nf==='back')return record(d,{v:'back',why:why});
    var on=f.querySelector('.nwho.on');record(d,{v:'give',to:on?on.dataset.nwho:d.dataset.pri.split(',')[0],why:why});
  },true);
  // 這三顆按鈕本身不觸發「整列都能點」
})();
