/* 逐流 v245（2026-11-30）：從 11/26 作品冊帶進來的兩樣會動的設定
   1. 按住手感（作品冊 p-feel「按住刪掉這筆」）：會刪掉、拿掉資料的按鈕要按住 0.8 秒才算數，放手就取消；
      按下去馬上有一條填滿的底色回應。點一下只提示「要按住」，不會刪。做完以後原本的復原提示照舊出現，留 10 秒（見 app.js toast）。
      不套用：付款、繳費、收款（錢的流程照舊）、要輸入完整案名的徹底刪除（pkill／ppurge 本來就有更強的確認）、步驟編輯器裡還沒存的拿掉（stdel）。
   2. 跟著時間變的天空（作品冊 p-sky 那頁的夜空底）：暮光外觀的光場顏色依台北時間一分一分漸變（深夜、清晨、白天、黃昏、晚上）。
      每個顏色都壓在白字對比 4.5:1 以上（相對亮度 ≤ 0.18）；顏色是一分鐘換一次的靜態值、不做動畫，所以「減少動態效果」的人也不會看到東西在動。
      網址加 ?sky=18.5 可以指定時刻（截圖、檢查用）；localStorage zl.sky=off 會回到原本固定的黃昏色。
   不碰 bot_face、後端、API。 */
(function(){
'use strict';
var RM=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)');
/* ---------- 1. 按住手感 ---------- */
var HOLD_ACTS={del:1,tdel:1,wishdel:1,routdel:1,gdrop:1,ltdel:1,ldel:1};
var HOLD_MS=800;
function holdable(el){if(!el||el.disabled)return false;var a=el.dataset.act;if(HOLD_ACTS[a])return true;
  return a==='pst'&&/\|del$/.test(el.dataset.id||'');}
var cur=null,timer=0,passing=null;
function mark(root){(root||document).querySelectorAll('[data-act]').forEach(function(el){if(holdable(el)&&!el.classList.contains('zh-hold')){el.classList.add('zh-hold');el.setAttribute('aria-description','按住 0.8 秒才會刪掉，放手就取消');}})}
function start(el,e){if(cur)return;cur=el;el.style.setProperty('--hold-ms',HOLD_MS+'ms');el.classList.add('zh-on');
  try{navigator.vibrate&&navigator.vibrate(8)}catch(_){}
  timer=setTimeout(function(){var t=cur;stop();if(!t||!t.isConnected)return;t.classList.add('zh-done');setTimeout(function(){t.classList.remove('zh-done')},400);
    try{navigator.vibrate&&navigator.vibrate([12,40,18])}catch(_){}
    passing=t;t.click();passing=null},HOLD_MS)}
function stop(){clearTimeout(timer);if(cur)cur.classList.remove('zh-on');cur=null}
function hint(el){el.classList.remove('zh-nudge');void el.offsetWidth;el.classList.add('zh-nudge');
  var tm=document.getElementById('toastMsg'),t=document.getElementById('toast'),u=document.getElementById('toastUndo');
  if(tm&&t){tm.textContent='要刪就按住 0.8 秒，放手就取消';if(u)u.hidden=true;t.classList.remove('u','u10');t.classList.add('in');clearTimeout(hint.t);hint.t=setTimeout(function(){t.classList.remove('in')},2200)}}
document.addEventListener('pointerdown',function(e){if(e.button>0)return;var el=e.target.closest&&e.target.closest('[data-act]');if(!holdable(el))return;mark(el.parentNode);start(el,e)},true);
['pointerup','pointercancel','pointerleave'].forEach(function(t){document.addEventListener(t,function(e){if(cur&&(t!=='pointerleave'||e.target===cur))stop()},true)});
document.addEventListener('pointermove',function(e){if(!cur)return;var r=cur.getBoundingClientRect();if(e.clientX<r.left-12||e.clientX>r.right+12||e.clientY<r.top-12||e.clientY>r.bottom+12)stop()},true);
document.addEventListener('click',function(e){var el=e.target.closest&&e.target.closest('[data-act]');if(!holdable(el))return;if(passing===el)return;
  e.stopImmediatePropagation();e.preventDefault();hint(el)},true);
document.addEventListener('keydown',function(e){if((e.key==='Enter'||e.key===' ')&&holdable(document.activeElement)){e.preventDefault();if(!e.repeat)start(document.activeElement,e)}},true);
document.addEventListener('keyup',function(e){if((e.key==='Enter'||e.key===' ')&&cur)stop()},true);
document.addEventListener('contextmenu',function(e){if(cur)e.preventDefault()},true);
new MutationObserver(function(){mark()}).observe(document.documentElement,{childList:true,subtree:true});
/* ---------- 2. 跟著時間變的天空 ---------- */
// 每個時刻五個色階（中心→外圈），17 點那組就是原本暮光的顏色。
var SKY=[
 [0,  ['#33407e','#25306a','#18204f','#0d1438','#02041a']],
 [4.5,['#3c3f86','#2c3171','#1f2558','#121a40','#03061f']],
 [6,  ['#b0607a','#7a4a86','#4a3a7c','#24295e','#050c34']],
 [8,  ['#3f7cb8','#30639e','#244c84','#183868','#061a44']],
 [12, ['#3a86c4','#2c6eaa','#20568e','#163f72','#06204c']],
 [15.5,['#4a78b0','#3b5f98','#2e4880','#1d3264','#04123c']],
 [17, ['#c386ab','#855a92','#543c7b','#29285e','#00052e']],
 [18.5,['#c0604a','#8a3e66','#52306a','#28214f','#040826']],
 [20, ['#5c4596','#43367c','#2c2a64','#1a1a4a','#03051e']],
 [24, ['#33407e','#25306a','#18204f','#0d1438','#02041a']]];
function hx(c){return [1,3,5].map(function(i){return parseInt(c.substr(i,2),16)})}
function lin(v){v/=255;return v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4)}
function lum(rgb){return .2126*lin(rgb[0])+.7152*lin(rgb[1])+.0722*lin(rgb[2])}
var MAXL=.18; // 白字（#fff）對比 ≥ (1.05)/(0.18+0.05)=4.57
function clampL(rgb){var k=1;while(lum(rgb.map(function(v){return v*k}))>MAXL&&k>.2)k-=.02;return rgb.map(function(v){return Math.round(v*k)})}
function mix(a,b,t){var A=hx(a),B=hx(b);return A.map(function(v,i){return v+(B[i]-v)*t})}
function hourNow(){var q=new URLSearchParams(location.search).get('sky');if(q!=null&&q!==''&&!isNaN(+q))return ((+q)%24+24)%24;
  try{var p=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Taipei',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date());var h=0,m=0;p.forEach(function(x){if(x.type==='hour')h=+x.value;if(x.type==='minute')m=+x.value});return h+m/60}catch(_){var d=new Date();return d.getHours()+d.getMinutes()/60}}
function phase(h){return h<4.5?'深夜':h<7?'清晨':h<11?'早上':h<15.5?'白天':h<18?'黃昏':h<20?'傍晚':'晚上'}
function paint(){var R=document.documentElement;
  var off=false;try{off=localStorage.getItem('zl.sky')==='off'}catch(_){}
  if(off){['0','1','2','3','4'].forEach(function(i){R.style.removeProperty('--sky'+i)});delete R.dataset.sky;return}
  var h=hourNow(),i=0;while(i<SKY.length-2&&h>=SKY[i+1][0])i++;var a=SKY[i],b=SKY[i+1],t=(h-a[0])/(b[0]-a[0]);
  a[1].forEach(function(c,k){var rgb=clampL(mix(c,b[1][k],t));R.style.setProperty('--sky'+k,'rgb('+rgb.join(',')+')')});
  R.dataset.sky=phase(h);}
paint();setInterval(paint,60000);document.addEventListener('visibilitychange',function(){if(!document.hidden)paint()});
window.__zlFeel={paint:paint,holdActs:Object.keys(HOLD_ACTS),reduced:function(){return !!(RM&&RM.matches)}};
})();
