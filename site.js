/* Mike Adelholm — delt sideadfærd: reveal-on-scroll, kurvetegning, søjlevækst,
   fotobånd, der tørres frem én gang. Alt er progressiv forbedring: uden JS vises
   indholdet som normalt. prefers-reduced-motion slår al bevægelse fra.

   Filen rydder også den pre-renderede reservekopi op — se bunden. */
(function () {
  var reduced = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
  var EASE = 'cubic-bezier(.16,1,.3,1)';

  /* Reservekopien fra tools/prerender.mjs er statisk markup. Den må hverken
     animeres eller gøres usynlig — den er alt, brugeren har at se på, indtil
     React er klar. */
  function skip(el) {
    return !!(el.closest && el.closest('#dc-prerender'));
  }

  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      show(e.target._maDraw || e.target);
      io.unobserve(e.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 }) : null;

  function show(el) {
    var kind = el.getAttribute('data-ma-kind');
    el.addEventListener('transitionend', function clear() {
      el.style.willChange = 'auto';
      el.removeEventListener('transitionend', clear);
      if (kind === 'reveal') {
        /* Giv elementet sin egen transition/transform tilbage, så hover-
           løftet i components.css (kort) kan tage over efter reveal. */
        el.style.transition = el.dataset.maTr || '';
        el.style.transform = el.dataset.maT || '';
        el.setAttribute('data-ma-done', '');
      }
    });
    if (kind === 'wipe') {
      el.setAttribute('data-ma-in', '');
      return;
    }
    if (kind === 'draw') {
      el.style.strokeDashoffset = '0';
    } else if (kind === 'grow') {
      el.style.transform = 'scaleY(1)';
      el.style.opacity = '1';
    } else {
      el.style.opacity = '1';
      el.style.transform = 'none';
    }
  }

  function prep(el, kind) {
    if (skip(el)) return false;
    if (el.dataset.maReady === '1') return false;
    el.dataset.maReady = '1';
    el.setAttribute('data-ma-kind', kind);
    if (reduced || !io) return false;
    return true;
  }

  function init() {
    document.querySelectorAll('[data-reveal]').forEach(function (el) {
      if (!prep(el, 'reveal')) return;
      var d = parseInt(el.getAttribute('data-reveal'), 10) || 0;
      /* Kun opacity og transform animeres. Den tidligere blur() kunne ikke
         køre på compositoren og tvang en genoptegning af hele elementet i
         hver frame. */
      el.dataset.maTr = el.style.transition;
      el.dataset.maT = el.style.transform;
      el.style.opacity = '0';
      el.style.transform = 'translateY(18px)';
      el.style.willChange = 'opacity, transform';
      el.style.transition = 'opacity .72s ' + EASE + ' ' + d + 'ms,transform .72s ' + EASE + ' ' + d + 'ms';
      io.observe(el);
    });

    document.querySelectorAll('[data-draw]').forEach(function (el) {
      if (!prep(el, 'draw')) return;
      var dur = parseInt(el.getAttribute('data-draw'), 10) || 1600;
      var d = parseInt(el.getAttribute('data-draw-delay'), 10) || 0;
      var len = 0;
      try { len = el.getTotalLength(); } catch (err) { return; }
      if (!len) return;
      el.style.strokeDasharray = len;
      el.style.strokeDashoffset = len;
      el.style.transition = 'stroke-dashoffset ' + dur + 'ms ' + EASE + ' ' + d + 'ms';
      /* En sti inde i en <mask> tegnes ikke selv og har ingen boks, som
         IntersectionObserver kan se — så den ydre svg observeres i stedet. */
      var host = el.closest('mask') ? el.ownerSVGElement : el;
      if (host !== el) host._maDraw = el;
      io.observe(host);
    });

    document.querySelectorAll('[data-grow]').forEach(function (el) {
      if (!prep(el, 'grow')) return;
      var d = parseInt(el.getAttribute('data-grow'), 10) || 0;
      el.style.transformOrigin = el.getAttribute('data-grow-origin') || 'bottom';
      el.style.transform = 'scaleY(0)';
      el.style.transition = 'transform .9s ' + EASE + ' ' + d + 'ms';
      io.observe(el);
    });

    /* Fotobånd (sektioner med aria-hidden og et billede) tørres frem én
       gang. Kun i Reacts træ — reservekopien står stille. */
    document.querySelectorAll('section[aria-hidden="true"] > div').forEach(function (el) {
      if (skip(el) || !el.querySelector('img') || el.hasAttribute('data-ma-wipe')) return;
      if (reduced || !io) return;
      el.setAttribute('data-ma-wipe', '');
      el.setAttribute('data-ma-kind', 'wipe');
      /* Rammen er klippet til nul højde, så observeren ville aldrig se den
         som synlig — sektionen udenom observeres i stedet. */
      var host = el.parentElement;
      host._maDraw = el;
      io.observe(host);
    });
  }

  /* ── Overdragelse fra pre-render til React ──────────────────────────────
     Serveren leverer den færdige side som statisk HTML i #dc-prerender, så
     der er noget at se og noget at læse for crawlere med det samme. Når
     dc-runtimet har renderet sit eget træ i #dc-root, fjernes reservekopien
     i samme frame — MutationObserveren kører, før browseren maler igen, så
     de to versioner aldrig ses samtidig. */
  function dropPrerender() {
    var pre = document.getElementById('dc-prerender');
    if (!pre) return true;
    var root = document.getElementById('dc-root');
    if (!root || !root.firstElementChild) return false;
    pre.remove();
    return true;
  }

  function watchHandover() {
    if (dropPrerender()) return;
    var mo = new MutationObserver(function () {
      if (dropPrerender()) mo.disconnect();
    });
    mo.observe(document.body, { childList: true, subtree: true });
    /* Kommer React aldrig, bliver reservekopien stående — den er brugbar.
       Så skal hero-ordet, som CSS holder skjult til animationen, også vises. */
    setTimeout(function () {
      if (document.getElementById('dc-prerender')) document.documentElement.classList.add('ma-pre-show');
    }, 2500);
  }

  /* ── FAQ: blød fold ud og ind ─────────────────────────────────────────
     <details> kan ikke animeres med CSS i alle browsere, så højden animeres
     her. Lytteren sidder på document og virker derfor også, efter at React
     har overtaget fra den pre-renderede kopi. Et klik midt i en animation
     vender den fra den højde, svaret har lige nu. */
  var FAQ_TIME = { duration: 380, easing: 'cubic-bezier(.22,.8,.24,1)', fill: 'forwards' };

  function toggleFaq(box, summary) {
    var body = box.querySelector('.ma-faq__a');
    var opening = !box.open || box.hasAttribute('data-closing');
    var from = box.offsetHeight;
    var fadeFrom = box.open ? getComputedStyle(body).opacity : 0;
    if (box._maAnim) box._maAnim.forEach(function (a) { a.cancel(); });

    var to;
    if (opening) {
      box.removeAttribute('data-closing');
      box.open = true;
      to = box.offsetHeight;
    } else {
      box.setAttribute('data-closing', '');
      var cs = getComputedStyle(box);
      to = summary.offsetHeight + parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth);
    }

    var size = box.animate([{ height: from + 'px' }, { height: to + 'px' }], FAQ_TIME);
    var fade = body.animate([
      { opacity: fadeFrom, transform: opening ? 'translateY(-6px)' : 'none' },
      { opacity: opening ? 1 : 0, transform: opening ? 'none' : 'translateY(-6px)' }
    ], FAQ_TIME);
    box._maAnim = [size, fade];
    size.onfinish = function () {
      if (!opening) box.open = false;
      box.removeAttribute('data-closing');
      size.cancel();
      fade.cancel();
      box._maAnim = null;
    };
  }

  document.addEventListener('click', function (e) {
    var summary = e.target.closest && e.target.closest('.ma-faq > summary');
    if (!summary || reduced || !summary.parentElement.animate) return;
    e.preventDefault();
    toggleFaq(summary.parentElement, summary);
  });


  /* ── Forhåndsvisning af navigationsvarianter (midlertidig) ───────────
     ?nav=a|b|c gemmes for fanen, og en lille vælger nederst til venstre
     skifter mellem dem. Uden parameteren vises intet, og SiteNav bruger A.
     Fjernes sammen med de fravalgte varianter. */
  (function navPreview() {
    var key = 'ma-nav';
    try {
      var m = /[?&]nav=([abc])\b/.exec(location.search);
      if (m) sessionStorage.setItem(key, m[1]);
      var cur = sessionStorage.getItem(key);
      if (!cur) return;
    } catch (err) { return; }
    function build() {
      if (document.querySelector('.ma-nav-switch')) return;
      var box = document.createElement('div');
      box.className = 'ma-nav-switch';
      box.setAttribute('role', 'group');
      box.setAttribute('aria-label', 'Vælg navigationsvariant (forhåndsvisning)');
      box.innerHTML = '<span>NAV</span>';
      ['a', 'b', 'c'].forEach(function (v) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = v.toUpperCase();
        b.setAttribute('aria-pressed', v === cur ? 'true' : 'false');
        b.addEventListener('click', function () {
          try { sessionStorage.setItem(key, v); } catch (err) { /* */ }
          location.reload();
        });
        box.appendChild(b);
      });
      document.body.appendChild(box);
    }
    if (document.body) build(); else document.addEventListener('DOMContentLoaded', build);
  })();

  window.MASite = { init: init };
  if (document.readyState !== 'loading') { watchHandover(); setTimeout(init, 0); }
  else document.addEventListener('DOMContentLoaded', function () { watchHandover(); init(); });
})();
