/* Mike Adelholm — kortet åbner undersiden.

   Forsidens to store kort (blå → Styrke & performance, grøn → Smerter &
   genoptræning) vokser fra kortets egen plads til hele skærmen. Farven skifter
   undervejs fra kortets mættede gradient til undersidens egen baggrund i det
   aktive tema, og så tones den rigtige side ind.

   Ekstern fil, ikke inline: CSP'ens script-src tillader ikke 'unsafe-inline'.
   Ikke defer: på undersiden skal dækket males, før browseren når at vise
   siden. Alt er progressiv forbedring — uden JS, med Ctrl/Cmd-klik eller med
   prefers-reduced-motion åbner linket helt normalt. */
(function () {
  var KEY = 'ma-page-open';
  var DUR = 720;
  var EASE = 'cubic-bezier(.7,0,.2,1)';
  var doc = document.documentElement;

  /* Undersidernes baggrund (--ink-950) pr. tema. Skal følge "Univers"-blokken
     i hver sides data-page-css. */
  var PAGES = {
    'styrke-performance.dc.html': { dark: '#060d1d', light: '#f2f6fc' },
    'smerter-genoptraening.dc.html': { dark: '#05110c', light: '#f1f8f3' }
  };

  function theme() {
    return doc.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  }
  function reducedMotion() {
    try { return window.matchMedia('(prefers-reduced-motion:reduce)').matches; }
    catch (err) { return false; }
  }
  function remove(el) { if (el && el.parentNode) el.parentNode.removeChild(el); }
  function leaving() { return document.getElementById('ma-open-out'); }

  /* ── Ankomst: dæk siden med det samme, ton den ud, når indholdet er klar ── */
  function arrive() {
    var raw = null;
    try { raw = sessionStorage.getItem(KEY); sessionStorage.removeItem(KEY); } catch (err) { return; }
    if (!raw) return;
    var data;
    try { data = JSON.parse(raw); } catch (err) { return; }
    if (!data || !data.c || Date.now() - data.t > 8000) return;
    if (reducedMotion()) return;

    var cover = document.createElement('div');
    cover.id = 'ma-open-in';
    cover.setAttribute('aria-hidden', 'true');
    cover.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;z-index:2147483000;' +
      'pointer-events:none;background:' + data.c + ';opacity:1;';
    doc.appendChild(cover);

    var done = false;
    var start = Date.now();
    function fade() {
      if (done) return;
      done = true;
      var a = cover.animate ? cover.animate([{ opacity: 1 }, { opacity: 0 }],
        { duration: 420, easing: 'ease-out', fill: 'forwards' }) : null;
      if (a) a.onfinish = function () { remove(cover); };
      else remove(cover);
      setTimeout(function () { remove(cover); }, 700);
    }
    function ready() {
      var root = document.getElementById('dc-root');
      return !!(root && root.firstElementChild);
    }
    function poll() {
      if (done) return;
      var waited = Date.now() - start;
      if ((ready() && waited > 140) || waited > 2000) fade();
      else setTimeout(poll, 40);
    }
    /* Sikkerhedsnet: dækket må aldrig blive stående. */
    setTimeout(fade, 2400);
    poll();
  }

  /* ── Afgang: kortet vokser til hele skærmen ── */
  function depart(card, href, colour) {
    var r = card.getBoundingClientRect();
    var cs = getComputedStyle(card);
    var radius = cs.borderTopLeftRadius || '24px';
    var gradient = cs.backgroundImage && cs.backgroundImage !== 'none'
      ? cs.backgroundImage : cs.backgroundColor;

    var wrap = document.createElement('div');
    wrap.id = 'ma-open-out';
    wrap.setAttribute('aria-hidden', 'true');
    wrap.style.cssText = 'position:fixed;z-index:2147483000;overflow:hidden;' +
      'left:' + r.left + 'px;top:' + r.top + 'px;width:' + r.width + 'px;height:' + r.height + 'px;' +
      'border-radius:' + radius + ';background:' + colour + ';will-change:left,top,width,height,border-radius;';

    var top = document.createElement('div');
    top.style.cssText = 'position:absolute;left:0;top:0;right:0;bottom:0;background:' + gradient + ';';
    wrap.appendChild(top);
    doc.appendChild(wrap);

    function go() {
      try { sessionStorage.setItem(KEY, JSON.stringify({ c: colour, t: Date.now() })); } catch (err) { /* privat browsing */ }
      window.location.assign(href);
    }

    if (!wrap.animate) { go(); return; }

    var vw = window.innerWidth, vh = window.innerHeight;
    var grow = wrap.animate([
      { left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px', borderRadius: radius },
      { left: '0px', top: '0px', width: vw + 'px', height: vh + 'px', borderRadius: '0px' }
    ], { duration: DUR, easing: EASE, fill: 'forwards' });
    top.animate([{ opacity: 1 }, { opacity: 0 }],
      { duration: DUR * 0.85, easing: 'ease-in-out', fill: 'forwards' });
    grow.onfinish = go;
    grow.oncancel = go;
  }

  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (reducedMotion() || leaving()) return;
    var card = e.target && e.target.closest ? e.target.closest('a[data-blue][href],a[data-green][href]') : null;
    if (!card || card.target === '_blank' || card.hasAttribute('download')) return;
    var href = card.getAttribute('href');
    var page = PAGES[href];
    if (!page) return;
    e.preventDefault();
    depart(card, href, page[theme()]);
  });

  /* Tilbage-knappen kan gendanne forsiden fra bfcache med dækket på. */
  window.addEventListener('pageshow', function (e) {
    if (e.persisted) remove(leaving());
  });

  arrive();
})();
