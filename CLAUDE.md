# Mike Adelholm — hjemmeside

Statisk site udgivet med GitHub Pages fra repo-roden. Siderne bygges i browseren
af dc-runtimet (`support.js`) og leveres samtidig pre-renderet, så indholdet er
der uden JavaScript. Dansk site.

## Kommandoer
```bash
npm install                      # kun første gang
npx playwright install chromium  # kun første gang

npm run serve      # http://127.0.0.1:8123
npm run build      # = meta + prerender. SKAL køres efter enhver indholdsændring
npm test           # smoke-test hele sitet i Chromium
npm run images     # kun når der er nye filer i assets/
```

**Rækkefølgen i `build` betyder noget:** `build-meta.py` genopbygger `<head>` og
fjerner pre-renderen, `prerender.mjs` lægger den ind igen. Glemmer man `build`,
ligger den gamle udgave stadig i `<div id="dc-prerender">`.

## Hvad rettes hvor
| Skal ændres | Fil |
|---|---|
| E-mail, telefon, svartid, CVR, adresse, formularmodtager | `site-config.js` |
| Anmeldelser (kræver dateret samtykke) | `site-config.js` → `reviews` |
| Sidernes indhold | `<side>.dc.html`, mellem `<x-dc>` og `</x-dc>` |
| Nav, footer, anmeldelseskarrusel | `SiteNav.dc.html`, `SiteFooter.dc.html`, `ReviewCarousel.dc.html` |
| Titler, beskrivelser, canonical, domæne | `tools/build-meta.py` |
| Farver, skrift, afstande | `_ds/…/tokens/` |
| Fælles regler for fragmenter | `_ds/…/components.css` |
| Kort og knapper (alle sider) | `_ds/…/components.css`: `data-bronze` = mørkt kort med kant og skær i sidens accent, `data-plate` = kobberplade (forsidens grafer), `data-lift` = hover-løft på andre flader, `.ma-book` = kobber (Book en samtale), `.ma-book--direkte` = bordeaux (Vælg tid i kalenderen ↗) |

**Farvesystem (2026-11-19, Lasses beslutning efter unslop-passet):** kobber =
generelt + primærknap · blå = Styrke & performance · grøn = Smerter & genoptræning ·
bordeaux = EmCare. Styrke- og Smerter-siden farver tokens om i deres `data-page-css`
(blokken "Univers"), så hele siden skifter univers — ret farverne dér. Forsidens
vej-kort er fyldt blå/grøn.
**2026-12-01 (efter kundens ønske):** Smerter-siden har næsten forsidens neutrale
mørke bund; grønt sidder i overskrift, menupunkt, kortkanter og detaljer. Styrke
har kun en lidt blødere navy. Kortskær og hover-glød er dæmpet i hver sides
`data-page-css` — ret aldrig det i `components.css`, som forsiden deler. Ændres en
sides `--ink-950`, skal `page-open.js` følge med. Hover-løft og lysende kant er tilladt; uendelige
animationer, glans-løkker, kornfilter og parallax er det ikke.
**Premium-bevægelse (2026-12-08, "Bevægelse"-blokken i `components.css`):** kun
engangsbevægelser. Highlight-ordet i sidens første h1 fyldes med accentfarven
(background-clip; ingen inline-block — det ændrer ombrydningen, og h1 er LCP og
må ikke skjules). Eyebrow-stregen trækkes ud, fotobånd (`section[aria-hidden]`
med billede) tørres frem én gang via site.js, pilen på `.ma-book` skubbes 3 px,
mobilmenuen kommer i trin. `html.ma-js` (theme-init.js) gater alt, der starter
skjult. Navigationen er "A · Dok" (valgt af Lasse 2026-12-08): frostet efter
40 px, glider væk ved scroll ned, tilbage ved scroll op (`translate`, ikke
`transform`). Fravalgt: lys der følger musen i kort, scroll-progress, tælle-op
på tal, maske på alle sektionsoverskrifter.
**Tema (2026-12-08, Lasse):** følger enhedens lys/mørk-indstilling, også ved skift
mens siden er åben. Temaknappen gemmer et valg i localStorage, der derefter vinder
(`theme-init.js`).
**Highlight-ordet i hver h1 er samme fede Archivo-versaler som resten af
overskriften, kun i accentfarven** (`<span style="color:var(--copper-150-text)">`).
Låst: EB Garamond (2026-08-25) og Cormorant Garamond kursiv (2026-11-19) er begge
prøvet og fjernet — ingen kursiv eller serif. Forsidens "Tilgang" er en trin-rejse
(`.ma-journey` i index.html's data-page-css): nittede, let skæve kort med fede
Archivo-tal og en stiplet sti, der tegner sig én gang (data-draw på en <mask>-sti,
se site.js). Forsidens "Erfaring" er to spor (`.ma-cred`): Klinikken (grøn) og
Under stangen (blå), hvert med ét fremhævet kort med et rigtigt tal (2018 / 6 år)
og ikonet som stort vandmærke. Nye tal kræver bekræftede fakta.

**FAQ:** `<details class="ma-faq" data-bronze>` med `.ma-faq__q`, `.ma-faq__icon` og
`.ma-faq__a`. Udseende i `components.css`, folde-animationen i `site.js` — nye
FAQ'er får det hele ved at bruge samme markup.

**Guides (2026-12-08):** længere tekster om ét spørgsmål ligger som egne sider
under Viden — aldrig som menupunkt. Brødkrumme Forside → Viden → guide
(`parent="viden.dc.html"` i build-meta), nav-markering "viden", og et kort i Videns
"Emner"-sektion. Første guide: `tilbage-til-tung-styrketraening.dc.html` med
"Broen" (forsidens trin-rejse med tre kort; grøn prik = Smerter, blå = Styrke, kun
endepunkterne er farvede). Siden er **noindex-forhåndsvisning** (`noindex=True`
i build-meta: ingen canonical, ikke i sitemap, ingen Article/forfatter; testes
via `NOINDEX_PAGES` i smoke-test). Lanceringstrin står som kommentar ved siden i
`tools/build-meta.py`. `assets/ig-squat.jpg` er et Instagram-thumbnail (Side
Bends med tekst) — brug det ikke som squat-foto.
`kontakt.dc.html#spoerg-mig-foerst`: enkel mailto-vej før de tre trin (ingen formular).

## Værktøjer i tools/
`build-meta.py` (head, tokens/bundle.css, sitemap.xml, robots.txt — idempotent) ·
`prerender.mjs` (Chromium → statisk DOM i filen) · `build-images.mjs` (AVIF/WebP) ·
`build-icons.mjs` · `build-picture.py` (`<img>` → `<picture>` med srcset) ·
`smoke-test.mjs` (konsol/netværksfejl, metadata, JSON-LD, døde links, formular
med mus og tastatur, no-JS, reduced-motion, 320-1920 px, kontrast, axe-core)

## Regler
- Anmeldelser må kun ligge i `site-config.js` med dateret samtykke.
- Manglende oplysninger står i ejerens private noter — udfyld dem, opfind dem ikke.
- Eget domæne: ret `SITE_ORIGIN` og `BASE_PATH` i `tools/build-meta.py`, kør build.
- `.claude/`, `.impeccable/` og `deploy.command` er gitignored med vilje.

Repo: lassebrandtchr/Mike-Adelholm-ny-hjemmeside · Deploy: GitHub Pages fra roden

<!-- kunde-standard -->
## Kunde-standard (VesterWorks)

Projektets 5 faste dokumenter (sikkerhed, login, data, trusler, lancering) ligger i det private repo `vesterworks-os` i `docs/kunder/mike-adelholm-ny-hjemmeside/`. Læg dem aldrig her. Har du ikke adgang til det repo, så stop ved ændringer af login, persondata og første lancering, og sig det til Lasse; andet arbejde kan fortsætte.

- Læs dem, før du ændrer noget om login, persondata, formularer, betaling, sporing eller tredjepartstjenester, og før første lancering. Rene tekst-, billed- og designrettelser kræver det ikke.
- Er et felt, du har brug for, stadig `[udfyld: …]`, så udled det af koden eller spørg Lasse. Gæt aldrig.
- Kode og dokumenter skal passe sammen: ret dokumentet i samme omgang som koden.
- Første lancering kræver, at lanceringstjeklisten er afkrydset med bevis, og at Lasse har sagt ja. Projektets egne regler og Lasses stående tilladelser til at udgive gælder uændret.
- Ingen nøgler, adgangskoder eller persondata i dokumenterne.
