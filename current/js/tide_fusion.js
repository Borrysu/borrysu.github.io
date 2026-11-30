/* 逐流節奏區暫時套鬆鬆版：不改 bot_face.js。拿掉同步字樣，條列視覺跟他一樣。 */
(function () {
  'use strict';
  document.documentElement.classList.add('tfuse');
  if (!window.__tfIds) window.__tfIds = [];

  var BANDS = '<svg class="tf-bands" viewBox="0 0 170 170" aria-hidden="true"><line class="b0" x1="96" y1="20" x2="14" y2="96"/><line class="b1" x1="118" y1="42" x2="10" y2="142"/><line class="b2" x1="140" y1="64" x2="56" y2="142"/><line class="b3" x1="160" y1="88" x2="104" y2="140"/></svg>';
  var PROG = '<svg class="tf-prog-ring" viewBox="0 0 256 116" preserveAspectRatio="none" aria-hidden="true"><rect x="1.5" y="1.5" width="253" height="113" rx="10.5" pathLength="100" stroke-dasharray="100 100"/></svg>';
  var ICO_PAUSE = '<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="2.4" y="2" width="2.6" height="8" rx="1" fill="currentColor"/><rect x="7" y="2" width="2.6" height="8" rx="1" fill="currentColor"/></svg>';
  var ICO_PLAY = '<svg viewBox="0 0 12 12" aria-hidden="true"><polygon points="3,2 10,6 3,10" fill="currentColor"/></svg>';
  var SYNC_RE = /逐流剛按了開始|來自逐流|與逐流同步|已同步|\d{1,2}:\d{2}\s*同步/;

  function wants() {
    return Array.prototype.slice.call(document.querySelectorAll('.ckbox .cklist .ck.want'));
  }
  function openRows() {
    return wants().filter(function (li) { return !li.classList.contains('done'); });
  }
  function songDur(m) {
    m = Math.round(+m || 0);
    if (m <= 0) return '';
    if (m >= 60) {
      var h = m / 60;
      var s = (m % 60 === 0) ? String(m / 60) : String(Math.round(h * 10) / 10);
      return s + ' 小時';
    }
    return m + ' 分';
  }
  function songSum(m) {
    m = Math.round(+m || 0);
    if (m <= 0) return '0 分';
    if (m < 60) return m + ' 分';
    var h = Math.floor(m / 60), r = m % 60;
    return r ? (h + ' 小時 ' + r + ' 分') : (h + ' 小時');
  }
  function parseDur(t) {
    t = (t || '').trim();
    var m;
    m = t.match(/^(\d+(?:\.\d+)?)\s*小時(?:\s*(\d+)\s*分)?/);
    if (m) return Math.round(parseFloat(m[1]) * 60) + (+m[2] || 0);
    m = t.match(/^(\d+(?:\.\d+)?)h(?:\s*(\d+)\s*m)?$/i);
    if (m) return Math.round(parseFloat(m[1]) * 60) + (+m[2] || 0);
    m = t.match(/^(\d+)\s*分/);
    if (m) return +m[1];
    m = t.match(/^(\d+)\s*m$/i);
    if (m) return +m[1];
    return 0;
  }
  function minutesOf(li) {
    var id = li && li.dataset && li.dataset.wid;
    if (id && typeof window.__tfDurMin === 'function') {
      try {
        var n = window.__tfDurMin(id);
        if (n && typeof n === 'object' && +n.m) return +n.m;
        if (typeof n === 'number' && n) return n;
      } catch (e) {}
    }
    var dur = li.querySelector('.ckdur, .tf-du');
    return parseDur(dur ? dur.textContent : '');
  }
  function syncFromDomNumbers() {
    var live = {};
    openRows().forEach(function (li) { live[li.dataset.wid] = li; });
    window.__tfIds = (window.__tfIds || []).filter(function (id) { return live[id]; });
  }
  function totalMin() {
    var map = {};
    openRows().forEach(function (li) { map[li.dataset.wid] = minutesOf(li); });
    return (window.__tfIds || []).reduce(function (s, id) { return s + (map[id] || 0); }, 0);
  }
  function labelFocus() {
    var b = document.querySelector('.ckbox .ckfoc[data-act="ckfocus"]');
    if (!b) return;
    var n = (window.__tfIds || []).length;
    var tot = totalMin();
    var want = n ? ('專注 ' + n + ' 件・' + songSum(tot)) : '專注';
    var texts = [];
    b.childNodes.forEach(function (x) { if (x.nodeType === 3) texts.push(x); });
    if (texts.length) {
      texts[0].textContent = want;
      for (var i = 1; i < texts.length; i++) texts[i].textContent = '';
    } else {
      b.appendChild(document.createTextNode(want));
    }
  }
  function relabelDur() {
    wants().forEach(function (li) {
      var d = li.querySelector('.ckdur');
      var m = minutesOf(li);
      if (!m && d) m = parseDur(d.textContent);
      if (!m) return;
      var s = songDur(m);
      if (d) {
        if (s && d.textContent !== s) d.textContent = s;
        return;
      }
      /* 已完成列原本沒有時長鈕，補一顆鬆鬆樣式的純文字，跟他一樣右邊還是有「30 分」 */
      var du = li.querySelector('.tf-du');
      if (!du) {
        du = document.createElement('span');
        du.className = 'tf-du';
        li.appendChild(du);
      }
      if (du.textContent !== s) du.textContent = s;
    });
    var pop = document.querySelector('.ckdurp');
    if (!pop) return;
    pop.querySelectorAll('button').forEach(function (btn) {
      var t = (btn.textContent || '').trim();
      var s = t
        .replace(/^(\d+(?:\.\d+)?)h$/, function (_, h) { return h + ' 小時'; })
        .replace(/^(\d+)m$/, function (_, n) { return n + ' 分'; });
      if (s !== t) btn.textContent = s;
    });
  }
  function ensureShell() {
    var box = document.querySelector('.ckbox');
    if (!box) return;
    var list = box.querySelector('.cklist');
    if (!list) return;
    var wrap = list.parentElement;
    if (!wrap.classList.contains('tf-list')) {
      wrap = document.createElement('div');
      wrap.className = 'tf-list';
      list.parentNode.insertBefore(wrap, list);
      wrap.appendChild(list);
    }
    var lh = wrap.querySelector('.tf-lh');
    if (!lh) {
      lh = document.createElement('div');
      lh.className = 'tf-lh';
      lh.innerHTML = '<b>今日節奏</b>';
      wrap.insertBefore(lh, list);
    } else if (SYNC_RE.test(lh.textContent || '')) {
      lh.innerHTML = '<b>今日節奏</b>';
    }
    var doneLab = Array.prototype.slice.call(document.querySelectorAll('.ckbox .ckh small, .ckbox h2 small, .ckbox small')).find(function (el) {
      return /做完/.test(el.textContent || '');
    });
    if (doneLab) {
      var right = lh.querySelector('.tf-lh-r');
      if (!right) {
        right = document.createElement('span');
        right.className = 'tf-lh-r';
        lh.appendChild(right);
      }
      var tx = (doneLab.textContent || '').trim();
      if (right.textContent !== tx) right.textContent = tx;
    }
  }
  function paintPicks() {
    syncFromDomNumbers();
    var ids = window.__tfIds || [];
    wants().forEach(function (li) {
      var bx = li.querySelector('.ckbx');
      var pk = li.querySelector('.tf-pick');
      if (!pk) {
        pk = document.createElement('button');
        pk.type = 'button';
        pk.className = 'tf-pick';
        pk.innerHTML = '<i aria-hidden="true"></i><span></span>';
        pk.addEventListener('click', onPick);
        if (bx && bx.parentNode === li) li.insertBefore(pk, bx);
        else li.insertBefore(pk, li.firstChild);
      }
      var done = li.classList.contains('done');
      if (done) {
        delete pk.dataset.n;
        pk.removeAttribute('aria-pressed');
        pk.setAttribute('aria-label', '已完成');
        pk.disabled = true;
        li.classList.remove('tf-on');
        var ordDone = li.querySelector('.tf-ord');
        if (ordDone) ordDone.remove();
        return;
      }
      pk.disabled = false;
      var id = li.dataset.wid;
      var i = ids.indexOf(id);
      var m = li.querySelector('.ckm') || li;
      var ord = li.querySelector('.tf-ord');
      if (i >= 0) {
        pk.dataset.n = String(i + 1);
        pk.setAttribute('aria-pressed', 'true');
        pk.setAttribute('aria-label', '第 ' + (i + 1) + ' 件，點了取消選取');
        li.classList.add('tf-on');
        if (!li.classList.contains('cknow')) {
          if (!ord) {
            ord = document.createElement('span');
            ord.className = 'tf-ord';
            m.appendChild(ord);
          }
          if (ord.textContent !== String(i + 1)) ord.textContent = String(i + 1);
        } else if (ord) ord.remove();
      } else {
        delete pk.dataset.n;
        pk.setAttribute('aria-pressed', 'false');
        pk.setAttribute('aria-label', '選這件來專注');
        if (!li.classList.contains('cknow')) li.classList.remove('tf-on');
        if (ord) ord.remove();
      }
    });
  }
  function onPick(e) {
    e.preventDefault();
    e.stopPropagation();
    if (document.body.classList.contains('fselmode')) { paintPicks(); labelFocus(); return; }
    var li = e.currentTarget.closest('.ck.want');
    if (!li || li.classList.contains('done')) return;
    var id = li.dataset.wid;
    if (typeof window.__tfToggle === 'function') {
      window.__tfToggle(id);
    } else {
      var i = (window.__tfIds || []).indexOf(id);
      if (i >= 0) window.__tfIds.splice(i, 1);
      else window.__tfIds.push(id);
    }
    paintPicks();
    labelFocus();
    tagCurrent();
    prog();
  }
  function tagCurrent() {
    wants().forEach(function (li) {
      var tag = li.querySelector('.tf-tag');
      if (li.classList.contains('cknow')) {
        if (!tag) {
          tag = document.createElement('span');
          tag.className = 'tf-tag';
          tag.textContent = '這輪';
          var m = li.querySelector('.ckm');
          if (m) m.appendChild(tag);
          else li.appendChild(tag);
        }
        var ord = li.querySelector('.tf-ord');
        if (ord) ord.remove();
        li.classList.add('tf-on');
      } else if (tag) tag.remove();
    });
  }
  function prog() {
    var box = document.querySelector('.ckbox');
    if (!box) return;
    var list = box.querySelector('.cklist');
    if (!list) return;
    var rows = wants();
    var done = rows.filter(function (li) { return li.classList.contains('done'); }).length;
    var cur = rows.findIndex(function (li) { return li.classList.contains('cknow'); });
    var el = box.querySelector('.tf-prog');
    if (!el) {
      el = document.createElement('div');
      el.className = 'tf-prog';
      el.innerHTML = '<span class="tf-dots" aria-hidden="true"></span><span class="tf-frac"></span><span class="sp"></span><span class="tf-prog-n"></span>';
    }
    var wrap = box.querySelector('.tf-list');
    var after = wrap || list;
    if (el.previousElementSibling !== after) after.after(el);
    var dots = el.querySelector('.tf-dots');
    var html = '';
    rows.forEach(function (li, i) {
      var cls = li.classList.contains('done') ? 'done' : (i === cur ? 'on' : '');
      html += '<i class="' + cls + '"></i>';
    });
    if (dots && dots.innerHTML !== html) dots.innerHTML = html;
    var frac = el.querySelector('.tf-frac');
    var fracTxt = (cur >= 0 ? (cur + 1) : Math.min(done + 1, rows.length)) + '／' + rows.length;
    if (frac && frac.textContent !== fracTxt) frac.textContent = fracTxt;
    var n = el.querySelector('.tf-prog-n');
    var txt = '今天完成 ' + done + ' 輪';
    if (n && n.textContent !== txt) n.textContent = txt;
    var log = box.querySelector('.ckft .ckflog') || el.querySelector('.ckflog');
    if (log && log.parentNode !== el) el.appendChild(log);
    if (log) {
      var lab = (log.textContent || '').replace(/[›>]\s*$/, '').trim();
      if (lab && log.childNodes.length === 1 && log.firstChild.nodeType === 3 && log.textContent !== lab) log.textContent = lab;
    }
  }
  function enhanceHero() {
    var o = document.getElementById('fov');
    if (!o || o.classList.contains('fmin') || o.classList.contains('fvlog')) return;
    if (!o.querySelector('#fvc')) return;
    var head = o.querySelector('.fvt span');
    var headT = (head && head.textContent) || '';
    if (/專注結束|專注紀錄/.test(headT)) return;
    var hero = o.querySelector('.fvr');
    if (!hero) return;
    if (!hero.querySelector('.tf-bands')) hero.insertAdjacentHTML('afterbegin', BANDS);
    if (!hero.querySelector('.tf-prog-ring')) hero.insertAdjacentHTML('afterbegin', PROG);
    var el = hero.querySelector('.tf-round');
    var m = /第\s*(\d+)\s*／\s*(\d+)\s*件/.exec(headT);
    var top = '';
    if (/休息/.test(headT)) top = headT.replace(/^休息中/, '休息').replace('・', '・');
    else if (m) top = '專注・第 ' + m[1] + '／' + m[2] + ' 件';
    if (top) {
      if (!el) {
        el = document.createElement('div');
        el.className = 'tf-round';
        hero.appendChild(el);
      }
      if (el.textContent !== top) el.textContent = top;
    }
    var nm = o.querySelector('.fvn');
    if (nm && nm.parentNode !== hero) hero.appendChild(nm);
    var meta = o.querySelector('.fvp');
    if (meta && meta.parentNode === hero) { /* keep hidden via css */ }
    var paused = false;
    var pb = o.querySelector('[data-f="pause"]');
    if (pb) {
      var pt = (pb.textContent || '') + (pb.getAttribute('aria-label') || '');
      paused = /繼續|開始/.test(pt) && !/暫停/.test(pt);
    }
    var act = hero.querySelector('.tf-hact');
    if (!act) {
      act = document.createElement('span');
      act.className = 'tf-hact';
      hero.appendChild(act);
    }
    var wantAct = paused ? (ICO_PLAY + '按一下繼續') : (ICO_PAUSE + '按一下暫停');
    if (act.dataset.k !== (paused ? 'go' : 'pause')) {
      act.dataset.k = paused ? 'go' : 'pause';
      act.innerHTML = wantAct;
    }
    var arc = document.getElementById('fva');
    var rect = hero.querySelector('.tf-prog-ring rect');
    if (arc && rect) {
      var total = parseFloat((arc.getAttribute('stroke-dasharray') || '339.3').split(/[\s,]/)[0]) || 339.3;
      var off = parseFloat(arc.getAttribute('stroke-dashoffset') || '0') || 0;
      var pct = Math.max(0, Math.min(100, 100 * (1 - off / total)));
      var dash = pct.toFixed(2) + ' 100';
      if (rect.getAttribute('stroke-dasharray') !== dash) rect.setAttribute('stroke-dasharray', dash);
    }
    o.querySelectorAll('.fvq li').forEach(function (li) {
      var nx = (li.textContent || '').replace(/\u30fb(\d+(?:\.\d+)?)h$/, function (_, h) { return '\u30fb' + h + ' 小時'; });
      if (nx !== li.textContent) li.textContent = nx;
    });
  }
  function stripSync() {
    var roots = document.querySelectorAll('.ckbox, #fov, .nstrip');
    roots.forEach(function (root) {
      if (!root) return;
      Array.prototype.slice.call(root.querySelectorAll('span,small,b,p,div,button')).forEach(function (el) {
        if (el.childElementCount) return;
        var t = (el.textContent || '').trim();
        if (!t || !SYNC_RE.test(t)) return;
        if (t === '今日節奏・來自逐流' || /來自逐流/.test(t)) {
          el.textContent = t.replace(/・?來自逐流/g, '').replace(/^\s*・\s*/, '') || '今日節奏';
          return;
        }
        el.textContent = t.replace(SYNC_RE, '').replace(/[・·]\s*$/, '').trim();
        if (!el.textContent) el.hidden = true;
      });
    });
  }

  function styleArrange() {
    var b = document.querySelector('.ckbox .ckarr[data-act="ckarrange"]');
    if (!b) return;
    var svg = b.querySelector('svg');
    if (svg && svg.getAttribute('data-tf') === 'clock') return;
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" data-tf="clock" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.25"/><path d="M12 7.75V12l3.1 2"/></svg>安排';
  }
  function apply() {
    ensureShell();
    relabelDur();
    paintPicks();
    labelFocus();
    tagCurrent();
    prog();
    enhanceHero();
    stripSync();
    styleArrange();
  }
  var busy = 0;
  function run() {
    if (busy) return;
    busy = 1;
    try { apply(); } finally { busy = 0; mo && mo.takeRecords && mo.takeRecords(); }
  }
  var mo = new MutationObserver(run);
  function start() {
    mo.observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    run();
  }
  if (document.body) start();
  else document.addEventListener('DOMContentLoaded', start);
  setInterval(run, 800);
})();
