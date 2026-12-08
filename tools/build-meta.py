#!/usr/bin/env python3
"""Skriver det statiske <head> i alle sider.

Siderne renderes af dc-runtimet i browseren. Tidligere lå titel, beskrivelse
og stylesheets inde i <helmet> og blev først sat på plads, når React var
hentet og kørt — det betød dels ingen metadata for crawlere, dels en
render-blokerende kæde HTML → support.js → React → CSS → skrift.

Derfor genereres <head> her i stedet, som almindelig statisk HTML. Scriptet er
idempotent: kør det igen, når SITE_ORIGIN, titler eller beskrivelser skal
ændres.

    python3 tools/build-meta.py
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Skiftes der til eget domæne, rettes kun de to standardværdier herunder
# (BASE_PATH bliver "/") — canonical, Open Graph, JSON-LD, sitemap.xml og
# robots.txt følger med, når siden bygges igen. Miljøvariablerne er kun til en
# prøvekørsel; de gemmes ikke. Se "Skifte til eget domæne" i README.md.
SITE_ORIGIN = os.environ.get("SITE_ORIGIN", "https://lassebrandtchr.github.io").rstrip("/")
BASE_PATH = "/" + os.environ.get("BASE_PATH", "/Mike-Adelholm-ny-hjemmeside/").strip("/") + "/"
BASE_PATH = "/" if BASE_PATH == "//" else BASE_PATH
BASE_URL = SITE_ORIGIN + BASE_PATH

SITE_NAME = "Mike Adelholm"
DS = "_ds/mike-adelholm-design-system-675d4354-f3e6-4d20-81c6-e6bff42594f8"
OG_IMAGE = "assets/og-image.jpg"
OG_IMAGE_ALT = "Mike Adelholm — fysioterapi og online coaching"
CONTACT_EMAIL = "ma@emcare.dk"   # samme adresse som i site-config.js

# Token-filerne er kilden; de samles til én fil, så en side ikke skal hente ni
# render-blokerende stylesheets. Bundtet lægges i tokens/, så de relative
# url()-stier til skrifterne stadig passer.
TOKEN_BUNDLE = "tokens/bundle.css"
TOKEN_CSS = [
    "tokens/fonts.css",
    "tokens/colors.css",
    "tokens/typography.css",
    "tokens/spacing.css",
    "tokens/radius.css",
    "tokens/elevation.css",
    "tokens/motion.css",
    "tokens/shadows.css",
    "tokens/base.css",
    # Regler, der hører til de importerede fragmenter (SiteNav, SiteFooter,
    # ReviewCarousel). Deres eget <head> følger ikke med ind i siderne, så
    # reglerne skal ligge i bundtet for at nå frem.
    "components.css",
]

PRELOAD_FONTS = [
    f"{DS}/assets/fonts/Archivo-latin.woff2",
    f"{DS}/assets/fonts/HankenGrotesk-latin.woff2",
]

# Kun samme-origin-ressourcer indlæses. 'unsafe-eval' er nødvendig, fordi
# dc-runtimet i support.js kompilerer sidernes <script type="text/x-dc"> med
# new Function; 'unsafe-inline' for style, fordi hele designet er skrevet med
# style-attributter og :hover-regler, runtimet injicerer som <style>.
CSP = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self' https:; "
    "form-action 'self'; "
    "frame-src 'none'; "
    "object-src 'none'; "
    "base-uri 'self'"
)

# ── Sider ────────────────────────────────────────────────────────────────────
# slug: URL-stien relativt til BASE_URL. nav: navn i brødkrummer og fallback.
PAGES = {
    "index.html": dict(
        slug="",
        nav="Forside",
        title="Online fysioterapi og coaching | Mike Adelholm",
        desc="Online coaching og fysioterapeutisk vejledning i samme forløb. Byg styrke, "
             "få færre begrænsninger og skab fremdrift, der holder. Book en samtale.",
        priority="1.0",
    ),
    "online-coaching.dc.html": dict(
        slug="online-coaching.dc.html",
        nav="Online coaching",
        title="Online træningscoaching med individuel plan | Mike Adelholm",
        desc="Online coaching med individuel plan, check-ins, progression og løbende "
             "tilpasning. Fysioterapeutisk vejledning og træning fra samme person.",
        service="Online coaching",
        priority="0.9",
    ),
    "styrke-performance.dc.html": dict(
        slug="styrke-performance.dc.html",
        nav="Styrke & performance",
        title="Styrke & performance — byg styrke, der holder | Mike Adelholm",
        desc="Holdbar styrke, teknik, kapacitet og tillid til egen krop. Forstå progressiv "
             "overbelastning, dosering, restitution og konsistens — og kom tilbage til din sport.",
        service="Styrke og performance",
        priority="0.9",
    ),
    "smerter-genoptraening.dc.html": dict(
        slug="smerter-genoptraening.dc.html",
        nav="Smerter & genoptræning",
        title="Online fysioterapi ved smerter og genoptræning | Mike Adelholm",
        desc="Smerter under træning, tilbagevendende gener eller usikkerhed om belastning? "
             "Rolig, fysioterapeutisk vejledning og gradueret træning tilbage mod dit niveau.",
        service="Smerter og genoptræning",
        priority="0.9",
        reviewed="2026-08-15",
    ),
    "forloeb.dc.html": dict(
        slug="forloeb.dc.html",
        nav="Sådan foregår et forløb",
        title="Priser og forløb for online fysioterapi | Mike Adelholm",
        desc="Priser for videokonsultation med og uden lægehenvisning, og sådan starter et "
             "forløb: fra dine svar over en samtale til en plan.",
        # Egenbetaling, som den står synligt på siden.
        offers=[
            ("Første konsultation (video), med lægehenvisning",
             "Overenskomstens takst. Tilskud fra Sygeforsikringen \u201edanmark\u201c: 133 kr.", "321.49"),
            ("Efterfølgende videokonsultation, med lægehenvisning",
             "Overenskomstens takst. Tilskud fra Sygeforsikringen \u201edanmark\u201c: 88 kr.", "204.41"),
            ("Første videokonsultation, uden lægehenvisning",
             "Privatforløb. Ingen henvisning nødvendig.", "529.63"),
            ("Efterfølgende videokonsultation, uden lægehenvisning",
             "Privatforløb. Fuldt fleksibelt forløb.", "336.76"),
            ("Tillæg: programmering, med lægehenvisning",
             "Skræddersyet og periodiseret styrkeprogram i Excel.", "165.95"),
            ("Tillæg: programmering, uden lægehenvisning",
             "Skræddersyet og periodiseret styrkeprogram i Excel.", "273.39"),
        ],
        priority="0.8",
    ),
    "resultater.dc.html": dict(
        slug="resultater.dc.html",
        nav="Resultater",
        title="Sådan følger vi din fremgang | Mike Adelholm",
        desc="Det følger vi i et forløb: belastning over tid, funktion i hverdagen, oplevet "
             "begrænsning og gennemførte træninger.",
        priority="0.7",
    ),
    "om-mike.dc.html": dict(
        slug="om-mike.dc.html",
        nav="Om Mike",
        title="Om Mike — muskuloskeletal fysioterapeut og online coach | Mike Adelholm",
        desc="Muskuloskeletal fysioterapeut, uddannet fysioterapeut i 2018. Seks år på "
             "landsholdet i boksning, styrkeløft og strongman. Én person hele vejen, faglighed uden fagsprog og ærlighed om, "
             "hvad der kan loves.",
        priority="0.8",
    ),
    "viden.dc.html": dict(
        slug="viden.dc.html",
        nav="Viden",
        title="Viden — smerte, belastning og træning forklaret enkelt | Mike Adelholm",
        desc="Korte, brugbare forklaringer om smerte, belastning, restitution og progression. "
             "Skrevet i almindeligt dansk, uden fagsprog og uden løfter.",
        reviewed="2026-08-15",
        priority="0.6",
    ),
    "kontakt.dc.html": dict(
        slug="kontakt.dc.html",
        nav="Kontakt",
        title="Book en samtale om fysioterapi og træning | Mike Adelholm",
        desc="Svar i tre korte trin om, hvad du vil have hjælp til. Kopiér dine svar, og "
             "send dem til Mike fra din egen mail.",
        priority="0.9",
    ),
    "privatliv.dc.html": dict(
        slug="privatliv.dc.html",
        nav="Privatlivspolitik",
        title="Privatlivspolitik | Mike Adelholm",
        desc="Hvordan oplysninger om dig behandles, hvor længe de gemmes, og hvilke "
             "rettigheder du har.",
        priority="0.3",
    ),
    # Guide under Viden. Endnu ikke godkendt af Mike, derfor noindex=True:
    # ingen canonical, robots noindex, ikke i sitemap.xml, og ingen Article/
    # forfatter i JSON-LD (der er bevidst intet "reviewed").
    # LANCERING, når Mike har godkendt tekst, foto og kontaktveje:
    #   1. Fjern noindex=True herunder (giver canonical, index og sitemap).
    #   2. Tilføj reviewed="ÅÅÅÅ-MM-DD" (godkendelsesdatoen) → Article med
    #      Mike som forfatter, og vis samme dato + "Skrevet af" synligt på siden.
    #   3. Flyt siden fra NOINDEX_PAGES til PAGES i tools/smoke-test.mjs.
    #   4. npm run build && npm test.
    "tilbage-til-tung-styrketraening.dc.html": dict(
        slug="tilbage-til-tung-styrketraening.dc.html",
        nav="Tilbage til tung styrketræning",
        parent="viden.dc.html",
        title="Tilbage til tung styrketræning | Mike Adelholm",
        desc="Vil du tilbage til squat, bænkpres eller dødløft efter smerter, en skade eller "
             "en pause? Se, hvordan fysioterapeut Mike Adelholm griber et forløb an.",
        noindex=True,
        priority="0.6",
    ),
}

# Implementeringsfragmenter. De hentes af dc-runtimet med fetch() og skal derfor
# blive liggende som offentlige filer, men de er ikke sider og må ikke indekseres.
FRAGMENTS = {
    "SiteNav.dc.html": "Sidenavigation (fragment)",
    "SiteFooter.dc.html": "Sidefod (fragment)",
    "ReviewCarousel.dc.html": "Anmeldelseskarrusel (fragment)",
}

NAV_ORDER = [
    "online-coaching.dc.html",
    "styrke-performance.dc.html",
    "smerter-genoptraening.dc.html",
    "forloeb.dc.html",
    "resultater.dc.html",
    "om-mike.dc.html",
    "viden.dc.html",
    "kontakt.dc.html",
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def page_url(slug: str) -> str:
    return BASE_URL + slug


def jsonld(page: str, meta: dict) -> list[dict]:
    """Kun påstande, der også står synligt på siden, markeres op."""
    # Udbyderen er Mike selv (Person). Virksomhedens juridiske form og navn er
    # ikke bekræftet, så der opfindes ingen virksomhedsentitet. EmCare står som
    # samarbejdspartner (affiliation). Se NEEDS_INPUT.md.
    provider_ref = {"@id": BASE_URL + "#mike"}
    emcare = {
        "@type": "Organization",
        "@id": BASE_URL + "#emcare",
        "name": "EmCare Sundhed",
        "url": "https://emcare.dk",
    }
    person = {
        "@type": "Person",
        "@id": BASE_URL + "#mike",
        "name": "Mike Adelholm",
        "url": BASE_URL + "om-mike.dc.html",
        "image": BASE_URL + "assets/mike-brand-portrait.webp",
        "jobTitle": "Muskuloskeletal fysioterapeut og online coach",
        "description": "Online coaching og fysioterapeutisk vejledning i samme forløb.",
        "affiliation": {"@id": BASE_URL + "#emcare"},
        "email": CONTACT_EMAIL,
        "knowsLanguage": "da",
        "knowsAbout": [
            "Muskuloskeletal fysioterapi",
            "Genoptræning",
            "Styrketræning",
            "Styrkeløft",
            "Strongman",
            "Boksning",
        ],
    }

    blocks: list[dict] = []
    if page == "index.html":
        blocks.append({
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "@id": BASE_URL + "#website",
                    "url": BASE_URL,
                    "name": SITE_NAME,
                    "inLanguage": "da-DK",
                    "publisher": provider_ref,
                },
                person,
                emcare,
            ],
        })
    else:
        trail = [("Forside", BASE_URL)]
        if meta.get("parent"):
            parent = PAGES[meta["parent"]]
            trail.append((parent["nav"], page_url(parent["slug"])))
        trail.append((meta["nav"], page_url(meta["slug"])))
        crumbs = [
            {"@type": "ListItem", "position": i, "name": name, "item": item}
            for i, (name, item) in enumerate(trail, start=1)
        ]
        graph: list[dict] = [{
            "@type": "BreadcrumbList",
            "@id": page_url(meta["slug"]) + "#brodkrumme",
            "itemListElement": crumbs,
        }]
        if meta.get("service"):
            graph.append({
                "@type": "Service",
                "@id": page_url(meta["slug"]) + "#ydelse",
                "name": meta["service"],
                "serviceType": meta["service"],
                "description": meta["desc"],
                "url": page_url(meta["slug"]),
                "provider": provider_ref,
                "availableChannel": {
                    "@type": "ServiceChannel",
                    "serviceUrl": page_url("kontakt.dc.html"),
                    "availableLanguage": "da",
                },
            })
        if meta.get("offers"):
            graph.append({
                "@type": "Service",
                "@id": page_url(meta["slug"]) + "#priser",
                "name": "Videokonsultation hos muskuloskeletal fysioterapeut",
                "serviceType": "Fysioterapi (video)",
                "url": page_url(meta["slug"]) + "#priser",
                "provider": provider_ref,
                "areaServed": {"@type": "Country", "name": "Danmark"},
                "offers": [
                    {
                        "@type": "Offer",
                        "name": name,
                        "description": desc,
                        "price": price,
                        "priceCurrency": "DKK",
                        "url": page_url(meta["slug"]) + "#priser",
                    }
                    for name, desc, price in meta["offers"]
                ],
            })
        # Sundhedsfagligt indhold: kun de oplysninger, der også står synligt på
        # siden — forfatter og dato for seneste gennemgang. Der markeres
        # bevidst ingen reviewedBy og ingen citations op, før de findes.
        if meta.get("reviewed"):
            graph.append({
                "@type": "Article",
                "@id": page_url(meta["slug"]) + "#artikel",
                "headline": meta["nav"],
                "description": meta["desc"],
                "url": page_url(meta["slug"]),
                "inLanguage": "da-DK",
                "author": {"@id": BASE_URL + "#mike"},
                "publisher": provider_ref,
                "dateModified": meta["reviewed"],
                "isAccessibleForFree": True,
            })
        graph += [person, emcare]
        blocks.append({"@context": "https://schema.org", "@graph": graph})
    return blocks


def build_head(page: str, meta: dict, page_style: str) -> str:
    url = page_url(meta["slug"])
    title, desc = meta["title"], meta["desc"]
    lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<meta http-equiv="Content-Security-Policy" content="{esc(CSP)}">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
    ]
    if meta.get("noindex"):
        # Forhåndsvisning, ikke godkendt: ingen canonical, ikke i søgeresultater.
        lines.append('<meta name="robots" content="noindex,follow">')
    else:
        lines += [
            f'<link rel="canonical" href="{esc(url)}">',
            '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">',
        ]
    lines += [
        '<meta name="theme-color" content="#080706">',
        '<meta name="color-scheme" content="dark light">',
        "",
        "<!-- Lyst/mørkt tema: sættes før CSS'en indlæses, så siden aldrig blinker",
        "     i det forkerte tema. Ekstern fil, ikke inline — CSP'ens script-src",
        "     tillader ikke 'unsafe-inline'. Ikke defer/async: skal køre og sætte",
        "     data-theme, før noget når at male. -->",
        '<script src="theme-init.js"></script>',
        "<!-- Kort → underside: dæk ved ankomst, før første maling (se page-open.js). -->",
        '<script src="page-open.js"></script>',
        "",
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{esc(SITE_NAME)}">',
        '<meta property="og:locale" content="da_DK">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:url" content="{esc(url)}">',
        f'<meta property="og:image" content="{esc(BASE_URL + OG_IMAGE)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{esc(OG_IMAGE_ALT)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
        f'<meta name="twitter:image" content="{esc(BASE_URL + OG_IMAGE)}">',
        f'<meta name="twitter:image:alt" content="{esc(OG_IMAGE_ALT)}">',
        "",
        '<link rel="icon" href="assets/favicon-32.png" sizes="32x32" type="image/png">',
        '<link rel="icon" href="assets/favicon-192.png" sizes="192x192" type="image/png">',
        '<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">',
        "",
    ]
    for f in PRELOAD_FONTS:
        lines.append(f'<link rel="preload" href="{f}" as="font" type="font/woff2" crossorigin>')
    lines.append(f'<link rel="stylesheet" href="{DS}/{TOKEN_BUNDLE}">')
    lines += [
        "",
        "<!-- Rå skabelon skjules, indtil dc-runtimet har renderet. Uden JavaScript",
        "     vises reserveindholdet øverst i dokumentet i stedet. -->",
        "<style>x-dc{display:none}</style>",
    ]
    if page_style:
        lines.append(page_style.strip())
    lines += [
        "",
        "<!-- React hostes lokalt (samme filer som unpkg leverede, samme SRI-hash).",
        "     Alle fire scripts er defer: de hentes parallelt med CSS og køres i",
        "     rækkefølge, når dokumentet er parset. -->",
        '<script defer src="vendor/react-18.3.1.production.min.js"></script>',
        '<script defer src="vendor/react-dom-18.3.1.production.min.js"></script>',
        '<script defer src="site-config.js"></script>',
        '<script defer src="site.js"></script>',
        '<script defer src="support.js"></script>',
        "",
    ]
    for block in jsonld(page, meta):
        lines.append('<script type="application/ld+json">')
        lines.append(json.dumps(block, ensure_ascii=False, indent=2))
        lines.append("</script>")
    return "\n".join(lines)


def build_noscript(page: str) -> str:
    """Statisk navigation og næste skridt, når JavaScript ikke kører."""
    items = []
    for p in NAV_ORDER:
        if p == page:
            continue
        items.append(f'<li><a href="{PAGES[p]["slug"] or "./"}">{esc(PAGES[p]["nav"])}</a></li>')
    if page != "index.html":
        items.insert(0, '<li><a href="./">Forside</a></li>')
    nav = "\n      ".join(items)
    return f"""<noscript>
  <div style="font-family:'Hanken Grotesk',system-ui,sans-serif;background:#080706;color:#ede3d4;padding:32px 20px;">
    <div style="max-width:720px;margin:0 auto;">
      <p style="font-family:'Archivo',system-ui,sans-serif;font-weight:900;font-size:28px;text-transform:uppercase;margin:0 0 16px;color:#f3ead9;">{esc(SITE_NAME)}</p>
      <p style="margin:0 0 20px;line-height:1.65;color:#bcae99;">Siden bygges i browseren med JavaScript. Slå JavaScript til for at se den fulde side — indtil da kan du bruge linkene herunder.</p>
      <ul style="margin:0 0 24px;padding-left:20px;line-height:2;">
      {nav}
      </ul>
      <p style="margin:0;line-height:1.65;color:#8c7e6b;">Ved akutte, kraftige eller forværrede symptomer skal du kontakte egen læge, vagtlæge eller 112.</p>
    </div>
  </div>
</noscript>
"""


HELMET_RE = re.compile(r"[ \t]*<helmet>.*?</helmet>\n?", re.S)
STYLE_RE = re.compile(r"<style>.*?</style>", re.S)
# Sidens egen CSS mærkes, så den kan hentes uændret ud af et allerede
# genereret <head>. Tidligere blev den fundet ved at lede efter <style> i
# hovedet, hvilket brød sammen, så snart hovedet indeholdt andet markup.
PAGE_CSS_RE = re.compile(r"<style data-page-css>.*?</style>", re.S)


def rewrite(path: Path, page: str, meta: dict, fragment: bool) -> None:
    """Bygger dokumentet op igen: fast skelet + genereret <head> + alt fra
    <x-dc> og ned, som er sidens eget indhold. Kun hovedet ejes af dette
    script; kroppen røres ikke."""
    src = path.read_text(encoding="utf-8")

    # Sidens egen CSS: mærket blok hvis den findes, ellers fra <helmet>
    # (første kørsel), ellers fra tools/page-styles/ (nødspor).
    marked = PAGE_CSS_RE.search(src)
    if marked:
        page_css = marked.group(0)[len("<style data-page-css>"):-len("</style>")]
    else:
        helmet = HELMET_RE.search(src)
        if helmet:
            page_css = "\n".join(
                st[len("<style>"):-len("</style>")] for st in STYLE_RE.findall(helmet.group(0))
            )
        else:
            fallback = ROOT / "tools" / "page-styles" / (page + ".css")
            page_css = fallback.read_text(encoding="utf-8") if fallback.exists() else ""

    page_style = f"<style data-page-css>{page_css.rstrip()}\n</style>" if page_css.strip() else ""

    i = src.find("<x-dc")
    if i == -1:
        raise SystemExit(f"{path.name}: intet <x-dc> — filen kan ikke genopbygges")
    body = src[i:]

    if fragment:
        new_head = (
            '<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            "<!-- Implementeringsfragment, ikke en side: hentes af dc-runtimet og må\n"
            "     ikke indekseres. Står derfor heller ikke i sitemap.xml. -->\n"
            '<meta name="robots" content="noindex,nofollow">\n'
            f"<title>{esc(FRAGMENTS[page])}</title>\n"
            + f'<link rel="stylesheet" href="{DS}/{TOKEN_BUNDLE}">' 
            + "\n<style>x-dc{display:none}</style>\n"
            + (page_style + "\n" if page_style else "")
            + '<script defer src="vendor/react-18.3.1.production.min.js"></script>\n'
              '<script defer src="vendor/react-dom-18.3.1.production.min.js"></script>\n'
              '<script defer src="site-config.js"></script>\n'
              '<script defer src="site.js"></script>\n'
              '<script defer src="support.js"></script>'
        )
        pre = ""
    else:
        new_head = build_head(page, meta, page_style)
        # Ingen <noscript>-blok: tools/prerender.mjs lægger hele siden ind som
        # statisk HTML, så en browser uden JavaScript får det rigtige indhold
        # i stedet for en reserveliste med links.
        pre = ""

    path.write_text(
        "<!DOCTYPE html>\n"
        '<html lang="da">\n'
        "<head>\n" + new_head + "\n</head>\n"
        "<body>\n" + pre + body,
        encoding="utf-8",
    )


def build_token_bundle() -> None:
    parts = ["/* GENERERET af tools/build-meta.py — ret token-filerne, ikke denne. */"]
    for name in TOKEN_CSS:
        css = (ROOT / DS / name).read_text(encoding="utf-8")
        parts.append(f"\n/* ── {name} ── */\n{css.strip()}")
    (ROOT / DS / TOKEN_BUNDLE).write_text("\n".join(parts) + "\n", encoding="utf-8")


def build_sitemap() -> None:
    urls = []
    for meta in PAGES.values():
        if meta.get("noindex"):
            continue
        urls.append(
            "  <url>\n"
            f"    <loc>{esc(page_url(meta['slug']))}</loc>\n"
            f"    <priority>{meta['priority']}</priority>\n"
            "  </url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemap.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    ).replace("www.sitemap.org", "www.sitemaps.org")
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


def build_robots() -> None:
    (ROOT / "robots.txt").write_text(
        "# Alle crawlere må hente og indeksere siden.\n"
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        "# Implementeringsfragmenterne (SiteNav, SiteFooter, ReviewCarousel) er\n"
        "# bevidst IKKE spærret her. De hentes af browseren — og af Googlebot —\n"
        "# når siden renderes; spærrer man dem, forsvinder navigation og sidefod\n"
        "# fra det, crawleren ser. De holdes ude af søgeresultater med\n"
        "# <meta name=\"robots\" content=\"noindex\"> i filerne selv, hvilket\n"
        "# kræver, at de må hentes.\n"
        "\n"
        "# OAI-SearchBot (søgning i ChatGPT) er udtrykkeligt tilladt. Det er en anden\n"
        "# robot end GPTBot, som henter træningsdata.\n"
        "User-agent: OAI-SearchBot\n"
        "Allow: /\n"
        "\n"
        "# Søge-agenter (Googlebot, OAI-SearchBot, Claude-SearchBot, PerplexityBot)\n"
        "# er bevidst ikke blokeret — de er forudsætningen for at blive fundet.\n"
        "#\n"
        "# Vil ejeren frameldes træning af sprogmodeller, fjernes # herunder.\n"
        "# Det påvirker ikke søgning.\n"
        "# User-agent: GPTBot\n"
        "# Disallow: /\n"
        "# User-agent: ClaudeBot\n"
        "# Disallow: /\n"
        "# User-agent: Google-Extended\n"
        "# Disallow: /\n"
        "\n"
        f"Sitemap: {BASE_URL}sitemap.xml\n",
        encoding="utf-8",
    )


def main() -> None:
    build_token_bundle()
    for page, meta in PAGES.items():
        rewrite(ROOT / page, page, meta, fragment=False)
        print("head:", page)
    for page in FRAGMENTS:
        rewrite(ROOT / page, page, {}, fragment=True)
        print("head:", page, "(noindex)")
    build_token_bundle()
    build_sitemap()
    build_robots()
    print("skrev sitemap.xml og robots.txt")
    if BASE_PATH != "/":
        print("bemærk: robots.txt ligger under", BASE_PATH, "og læses først, når siden",
              "ligger på et værtsnavns rod")


if __name__ == "__main__":
    main()
