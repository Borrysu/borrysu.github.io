/* 逐流頂部（皮皮 12/01）：捲動超過 8px 才給標題列加霧面（.is-stuck）。
   同時把 theme-color、color-scheme 跟目前外觀的 --bg 對齊，避免亮色時狀態列還是近黑色。
   只動畫面，不碰資料、不改 bot_face。 */
(function(){
  var t=document.getElementById('top');
  var on=false,q=0;
  function stuck(){
    if(!t) t=document.getElementById('top');
    if(!t) return;
    var s=(window.scrollY||document.documentElement.scrollTop)>8;
    if(s!==on){on=s;t.classList.toggle('is-stuck',s)}
  }
  function theme(){
    var root=document.documentElement;
    var bg=getComputedStyle(root).getPropertyValue('--bg').trim()||'#07060d';
    if(/^#|^rgb|^hsl/.test(bg)){
      var m=document.querySelector('meta[name="theme-color"]');
      if(m) m.setAttribute('content', bg);
    }
    var cs=document.querySelector('meta[name="color-scheme"]');
    if(cs){
      var ink=getComputedStyle(root).getPropertyValue('--ink').trim()||'#fff';
      function lum(c){
        var r,g,b;
        if(c[0]==='#'){
          var h=c.slice(1);
          if(h.length===3)h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
          r=parseInt(h.slice(0,2),16)/255;g=parseInt(h.slice(2,4),16)/255;b=parseInt(h.slice(4,6),16)/255;
        }else{
          var n=c.match(/[\d.]+/g)||[255,255,255];
          r=(+n[0])/255;g=(+n[1])/255;b=(+n[2])/255;
        }
        var a=[r,g,b].map(function(v){return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});
        return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];
      }
      cs.setAttribute('content', lum(ink)>0.5?'dark':'light');
    }
  }
  /* v249.2：編修工具列（#mkBar，固定在標題列下面）開著時，量它比標題列多出多少，讓頁面頂端讓出那段，不蓋住「晚安，老大」 */
  var mq=0;
  function mkpad(){
    mq=0;var root=document.documentElement,b=document.getElementById('mkBar');
    if(!t) t=document.getElementById('top');
    if(!b||!t){root.style.removeProperty('--mkpad');return}
    var p=Math.max(0,Math.round(b.getBoundingClientRect().bottom-t.getBoundingClientRect().height+8));
    root.style.setProperty('--mkpad',p+'px');
  }
  /* v249.3：卡片開著時的「編修」浮鈕（#mkFab）對齊到標題列那顆編修鈕的正中，看起來就是同一顆 */
  function fabpos(){var f=document.getElementById('mkFab'),k=document.getElementById('mkBtn');if(!f||!k)return;
    var r=k.getBoundingClientRect();if(!r.width)return;var fw=f.offsetWidth||r.width;
    f.style.left=Math.round(r.left+r.width/2-fw/2)+'px';f.style.right='auto';f.style.top=Math.round(r.top+r.height/2-(f.offsetHeight||32)/2)+'px'}
  function mkq(){if(!mq)mq=requestAnimationFrame(function(){mkpad();fabpos()})}
  if(window.MutationObserver){
    new MutationObserver(mkq).observe(document.body||document.documentElement,{childList:true,subtree:false});
    new MutationObserver(mkq).observe(document.documentElement,{attributes:true,attributeFilter:['class']});
  }
  addEventListener('resize',mkq);
  /* v249.3：量標題列實際高度給離線條當基準（--toph）；量不到就不設，CSS 退回 57px */
  function toph(){if(!t) t=document.getElementById('top');if(!t) return;var h=t.offsetHeight;if(h>0) document.documentElement.style.setProperty('--toph',h+'px')}
  if(window.ResizeObserver){var ro=new ResizeObserver(toph);var hook=function(){if(!t) t=document.getElementById('top');if(t) ro.observe(t)};if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',hook);else hook()}
  addEventListener('resize',toph);
  function onScroll(){if(!q)q=requestAnimationFrame(function(){q=0;stuck()})}
  addEventListener('scroll',onScroll,{passive:true});
  if(window.MutationObserver){
    new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-skin']});
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',function(){stuck();theme();toph()});
  else {stuck();theme();toph()}
})();

/* 鎖雙指放大（老大 12/01 05:34 拍板：兩個頁面都不要能放大）。iOS 會忽略 viewport 的 user-scalable=no，所以再擋 gesture 事件與兩指以上的 touchmove；一指捲動、點按不受影響 */
(function(){var no=function(e){e.preventDefault()};document.addEventListener('gesturestart',no,{passive:false});document.addEventListener('gesturechange',no,{passive:false});document.addEventListener('gestureend',no,{passive:false});document.addEventListener('touchmove',function(e){if(e.touches&&e.touches.length>1)e.preventDefault()},{passive:false})})();
