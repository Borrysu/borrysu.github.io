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
  function onScroll(){if(!q)q=requestAnimationFrame(function(){q=0;stuck()})}
  addEventListener('scroll',onScroll,{passive:true});
  if(window.MutationObserver){
    new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-skin']});
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',function(){stuck();theme()});
  else {stuck();theme()}
})();
