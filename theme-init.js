/* Mike Adelholm — lyst/mørkt tema.

   Bevidst IKKE defer/async, og indsat før CSS'en i <head>: scriptet skal
   nå at sætte data-theme på <html>, før browseren maler noget som helst,
   ellers blinker siden kort i det forkerte tema (FOUC). Ligger som egen
   fil frem for inline, fordi CSP'ens script-src ikke tillader
   'unsafe-inline'.

   Temaet følger enhedens indstilling (prefers-color-scheme), også hvis
   den skifter, mens siden er åben (fx automatisk mørkt om aftenen).
   Trykker man på temaknappen i SiteNav.dc.html, gemmes valget i
   localStorage og vinder derefter over enheden i denne browser.
   Uden matchMedia (meget gamle browsere) er standarden mørkt. */
(function () {
  /* Fortæller CSS, at scripts kører — bevægelse, der starter skjult, gælder
     kun da. Uden JavaScript står alt synligt. */
  document.documentElement.classList.add('ma-js');
  var root = document.documentElement;
  var mq = null;
  try { mq = window.matchMedia('(prefers-color-scheme: light)'); } catch (err) { /* ingen matchMedia */ }

  function stored() {
    try {
      var v = localStorage.getItem('ma-theme');
      return (v === 'light' || v === 'dark') ? v : null;
    } catch (err) { return null; /* privat browsing m.m. */ }
  }
  function system() {
    return mq && mq.matches ? 'light' : 'dark';
  }
  function apply(next) {
    root.setAttribute('data-theme', next);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', next === 'light' ? '#faf6ee' : '#080706');
  }

  apply(stored() || system());

  /* Enheden skifter tema: følg med, så længe der ikke er trykket på knappen. */
  if (mq) {
    var onSystem = function () {
      if (stored()) return;
      var next = system();
      apply(next);
      window.dispatchEvent(new CustomEvent('ma-theme-change', { detail: next }));
    };
    if (mq.addEventListener) mq.addEventListener('change', onSystem);
    else if (mq.addListener) mq.addListener(onSystem);
  }

  window.MATheme = {
    get: function () {
      return root.getAttribute('data-theme') || 'dark';
    },
    set: function (next) {
      apply(next);
      try { localStorage.setItem('ma-theme', next); } catch (err) { /* privat browsing m.m. */ }
      window.dispatchEvent(new CustomEvent('ma-theme-change', { detail: next }));
    },
    toggle: function () {
      window.MATheme.set(window.MATheme.get() === 'light' ? 'dark' : 'light');
    }
  };
})();
