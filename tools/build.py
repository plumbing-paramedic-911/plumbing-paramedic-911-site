#!/usr/bin/env python3
"""
Plumbing Paramedic 911 — static page generator.

Produces the service pages, city pages, hub pages, and utility pages in this
repo from a single source-of-truth dict. The homepage and the emergency-plumbing
service page are authored by hand (richer content); everything else is generated
from this script.

Usage:
    python3 tools/build.py

Output: writes index.html into each target directory under repo root.
"""
from __future__ import annotations
import os, re, textwrap, json, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

BASE_URL = "https://plumbingparamedic911.com"

# Google Business Profile listing (CID) and keyless Maps embeds. To use the exact
# embed code from GBP (Google Maps > Share > Embed a map), replace GBP_MAP_EMBED.
GBP_MAPS_URL = "https://maps.google.com/?cid=12319185328943590636"
GBP_DIRECTIONS_URL = "https://www.google.com/maps/dir/?api=1&amp;destination=Plumbing+Paramedic+911%2C+13+Callaway+Dr%2C+Abbeville%2C+SC+29620"
GBP_MAP_EMBED = "https://maps.google.com/maps?q=Plumbing+Paramedic+911%2C+13+Callaway+Dr%2C+Abbeville%2C+SC+29620&amp;z=13&amp;output=embed"


def map_embed(src: str, title: str, height: int = 320) -> str:
    return (f'<div class="map-embed"><iframe src="{src}" title="{title}" width="600" height="{height}" '
            'style="border:0;width:100%;display:block" loading="lazy" allowfullscreen '
            'referrerpolicy="no-referrer-when-downgrade"></iframe></div>')

PHONE_DISPLAY = "(864) 446-8911"
PHONE_TEL = "+18644468911"
GA_ID = "G-54J49X5XJP"
GTM_ID = "GTM-T33LBNF"

# ─── Shared HTML chunks ────────────────────────────────────────────────────
NAV_HTML = """\
<div class="topbar">
  <div class="container">
    <div class="topbar-inner">
      <span>📍 13 Callaway Dr, Abbeville, SC 29620 · Serving Abbeville, Greenwood, Anderson, Laurens, McCormick &amp; Upstate SC</span>
      <div class="topbar-right">
        <a href="mailto:plumbingparamedic911@gmail.com">✉ plumbingparamedic911@gmail.com</a>
        <a href="tel:+18644468911"><strong>📞 (864) 446-8911</strong></a>
      </div>
    </div>
  </div>
</div>

<nav class="site-nav" aria-label="Primary">
  <div class="container">
    <div class="nav-inner">
      <a href="/" class="nav-logo" aria-label="Plumbing Paramedic 911 — Home">
        <svg class="logo-mark" viewBox="0 0 42 42" fill="none" aria-hidden="true"><polygon points="21,1 27,8 36,8 36,17 42,21 36,25 36,34 27,34 21,41 15,34 6,34 6,25 0,21 6,17 6,8 15,8" fill="#1565C0"/><polygon points="21,1 27,8 36,8 36,17 42,21 36,25 36,34 27,34 21,41 15,34 6,34 6,25 0,21 6,17 6,8 15,8" fill="none" stroke="#43A047" stroke-width="2"/><rect x="18" y="10" width="6" height="22" rx="1.5" fill="white"/><rect x="10" y="18" width="22" height="6" rx="1.5" fill="white"/></svg>
        <div class="logo-text">PLUMBING PARAMEDIC 911<span class="logo-sub">When Emergencies Happen...</span></div>
      </a>
      <ul class="nav-links">
        <li><a href="/"{HOME_ACTIVE}>Home</a></li>
        <li class="has-dropdown"><a href="/services/"{SERVICES_ACTIVE}>Services ▾</a><div class="dropdown"><a href="/services/24-7-emergency-plumbing/">🚨 Emergency Plumbing</a><a href="/services/drain-cleaning/">🚿 Drain Cleaning</a><a href="/services/water-heater-repair-replacement/">🔥 Water Heater Services</a><a href="/services/tankless-water-heater-installation-repair/">🔥 Tankless Water Heaters</a><a href="/services/leak-detection/">💦 Leak Detection</a><a href="/services/slab-leak-repair/">💦 Slab Leak Repair</a><a href="/services/plumbing-fixture-installation-repair/">🚰 Fixture Install &amp; Repair</a><a href="/services/water-filtration-softener-systems/">💧 Water Filtration &amp; Softeners</a><a href="/services/well-pump-repair/">💧 Well Pump Repair</a><a href="/services/backflow-prevention-testing/">🛡️ Backflow Testing</a><a href="/services/commercial-plumbing/">🏢 Commercial Plumbing</a></div></li>
        <li class="has-dropdown"><a href="/service-areas/"{AREAS_ACTIVE}>Service Areas ▾</a><div class="dropdown"><a href="/service-areas/abbeville-sc/">📍 Abbeville, SC</a><a href="/service-areas/greenwood-sc/">📍 Greenwood, SC</a><a href="/service-areas/anderson-sc/">📍 Anderson, SC</a><a href="/service-areas/laurens-sc/">📍 Laurens, SC</a><a href="/service-areas/mccormick-sc/">📍 McCormick, SC</a><a href="/service-areas/ninety-six-sc/">📍 Ninety Six, SC</a><a href="/service-areas/calhoun-falls-sc/">📍 Calhoun Falls, SC</a><a href="/service-areas/due-west-sc/">📍 Due West, SC</a></div></li>
        <li><a href="/pricing/"{PRICING_ACTIVE}>💰 Pricing</a></li>
        <li><a href="/pricing/#jax-diagnostic">Diagnose</a></li>
        <li><a href="/shop/"{SHOP_ACTIVE}>Shop</a></li>
        <li><a href="/about/"{ABOUT_ACTIVE}>About</a></li>
        <li><a href="/contact/"{CONTACT_ACTIVE}>Contact</a></li>
      </ul>
      <div style="display:flex;align-items:center;gap:12px"><a href="tel:+18644468911" class="nav-phone speakable-phone">📞 (864) 446-8911</a><a href="tel:+18644468911" class="btn btn-green btn-sm">Call Now</a></div>
      <button class="hamburger" id="ham" aria-label="Open menu" aria-expanded="false"><span></span><span></span><span></span></button>
    </div>
  </div>
</nav>

<div class="mobile-nav" id="mobileNav">
  <a href="/">🏠 Home</a>
  <span class="mobile-section-label">Services</span>
  <a href="/services/24-7-emergency-plumbing/">🚨 Emergency Plumbing</a>
  <a href="/services/drain-cleaning/">🚿 Drain Cleaning</a>
  <a href="/services/water-heater-repair-replacement/">🔥 Water Heater Services</a>
  <a href="/services/tankless-water-heater-installation-repair/">🔥 Tankless Water Heaters</a>
  <a href="/services/leak-detection/">💦 Leak Detection</a>
  <a href="/services/slab-leak-repair/">💦 Slab Leak Repair</a>
  <a href="/services/plumbing-fixture-installation-repair/">🚰 Fixtures</a>
  <a href="/services/water-filtration-softener-systems/">💧 Water Filtration &amp; Softeners</a>
  <a href="/services/well-pump-repair/">💧 Well Pump Repair</a>
  <a href="/services/backflow-prevention-testing/">🛡️ Backflow Testing</a>
  <a href="/services/commercial-plumbing/">🏢 Commercial</a>
  <span class="mobile-section-label">Service Areas</span>
  <a href="/service-areas/abbeville-sc/">📍 Abbeville, SC</a>
  <a href="/service-areas/greenwood-sc/">📍 Greenwood, SC</a>
  <a href="/service-areas/anderson-sc/">📍 Anderson, SC</a>
  <a href="/service-areas/laurens-sc/">📍 Laurens, SC</a>
  <a href="/service-areas/mccormick-sc/">📍 McCormick, SC</a>
  <a href="/service-areas/ninety-six-sc/">📍 Ninety Six, SC</a>
  <a href="/service-areas/calhoun-falls-sc/">📍 Calhoun Falls, SC</a>
  <a href="/service-areas/due-west-sc/">📍 Due West, SC</a>
  <span class="mobile-section-label">More</span>
  <a href="/pricing/">💰 Pricing Calculator</a>
  <a href="/pricing/#jax-diagnostic">🐍 Diagnose with Cutter Jax</a>
  <a href="/shop/">🛒 Shop</a>
  <a href="/about/">👤 About</a>
  <a href="/contact/">✉ Contact</a>
  <a href="tel:+18644468911" class="btn btn-green" style="margin-top:8px;justify-content:center">📞 Call (864) 446-8911</a>
</div>
"""

FOOTER_HTML = """\
<footer>
  <div class="container">
    <div class="footer-grid">
      <div>
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px"><svg width="36" height="36" viewBox="0 0 42 42" fill="none" aria-hidden="true"><polygon points="21,1 27,8 36,8 36,17 42,21 36,25 36,34 27,34 21,41 15,34 6,34 6,25 0,21 6,17 6,8 15,8" fill="#1565C0"/><rect x="18" y="10" width="6" height="22" rx="1.5" fill="white"/><rect x="10" y="18" width="22" height="6" rx="1.5" fill="white"/></svg><strong style="color:white;font-family:var(--ff-head);font-size:1.05rem">PLUMBING PARAMEDIC 911</strong></div>
        <p class="footer-brand-desc">SC Master Plumber serving Abbeville, Greenwood, Anderson &amp; Upstate South Carolina since 2015. In the plumbing trade since 1998. 24/7 emergency dispatch, upfront flat-rate pricing and a 2-year workmanship warranty.</p>
        <div class="footer-phone"><a href="tel:+18644468911">📞 (864) 446-8911</a></div>
        <div class="footer-tagline">When emergencies happen, we respond.</div>
        <address class="footer-addr">13 Callaway Dr<br>Abbeville, SC 29620<br><a href="mailto:plumbingparamedic911@gmail.com" style="color:rgba(255,255,255,.6)">plumbingparamedic911@gmail.com</a></address>
      </div>
      <div><h4>Services</h4><ul class="footer-links"><li><a href="/services/24-7-emergency-plumbing/">Emergency Plumbing</a></li><li><a href="/services/drain-cleaning/">Drain Cleaning</a></li><li><a href="/services/water-heater-repair-replacement/">Water Heater Services</a></li><li><a href="/services/tankless-water-heater-installation-repair/">Tankless Water Heaters</a></li><li><a href="/services/leak-detection/">Leak Detection</a></li><li><a href="/services/slab-leak-repair/">Slab Leak Repair</a></li><li><a href="/services/plumbing-fixture-installation-repair/">Fixture Install &amp; Repair</a></li><li><a href="/services/water-filtration-softener-systems/">Water Filtration &amp; Softeners</a></li><li><a href="/services/well-pump-repair/">Well Pump Repair</a></li><li><a href="/services/backflow-prevention-testing/">Backflow Testing</a></li><li><a href="/services/commercial-plumbing/">Commercial Plumbing</a></li></ul></div>
      <div><h4>Service Areas</h4><ul class="footer-links"><li><a href="/service-areas/abbeville-sc/">Abbeville, SC</a></li><li><a href="/service-areas/greenwood-sc/">Greenwood, SC</a></li><li><a href="/service-areas/anderson-sc/">Anderson, SC</a></li><li><a href="/service-areas/laurens-sc/">Laurens, SC</a></li><li><a href="/service-areas/mccormick-sc/">McCormick, SC</a></li><li><a href="/service-areas/ninety-six-sc/">Ninety Six, SC</a></li><li><a href="/service-areas/calhoun-falls-sc/">Calhoun Falls, SC</a></li><li><a href="/service-areas/due-west-sc/">Due West, SC</a></li></ul></div>
      <div><h4>Company</h4><ul class="footer-links"><li><a href="/about/">About Eric Callaway</a></li><li><a href="/pricing/">Pricing Calculator</a></li><li><a href="/shop/">Shop</a></li><li><a href="/financing/">Financing</a></li><li><a href="/reviews/">Reviews</a></li><li><a href="/faq/">FAQ</a></li><li><a href="/contact/">Contact</a></li><li><a href="/privacy/">Privacy</a></li><li><a href="/terms/">Terms</a></li></ul></div>
    </div>
    <div class="footer-bottom">
      <div>© <span id="y">2026</span> Plumbing Paramedic 911, LLC · SC Master Plumber · Licensed &amp; Insured</div>
      <div>Built for Upstate South Carolina</div>
    </div>
  </div>
</footer>
<script>document.getElementById('y').textContent=new Date().getFullYear();</script>
<script src="/js/insights.js?v=20261211-shop1" defer></script>
<script src="/js/app.js?v=20261211-shop1" defer></script>
"""


def nav(active: str | None = None) -> str:
    flags = {k: '' for k in ['HOME_ACTIVE','SERVICES_ACTIVE','AREAS_ACTIVE','PRICING_ACTIVE','SHOP_ACTIVE','ABOUT_ACTIVE','CONTACT_ACTIVE']}
    if active:
        key = active.upper() + '_ACTIVE'
        if key in flags:
            flags[key] = ' class="active"'
    return NAV_HTML.format(**flags)


def head(title: str, description: str, path: str, og_image: str = "/og-image.jpg",
         extra_jsonld: list[dict] | None = None, og_type: str = "website",
         body_page: str = "site") -> str:
    canonical = BASE_URL + path
    og_url = canonical
    og_image_url = og_image if og_image.startswith("http") else BASE_URL + og_image
    jsonld = ""
    if extra_jsonld:
        graph = {"@context": "https://schema.org", "@graph": extra_jsonld}
        jsonld = '<script type="application/ld+json">\n' + json.dumps(graph, ensure_ascii=False) + '\n</script>'
    return f"""<!DOCTYPE html>
<html lang="en-US">
<head>
<!-- Google Tag Manager -->
<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
}})(window,document,'script','dataLayer','{GTM_ID}');</script>
<!-- End Google Tag Manager -->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#0D47A1">
<meta name="format-detection" content="telephone=yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="PP911">
<meta name="mobile-web-app-capable" content="yes">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
<link rel="shortcut icon" href="/favicon.ico">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="apple-touch-icon" sizes="152x152" href="/apple-touch-icon-152x152.png">
<link rel="apple-touch-icon" sizes="120x120" href="/apple-touch-icon-120x120.png">
<link rel="apple-touch-icon" sizes="76x76" href="/apple-touch-icon-76x76.png">
<link rel="manifest" href="/site.webmanifest">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Plumbing Paramedic 911">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{og_url}">
<meta property="og:locale" content="en_US">
<meta property="og:image" content="{og_image_url}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="business:contact_data:street_address" content="13 Callaway Dr">
<meta property="business:contact_data:locality" content="Abbeville">
<meta property="business:contact_data:region" content="SC">
<meta property="business:contact_data:postal_code" content="29620">
<meta property="business:contact_data:country_name" content="United States">
<meta property="business:contact_data:phone_number" content="+1-864-446-8911">
<meta property="business:contact_data:website" content="https://plumbingparamedic911.com/">
<meta property="place:location:latitude" content="34.178172">
<meta property="place:location:longitude" content="-82.379015">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{og_image_url}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@300;400;500;600;700;800;900&family=Barlow:ital,wght@0,400;0,500;0,600;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/css/style.css?v=20261211-shop1">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>
{jsonld}
</head>
<body data-page="{body_page}">
<!-- Google Tag Manager (noscript) -->
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<!-- End Google Tag Manager (noscript) -->
"""


# ---------------------------------------------------------------------------
# Business schema reused from the homepage
#
# The canonical LocalBusiness/Plumber node lives in the hand-authored
# index.html. Rather than retyping it here - two copies of a NAP drift, and a
# wrong address in schema is worse than none - these helpers read it back out
# of index.html at build time, so there stays exactly one source of truth.
# ---------------------------------------------------------------------------

LOCALBUSINESS_ID = BASE_URL + "/#localbusiness"
PERSON_ID = BASE_URL + "/#eric-callaway"
WEBSITE_ID = BASE_URL + "/#website"


def _homepage_graph() -> dict[str, dict]:
    """Every @id-bearing node in the homepage's JSON-LD, keyed by @id."""
    if not hasattr(_homepage_graph, "_cache"):
        home = os.path.join(ROOT, "index.html")
        with open(home, encoding="utf-8") as fh:
            text = fh.read()
        nodes: dict[str, dict] = {}
        for block in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', text, re.S
        ):
            for node in json.loads(block).get("@graph", []):
                if node.get("@id"):
                    nodes[node["@id"]] = node
        if LOCALBUSINESS_ID not in nodes:
            raise RuntimeError(
                "index.html no longer defines the LocalBusiness node "
                f"{LOCALBUSINESS_ID}; city-page business schema cannot be built"
            )
        _homepage_graph._cache = nodes
    return _homepage_graph._cache


def _is_bare_ref(value) -> bool:
    return isinstance(value, dict) and set(value) == {"@id"}


def _drop_unresolvable_refs(node: dict, present: set[str]) -> dict:
    """Strip pointers to nodes that are not travelling with this one.

    The homepage LocalBusiness node points at its OfferCatalog and eight
    Service nodes. Copying those onto a city page would drag most of the
    homepage graph along for no local-search gain, so a reference is kept only
    when its target is also being emitted. Dropping a reference loses a
    property; keeping a dangling one states a node exists that does not.
    """
    cleaned = {}
    for key, value in node.items():
        if _is_bare_ref(value):
            if value["@id"] in present:
                cleaned[key] = value
            continue
        if isinstance(value, list) and value and all(_is_bare_ref(v) for v in value):
            kept = [v for v in value if v["@id"] in present]
            if kept:
                cleaned[key] = kept
            continue
        cleaned[key] = value
    return cleaned


def business_ld() -> list[dict]:
    """The business, its owner and the site, as a self-contained sub-graph.

    A city page already says provider: {"@id": .../#localbusiness} on its
    Service node and isPartOf: {"@id": .../#website} on its WebPage node, but
    defines neither, so a crawler reading that page alone resolves no business
    at all. These three nodes close that gap.

    The @id stays the homepage's. One business, one Abbeville address, one
    entity - a per-city @id would assert branch offices that do not exist.
    """
    graph = _homepage_graph()
    present = {LOCALBUSINESS_ID, PERSON_ID, WEBSITE_ID} & set(graph)
    return [_drop_unresolvable_refs(graph[node_id], present)
            for node_id in (LOCALBUSINESS_ID, PERSON_ID, WEBSITE_ID)
            if node_id in graph]


def breadcrumb_ld(items):
    return {
        "@type":"BreadcrumbList",
        "itemListElement":[
            {"@type":"ListItem","position":i+1,"name":name,"item":BASE_URL+path}
            for i,(name,path) in enumerate(items)
        ]
    }


def faq_ld(faqs):
    return {
        "@type":"FAQPage",
        "mainEntity":[
            {"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}}
            for q,a in faqs
        ]
    }


def faq_html(faqs):
    return "\n".join(
        f'<div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>{q}</span><span class="faq-arrow">+</span></button><div class="faq-a">{a}</div></div>'
        for q,a in faqs
    )


def breadcrumb_html(items):
    """Items: list of (name, path) tuples; last is current (no link)."""
    parts = []
    for i,(name,path) in enumerate(items):
        if i == len(items)-1:
            parts.append(f"<span>{name}</span>")
        else:
            parts.append(f'<a href="{path}">{name}</a>')
    return '<span>/</span>'.join(parts)


# ─── Service pages ─────────────────────────────────────────────────────────
SERVICES = {
    "drain-cleaning": {
        "title": "Drain Cleaning &amp; Hydro Jetting in Abbeville, SC | Plumbing Paramedic 911",
        "description": "Clogged drains and main sewer lines cleared fast in Abbeville, Greenwood, Anderson, Laurens &amp; McCormick. Hydro jetting, augering, camera inspection. Flat-rate from $199. Call (864) 446-8911.",
        "h1": "Drain Cleaning in Abbeville &amp; Upstate SC",
        "badge": "● Same-Day Service Available",
        "intro": "Slow sinks, gurgling toilets, sewer smells, water backing up in the shower — most clogs are not random. They are buildup that's been forming for months and finally chose today to announce itself. We clear them quickly, identify what caused the clog, and tell you whether you have a deeper sewer problem before it floods your floor.",
        "schema_id": "https://plumbingparamedic911.com/#service-draincleaning",
        "service_type": "Drain Cleaning",
        "schema_desc": "Hydro-jetting, augering, and rooter service to clear clogged sinks, tubs, toilets, and main sewer lines across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties.",
        "price_range": "$199 – $699",
        "price_note": "Single drain $199–$349. Hydro jetting from $399. Sewer camera $199.",
        "og": "/images/og/drain-cleaning-1200x630.jpg",
        "body": """
<h3>What we clear, and how</h3>
<p>Where the water backs up helps us narrow down the problem. Hair and soap film build up in shower drains. Grease and food waste line kitchen drains. Wipes and "flushable" products absolutely do not flush — they catch on every pipe joint in your main line. Tree roots find old clay sewer lines from the outside in. Our job is figuring out which of those is causing your specific problem and clearing it without making it worse.</p>
<p>For many household drains — sinks, tubs, showers, toilets — a hand or power auger ("snake") can clear a local obstruction. For a main sewer line, we typically pull a heavier machine. For lines that re-clog repeatedly, hydro jetting (high-pressure water) scrubs the inside of the pipe back to its original diameter and is the only thing that truly clears grease buildup or root intrusion.</p>
<h3>When to call a plumber instead of pouring a chemical</h3>
<ul>
  <li>If a chemical drain cleaner didn't fix it the first time, stop — repeated chemicals corrode old galvanized and cast-iron pipes from the inside</li>
  <li>If more than one drain is slow at the same time, the clog is downstream of those fixtures — likely in the main line</li>
  <li>If water rises in another fixture when you flush a toilet, you have a main-line block — stop running water and call</li>
  <li>If you smell sewer gas inside the house, you have a venting issue or a dry trap — needs professional inspection</li>
  <li>If your house has clay or Orangeburg sewer lines (most homes built before 1980 in Abbeville and Greenwood), you may need camera inspection before recurring clogs return</li>
</ul>
<h3>What's included</h3>
<ul>
  <li>Diagnosis of where the clog is — fixture, branch line, or main</li>
  <li>Single-drain clear with auger, or main-line clear from cleanout</li>
  <li>Camera inspection on request — see the inside of your pipe on a real video screen</li>
  <li>Hydro jetting for grease, scale, and root intrusion</li>
  <li>Honest assessment of whether you have a deeper issue (root damage, sewer-line collapse) and what it would cost to address</li>
  <li>2-year workmanship warranty on any pipe repair we make (clearing a stoppage is not covered, because new buildup can cause a new clog)</li>
</ul>
<h3>Why drains in Upstate SC clog the way they do</h3>
<p>Abbeville and Greenwood have a lot of older housing stock — pre-1960 homes still on galvanized supply and cast-iron drain stacks. As cast iron ages, its inside surface gets rougher; everything that goes down a drain catches on it. That's why a 70-year-old house seems to clog twice a year and a brand-new build never does. Out in rural Abbeville and McCormick counties, septic systems mean that a clog can also be a full tank — we'll tell you before you spend on a snake.</p>
<h3>How much does drain cleaning cost?</h3>
<p>A single drain clear (sink, tub, shower, or toilet) runs $199 to $349 with our flat-rate pricing, depending on how stubborn the grease or root blockage is. Main sewer line cleaning runs $249 to $449 depending on access and severity. Hydro jetting for stubborn grease or root intrusion is $399 to $699. You get the exact price in writing before we start — see our <a href="/pricing/">pricing page</a> for more detail.</p>
<h3>What causes a clogged drain?</h3>
<p>The cause depends on which drain is clogged. Kitchen sinks clog from grease and food particles that coat the inside of the pipe over months. Bathroom sinks and showers clog from hair and soap residue. Toilets clog from excessive paper, wipes marketed as "flushable" (they aren't), or foreign objects. Main sewer lines clog from tree roots that infiltrate pipe joints — especially in older clay or Orangeburg pipes — or from accumulated grease that hardens along the line.</p>
<h3>Signs you need a plumber vs. a DIY fix</h3>
<p>A single slow drain that clears with a plunger or a $5 drain snake from the hardware store is usually fine to handle yourself. Call a plumber when:</p>
<ul>
  <li>More than one drain is slow at the same time — that means the clog is in a shared line or the main</li>
  <li>A plunger or store-bought snake didn't fix it — the clog is deeper than you can reach</li>
  <li>Chemical drain cleaner didn't work (and stop using it — it corrodes pipes)</li>
  <li>Water backs up into a different fixture when you flush or run a sink</li>
  <li>You smell sewer gas inside the house</li>
  <li>The drain clears but clogs again within a week or two — that pattern means a deeper problem</li>
</ul>
<h3>Where we clear drains</h3>
<p>We provide drain cleaning across Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, and Due West — same-day service in most cases, 24/7 for emergencies.</p>
""",
        "faqs": [
            ("How much does drain cleaning cost in Abbeville SC?",
             "A single drain clear runs $199 to $349 with our flat-rate pricing. Main sewer line cleaning is $249 to $449. Hydro jetting for grease or roots is $399 to $699. The exact quote is given in writing before any work begins."),
            ("What's the difference between snaking and hydro jetting?",
             "Snaking (augering) pokes a hole through the clog and pulls debris back. Hydro jetting scrubs the entire inner wall of the pipe with high-pressure water. Snaking is faster and cheaper; hydro jetting is the only fix for grease coating or root intrusion."),
            ("Will Drano damage my pipes?",
             "Chemical drain cleaners are caustic and can corrode old galvanized, copper, and cast-iron pipes from the inside. They are also dangerous to handle. We do not recommend them — especially in pre-1980 Upstate SC homes with original drain stacks."),
            ("Do you offer camera inspection?",
             "Yes. A sewer camera inspection runs $199 to $299 and lets you see exactly what's inside your pipe — roots, breaks, bellies, or scale — on a video screen during the appointment. We recommend it for recurring clogs."),
            ("How do I know if my sewer line is broken vs just clogged?",
             "Signs of a broken sewer line include sewage smells outside, soft or sunken patches in the yard, multiple drain backups across the house, gurgling sounds in toilets, and slow drains that return immediately after clearing. A camera inspection confirms it."),
            ("Can roots really break a sewer line?",
             "Yes — especially in older clay or Orangeburg pipes common in Abbeville, Greenwood, and McCormick. Tree roots find joints, push in, then expand and crack the pipe. Hydro jetting clears them but a permanent fix requires section replacement or pipe lining."),
        ],
    },

    "water-heater-repair-replacement": {
        "title": "Water Heater Repair &amp; Replacement in Abbeville, SC | Plumbing Paramedic 911",
        "description": "Same-day water heater repair and replacement in Abbeville, Greenwood, Anderson, Laurens, McCormick — tank, tankless, gas, electric, heat-pump. Repair from $149; tank replacement starts around $1,800. Call (864) 446-8911.",
        "h1": "Water Heater Repair &amp; Replacement",
        "badge": "● Same-Day Replacement Available",
        "intro": "Cold shower today, no hot water tomorrow — water heaters give some warning before they quit, but not much. We diagnose, repair, and replace tank and tankless models same day in most cases, with stock heaters ranging from 40 to 80 gallons on the truck.",
        "schema_id": "https://plumbingparamedic911.com/#service-waterheater",
        "service_type": "Water Heater Repair",
        "schema_desc": "Diagnose, repair, and install tank and tankless water heaters — gas, electric, and heat-pump models. Same-day replacement in Abbeville, Greenwood, Anderson, Laurens, and McCormick counties.",
        "price_range": "Repair from $149 · replacement from $1,800",
        "price_note": "Repair from $149. Replacement starts around $1,800 for 40 gallons, $2,065 for 50 gallons and $3,100 for tankless. Equipment, access and installation requirements affect the written quote.",
        "og": "/images/og/water-heater-1200x630.jpg",
        "body": """
<h3>Water heater repair vs. replacement: what we check first</h3>
<p>Before recommending a replacement, we identify the heater's fuel type, capacity, age and manufacturer warranty status. We check whether the leak is from the tank shell or a repairable fitting, drain valve, T&amp;P relief valve or connection. For an electric heater we test thermostats and elements; for gas or tankless equipment we evaluate the controls and applicable venting or combustion requirements.</p>
<p><strong>Usually repairable:</strong> a sound tank with one failed electric heating element, thermostat, accessible valve or connection. <strong>Usually replacement:</strong> a leaking tank shell, serious corrosion or an unsafe installation that cannot be reasonably corrected. A heater's age alone is not a diagnosis.</p>
<p><strong>Ask about warranty before replacing:</strong> the data plate's model and serial number help establish equipment age, and the manufacturer's written coverage may affect the decision. A warranty-covered tank can still require paid labor, materials and code-related work. We quote those separately.</p>
<p>Our recorded price-book examples include a single thermostat replacement at $165 (SKU 23-03), a heating element replacement at $285 (SKU 23-01), 40-gallon electric tank installation at $1,800 (SKU 24-03), and 50-gallon electric tank installation at $2,065 (SKU 24-06) during regular hours. Final prices depend on the actual work; the service / diagnostic call is separate. <a href="/pricing/">See how our upfront pricing works</a>.</p>
<h3>Repair or replace?</h3>
<p>The rule of thumb: if your heater is under 8 years old, repair almost always makes sense. Common repairs include thermocouple/igniter on a gas unit (under $200), heating element on an electric unit (under $250), or T&P relief valve and anode rod ($149–$199). Past 10 years, replacement is usually the smarter spend — efficiency, warranty, and reliability all tilt toward a new unit.</p>
<h3>Tank vs tankless</h3>
<p>A 40 or 50-gallon tank is what most Upstate SC homes already have. It's the cheapest install, holds 40–50 gallons of hot water ready to go, and lasts 8–12 years. A tankless unit ("on-demand") heats water as you use it — never runs out, lasts 18–20 years, takes up almost no space, and saves about 25% on energy. The trade-off: tankless costs more to install (starting around $3,100 for tankless vs $1,800 for a 40-gallon tank or $2,065 for a 50-gallon tank) and may require gas-line or electrical upgrades. We'll walk you through both options at quote time.</p>
<h3>What's included in a replacement</h3>
<ul>
  <li>Removal and disposal of the old unit</li>
  <li>New heater (stocked sizes 40, 50, 65, 75, 80 gallons; tankless on order)</li>
  <li>New flex connectors, ball valves, T&amp;P relief valve, expansion tank if required by SC code</li>
  <li>Drip pan and drain line if installed in living space</li>
  <li>Code-compliant venting on gas units</li>
  <li>Permit if your municipality requires one (Abbeville, Greenwood, Anderson all do for new installs)</li>
  <li>Pressure test and full hot-water test before we leave</li>
  <li>Manufacturer warranty (typically 6 years on tank, 10–15 on tankless) plus our 2-year labor warranty</li>
</ul>
<h3>Signs your water heater is dying</h3>
<ul>
  <li>Hot water runs out faster than it used to</li>
  <li>Rust-colored water from hot taps (anode rod or tank corrosion)</li>
  <li>Popping or rumbling sounds (sediment buildup)</li>
  <li>Water around the base of the tank (leak — almost always means replacement)</li>
  <li>Pilot light won't stay lit (thermocouple — usually repairable)</li>
  <li>Heater is older than 10 years</li>
</ul>
<h3>How our diagnosis and written price work</h3>
<p>The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays. Repairs and installations are priced separately. After checking the heater, we explain the problem and provide a written repair or replacement quote for approval. Gas-line, venting, access or electrical changes are discussed before additional work begins.</p>
""",
        "faqs": [
            ("How much does it cost to replace a water heater in Abbeville SC?",
             "Water heater replacement starts around $1,800 for a 40-gallon tank, $2,065 for a 50-gallon tank, and $3,100 for tankless. Equipment, access and installation requirements affect the written quote. The service call is separate; repair or installation pricing is approved before work begins."),
            ("How long does water heater installation take?",
             "A like-for-like tank replacement (same fuel, same size, same location) is typically 2 to 3 hours. A tankless installation is 4 to 7 hours. Conversion from electric to gas, or relocation to a different room, can take a full day."),
            ("Tank or tankless — which is better for a home in Upstate SC?",
             "Tank heaters are cheaper to install and fine for most households. Tankless is worth it if you have a large family, run multiple showers at once, or want to save 25% on energy and don't mind the higher install cost. Both work well in our climate."),
            ("Do you install heat-pump water heaters?",
             "Yes. Heat-pump (or hybrid) water heaters are the most efficient option — they pull heat from the surrounding air. They cost $1,500 to $2,500 installed but qualify for federal tax credits and can cut water-heating bills by 60% in our climate."),
            ("Why is my water heater making a popping noise?",
             "That sound is water bubbling under a layer of mineral sediment that has settled to the bottom of the tank. It's reducing efficiency and shortening the tank's life. We can flush it ($149) and add an anode rod, but tanks more than 10 years old typically need replacing."),
            ("Do you offer financing on water heater replacement?",
             "Yes. In-house financing is available on any job over $500, including water heater replacement. We work with all credit profiles. Ask at quote time and we'll walk you through the options."),
        ],
    },

    "leak-detection": {
        "title": "Leak Detection in Abbeville &amp; Upstate SC | Plumbing Paramedic 911",
        "description": "Find and fix hidden leaks fast in Abbeville, Greenwood, Anderson, Laurens, McCormick. Acoustic, thermal &amp; pressure leak detection. Slab leaks, wall leaks, underground supply lines. Call (864) 446-8911.",
        "h1": "Leak Detection &amp; Repair",
        "badge": "● Same-Day Diagnostic",
        "intro": "A leak you can see is easy. A leak you can hear but can't find — behind drywall, under a slab, buried 18 inches under the front yard — is the one that runs up the water bill and rots out a wall before you notice. We find them with acoustic listening, thermal imaging, and line pressure testing, then fix the specific spot without tearing apart your house.",
        "schema_id": "https://plumbingparamedic911.com/#service-leakdetection",
        "service_type": "Leak Detection",
        "schema_desc": "Acoustic, thermal, and pressure-based leak detection for slab leaks, wall leaks, supply-line breaks, and underground leaks across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties.",
        "price_range": "$149 – $399 detection",
        "price_note": "Diagnostic with locating equipment from $149. Spot repair after location identified from $149.",
        "og": "/images/og/leak-detection-1200x630.jpg",
        "body": """
<h3>Where leaks hide</h3>
<p>The leak you can see is a 5-minute fix. The leaks we get called about are the ones nobody can find:</p>
<ul>
  <li><strong>Slab leaks</strong> — supply lines run under concrete slab in many post-1970 Abbeville and Greenwood homes; a pinhole leak can flood under the floor for weeks before water finds its way up.</li>
  <li><strong>Wall leaks</strong> — supply lines inside walls or running up to second-floor bathrooms drip behind drywall, damaging studs and insulation invisibly.</li>
  <li><strong>Underground supply-line leaks</strong> — between the meter and the house, often in old galvanized or polybutylene; a 1/16th-inch hole leaks 200+ gallons a day.</li>
  <li><strong>Drain leaks</strong> — sometimes inside the floor between stories; you only notice when ceiling stains appear below the upstairs bathroom.</li>
  <li><strong>Pinhole copper leaks</strong> — common in 30+ year old copper plumbing; usually pre-corroded, often appearing in clusters.</li>
</ul>
<h3>How we find them without tearing your house apart</h3>
<p>The traditional method ("cut drywall until we find it") wastes time and damages your home. We use three modern techniques:</p>
<ul>
  <li><strong>Acoustic leak listening</strong> — a high-sensitivity microphone amplifies the sound of escaping water; we trace it to within inches of the leak before cutting anything</li>
  <li><strong>Thermal imaging</strong> — infrared cameras read surface temperature; warm water leaks show up as bright spots, cold leaks as dark</li>
  <li><strong>Line pressure testing</strong> — we isolate sections of plumbing and measure pressure loss to confirm where (not just whether) a leak exists</li>
  <li><strong>Moisture mapping</strong> — for wall or ceiling leaks where the leak point may be several feet from where you see the stain</li>
</ul>
<h3>What you'll see on a typical visit</h3>
<p>We arrive, you show us the symptom (water bill spike, wet spot, stained ceiling, sound of running water). We start with a meter check — if your shut-off valves are all closed and the meter still spins, there is definitely a leak between the meter and your shut-offs. Then we locate it acoustically, mark the spot, and quote the repair. Total diagnostic time is usually 30 to 60 minutes; you'll know what's wrong and what it costs before we open a single wall.</p>
<h3>Repair after detection</h3>
<p>Once located, a typical wall leak repair runs $149 to $399. A slab leak repair (where we can re-route through accessible space) is $399 to $999. A full re-route or pipe replacement varies depending on length and access. We always quote the repair in writing before starting and explain the trade-off between a spot fix and a longer-term re-route.</p>
""",
        "faqs": [
            ("How do I know if I have a hidden water leak?",
             "Sudden spike in your water bill with no usage change, sound of water running when no fixtures are on, warm or wet spots on floor (slab leak), mildew or mold smells, low water pressure, or your water meter spinning with everything shut off. Any of these means call."),
            ("How much does leak detection cost in Abbeville SC?",
             "Flat-rate diagnostic with full locating equipment starts at $149. We give you the location, what's leaking, and a written repair quote in the same visit. The diagnostic fee is credited toward the repair if you proceed."),
            ("What is a slab leak?",
             "A slab leak is a leak in the hot or cold water supply lines that run under the concrete slab foundation of your home. Symptoms include warm spots on the floor, water damage at the base of walls, and sudden water bill increases."),
            ("Can a leak in the wall really cause mold?",
             "Yes — wood framing and drywall are organic, and once wet they support mold growth within 24 to 48 hours. A wall leak left untreated for a week can produce health-affecting mold. We find leaks fast specifically to prevent this."),
            ("Do you fix the leak or just locate it?",
             "Both. We locate first, quote the repair before opening anything, and complete the repair the same day in most cases. Larger jobs (slab re-routes, underground supply-line replacement) are scheduled within a few days."),
            ("Will insurance cover a hidden water leak?",
             "Most homeowner's policies cover sudden and accidental water damage, but not the leak itself or gradual seepage. We document the leak location and provide an itemized invoice that helps your claim — call your insurer the same day you discover the leak."),
        ],
    },

    "plumbing-fixture-installation-repair": {
        "title": "Faucet, Toilet, Sink &amp; Fixture Install in Abbeville, SC | Plumbing Paramedic 911",
        "description": "Faucet, toilet, sink, garbage disposal, shower &amp; fixture installation and repair in Abbeville, Greenwood, Anderson, Laurens, McCormick. Flat-rate from $89. Call (864) 446-8911.",
        "h1": "Plumbing Fixture Install &amp; Repair",
        "badge": "● Same-Day Booking",
        "intro": "Faucets, toilets, sinks, garbage disposals, showers, outdoor spigots, washing-machine valves — every plumbing fixture in your house eventually needs repair or replacement. We do them quickly, with flat-rate pricing and standard parts on the truck.",
        "schema_id": "https://plumbingparamedic911.com/#service-fixtures",
        "service_type": "Plumbing Fixture Installation",
        "schema_desc": "Install and repair faucets, toilets, sinks, garbage disposals, showers, outdoor spigots, washing-machine valves, and other plumbing fixtures across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties.",
        "price_range": "$89 – $1,999",
        "price_note": "Toilet repair from $89. Faucet install $249–$429. Sink install $149–$349. Shower install $599–$1,499.",
        "og": "/images/og/fixtures-1200x630.jpg",
        "body": """
<h3>Fixtures we install and repair</h3>
<ul>
  <li><strong>Toilets</strong> — fill valves, flappers, supply lines, wax rings, and full bowl/tank replacement. Standard install $349–$599; high-efficiency or wall-hung models on request.</li>
  <li><strong>Faucets</strong> — bath, kitchen, laundry, outdoor. Install supplied faucet $249–$429; faucet repair $89–$169.</li>
  <li><strong>Sinks</strong> — drop-in, undermount, farmhouse, vessel. $149–$349 for a like-for-like swap; more for new countertop work.</li>
  <li><strong>Garbage disposals</strong> — Insinkerator, Waste King, KitchenAid. Install $149–$299; jam-clearing $89.</li>
  <li><strong>Showers and tub valves</strong> — single-handle, dual-handle, pressure-balanced, thermostatic. Valve replacement $349–$699 in finished walls; new shower install $599–$1,499.</li>
  <li><strong>Outdoor spigots and hose bibs</strong> — frost-free replacement $149–$249, including soldered copper or PEX connection.</li>
  <li><strong>Washing-machine valves and laundry boxes</strong> — old gate valves replaced with quarter-turn ball valves, $179–$249.</li>
  <li><strong>Bidets, water filters, ice-maker lines, dishwasher hookups</strong> — quoted on request.</li>
</ul>
<h3>"You break it, you fix it" — fixtures that have already failed</h3>
<p>The most common emergency call we get on a fixture: a homeowner tried to swap a toilet or kitchen faucet, hit a frozen shut-off valve, broke it off, and water is now spraying. Don't panic — shut off the main, call us, we'll have the right shut-off valve and angle stops on the truck. We can usually clean up a DIY fail, install the new fixture, and have you back to running water in under two hours.</p>
<h3>What's included with every install</h3>
<ul>
  <li>Removal and disposal of the old fixture</li>
  <li>New supply lines, valves, and wax rings (toilets) or flanges as needed</li>
  <li>Code-compliant connections with quarter-turn shut-offs</li>
  <li>Pressure test and full functional check (drain, fill, water-tight)</li>
  <li>2-year warranty on labor</li>
</ul>
<h3>When to repair, when to replace</h3>
<p>A leaking faucet under 5 years old is almost always a $20 cartridge repair. Over 10 years, the seats and stems are worn and replacement makes more sense. Toilets that wobble usually need a new wax ring and flange repair. Garbage disposals that hum but don't spin can usually be unjammed for $89; if the motor is dead, replacement is the only option. We'll always tell you up-front which path is cheaper over the next 5 years.</p>
""",
        "faqs": [
            ("How much does it cost to replace a kitchen faucet?",
             "Installation of a customer-supplied kitchen faucet is $249 to $429 flat-rate. If you'd like us to supply the faucet, mid-range models add $99 to $299 depending on brand and style."),
            ("How much does it cost to install a toilet?",
             "Like-for-like toilet replacement is $349 to $599 installed. That includes the new bowl/tank assembly (standard height or comfort height), new wax ring, new supply line, new fill valve, and disposal of the old toilet."),
            ("Why does my toilet rock?",
             "A rocking toilet means the toilet isn't sitting flush on the floor — usually because the closet flange is broken or set too low. Left long enough, water will leak under the toilet, rotting the subfloor. The fix is to lift the toilet, repair the flange, and reset on a new wax ring."),
            ("Can you install a customer-supplied fixture?",
             "Yes. We install your fixture (faucet, toilet, sink, disposal, etc.) for the flat install price. We don't warranty manufacturer defects on customer-supplied parts — only our installation workmanship — but standard 2-year labor warranty applies."),
            ("My faucet drips constantly — repair or replace?",
             "A constant drip is almost always a worn cartridge or O-ring. If your faucet is under 5 years old and a quality brand (Moen, Delta, Kohler), repair is $89 to $169 and lasts. Older or low-end faucets often make more sense to replace."),
            ("Do you install bidets?",
             "Yes. Both add-on bidet seats (which connect to the existing water supply, $129 install) and standalone bidet fixtures (full install $349–$699). Heated and electronic models welcome."),
        ],
    },

    "well-pump-repair": {
        "title": "Well Pump Repair &amp; Installation in Abbeville &amp; Upstate SC | Plumbing Paramedic 911",
        "description": "Submersible &amp; jet well pump repair, pressure tank replacement, water-line install across rural Abbeville, McCormick, Calhoun Falls &amp; Upstate SC. Same-day service. Call (864) 446-8911.",
        "h1": "Well Pump Repair &amp; Installation",
        "badge": "● Same-Day Rural Service",
        "intro": "If you're on well water, your house has no water when the pump fails — period. We diagnose and repair submersible and jet pumps, replace pressure tanks, and fix pressure-switch and bladder-tank problems same-day across rural Abbeville, McCormick, Calhoun Falls, and the surrounding farms.",
        "schema_id": "https://plumbingparamedic911.com/#service-wellpump",
        "service_type": "Well Pump Service",
        "schema_desc": "Submersible and jet pump repair, pressure tank replacement, pressure-switch troubleshooting, well water testing, and well water filtration across rural Upstate South Carolina.",
        "price_range": "$349 – $2,299+",
        "price_note": "Pump repair from $349. Pump replacement $1,499–$2,299 up to 200 ft; deeper wells from $2,299. Pressure tank $499–$899. Water test $99–$199.",
        "og": "/images/og/well-pump-1200x630.jpg",
        "body": """
<h3>What kind of well pump do you have?</h3>
<p>Two basic types: submersible (the pump is at the bottom of the well, underwater) and jet (the pump is on the surface, suction-pulling water up). Most Upstate SC wells drilled in the last 30 years are submersible — they last longer and push water from any depth. Older shallow wells (under 25 feet) often have jet pumps. The repair cost and process is different for each; we identify which you have on arrival.</p>
<h3>Common well-water problems we fix</h3>
<ul>
  <li><strong>No water at any tap</strong> — pump has failed, pressure switch is bad, breaker is tripped, or pressure tank is waterlogged. We check the power supply, pressure switch, tank pressure and pump performance to narrow down the cause before recommending a repair.</li>
  <li><strong>Water pressure too low</strong> — pressure switch set wrong, bladder in pressure tank failed, or pump worn. A switch adjustment may be simple; a failed tank or pump can cost more. We test before quoting.</li>
  <li><strong>Pump runs constantly</strong> — leak somewhere on the system, check valve failed, or pressure tank lost its air charge. Cycling like this kills pumps in months.</li>
  <li><strong>Air spitting from faucets</strong> — drawing air into the system, usually from a low water table or a leaking suction line on jet pumps.</li>
  <li><strong>Dirty, cloudy, or sandy water</strong> — sediment may come from the well, pump disturbance, or household piping. We investigate the source and discuss testing before suggesting a filter.</li>
  <li><strong>Iron or sulfur (rotten egg) smell</strong> — common in Upstate SC well water; treatable with appropriate filtration or aeration.</li>
</ul>
<h3>What's included in a pump replacement</h3>
<ul>
  <li>Pull the old pump from the well (200+ feet of pipe and wire) — this is the labor-intensive part</li>
  <li>New pump matched to your well depth and household demand</li>
  <li>New torque arrestor, splice kit, and rope/safety line</li>
  <li>New check valve and pitless adapter seal if needed</li>
  <li>Reset the system, pressure-test, and confirm full house flow</li>
  <li>2-year warranty on labor; manufacturer warranty on pump (typically 5 years)</li>
</ul>
<h3>Pressure tanks</h3>
<p>The blue or red tank in your basement or pump house is the pressure tank. It contains a rubber bladder filled with compressed air. As the pump runs, water fills the bladder; the air keeps water under pressure between pump cycles. When that bladder fails — every 8–15 years — the pump short-cycles and burns up. Replacement is $499–$899 depending on size (20, 32, or 44 gallon).</p>
<p>In McCormick County? See our <a href="/service-areas/mccormick-sc/well-pump-repair/">McCormick well pump and pressure tank service page</a> for local response details and price ranges.</p>
<h3>Well water testing</h3>
<p>If you've moved into a home with a well, or you haven't tested in a few years, we recommend a basic water test ($99–$199). It checks bacteria (coliform, E. coli), nitrates, iron, hardness, and pH. Based on results we can recommend appropriate filtration — softeners for hard water, sediment filters, iron filters, or UV sterilization.</p>
""",
        "faqs": [
            ("Why does my well pump keep running?",
             "Three common reasons: a leak somewhere on the supply system, a failed check valve letting water drain back, or a pressure tank that has lost its air charge. Constant running burns out pumps quickly — call before the motor fails."),
            ("How much does it cost to replace a well pump in Upstate SC?",
             "Submersible pump replacement runs $1,499 to $2,299 installed for most wells up to 200 feet, depending on pump horsepower. Wells deeper than 200 feet start at $2,299 and are quoted on measured depth, because extra drop pipe, wire and hoist labor add real cost. Jet pump replacement is $499 to $999. Both include the new pump, pull and reinstall labor, a 2-year workmanship warranty, and the manufacturer's warranty on the pump."),
            ("My water has a sulfur smell — is the pump bad?",
             "No — that's hydrogen sulfide gas, common in Upstate SC well water. It's a water-quality issue, not a pump issue. Aeration or activated-carbon filtration eliminates it. We can recommend a system after a basic water test."),
            ("How long does a submersible well pump last?",
             "Average life is 10 to 15 years. Pumps that short-cycle (turn on and off constantly because of a bad pressure tank or leak) fail much sooner — often in 3 to 5 years. Properly sized and maintained, 20+ years is achievable."),
            ("Do you service wells in Calhoun Falls and McCormick?",
             "Yes. We routinely service wells across rural Abbeville County, McCormick County (including lakefront properties near Lake Thurmond), Calhoun Falls, Iva, Donalds, Antreville, and Bradley. We are just a call away."),
            ("Should I get my well water tested?",
             "Yes — at least every 2 years if you've never had issues, and immediately if you've moved into a new home with well water or notice taste/smell changes. A basic test is $99 to $199 and screens for bacteria, nitrates, iron, hardness, and pH."),
        ],
    },

    "backflow-prevention-testing": {
        "title": "Backflow Prevention Testing &amp; Repair in South Carolina | Plumbing Paramedic 911",
        "description": "State-certified backflow prevention assembly testing, repair, and installation in Abbeville, Greenwood, Anderson, Laurens &amp; Upstate SC. Annual testing for irrigation, fire systems, commercial. Call (864) 446-8911.",
        "h1": "Backflow Prevention Testing",
        "badge": "● SC-Certified Testing",
        "intro": "If you have an irrigation system, a fire-sprinkler system, or a commercial property in Upstate SC, your municipal water utility almost certainly requires annual backflow prevention assembly testing. We perform certified testing, file the paperwork with your utility, and repair or replace failing assemblies same-day.",
        "schema_id": "https://plumbingparamedic911.com/#service-backflow",
        "service_type": "Backflow Testing",
        "schema_desc": "South Carolina state-certified backflow prevention assembly testing, repair, and installation for residential, commercial, and irrigation properties. Annual testing and paperwork filing with municipal water utilities.",
        "price_range": "$129 – $599",
        "price_note": "Annual test from $129. Repair from $199. Full assembly replacement $399–$599.",
        "og": "/images/og/backflow-1200x630.jpg",
        "body": """
<h3>What is backflow, and why does it matter?</h3>
<p>"Backflow" is when contaminated water flows backward into the municipal supply — for example, irrigation water (which has been sitting in pipes, in the dirt, mixed with whatever fertilizer or pesticide is on your lawn) being sucked back into the city's drinking water when there's a pressure drop in the main. A backflow prevention assembly is a one-way valve that physically blocks this from happening. South Carolina state law and most municipal water utilities require annual testing of these assemblies on:</p>
<ul>
  <li>Lawn irrigation systems</li>
  <li>Fire-suppression sprinkler systems</li>
  <li>Commercial properties with boilers, dishwashers, or chemical injection</li>
  <li>Properties with auxiliary water supplies (wells in addition to city water)</li>
  <li>Multi-family buildings (apartments, condos)</li>
</ul>
<h3>Annual testing</h3>
<p>If you got a letter from Abbeville Water, Greenwood Commissioners of Public Works, Anderson Joint Regional Water System, or Laurens Commission of Public Works asking for proof of annual backflow testing, that's us. The test takes 20–30 minutes per assembly and consists of measuring pressure differentials across the check valves to confirm they hold. We submit the paperwork to your utility within 5 business days; you get a copy for your records.</p>
<h3>Repair and replacement</h3>
<p>Backflow assemblies that fail testing usually need a rubber check kit or relief valve replacement ($199–$349). If the body is corroded or the assembly is more than 20 years old, full replacement is often more cost-effective ($399–$599 for standard residential RPZ or DCVA). We carry common Watts, Wilkins, Apollo, and Febco parts on the truck.</p>
<h3>New installations</h3>
<p>If you're adding an irrigation system, fire sprinkler, or commercial-use water connection, your project will likely require a backflow assembly. We install in-line or above-ground assemblies to municipal code, schedule the required initial test, and submit paperwork.</p>
<h3>What's included with every test</h3>
<ul>
  <li>Test of every required check valve and relief valve in the assembly</li>
  <li>Written report with measurements (pass/fail and pressure readings)</li>
  <li>Submission of the report to your municipal water utility</li>
  <li>Sticker on the assembly showing date of last test</li>
  <li>Reminder one year out for next test</li>
</ul>
""",
        "faqs": [
            ("How often does my backflow preventer need to be tested?",
             "Annually. South Carolina state law and every major Upstate SC water utility (Abbeville, Greenwood, Anderson, Laurens) require yearly testing of backflow prevention assemblies on irrigation, fire, and commercial connections."),
            ("How much does backflow testing cost?",
             "An annual test on a standard residential or commercial assembly is $129 to $179, depending on type (RPZ, DCVA, PVB). We file the paperwork with your utility at no additional cost. Testing multiple assemblies on one site is discounted."),
            ("Why did I get a letter from my water utility about backflow?",
             "Your water utility tracks which connections have backflow assemblies and requires proof of annual testing to keep your water service active. If you got a notice, schedule a test before the deadline to avoid service interruption."),
            ("Do you test commercial fire-sprinkler backflow?",
             "Yes. We test residential and commercial RPZ (Reduced Pressure Zone), DCVA (Double Check Valve Assembly), and PVB (Pressure Vacuum Breaker) assemblies on irrigation, fire-suppression, and chemical-injection systems across Upstate SC."),
            ("My backflow preventer failed the test — what now?",
             "We can almost always repair on the spot. Most failures are a worn rubber check kit or relief valve, $199 to $349 in parts and labor. If the assembly body is corroded or obsolete, full replacement is $399 to $599. We re-test before leaving and file the updated paperwork."),
            ("Are you certified to test backflow in South Carolina?",
             "Yes. Owner Eric Callaway holds the appropriate South Carolina certifications to test backflow prevention assemblies and is recognized by the major Upstate SC water utilities. Our test reports satisfy state and municipal requirements."),
        ],
    },

    "commercial-plumbing": {
        "title": "Commercial Plumbing in Abbeville &amp; Upstate SC | Plumbing Paramedic 911",
        "description": "Full-service commercial plumbing for restaurants, offices, retail, multi-family &amp; industrial in Abbeville, Greenwood, Anderson, Laurens, McCormick SC. 24/7 service, scheduled maintenance. Call (864) 446-8911.",
        "h1": "Commercial Plumbing Services",
        "badge": "● 24/7 Commercial Service",
        "intro": "When a restaurant's grease trap backs up at 11 AM, or an office building's water heater fails on a Monday morning, the cost isn't just the repair — it's lost revenue, unhappy customers, and frustrated tenants. We service commercial properties across Upstate SC with the same 24/7 responsiveness and flat-rate pricing we bring to homes.",
        "schema_id": "https://plumbingparamedic911.com/#service-commercial",
        "service_type": "Commercial Plumbing",
        "schema_desc": "Full-service commercial plumbing for restaurants, offices, retail, industrial, and multi-family properties across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties. 24/7 service, scheduled maintenance, code-compliant installs.",
        "price_range": "Quoted per job",
        "price_note": "Service / diagnostic call: $79 weekdays, $99 after hours and weekends, and $158 after midnight or on holidays. Commercial water heaters, grease traps, backflow, and repipes are priced separately and approved before work begins.",
        "og": "/images/og/commercial-1200x630.jpg",
        "body": """
<h3>Properties we serve</h3>
<ul>
  <li><strong>Restaurants and food service</strong> — grease traps, dish stations, ice machines, walk-in cooler drains, three-compartment sinks, mop sinks, gas connections</li>
  <li><strong>Offices and professional buildings</strong> — restrooms, breakroom kitchens, water heaters (commercial gas/electric), drinking fountains</li>
  <li><strong>Retail spaces</strong> — restroom plumbing, customer-facing fixtures, mop sinks, ADA compliance</li>
  <li><strong>Multi-family</strong> — apartment buildings, condos, duplexes — unit-level repairs, common-area plumbing, shared water heaters, backflow assemblies</li>
  <li><strong>Light industrial</strong> — boiler feed, process water, chemical injection systems with required backflow protection</li>
  <li><strong>Schools, churches, community centers</strong> — large-volume restroom plumbing, ADA compliance, scheduled inspection</li>
  <li><strong>Medical and dental offices</strong> — clinical sinks, vacuum drains, code-compliant fixture spacing</li>
</ul>
<h3>What's different about commercial work</h3>
<p>Commercial plumbing has different rules: higher-volume fixtures, stricter code compliance (especially for grease, backflow, and gas), and downtime is expensive. We schedule service outside business hours when possible to avoid disrupting your operation; for emergencies, we treat commercial calls with the same 24/7 urgency as residential — often higher, since a backed-up restaurant kitchen costs $1,000+ per hour in lost service.</p>
<h3>Services on offer</h3>
<ul>
  <li><strong>Grease trap pumping, cleaning, and replacement</strong> — restaurant-required intervals, manifest-tracked disposal</li>
  <li><strong>Commercial water heaters</strong> — gas, electric, and tankless; 75–199-gallon capacity</li>
  <li><strong>Backflow testing and repair</strong> — annual, with paperwork filed to your utility</li>
  <li><strong>Drain and sewer service</strong> — main-line clearing, hydro jetting, camera inspection</li>
  <li><strong>Repipes and re-routes</strong> — copper, PEX, CPVC, galvanized replacement</li>
  <li><strong>Fixture replacement</strong> — commercial-grade faucets, flushometers, urinals, ADA-compliant fixtures</li>
  <li><strong>Gas-line install and repair</strong> — for kitchen appliances, water heaters, boilers</li>
  <li><strong>Preventive maintenance contracts</strong> — quarterly or annual inspection on a fixed schedule</li>
</ul>
<h3>Pricing and billing</h3>
<p>Commercial work is quoted on-site after inspection. We use the same flat-rate, written-quote-before-work-starts policy as on residential, but we can also bill against open POs for property management companies and offer monthly statements for recurring service contracts. Net-30 terms available for established accounts.</p>
""",
        "faqs": [
            ("Do you service commercial accounts on emergency dispatch?",
             "Yes — and we prioritize commercial emergencies because the downtime cost is so much higher than residential. We treat a commercial emergency in Abbeville or Greenwood as a drop-everything call \u2014 we are just a call away."),
            ("Do you offer property management contracts?",
             "Yes. We work with property management companies across Upstate SC on recurring maintenance contracts and tenant-call dispatch. Monthly statement billing and net-30 terms available for established accounts."),
            ("Can you handle restaurant grease traps?",
             "Yes. We service indoor and outdoor grease interceptors, perform required cleaning intervals, and provide manifest-tracked disposal. We can also retrofit non-compliant kitchens to bring them up to current municipal code."),
            ("Do you do commercial water-heater replacements after hours?",
             "Yes — and we recommend it for active businesses. Most commercial water heater replacements happen overnight to avoid customer-facing downtime. Same flat-rate pricing applies, plus after-hours surcharge."),
            ("Are you certified for commercial backflow testing?",
             "Yes. We test commercial RPZ and DCVA backflow assemblies on irrigation, fire-suppression, and process-water connections across Upstate SC, and file the required paperwork with the appropriate municipal water utility."),
            ("Can you work with our general contractor on a new build?",
             "Yes. We sub on new commercial construction and tenant build-outs across Upstate SC, including restaurants, retail, and office space. We work to plans, pull permits, and schedule inspections directly with the municipality."),
        ],
    },

    "tankless-water-heater-installation-repair": {
        "title": "Tankless Water Heater Install &amp; Repair | Abbeville SC | Plumbing Paramedic 911",
        "description": "Tankless water heater installation and repair across Upstate SC. Flat-rate pricing, 2-year workmanship warranty, SC Master Plumber licensed. Call (864) 446-8911.",
        "h1": "Tankless Water Heater Installation &amp; Repair",
        "badge": "● Endless Hot Water, Lower Energy Bills",
        "intro": "Running out of hot water halfway through a shower gets old fast. A tankless (on-demand) water heater heats water only when you need it — which means endless hot water and lower energy bills compared to a traditional tank.",
        "schema_id": "https://plumbingparamedic911.com/#service-tankless",
        "service_type": "Tankless Water Heater Installation and Repair",
        "schema_desc": "Tankless water heater installation, repair, and maintenance across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties. Gas and electric models.",
        "price_range": "Repair from $199 · installation from $3,100",
        "price_note": "Repair from $199. New tankless installation starts around $3,100. Tank-to-tankless conversion quoted on-site.",
        "og": "/images/og/tankless-water-heater-1200x630.jpg",
        "body": """
<h3>Why go tankless?</h3>
<p>A traditional tank heater keeps 40 to 80 gallons of water hot around the clock — even at 3 AM when nobody's using it. A tankless unit fires only when you open a hot-water tap, heats the water on demand, and shuts off when you close the tap. The result: you never run out of hot water, and your energy bill for water heating drops 20 to 40 percent depending on the model and your usage.</p>
<p>Tankless units also last longer — 20 years is typical with annual maintenance, versus 8 to 12 for a traditional tank. They take up far less space (wall-mounted, about the size of a carry-on suitcase), and they eliminate the risk of a 50-gallon tank rupture flooding your utility room.</p>
<h3>What we handle</h3>
<ul>
  <li><strong>New tankless water heater installation</strong> — gas or electric, whole-house or point-of-use</li>
  <li><strong>Tankless repair</strong> — no hot water, error codes, flow sensor issues, ignition failure, temperature fluctuation</li>
  <li><strong>Annual descaling and flushing</strong> — removes mineral buildup and keeps your unit running at peak efficiency, especially on the harder well water outside the city limits</li>
  <li><strong>Tank-to-tankless conversion</strong> — replacing an old tank-style heater with a tankless system, including any gas line, venting, or electrical upgrades needed</li>
</ul>
<h3>Where we install</h3>
<p>We install and repair tankless water heaters across Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, and Due West. Whether you're building new, replacing a failed tank heater, or upgrading for efficiency, we'll walk you through gas vs. electric, sizing for your household, and what the install involves — before you commit to anything.</p>
<h3>What to expect</h3>
<p>Like everything we do, you get a flat-rate price in writing before we start — no surprise charges — and a 2-year warranty on our workmanship, plus the manufacturer's warranty on the heater. Most tankless installs are completed in a single day. Repairs are typically same-day.</p>
""",
        "faqs": [
            ("How much does a tankless water heater cost to install?",
             "Tankless water heater installation starts around $3,100. Equipment, access, gas-line, electrical and venting requirements affect the written quote. We give you a flat-rate written quote before any work begins."),
            ("Is a tankless water heater worth it?",
             "For most households, yes. You'll save 20 to 40 percent on water-heating energy costs, never run out of hot water, and the unit lasts about twice as long as a tank. The upfront cost is higher, but the lifetime cost is usually lower."),
            ("Do tankless water heaters need maintenance?",
             "Yes — annual descaling (flushing with vinegar solution) is recommended, especially on the harder well water common outside the city limits. Without it, mineral buildup reduces efficiency and can trigger error codes. We offer annual maintenance service."),
            ("Can you convert my tank water heater to tankless?",
             "Yes. We handle the full conversion — removing the old tank, installing the tankless unit, and upgrading gas lines, venting, or electrical as needed. We'll quote the complete job upfront so there are no surprises."),
            ("What brands of tankless water heaters do you install?",
             "We install major brands including Rinnai, Navien, Noritz, and Rheem. We'll recommend a unit based on your household size, water usage, and whether you want gas or electric."),
            ("How long does a tankless water heater last?",
             "With annual maintenance, a quality tankless unit lasts 20 years or more — roughly double the lifespan of a traditional tank water heater."),
        ],
    },

    "slab-leak-repair": {
        "title": "Slab Leak Repair | Abbeville &amp; Upstate SC | Plumbing Paramedic 911",
        "description": "Slab leak detection and repair in Abbeville, Greenwood, Anderson &amp; Upstate SC. Locate and fix leaks under your foundation without tearing up your whole yard. Call (864) 446-8911.",
        "h1": "Slab Leak Repair",
        "badge": "● Pinpoint Accuracy, Minimal Disruption",
        "intro": "A slab leak — a leak in the water line running under your home's concrete foundation — is one of the trickiest plumbing problems to catch early. We use leak detection equipment to pinpoint exactly where a slab leak is before we start any repair, which means less digging, less mess, and a lower bill.",
        "schema_id": "https://plumbingparamedic911.com/#service-slableak",
        "service_type": "Slab Leak Repair",
        "schema_desc": "Slab leak detection and repair services across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties. Non-invasive detection, minimal-disruption repair.",
        "price_range": "$399 – $2,500+",
        "price_note": "Detection from $399. Spot repair from $799. Re-route from $1,500. Quoted in writing before work begins.",
        "og": "/images/og/slab-leak-repair-1200x630.jpg",
        "body": """
<h3>Warning signs of a slab leak</h3>
<ul>
  <li><strong>A warm or wet spot on an otherwise dry floor</strong> — hot-water slab leaks heat the concrete above them</li>
  <li><strong>Your water bill jumped with no explanation</strong> — a steady leak under the slab runs 24/7</li>
  <li><strong>Low water pressure throughout the house</strong> — water escaping before it reaches your fixtures</li>
  <li><strong>The sound of running water when every fixture is off</strong> — listen near the floor in a quiet house</li>
  <li><strong>Cracks appearing in your flooring or foundation</strong> — water undermining the soil beneath the slab</li>
  <li><strong>Mold or mildew smell with no visible source</strong> — moisture wicking up through the slab</li>
</ul>
<h3>How we find slab leaks</h3>
<p>Guessing where a slab leak is means tearing up concrete until you find it — expensive and destructive. We use acoustic detection, pressure testing, and thermal imaging to pinpoint the exact location of the leak before we cut a single inch of concrete. In most cases, we can locate the leak within a few square feet, which means the repair opening is small and the cost stays down.</p>
<h3>Repair options</h3>
<p>Once we've located the leak, we'll walk you through your options and give you a flat-rate price in writing before any work begins:</p>
<ul>
  <li><strong>Spot repair</strong> — open the slab at the leak point, repair or replace the damaged section of pipe, patch the concrete. Best when the rest of the line is in good condition.</li>
  <li><strong>Re-route</strong> — run a new water line through the wall or attic to bypass the under-slab line entirely. Best when the under-slab pipe is old or has leaked before, since it avoids future slab cuts.</li>
  <li><strong>Full repipe</strong> — replace all under-slab supply lines. Recommended when the original plumbing is deteriorated system-wide (common in homes with copper supply lines from the 1960s–1980s that have thinned from the inside).</li>
</ul>
<h3>Don't wait on a slab leak</h3>
<p>A slab leak that goes untreated can undermine your foundation, cause mold growth, and run your water bill up hundreds of dollars a month. If you're seeing any of the warning signs above, call us. We serve Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, and Due West — 24/7 for emergencies.</p>
""",
        "faqs": [
            ("How much does slab leak repair cost?",
             "Detection runs $399 to $599. A spot repair (opening the slab, fixing the pipe, patching) typically costs $799 to $1,500. A re-route to bypass the under-slab line runs $1,500 to $2,500+. We give you a flat-rate written quote before any work begins."),
            ("How do you detect a slab leak without tearing up the floor?",
             "We use acoustic leak detection equipment, pressure testing, and thermal imaging to pinpoint the leak location through the concrete — no guessing, no exploratory demolition. In most cases, we can locate the leak within a few square feet."),
            ("Can a slab leak damage my foundation?",
             "Yes. Water leaking under a concrete slab erodes the soil that supports the foundation. Over time, this can cause the slab to settle unevenly, crack, and shift — leading to structural damage that's far more expensive to repair than the leak itself."),
            ("Should I repair or re-route a slab leak?",
             "If the pipe is otherwise in good condition and this is a first-time leak, a spot repair is usually the most cost-effective fix. If the pipe has leaked before, is old copper that's thinning, or is in a hard-to-reach location, a re-route through the wall or attic avoids future slab cuts."),
            ("How long does slab leak repair take?",
             "Detection typically takes 1 to 3 hours. A spot repair can often be completed the same day. A re-route usually takes a full day. We'll give you a timeline along with your quote."),
            ("Is slab leak repair covered by homeowners insurance?",
             "Many homeowners insurance policies cover sudden and accidental water damage from a slab leak, though they typically don't cover the plumbing repair itself. We recommend contacting your insurance company as soon as you suspect a slab leak — we can provide documentation of the damage for your claim."),
        ],
    },

    "water-filtration-softener-systems": {
        "extra_section": """  <section class="section" id="waterdrop-products" aria-labelledby="waterdrop-heading">
    <div class="container">
      <h2 id="waterdrop-heading">Waterdrop systems and replacement filters</h2>
      <p style="margin-bottom:20px">As an Amazon Associate, Plumbing Paramedic 911 earns from qualifying purchases. Eric's current recommendations, with live Amazon pricing, are in the equipment shop.</p>
      <div class="nav-grid">
        <a class="nav-card" href="/shop/#waterdrop-g3p800">
          <h3>Waterdrop G3P800</h3>
          <p>800 GPD under-sink reverse osmosis system.</p>
          <span class="arrow">See in the shop →</span>
        </a>
        <a class="nav-card" href="/shop/#waterdrop-g3p600">
          <h3>Waterdrop G3P600</h3>
          <p>600 GPD under-sink reverse osmosis system.</p>
          <span class="arrow">See in the shop →</span>
        </a>
        <a class="nav-card" href="/shop/#waterdrop-g3-n1cf">
          <h3>G3-N1CF replacement filter</h3>
          <p>6-month replacement cartridge for compatible Waterdrop G3 systems.</p>
          <span class="arrow">See in the shop →</span>
        </a>
        <a class="nav-card" href="/shop/#waterdrop-g3-n3cb">
          <h3>G3-N3CB replacement filter</h3>
          <p>12-month replacement cartridge for compatible Waterdrop G3 systems.</p>
          <span class="arrow">See in the shop →</span>
        </a>
        <a class="nav-card" href="/shop/#waterdrop-g3-combo">
          <h3>G3 CF + CB filter pack</h3>
          <p>Two G3-N1CF cartridges and one G3-N3CB cartridge.</p>
          <span class="arrow">See in the shop →</span>
        </a>
        <a class="nav-card" href="/shop/#waterdrop-mnr35">
          <h3>MNR35 remineralization filter</h3>
          <p>Inline filter that adds minerals back to water after reverse osmosis. Check fit before ordering.</p>
          <span class="arrow">See in the shop →</span>
        </a>
      </div>
      <p style="margin-top:18px"><a class="btn btn-blue" href="/shop/">Browse the equipment shop →</a></p>
    </div>
  </section>
""",
        "title": "Water Filtration &amp; Softener Systems | Abbeville SC | Plumbing Paramedic 911",
        "description": "Whole-house water filtration and water softener installation in Abbeville, Greenwood, Anderson &amp; Upstate SC. Flat-rate pricing, manufacturer's warranty on equipment. Call (864) 446-8911.",
        "h1": "Water Filtration &amp; Softener Systems",
        "badge": "● Cleaner Water, Longer Appliance Life",
        "intro": "Hard water and well water can mean scale buildup on your fixtures, spotty dishes, dry skin, and shorter appliance life. A whole-house filtration or softener system fixes that at the source, before water ever reaches a faucet.",
        "schema_id": "https://plumbingparamedic911.com/#service-filtration",
        "service_type": "Water Filtration and Softener Installation",
        "schema_desc": "Whole-house water filtration and water softener installation, repair, and maintenance for homes on city water and private wells across Abbeville, Greenwood, Anderson, Laurens, and McCormick counties.",
        "price_range": "$899 – $3,500+",
        "price_note": "Basic softener install from $899. Softener + filtration combo from $1,800. Well-water treatment systems quoted on-site.",
        "og": "/images/og/water-filtration-1200x630.jpg",
        "body": """
<h3>Start with the symptoms and a water test</h3>
<p>Scale on a showerhead, orange staining in a sink, sulfur odor or sediment in a faucet can come from different water-quality problems. Municipal water and individual wells are not interchangeable: hardness, iron, pH and other conditions should be tested at the property before selecting equipment.</p>
<p>A whole-house treatment system can address specific concerns at the point where water enters the home. A softener targets hardness; sediment and iron may need different equipment. We'll explain test results, maintenance and installation requirements before recommending a system.</p>
<h3>What we install and service</h3>
<ul>
  <li><strong>Whole-house water softener</strong> — removes calcium and magnesium (hardness) from city or well water, protecting fixtures and appliances</li>
  <li><strong>Sediment and carbon filtration</strong> — for well water or city water with taste, odor, or particulate issues</li>
  <li><strong>Iron and sulfur filters</strong> — for well water with rotten-egg smell or orange/brown staining</li>
  <li><strong>Combination softener + filtration systems</strong> — the most common install for well-water homes</li>
  <li><strong>UV disinfection</strong> — for well water that tests positive for bacteria</li>
  <li><strong>Reverse osmosis (under-sink)</strong> — for drinking-water quality at a single tap</li>
  <li><strong>Repair and maintenance of existing systems</strong> — resin replacement, media change, valve repair, salt delivery setup</li>
</ul>
<h3>Which water treatment solves which problem?</h3>
<p>A water softener is not the same thing as a drinking-water filter. Start with the water source and an actual test instead of assuming that every home in one town has the same water.</p>
<ul>
  <li><strong>White scale on showerheads or heater fittings:</strong> confirm hardness in grains per gallon; an ion-exchange softener is worth considering only when the measured hardness justifies it.</li>
  <li><strong>Chlorine taste or odor on municipal water:</strong> check the utility's annual Consumer Confidence Report; appropriately sized activated-carbon filtration may address taste and odor.</li>
  <li><strong>Orange staining or sediment on a private well:</strong> test iron, manganese, pH and sediment before selecting filtration or backwashing equipment.</li>
  <li><strong>Rotten-egg smell:</strong> determine whether it occurs in hot water only or at every tap. A water-heater anode reaction and a well-water problem call for different solutions.</li>
  <li><strong>Concern about specific drinking-water contaminants:</strong> choose a system with a verified contaminant-reduction claim for the substance found; reverse osmosis is not a universal answer.</li>
</ul>
<h3>What the visit and estimate include</h3>
<p>Tell us whether your home uses municipal water or a private well, which fixtures show symptoms, and whether you have recent test results. We check the space available at the main water entry, valve and drain connections, service access, maintenance requirements and any electrical needs. We'll explain options such as a point-of-use filter, carbon, softening, sediment filtration or a combined system only when they address a measured concern.</p>
<p>The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, or $158 after midnight or on holidays. Equipment and installation are priced separately and require approval before work begins. See our <a href="/pricing/">upfront service-call and repair pricing</a>.</p>
<h3>Anderson and Upstate SC service areas</h3>
<p>We work on city-water and private-well properties in <a href="/service-areas/anderson-sc/">Anderson</a>, <a href="/service-areas/greenwood-sc/">Greenwood</a>, <a href="/service-areas/abbeville-sc/">Abbeville</a>, <a href="/service-areas/mccormick-sc/">McCormick</a> and nearby communities. Anderson households can also review our <a href="/water-quality-anderson-sc/">water-quality guide</a>; the utility serving the specific address determines the relevant water report, and private wells need their own tests.</p>
<h3>Independent testing and product certifications</h3>
<p>The CDC recommends annual private-well tests for total coliform bacteria, nitrates, total dissolved solids and pH, plus additional tests based on local risks. Product certification must match the problem: NSF/ANSI 42 addresses certain aesthetic effects; NSF/ANSI 53 covers specific health-related reduction claims; NSF/ANSI 58 addresses reverse osmosis system performance. Certification to a standard does not mean a device treats every contaminant.</p>
<p>References: <a href="https://www.cdc.gov/drinking-water/safety/guidelines-for-testing-well-water.html" rel="noopener noreferrer">CDC private well testing guidance</a> and <a href="https://www.nsf.org/consumer-resources/articles/standards-water-treatment-systems" rel="noopener noreferrer">NSF water treatment standards</a>.</p>
<h3>Where we install</h3>
<p>We install and service water filtration and softener systems for homes on both city water and private wells throughout Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, and Due West.</p>
<h3>No-pressure approach</h3>
<p>We'll walk your water quality concerns through with you honestly — test your water if you'd like, explain what's actually in it and what (if anything) needs treatment. You'll receive a written equipment and installation quote. The equipment carries the manufacturer's warranty, and our labor and workmanship on the install carries a 2-year warranty. Not every home needs a system, and we'll tell you when test results don't justify one.</p>
""",
        "faqs": [
            ("How much does a water softener cost to install?",
             "A basic whole-house water softener installation runs $899 to $1,800 depending on the unit capacity and your home's plumbing. A combination softener + filtration system for well water runs $1,800 to $3,500+. We provide a flat-rate written quote before any work begins."),
            ("Do I need a water softener in Greenwood, SC?",
             "Not automatically. Check your utility's Consumer Confidence Report and test the water at your specific home. Hardness varies by water source; a softener targets hardness minerals, not chlorine taste or every drinking-water concern. Private wells require their own test."),
            ("What's the difference between a water softener and a water filter?",
             "A softener removes hardness minerals (calcium and magnesium) using ion exchange. A filter removes sediment, chlorine, iron, sulfur, or other contaminants using physical or chemical media. Many well-water homes need both."),
            ("How often does a water softener need maintenance?",
             "Salt-based softeners need salt refilled every 4 to 8 weeks depending on usage. The resin bed should be inspected annually and replaced every 10 to 15 years. We can set up a maintenance schedule for you."),
            ("Can you treat well water with a sulfur smell?",
             "Yes. Sulfur smell (rotten-egg odor) in well water is caused by hydrogen sulfide gas. An oxidizing iron/sulfur filter or an aeration system removes it effectively. We'll test your water to determine the right approach."),
            ("Will a water softener affect my septic system?",
             "A softener adds regeneration water and brine to a drain. Suitability depends on system sizing, discharge routing and the condition of your septic system. We review those details instead of promising every setup is safe."),
            ("Do you install water softeners in Anderson, SC?",
             "Yes. We serve Anderson and nearby Upstate communities, but we test or review water data first. Municipal water and private wells may need different equipment; a softener is only for demonstrated hardness."),
            ("Can carbon filtration replace a softener?",
             "Not for hard water. Carbon can help with certain taste and odor concerns; ion-exchange softening reduces hardness minerals. We select equipment according to the actual test and the product's certified treatment claims."),
        ],
    },
}


SERVICE_PAGE_TPL = """\
<main>
  <section class="service-hero">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb}</nav>
      <div class="service-hero-badge">{badge}</div>
      <h1 class="speakable-headline" style="color:white;margin-bottom:12px">{h1}</h1>
      <p class="lead lead-white speakable-summary" style="max-width:640px;margin-bottom:28px">{intro}</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 Call (864) 446-8911</a>
        <a href="/pricing/" class="btn btn-outline-white">💰 See Pricing</a>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div class="grid-2" style="gap:56px;align-items:start">
        <article class="prose">
          <span class="label">About This Service</span>
          <h2>{h1}</h2>
          <div class="divider"></div>
          {body}
        </article>
        <aside>
          <div class="card" style="margin-bottom:20px;border-color:var(--green);background:var(--green-xlt)">
            <div style="font-size:1.5rem;margin-bottom:8px">💰</div>
            <h3 style="margin-bottom:6px;font-size:1.1rem">Typical Price Range</h3>
            <div style="font-family:var(--ff-head);font-size:2rem;font-weight:900;color:var(--green-dk);margin-bottom:8px">{price_range}</div>
            <p style="font-size:.82rem;color:var(--ink3)">{price_note}</p>
            <a href="/pricing/" class="btn btn-green btn-sm" style="margin-top:12px">Open Pricing Calculator →</a>
          </div>
          <div class="card">
            <h3 style="margin-bottom:14px;font-size:1.1rem">Request Service</h3>
            <form class="lead-form" method="post" action="#">
              <div class="form-success">✅ Request received. We'll call you shortly.</div>
              <div class="form-field"><label>Name</label><input type="text" name="name" autocomplete="name"></div>
              <div class="form-field"><label>Phone *</label><input type="tel" name="phone" required autocomplete="tel"></div>
              <div class="form-field"><label>City / Town</label><input type="text" name="city" placeholder="Abbeville, Greenwood, etc."></div>
              <div class="form-field"><label>Describe the issue</label><textarea name="message" style="min-height:60px"></textarea></div>
              <button type="submit" class="btn btn-green" style="width:100%;justify-content:center">Request Service →</button>
            </form>
          </div>
          <div class="card" style="margin-top:20px;text-align:center;background:var(--blue-dk);color:#fff">
            <div style="font-size:2rem;margin-bottom:8px">🚨</div>
            <div style="font-family:var(--ff-head);font-weight:800;font-size:1rem;color:white;margin-bottom:4px">Active emergency?</div>
            <a href="tel:+18644468911" class="speakable-phone" style="font-family:var(--ff-head);font-size:1.6rem;font-weight:900;color:var(--green-lt)">(864) 446-8911</a>
            <div style="font-size:.78rem;color:rgba(255,255,255,.65);margin-top:4px">24/7 · 365 days a year</div>
          </div>
        </aside>
      </div>
    </div>
  </section>

{extra_section}
  <section class="section bg-alt">
    <div class="container" style="max-width:820px">
      <span class="label">Frequently Asked Questions</span>
      <h2 style="margin-bottom:28px">Common questions about this service</h2>
      {faqs_html}
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div style="text-align:center;margin-bottom:28px">
        <span class="label">Service available across</span>
        <h2>Upstate South Carolina</h2>
      </div>
      <div class="nav-grid">
        <a class="nav-card" href="/service-areas/abbeville-sc/"><h3>📍 Abbeville, SC</h3><p>Same-day service. Our home base.</p><span class="arrow">Abbeville →</span></a>
        <a class="nav-card" href="/service-areas/greenwood-sc/"><h3>📍 Greenwood, SC</h3><p>Full coverage county-wide.</p><span class="arrow">Greenwood →</span></a>
        <a class="nav-card" href="/service-areas/anderson-sc/"><h3>📍 Anderson, SC</h3><p>Licensed service across Anderson Co.</p><span class="arrow">Anderson →</span></a>
        <a class="nav-card" href="/service-areas/mccormick-sc/"><h3>📍 McCormick, SC</h3><p>Rural &amp; lakefront properties.</p><span class="arrow">McCormick →</span></a>
      </div>
    </div>
  </section>

  <section style="background:linear-gradient(135deg,var(--green-dk),var(--green));padding:64px 0">
    <div class="container" style="text-align:center">
      <h2 style="color:white;margin-bottom:10px">Ready to schedule?</h2>
      <p style="color:rgba(255,255,255,.9);margin-bottom:24px">Upfront flat-rate pricing. 2-year workmanship warranty. No hidden fees.</p>
      <a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""


def render_service_page(slug: str, s: dict) -> str:
    path = f"/services/{slug}/"
    breadcrumb_items = [("Home","/"),("Services","/services/"),(s["h1"].replace("&amp;","&"), path)]
    breadcrumb_h = breadcrumb_html(breadcrumb_items)
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":s["title"].replace("&amp;","&"),"about":{"@id":s["schema_id"]},"isPartOf":{"@id":BASE_URL+"/#website"},"inLanguage":"en-US","speakable":{"@type":"SpeakableSpecification","cssSelector":[".speakable-headline",".speakable-summary",".speakable-phone"]}},
        {"@type":"Service","@id":s["schema_id"],"name":s["h1"].replace("&amp;","&"),"serviceType":s["service_type"],"url":BASE_URL+path,"description":s["schema_desc"],"provider":{"@id":BASE_URL+"/#localbusiness"},"areaServed":[{"@type":"City","name":c} for c in ["Abbeville","Greenwood","Anderson","Laurens","McCormick","Ninety Six","Calhoun Falls","Due West"]],"hoursAvailable":{"@type":"OpeningHoursSpecification","dayOfWeek":["https://schema.org/Monday","https://schema.org/Tuesday","https://schema.org/Wednesday","https://schema.org/Thursday","https://schema.org/Friday","https://schema.org/Saturday","https://schema.org/Sunday"],"opens":"00:00","closes":"23:59"}},
        breadcrumb_ld(breadcrumb_items),
        faq_ld(s["faqs"]),
    ]
    h = head(s["title"], s["description"], path, og_image=s["og"], extra_jsonld=extra, body_page=f"service-{slug}")
    n = nav("services")
    body = SERVICE_PAGE_TPL.format(
        breadcrumb=breadcrumb_h,
        badge=s["badge"],
        h1=s["h1"],
        intro=s["intro"],
        body=s["body"],
        price_range=s["price_range"],
        price_note=s["price_note"],
        faqs_html=faq_html(s["faqs"]),
        extra_section=s.get("extra_section", ""),
    )
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


# ─── City pages ────────────────────────────────────────────────────────────
CITIES = {
    "abbeville-sc": {
        "city":"Abbeville","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Abbeville,_South_Carolina",
        "lat":34.178172,"lng":-82.379015,
        "response":"Just a call away",
        "title":"Abbeville SC Plumber | Plumbing Paramedic 911",
        "description":"Local SC Master Plumber in Abbeville, SC. 24/7 emergency dispatch, flat-rate pricing, drain cleaning, water heaters, well pumps, leak detection. Based at 13 Callaway Dr — call (864) 446-8911.",
        "og":"/images/og/abbeville-1200x630.jpg",
        "intro":"Plumbing Paramedic 911 is based in Abbeville and has served local homes and businesses since 2015. Owner Eric Callaway is a South Carolina Master Plumber. We handle leaks, drain and sewer problems, water heaters and well systems, with 24/7 emergency dispatch and repair pricing approved before work begins. Call (864) 446-8911 for current availability.",
        "body":"""
<h3>Local plumbing problems specific to Abbeville</h3>
<p>Abbeville has a deep stock of historic homes — many built in the late 1800s and early 1900s, particularly around the Trinity Episcopal and Court Square neighborhoods. These houses often have original galvanized supply lines or early copper that's reaching the end of its life. We see a lot of pinhole copper leaks, low water pressure from corroded galvanized, and 80-year-old cast-iron drain stacks that finally give up. We also see the opposite — newer subdivisions on the edge of town with slab foundations where a hot-water supply leak under the slab causes warm patches on the floor and water bills that double overnight.</p>
<h3>Common services in Abbeville</h3>
<ul>
  <li><strong>Emergency dispatch</strong> — call for current availability from our Abbeville home base</li>
  <li><strong>Galvanized and old-copper repipes</strong> — especially for Trinity, Court Square, and historic-district homes</li>
  <li><strong>Slab leak detection and repair</strong> — for 1970s+ subdivisions</li>
  <li><strong>Water heater replacement</strong> — most Abbeville homes are on city water with electric or gas tank heaters</li>
  <li><strong>Drain cleaning and main sewer line work</strong> — older cast-iron mains, plus city sewer connections</li>
  <li><strong>Backflow testing</strong> — for Abbeville Water utility annual compliance on irrigation and commercial</li>
  <li><strong>Well work</strong> — for the rural fringe of Abbeville County (Antreville, Donalds, Lowndesville)</li>
</ul>
<h3>About Abbeville</h3>
<p>Abbeville sits in the heart of Upstate South Carolina at the seat of Abbeville County. It's a town with a strong sense of history — the "Birthplace and Deathbed of the Confederacy" — and a well-preserved downtown square with the Abbeville Opera House at its center. Around 5,200 people live in the city; another 25,000 in the surrounding county. Most municipal water service is provided by Abbeville Public Utilities; rural areas rely on private wells.</p>
<h3>Why Abbeville homeowners call us first</h3>
<ul>
  <li>We're local — based at 13 Callaway Dr, not driving in from another county</li>
  <li>Eric Callaway is a licensed SC Master Plumber with 25+ years in the plumbing trade</li>
  <li>BBB A+ rated, 30+ Google reviews</li>
  <li>Flat-rate pricing — no hourly surprises</li>
  <li>2-year warranty on our workmanship</li>
  <li>In-house financing on jobs over $500</li>
  <li>Discounts for military, seniors, police, fire, and EMS</li>
</ul>
"""
    },
    "greenwood-sc": {
        "city":"Greenwood","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Greenwood,_South_Carolina",
        "lat":34.196601,"lng":-82.161262,
        "response":"Just a call away",
        "title":"Plumber in Greenwood, SC | 24/7 Emergency &amp; Scheduled Service | Plumbing Paramedic 911",
        "description":"Licensed SC Master Plumber serving Greenwood, SC and Greenwood County 24/7. Drain cleaning, water heaters, well pumps, slab leaks, water softeners, tankless installs. Flat-rate pricing, 2-year workmanship warranty. Call (864) 446-8911.",
        "og":"/images/og/greenwood-1200x630.jpg",
        "intro":"Greenwood is the city we work in most after our own. We cover Greenwood city limits and the surrounding county 24/7, and we are just a call away with no distance charge \u2014 Greenwood pays the same published flat rates as Abbeville. A licensed SC Master Plumber runs every job, from a same-day drain call to a full repipe.",
        "body":"""
<h3>Greenwood plumbing problems we see every week</h3>
<p>Greenwood's municipal water is moderately hard, and we see the consequences on water heaters and fixtures. Scale builds up on heating elements (electric heaters) and shortens tank life from a 12-year average to 6 or 7. Faucet aerators and showerheads clog faster. Pressure-balanced shower valves develop intermittent function. The fix is usually a <a href="/services/water-filtration-softener-systems/">softener or scale-inhibiting filter</a> on the main supply line — something we install regularly in Greenwood and almost never need to install in Abbeville (which has different source water chemistry).</p>
<p>Greenwood also has a wide mix of housing stock. We work in the 1920s-era homes near Uptown Greenwood and along Main Street, the mid-century neighborhoods around Lander University and Self Regional Healthcare, the 1970s subdivisions off Bypass 25 and Montague Avenue, and the newer construction around the Lake Greenwood area. We do everything from cast-iron drain stack work in the older parts of town to <a href="/services/slab-leak-repair/">slab leak detection</a> in newer slab-on-grade builds.</p>
<p>Out near Lake Greenwood — along SC 702 and the marina roads — homes often have well water and septic systems even though they're close to the city. We handle both, and we install <a href="/services/water-filtration-softener-systems/">well-water filtration systems</a> for the iron and sulfur issues common in that area.</p>
<h3>Common services in Greenwood, SC</h3>
<ul>
  <li><strong>Same-day service across Greenwood</strong> — we are just a call away</li>
  <li><strong>Water heater repair and replacement</strong> — our number-one Greenwood call. On city water the chlorine works through the anode rod and the elements; on the county wells it is hardness and iron</li>
  <li><strong><a href="/services/tankless-water-heater-installation-repair/">Tankless water heater installation</a></strong> — popular upgrade for Greenwood homeowners tired of running out of hot water</li>
  <li><strong><a href="/services/water-filtration-softener-systems/">Water softeners and filtration</a></strong> — to extend fixture and heater life on the harder well water around the lake and out in the county</li>
  <li><strong><a href="/services/drain-cleaning/">Drain cleaning and sewer service</a></strong> — including main line clearing for Uptown, Montague, and older Greenwood neighborhoods</li>
  <li><strong><a href="/services/slab-leak-repair/">Slab leak detection and repair</a></strong> — for newer Greenwood subdivisions on slab foundations</li>
  <li><strong><a href="/services/leak-detection/">Leak detection</a></strong> — acoustic, thermal, and slab leak locating</li>
  <li><strong>Well pump work</strong> — for Lake Greenwood and rural Greenwood County properties</li>
  <li><strong>Backflow testing</strong> — annual compliance for Greenwood CPW</li>
  <li><strong>Commercial plumbing</strong> — restaurants on Main Street and Uptown, Lander University area businesses, multi-family, retail along Bypass 25</li>
</ul>
<h3>Neighborhoods and areas we serve in Greenwood</h3>
<p>We work across all of Greenwood — from Uptown and the Main Street corridor, to the neighborhoods around Lander University, to Self Regional Healthcare and the medical campus area, to the residential streets off Montague Avenue and Bypass 25 (US 25), to the subdivisions near Greenwood Mall, to the lakefront and rural properties along SC 702 toward Lake Greenwood. If you're in Greenwood County, we'll come to you.</p>
<h3>About Greenwood</h3>
<p>Greenwood is the seat of Greenwood County and home to about 23,000 people in the city limits and 70,000+ in the county. Lander University is here; so is the headquarters of Self Regional Healthcare. The Uptown district, centered on Main Street, has seen significant revitalization in recent years. Municipal water comes from Greenwood Commissioners of Public Works (CPW), which sources from Lake Greenwood. We're roughly 20 miles east of our Abbeville shop on US 178 / SC 72.</p>
<h3>What plumbing in Greenwood actually costs</h3>
<p>The service / diagnostic call is <strong>$79 Monday–Friday 9 AM–5 PM</strong>, <strong>$99 after hours and weekends</strong>, and <strong>$158 after midnight or on holidays</strong>. No mileage charge, no distance markup. Repair work is flat-rate and approved in writing before it starts. During regular hours, clearing a sink, tub or shower drain is $245, a 40-gallon electric water heater installed is $1,800, and a well tank pressure switch is $165; evenings, weekends and holidays those same jobs are $343, $2,520 and $231. Both columns are published on our <a href="/plumbing-prices-greenwood-sc/">Greenwood plumbing prices page</a>.</p>
<h3>Why Greenwood homeowners call us</h3>
<ul>
  <li>Published flat-rate prices — the number is the number, and it is on the site before you call</li>
  <li>Same rates and same 24/7 response in Greenwood as in Abbeville, with no distance charge</li>
  <li>Licensed SC Master Plumber on every job — Eric Callaway personally on most Greenwood calls</li>
  <li>BBB A+ rated, 30+ Google reviews</li>
  <li>2-year warranty on our workmanship</li>
  <li>In-house financing on jobs over $500</li>
  <li>Military, senior, and first-responder discounts</li>
</ul>
""",
        "faqs":[
            ("How much does a plumber charge in Greenwood, SC?",
             "The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays, with no distance charge to Greenwood. Repair work is flat-rate on top of that. During regular hours, clearing a drain is $225–$325 and a 40-gallon electric water heater installed is $1,800; evenings, weekends and holidays those are $315–$455 and $2,520. Both columns are published on our Greenwood price list."),
            ("Does a repair cost more at night or on a weekend?",
             "Yes. Evenings, weekends and holidays move both the service call and the repair price — clearing a sink, tub or shower drain is $245 during regular hours and $343 after hours, for example. Both numbers are published on our Greenwood plumbing prices page, and if the job can safely wait for regular hours we will tell you."),
            ("Why do water heaters fail faster in Greenwood?",
             "Greenwood's municipal water is moderately hard. Scale builds on electric heating elements and in the bottom of the tank, which shortens a heater's working life from around twelve years to six or seven and clogs aerators and shower valves along the way. Treating the water is usually cheaper over a decade than replacing heaters early."),
            ("Do you install water softeners in Greenwood?",
             "Yes, regularly — it is one of the few services we install far more often in Greenwood than in Abbeville, because the source water chemistry is different. On well properties near Lake Greenwood we also install filtration for iron and sulfur."),
            ("Do you cover Lake Greenwood and the rural parts of the county?",
             "Yes. Properties along SC 702 and the marina roads are often on well and septic even though they are close to town, and we service both. Well pumps, pressure tanks and pressure switches are routine calls for us out there."),
            ("How fast can you get to Greenwood in an emergency?",
             "We dispatch 24 hours a day including weekends and holidays, and we are just a call away. Call for the current ETA — active jobs and weather change it."),
            ("Do you do backflow testing for Greenwood CPW?",
             "Yes. We handle annual backflow testing and the compliance paperwork for irrigation, commercial and fire systems in the Greenwood CPW service area."),
        ],
    },
    "anderson-sc": {
        "city":"Anderson","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Anderson,_South_Carolina",
        "lat":34.503376,"lng":-82.650123,
        "response":"Just a call away",
        "title":"Plumber in Anderson, SC | 24/7 Service | Plumbing Paramedic 911",
        "description":"Licensed plumber serving Anderson, SC and surrounding Anderson County 24/7. Water heaters, drain cleaning, well pumps, fixture install, leak detection. Call (864) 446-8911.",
        "og":"/images/og/anderson-1200x630.jpg",
        "intro":"Plumbing Paramedic 911 covers Anderson 24 hours a day, and we are just a call away with no distance charge \u2014 Anderson pays the same flat rates as our home market. We work inside the city limits, the neighborhoods along US 29 and SC 81, and the wider Anderson County area including Iva, Honea Path, Belton and Pendleton. A licensed SC Master Plumber runs every job.",
        "body":"""
<h3>What plumbing in Anderson actually costs</h3>
<p>The service / diagnostic call is <strong>$79 Monday–Friday 9 AM–5 PM</strong>, <strong>$99 after hours and weekends</strong>, and <strong>$158 after midnight or on holidays</strong>. There is no mileage or distance surcharge for Anderson. Repair work is flat-rate and quoted in writing before it starts. During regular hours, clearing a drain runs $225–$325, a drain camera inspection is $395, and a 40-gallon electric water heater installed is $1,800; evenings, weekends and holidays those same jobs are $315–$455, $553 and $2,520. Both columns are published on our <a href="/plumbing-prices-anderson-sc/">Anderson plumbing prices page</a>.</p>
<h3>The two plumbing problems Anderson calls us about most</h3>
<p><strong>Polybutylene supply lines in 1980s subdivisions.</strong> The gray plastic pipe went into a lot of Anderson-area homes and much of it is now past its service life. These lines rarely weep — they let go at full pressure, which is why so many of our <a href="/emergency-plumber-anderson-sc/">Anderson emergency calls</a> are burst supply lines. A patch will stop tonight's flood; if the rest of the line is the same age, a PEX repipe is the honest recommendation and we will tell you that rather than sell you the same repair four times.</p>
<p><strong>Cast-iron drain stacks in mid-century homes.</strong> Decades of scale shrink the usable diameter until the line re-clogs within weeks of being cleared. Cabling opens a channel. Hydro jetting cleans the pipe wall and buys real time. Neither restores a pipe that has lost its structure — a $395 camera inspection tells you which situation you are in before you spend money on the wrong one. That is the whole reason our <a href="/drain-cleaning-anderson-sc/">Anderson drain cleaning</a> starts with diagnosis.</p>
<h3>Common services in Anderson</h3>
<ul>
  <li><strong>24/7 emergency dispatch</strong> — we are just a call away</li>
  <li><strong><a href="/drain-cleaning-anderson-sc/">Drain cleaning, sewer clearing and hydro jetting</a></strong> — including camera inspection on repeat clogs</li>
  <li><strong>Polybutylene repipes</strong> — common in 1980s Anderson subdivisions</li>
  <li><strong>Cast-iron drain stack replacement</strong> — for mid-century homes</li>
  <li><strong><a href="/water-heater-repair-anderson-sc/">Water heater repair and replacement</a></strong> — tank and tankless</li>
  <li><strong><a href="/services/leak-detection/">Leak detection</a></strong> — acoustic, thermal and slab</li>
  <li><strong><a href="/services/well-pump-repair/">Well pumps and pressure tanks</a></strong> — for rural Anderson County properties</li>
  <li><strong><a href="/services/water-filtration-softener-systems/">Water filtration and softeners in Anderson</a></strong> — first identify the utility or private well, test the specific water concern, then choose carbon, sediment filtration, softening or other appropriate equipment</li>
  <li><strong><a href="/services/backflow-prevention-testing/">Backflow testing</a></strong> — annual compliance for Anderson Regional Joint Water System</li>
  <li><strong><a href="/services/commercial-plumbing/">Commercial plumbing</a></strong> — restaurants, offices, retail and multi-family</li>
</ul>
<h3>Where we work in Anderson County</h3>
<p>Inside Anderson city limits, the neighborhoods along US 29 and SC 81, and out through Iva, Honea Path, Belton, Pendleton, Starr and the rural county. Municipal customers are generally on Anderson Regional Joint Water System; properties outside the lines are typically on well or co-op water, and we service both. Rural well work is a routine call for us, not an exception.</p>
<h3>About Anderson</h3>
<p>Anderson is the seat of Anderson County and the largest city we serve — roughly 28,000 people in the city limits and over 200,000 countywide, within the Greenville–Anderson metropolitan area. The housing stock runs from pre-war in-town homes to 1980s subdivisions to new construction, which is exactly why the plumbing problems here vary so much street to street.</p>
<h3>Why Anderson homeowners and businesses call us</h3>
<ul>
  <li>SC Master Plumber on every job — Eric Callaway personally on most calls</li>
  <li>Flat-rate pricing, published in advance, with no distance markup to Anderson</li>
  <li>24/7 emergency dispatch, including nights, weekends and holidays</li>
  <li>2-year labor and workmanship warranty on anything we install, except drain stoppage calls</li>
  <li>In-house financing on larger jobs</li>
  <li>BBB A+ rating</li>
</ul>
""",
        "faqs":[
            ("Do you actually serve Anderson, or just the surrounding area?",
             "We serve Anderson itself — inside the city limits, the neighborhoods along US 29 and SC 81, and the wider county including Iva, Honea Path, Belton, Pendleton and Starr. Anderson is a regular route for us, not an occasional trip."),
            ("Does a repair cost more at night or on a weekend?",
             "Yes. Evenings, weekends and holidays move both the service call and the repair price — clearing a drain is $245 during regular hours and $343 after hours, for example. We publish both numbers on our Anderson plumbing prices page rather than spring one on you at the door, and if the job can safely wait for regular hours we will tell you."),
            ("Do you charge more because Anderson is further away?",
             "No. There is no mileage or distance surcharge for Anderson. The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays, and flat-rate repair prices are identical to the ones we charge at home."),
            ("My Anderson house has gray plastic water pipe. Is that a problem?",
             "Probably, eventually. Polybutylene was installed widely in 1980s subdivisions across the South and a lot of it is now failing — usually as a sudden full-pressure burst rather than a slow leak. We can repair a single failure, but if the rest of the line is the same vintage we will tell you honestly that a PEX repipe is the better spend."),
            ("Why does my Anderson drain keep clogging in the same spot?",
             "In mid-century Anderson homes that is almost always internal scale in an original cast-iron stack. The pipe's usable diameter has shrunk, so it re-blocks quickly after each clearing. A $395 camera inspection shows whether hydro jetting will buy you years or whether that section needs replacing."),
            ("Who treats the water in Anderson, and does it affect my plumbing?",
             "Anderson addresses may be supplied by different water utilities or by private wells. Check the name on the bill or test your individual well; don't assume one city-wide water report or one treatment system fits every address. We explain filtration and water softening options after checking the actual water."),
            ("Do you install water softeners and filters in Anderson?",
             "Yes. We offer whole-house water filtration, sediment filters, softeners, iron and sulfur treatment and under-sink systems in Anderson. We first check whether the issue is measurable hardness, taste/odor, sediment or a specific contaminant. A softener is not a substitute for a filter and may be unnecessary on soft water."),
            ("Can you get to Anderson overnight for an emergency?",
             "Yes. Dispatch runs 24/7 and we are just a call away. The after-midnight and holiday service-call rate is $158, posted before you book."),
        ],
    },
    "laurens-sc": {
        "city":"Laurens","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Laurens,_South_Carolina",
        "lat":34.499264,"lng":-82.018776,
        "response":"Just a call away",
        "h1":"Plumbers in Laurens, SC",
        "replace_core_faqs":True,
        "title":"Plumbers in Laurens, SC | 24/7 Emergency | Plumbing Paramedic 911",
        "description":"Plumbers in Laurens, SC, 24/7. Weekday diagnostic call $79, no mileage charge. Emergency, water heaters, well pumps. Also Clinton and Gray Court. (864) 446-8911.",
        "og":"/images/og/laurens-1200x630.jpg",
        "intro":"Plumbing Paramedic 911 is a licensed SC Master Plumber serving Laurens, Clinton, Gray Court, Cross Hill and the rest of Laurens County 24/7, dispatched from our Abbeville shop about an hour away, just up SC 252. The weekday service / diagnostic call is $79, evenings and weekends $99, and after midnight and holidays $158, with no mileage charge. We handle emergencies, drains, water heaters and the well-pump work common on rural Laurens County properties. Call (864) 446-8911.",
        "body":"""
<h2>Emergency plumber in Laurens, SC</h2>
<p>Dispatch runs 24 hours a day, 365 days a year, including nights, weekends and holidays, and it covers Laurens, Clinton and Gray Court. Call <a href="tel:+18644468911">(864) 446-8911</a> for the current ETA. Active jobs and weather change it, so we would rather tell you the real number when you call than print one here.</p>
<h3>What to do right now</h3>
<ul>
  <li><strong>Water is actively damaging the home:</strong> close the fixture shutoff or the main water valve if you can reach it safely, then call.</li>
  <li><strong>Sewage is backing up:</strong> stop using every toilet, sink, shower and appliance until the blockage is controlled.</li>
  <li><strong>You smell gas:</strong> leave the building first, then call the gas utility or 911 from outside before arranging any plumbing repair.</li>
</ul>
<h3>Emergency calls we take around Laurens</h3>
<ul>
  <li>Burst or spraying supply line, including older galvanized or early copper pipe in town</li>
  <li>Water coming through a ceiling, wall or light fixture</li>
  <li>Sewage backing up into a toilet, tub or floor drain</li>
  <li>Water heater leaking onto a floor, into a closet or into a crawlspace</li>
  <li>Whole house with no water or no pressure, including well-pump and pressure-tank failures on rural properties</li>
  <li>Main shutoff will not close while a leak is running</li>
</ul>
<p>More detail is on our <a href="/services/24-7-emergency-plumbing/">24/7 emergency plumbing</a> page.</p>
<h3>What an after-hours call costs in Laurens</h3>
<p>The service / diagnostic call is <strong>$79 Monday–Friday 9 AM–5 PM</strong>, <strong>$99 evenings and weekends</strong>, and <strong>$158 after midnight and on holidays</strong>. There is no per-mile or distance surcharge to Laurens. The repair itself moves to the after-hours price too: clearing a sink, tub or shower drain is $245 during regular hours and $343 after hours. If the problem can safely wait for regular hours, we will tell you and book it at the lower price.</p>

<h2>What plumbing in Laurens actually costs</h2>
<div class="table-wrap"><table class="price-table">
<thead><tr><th scope="col">Job</th><th scope="col">Mon–Fri, 9–5</th><th scope="col">After hours</th></tr></thead>
<tbody>
<tr><td class="job-cell">Clear a sink, tub or shower line</td><td class="price-cell" data-label="Regular hours">$245</td><td class="price-cell" data-label="After hours">$343</td></tr>
<tr><td class="job-cell">40-gallon electric water heater installed</td><td class="price-cell" data-label="Regular hours">$1,800</td><td class="price-cell" data-label="After hours">$2,520</td></tr>
<tr><td class="job-cell">50-gallon electric water heater installed</td><td class="price-cell" data-label="Regular hours">$2,065</td><td class="price-cell" data-label="After hours">$2,891</td></tr>
<tr><td class="job-cell">Replace the well tank pressure switch</td><td class="price-cell" data-label="Regular hours">$165</td><td class="price-cell" data-label="After hours">$231</td></tr>
</tbody></table></div>
<p>These are the published flat rates we already charge in Abbeville and Greenwood, with no distance charge to Laurens. Each price is flat-rate under normal access conditions, and the service / diagnostic call is charged separately. You approve the written price before work begins. If access, code-required upgrades, equipment, materials or hidden conditions change the job, we stop, explain the difference and get your approval before going further. <a href="/membership/">VIP Diamond Plan</a> members pay 15% less on covered repairs in either column, and <a href="/financing/">in-house financing</a> is available on jobs over $500. Jobs not listed here, such as 65-, 75- and 80-gallon tanks, heat-pump heaters, hydro jetting and camera inspection, are quoted in writing. See the full <a href="/plumbing-prices-greenwood-sc/">published flat-rate price book</a> or our <a href="/pricing/">pricing page</a>.</p>

<h2>Plumbing problems we see in Laurens and Laurens County</h2>
<h3>In town: Laurens and Clinton</h3>
<p>Inside the city limits we see the same pattern as Abbeville: older housing with galvanized or early copper supply, and cast-iron drains starting to corrode. Water heater and drain calls are routine. Municipal water is provided by Laurens Commission of Public Works (CPW), and we handle <a href="/services/backflow-prevention-testing/">backflow testing</a> for CPW customers.</p>
<h3>Rural Laurens County, including Gray Court and Cross Hill</h3>
<p>Laurens County has a lot of rural acreage, and many homes outside the Laurens and Clinton city limits are on well water and septic. Our <a href="/services/well-pump-repair/">well-pump</a> and pressure-tank work is heavily concentrated here, and same-day service is typical.</p>
<p>The county also has Presbyterian College in Clinton, several manufacturing employers and a strong agricultural footprint. We handle <a href="/services/commercial-plumbing/">commercial plumbing</a> for restaurants and retail along the I-26 corridor and Highway 76, including grease traps and backflow on irrigation systems.</p>

<h2>Towns we serve around Laurens</h2>
<ul>
  <li><strong>Laurens:</strong> inside the city limits and the surrounding neighborhoods, on CPW water.</li>
  <li><strong>Clinton:</strong> in-town homes and businesses, and the area around Presbyterian College. Emergency calls in Clinton are dispatched 24/7.</li>
  <li><strong>Gray Court:</strong> homes and farms, many on wells and septic, with the same 24/7 dispatch.</li>
  <li><strong>Cross Hill:</strong> rural properties where well-pump and pressure-tank work is common.</li>
  <li><strong>The rest of Laurens County:</strong> call us with your address and we will tell you what we can do.</li>
</ul>
<p>Not sure where we cover? See all of our <a href="/service-areas/">service areas</a>.</p>

<h2>Common services in Laurens</h2>
<ul>
  <li><strong><a href="/services/24-7-emergency-plumbing/">Emergency dispatch</a></strong>, 24/7 across Laurens County</li>
  <li><strong><a href="/services/well-pump-repair/">Well pump and pressure-tank repair and replacement</a></strong>, heavy demand on rural properties</li>
  <li><strong><a href="/services/water-heater-repair-replacement/">Water heater repair and replacement</a></strong>: we stock 40-, 50-, 65-, 75- and 80-gallon tanks, and like-for-like tank replacement is usually same-day</li>
  <li><strong><a href="/services/tankless-water-heater-installation-repair/">Tankless water heaters</a></strong>, usually scheduled within a few days</li>
  <li><strong><a href="/services/drain-cleaning/">Drain cleaning, sewer line and hydro jetting</a></strong></li>
  <li><strong><a href="/services/leak-detection/">Slab leak and wall leak detection</a></strong></li>
  <li><strong><a href="/services/backflow-prevention-testing/">Backflow testing</a></strong> for Laurens CPW</li>
  <li><strong><a href="/services/commercial-plumbing/">Commercial plumbing</a></strong>: restaurants, retail, schools, churches</li>
  <li><strong><a href="/services/plumbing-fixture-installation-repair/">Fixture installs</a></strong>: kitchens, bathrooms, laundry</li>
</ul>

<h2>About Laurens</h2>
<p>Laurens is the seat of Laurens County, with about 9,000 in the city and 65,000+ countywide. It's roughly 35 miles east of Abbeville. Municipal water is provided by Laurens Commission of Public Works; rural areas are typically on private wells.</p>

<h2>Why Laurens homeowners call us</h2>
<ul>
  <li>Flat rates posted on the site, including the after-hours column, so the number is not a surprise at the door</li>
  <li>No mileage charge to Laurens</li>
  <li>24/7 dispatch, including nights, weekends and holidays</li>
  <li>SC Master Plumber license on every job</li>
  <li>Same parts, same response, same flat-rate pricing as Abbeville and Greenwood</li>
  <li>2-year warranty on our workmanship</li>
  <li>In-house financing on jobs over $500</li>
  <li>Military, senior, police, fire and EMS discounts</li>
</ul>
""",
        "faqs":[
            ("Do you offer 24/7 emergency plumbing service in Laurens, SC?",
             "Yes. We dispatch to Laurens, Clinton, Gray Court and the rest of Laurens County 24 hours a day, 365 days a year. Call (864) 446-8911."),
            ("How much do you charge to come out to Laurens, SC?",
             "The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays. There is no per-mile or distance surcharge. Repair work is priced separately and approved before it begins."),
            ("Are you a licensed plumber for work in Laurens, SC?",
             "Yes. Eric Callaway holds a South Carolina Master Plumber license, valid for residential and commercial work statewide, including Laurens and Laurens County."),
            ("Do you replace water heaters same-day in Laurens?",
             "In most cases, yes. We stock 40-, 50-, 65-, 75- and 80-gallon tank water heaters and can usually do a like-for-like tank replacement the same day. A 40-gallon electric heater installed is $1,800 during regular hours and $2,520 after hours. Tankless installations are usually scheduled within a few days. Call (864) 446-8911 and we will tell you what is available for your address."),
            ("Do you fix well pumps in the Laurens area?",
             "Yes. We service submersible and jet pumps, pressure tanks and pressure switches on rural properties around Laurens, Clinton, Gray Court and Cross Hill. Same-day service is typical."),
            ("What's your warranty on plumbing work in Laurens?",
             "Equipment such as water heaters, well pumps, water filters and RO systems carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty, except drain stoppage (clog) calls. If our work fails within that window, we come back and fix it at no charge."),
            ("How fast can you get to Laurens in an emergency?",
             "Dispatch is 24/7, including weekends and holidays. Call (864) 446-8911 for the current ETA, because active jobs and weather change it."),
            ("Does a repair cost more at night or on a weekend?",
             "Yes. Evenings, weekends and holidays move both the service call and the repair price. For example, clearing a sink, tub or shower drain is $245 during regular hours and $343 after hours. If the job can safely wait for regular hours, we will say so and book it at the lower price."),
            ("Do you serve Clinton, Gray Court and Cross Hill?",
             "Yes. We serve Clinton, Gray Court and Cross Hill along with Laurens and the rest of Laurens County, with the same 24/7 dispatch, the same flat rates and no mileage charge."),
        ],
    },
    "mccormick-sc": {
        "city":"McCormick","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/McCormick,_South_Carolina",
        "lat":33.913,"lng":-82.292,
        "response":"Just a call away",
        "title":"Plumber in McCormick, SC | Well Pumps, Lakefront Plumbing | Plumbing Paramedic 911",
        "description":"24/7 plumber serving McCormick, SC and lakefront properties near Lake Thurmond. Well pumps, water heaters, drain cleaning, leak detection. Call (864) 446-8911.",
        "og":"/images/og/mccormick-1200x630.jpg",
        "intro":"McCormick is about 30 miles south of our Abbeville shop, on the way to the Georgia border and Lake Thurmond. A huge share of our McCormick calls are well-pump work and lakefront plumbing — homes off the grid, on well-and-septic, with seasonal occupancy patterns that create their own issues.",
        "body":"""
<h3>Local plumbing problems specific to McCormick</h3>
<p>McCormick County has Lake Thurmond on its southwestern edge and Sumter National Forest covering much of the rest. Many rural properties rely on private wells and septic systems. Homes in <a href="/service-areas/savannah-lakes-village-sc/">Savannah Lakes Village</a> have McCormick County water and sewer. Some common calls from rural properties:</p>
<ul>
  <li><strong>Well pump failure</strong> — submersible pumps in 200+-foot wells eventually fail; we replace them with new equipment, pull, splice, and test in a single visit</li>
  <li><strong>Pressure tank failure</strong> — the diaphragm tank that maintains house pressure between pump cycles fails about every 10 years</li>
  <li><strong>Frozen-pipe damage at lake homes</strong> — seasonal homes left unheated through winter routinely lose lines; we repair and add freeze protection</li>
  <li><strong>Septic-line clogs</strong> — between the house and the tank, we clear with augers or jetting; tank pumping is handled by our septic partners</li>
  <li><strong>Sediment in well water</strong> — older wells silt in; we install whole-house sediment filtration</li>
  <li><strong>Sulfur smell</strong> — common in McCormick County well water; treatable with appropriate filtration</li>
</ul>
<h3>Lake Thurmond properties</h3>
<p>Lakefront homes have their own pattern — long supply runs from a pump house to the main house, often through unheated crawl space; multiple bathrooms that see usage spikes (weekend guests); and freeze-vulnerable plumbing because nobody is home to catch a leak in February. We do a lot of winterization work in October–November and rapid response in January–February when something didn't get fully drained.</p>
<h3>Common services in McCormick</h3>
<ul>
  <li><strong><a href="/service-areas/mccormick-sc/well-pump-repair/">Well pump repair, replacement, and pressure tank service</a></strong> — McCormick-specific diagnostics, published price ranges and 24/7 no-water dispatch</li>
  <li><strong>Water quality testing and whole-house filtration</strong></li>
  <li><strong>Sediment, iron, and sulfur filter installation</strong></li>
  <li><strong>Septic line repair (house-side)</strong></li>
  <li><strong>Water heater repair and replacement</strong></li>
  <li><strong>Frozen pipe repair and winterization</strong></li>
  <li><strong>Drain cleaning</strong></li>
  <li><strong>Lakefront fixture installations</strong></li>
</ul>
<h3>About McCormick</h3>
<p>McCormick is the seat of McCormick County, with about 2,800 people in the town and 9,000 countywide. It's bordered by Lake Thurmond (also called Clarks Hill Lake) and Sumter National Forest, making it one of the least densely populated and most outdoor-oriented counties in South Carolina.</p>
<h3>Why McCormick homeowners call us</h3>
<ul>
  <li>We specialize in well-and-septic systems — this isn't an after-thought for us</li>
  <li>Just a call away from our Abbeville shop</li>
  <li>SC Master Plumber license</li>
  <li>2-year workmanship warranty</li>
  <li>Flat-rate pricing — no per-mile charges</li>
</ul>
"""
    },
    "ninety-six-sc": {
        "city":"Ninety Six","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Ninety_Six,_South_Carolina",
        "lat":34.175,"lng":-82.027,
        "response":"Just a call away",
        "title":"Plumber in Ninety Six, SC | 24/7 Service | Plumbing Paramedic 911",
        "description":"Local plumber serving Ninety Six, SC 24/7 — water heaters, drain cleaning, well pumps, leak detection. Flat-rate pricing. Call (864) 446-8911.",
        "og":"/images/og/ninety-six-1200x630.jpg",
        "intro":"Ninety Six sits between Greenwood and Saluda, and we are just a call away from our Abbeville shop. We've serviced homes and businesses in Ninety Six and the surrounding Greenwood County area for years.",
        "body":"""
<h3>Local plumbing problems specific to Ninety Six</h3>
<p>Ninety Six is small but has a wide range of housing — from historic homes near Star Fort to newer subdivisions on the edge of town. Many of the older properties have well-and-septic systems even though they're inside town; the newer subdivisions are typically on Greenwood CPW water and city sewer. Hard water from CPW source is a common issue here, just like in Greenwood — water heaters and fixtures wear faster than they would in Abbeville's softer water.</p>
<h3>Common services in Ninety Six</h3>
<ul>
  <li><strong>Same-day service</strong> — we are just a call away</li>
  <li><strong>Water heater repair and replacement</strong> — anode rods and elements worked through by chlorinated city water, and hardness on the wells outside town</li>
  <li><strong>Drain cleaning and sewer service</strong></li>
  <li><strong>Well pump repair</strong> — for properties on private well</li>
  <li><strong>Water softener installation</strong></li>
  <li><strong>Leak detection</strong></li>
  <li><strong>Fixture installation</strong> — kitchens, bathrooms</li>
  <li><strong>Commercial plumbing</strong> for businesses along Highway 246</li>
</ul>
<h3>About Ninety Six</h3>
<p>Ninety Six is a town of about 2,000 in Greenwood County, named for its historic distance (in miles) from the Cherokee village of Keowee. Ninety Six National Historic Site preserves the site of the Revolutionary War siege. The town is small but tightly knit; word-of-mouth referrals are how most of our Ninety Six customers find us.</p>
<h3>Why Ninety Six homeowners call us</h3>
<ul>
  <li>One of the quickest cities for us to reach — just a call away</li>
  <li>Same flat-rate pricing as Abbeville</li>
  <li>SC Master Plumber license</li>
  <li>2-year warranty on our workmanship</li>
  <li>In-house financing</li>
</ul>
"""
    },
    "calhoun-falls-sc": {
        "city":"Calhoun Falls","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Calhoun_Falls,_South_Carolina",
        "lat":34.094,"lng":-82.595,
        "response":"Just a call away",
        "title":"Plumber in Calhoun Falls, SC | Lakefront &amp; Well Service | Plumbing Paramedic 911",
        "description":"24/7 plumber in Calhoun Falls, SC. Lakefront plumbing, well pumps, freeze protection, water heaters, leak detection on Lake Russell/Richard B. Russell Lake. Call (864) 446-8911.",
        "og":"/images/og/calhoun-falls-1200x630.jpg",
        "intro":"Calhoun Falls is on the western edge of Abbeville County, right on Richard B. Russell Lake. Most of our calls here are lakefront and rural well work — pumps, freeze damage, and seasonal-home plumbing.",
        "body":"""
<h3>Local plumbing problems specific to Calhoun Falls</h3>
<p>Calhoun Falls sits on Richard B. Russell Lake and is the gateway to Calhoun Falls State Park. A high proportion of homes are lakefront or near-lakefront — many of them seasonal or weekend properties. The pattern we see most:</p>
<ul>
  <li><strong>Frozen pipes after long unoccupied stretches</strong> — every winter, multiple lake homes lose a line because the house dropped below freezing and nobody was there</li>
  <li><strong>Well pump and pressure tank failure</strong> — most lakefront properties are on private wells</li>
  <li><strong>Long-run supply line leaks</strong> — pump houses far from the main house mean long buried supply lines, which leak underground without obvious signs</li>
  <li><strong>Sediment and iron in well water</strong> — common in this part of Upstate SC; filtration is the fix</li>
  <li><strong>Seasonal turn-on / turn-off service</strong> — winterizing in fall, recommissioning in spring</li>
</ul>
<h3>Common services in Calhoun Falls</h3>
<ul>
  <li><strong>Well pump repair, replacement, and pressure tank service</strong></li>
  <li><strong>Frozen pipe repair and winterization</strong></li>
  <li><strong>Whole-house water filtration</strong></li>
  <li><strong>Underground supply line leak detection</strong></li>
  <li><strong>Water heater repair and replacement</strong></li>
  <li><strong>Drain cleaning and septic line clearing</strong></li>
  <li><strong>Seasonal turn-on/off for second homes</strong></li>
</ul>
<h3>About Calhoun Falls</h3>
<p>Calhoun Falls is a town of about 1,800 in western Abbeville County, on the South Carolina–Georgia border at Richard B. Russell Lake. Calhoun Falls State Park brings significant seasonal traffic; the town has a small downtown and a strong outdoor-recreation economy.</p>
<h3>Why Calhoun Falls homeowners call us</h3>
<ul>
  <li>We service Calhoun Falls regularly — we know the lakeside properties and their seasonal patterns</li>
  <li>Same SC Master Plumber license, same flat-rate pricing as Abbeville</li>
  <li>2-year workmanship warranty</li>
  <li>Just a call away</li>
  <li>24/7 emergency dispatch — critical for unoccupied lake homes</li>
</ul>
"""
    },
    "due-west-sc": {
        "city":"Due West","state":"South Carolina","abbr":"SC",
        "wiki":"https://en.wikipedia.org/wiki/Due_West,_South_Carolina",
        "lat":34.330,"lng":-82.391,
        "response":"Just a call away",
        "title":"Plumber in Due West, SC | 24/7 Service | Plumbing Paramedic 911",
        "description":"Local plumber serving Due West, SC and Erskine College area 24/7. Water heaters, drain cleaning, well pumps, leak detection. Flat-rate pricing. Call (864) 446-8911.",
        "og":"/images/og/due-west-1200x630.jpg",
        "intro":"Due West is the closest town to our Abbeville shop, and we are just a call away. We serve Due West, Donalds, and the Erskine College area for both routine plumbing and emergency dispatch.",
        "body":"""
<h3>Local plumbing problems specific to Due West</h3>
<p>Due West is home to Erskine College — the oldest four-year college in South Carolina — and the town's housing reflects that: many late-1800s and early-1900s homes around campus, plus newer faculty and family housing on the outskirts. Older homes here have the same plumbing issues as Abbeville's historic district: original galvanized, early copper, and cast-iron drain stacks at the end of their service life. Newer construction is generally on city water and standard PEX or copper.</p>
<p>Outside town limits, much of the surrounding area is rural — wells and septic predominate. We do steady well-pump work in this part of Abbeville County.</p>
<h3>Common services in Due West</h3>
<ul>
  <li><strong>Same-day service</strong> — we are just a call away</li>
  <li><strong>Historic-home repipes</strong> — galvanized and old-copper replacement</li>
  <li><strong>Water heater repair and replacement</strong></li>
  <li><strong>Drain cleaning and main sewer line work</strong></li>
  <li><strong>Cast-iron drain stack assessment and replacement</strong></li>
  <li><strong>Well pump repair</strong> — for rural Due West properties</li>
  <li><strong>Leak detection</strong></li>
  <li><strong>Fixture installation</strong></li>
</ul>
<h3>About Due West</h3>
<p>Due West is a small town of about 1,200 in Abbeville County, in the northeast corner. Erskine College and Erskine Theological Seminary anchor the community. The town has a quiet, historic feel with a tight network of residents — we get a lot of referrals here.</p>
<h3>Why Due West homeowners call us</h3>
<ul>
  <li>Closest outlying city to our Abbeville shop — fastest response time</li>
  <li>Experience with the historic housing stock around the college</li>
  <li>SC Master Plumber license on every job</li>
  <li>Flat-rate pricing</li>
  <li>2-year workmanship warranty</li>
  <li>In-house financing on jobs over $500</li>
</ul>
"""
    },
}


def city_faqs(c):
    if c.get("replace_core_faqs"):
        return list(c["faqs"])
    return [
        (f"Do you offer 24/7 emergency plumbing service in {c['city']}, {c['abbr']}?",
         f"Yes. Plumbing Paramedic 911 dispatches emergency plumbing service to {c['city']}, {c['abbr']} 24 hours a day, 365 days a year. We're just a call away \u2014 call (864) 446-8911 any time."),
        (f"How much do you charge to come out to {c['city']}, {c['abbr']}?",
         f"The service / diagnostic call in {c['city']} is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays. There is no per-mile or distance surcharge, and repair work is priced separately and approved before it begins."),
        (f"Are you a licensed plumber for work in {c['city']}, {c['abbr']}?",
         f"Yes. Eric Callaway holds a South Carolina Master Plumber license, valid for residential and commercial work statewide including {c['city']} and the surrounding {c['state']} area."),
        (f"Do you replace water heaters same-day in {c['city']}?",
         f"In most cases, yes. We stock 40-, 50-, 65-, 75-, and 80-gallon tank water heaters and can usually do a like-for-like tank replacement the same day. Tankless installations are usually scheduled within a few days."),
        (f"Do you fix well pumps in the {c['city']} area?",
         f"Yes. We service submersible and jet well pumps, pressure tanks, and pressure switches across the {c['city']} area and rural surrounding properties. Same-day service is typical."),
        (f"What's your warranty on plumbing work in {c['city']}?",
         f"Equipment such as water heaters, well pumps, water filters and RO systems carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty, except drain stoppage (clog) calls. If our work fails within that window, we come back and fix it at no charge."),
    ] + list(c.get("faqs", []))


CORE_MEMBERSHIP_MARKETS = {"abbeville-sc", "greenwood-sc", "anderson-sc", "mccormick-sc"}
# The seasonal slot holds one offer per city page. The October 2026 repipe
# promotion expired on 2026-10-31, so every market that carried it now carries
# the winter offer instead. /specials/whole-home-repipe/ remains as an
# evergreen repipe pricing page, linked from the repiping service page.
WINTERIZATION_PROMO_MARKETS = {
    "abbeville-sc", "greenwood-sc", "mccormick-sc",
    "anderson-sc", "laurens-sc", "ninety-six-sc", "calhoun-falls-sc", "due-west-sc",
}


def city_winterization_promo(slug: str, city: str) -> str:
    if slug not in WINTERIZATION_PROMO_MARKETS:
        return ""
    return f"""
  <section class="section" style="padding-top:34px;padding-bottom:34px">
    <div class="container">
      <div style="background:linear-gradient(135deg,#0D47A1,#1565C0);border:3px solid var(--green);border-radius:var(--r2);padding:30px;color:white">
        <div class="grid-2" style="gap:34px;align-items:center">
          <div>
            <span class="chip" style="background:var(--green);color:white;margin-bottom:12px">Frozen Pipe Prevention Offer</span>
            <h2 style="color:white;margin-bottom:10px">Stop frozen pipes in your {city} home, and save $50</h2>
            <p style="color:rgba(255,255,255,.9);font-size:1.02rem;line-height:1.65;margin-bottom:0">The next hard freeze is the one that splits an outdoor faucet or a crawlspace line. Take $50 off a frost-proof outdoor faucet, crawlspace pipe insulation or a full winterization for an empty house, completed by February 28, 2027.</p>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center">
            <a href="/specials/winterization/" class="btn btn-green btn-lg">View Offer &amp; Rates →</a>
            <a href="/contact/?service=winterization&amp;offer=freeze-50" class="btn btn-outline-white btn-lg">Book Freeze Protection</a>
          </div>
        </div>
      </div>
    </div>
  </section>
"""


def city_membership_promo(slug: str, city: str) -> str:
    if slug not in CORE_MEMBERSHIP_MARKETS:
        return ""
    return f"""
  <section class="section" style="background:linear-gradient(135deg,var(--blue-dk),var(--blue))">
    <div class="container">
      <div class="grid-2" style="gap:40px;align-items:center">
        <div>
          <span class="chip" style="background:var(--green);color:white;margin-bottom:14px">Limited-Time Membership Offer</span>
          <h2 style="color:white;margin-bottom:12px">VIP Diamond Plan for {city} homeowners</h2>
          <p style="color:rgba(255,255,255,.88);font-size:1.05rem;line-height:1.7">Get priority plumbing service, a yearly whole-home inspection, no overtime charges, and 15% off covered repairs.</p>
        </div>
        <div class="card" style="text-align:center;border:3px solid var(--green)">
          <div style="font-family:var(--ff-head);font-size:2.35rem;font-weight:900;color:var(--blue-dk)">$179/year</div>
          <div style="font-weight:700;color:var(--ink2);margin:5px 0 14px">or $17.99/month</div>
          <p style="font-size:.86rem;color:var(--ink3);margin-bottom:18px">Annual billing saves $36.88. New members receive their first monthly payment free.</p>
          <a href="/membership/" class="btn btn-green" style="width:100%;justify-content:center">See Benefits &amp; Join →</a>
        </div>
      </div>
    </div>
  </section>
"""


CITY_PAGE_TPL = """\
<main>
  <section class="city-hero">
    <div class="container">
      <nav class="city-breadcrumb" aria-label="Breadcrumb">{breadcrumb}</nav>
      <div class="chip chip-live" style="margin-bottom:14px">● Serving {city} Now</div>
      <h1 class="speakable-headline" style="color:white">{h1}</h1>
      <p class="lead lead-white speakable-summary" style="max-width:620px;margin-bottom:28px">{intro}</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 Call (864) 446-8911</a>
        <a href="/pricing/" class="btn btn-outline-white">💰 See Upfront Pricing</a>
      </div>
      <div class="city-info-bar">
        <div class="city-info-item"><div class="city-info-icon">⚡</div><div><span class="city-info-label">Availability</span><span class="city-info-val">{response}</span></div></div>
        <div class="city-info-item"><div class="city-info-icon">📞</div><div><span class="city-info-label">Emergency Line</span><span class="city-info-val">(864) 446-8911</span></div></div>
        <div class="city-info-item"><div class="city-info-icon">⏰</div><div><span class="city-info-label">Availability</span><span class="city-info-val">24/7 · 365 days</span></div></div>
        <div class="city-info-item"><div class="city-info-icon">🛡️</div><div><span class="city-info-label">Warranty</span><span class="city-info-val">2 Years on Workmanship</span></div></div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div class="grid-2" style="gap:56px;align-items:start">
        <article class="prose">
          <span class="label">Local Plumbing Service</span>
          <h2>Your local plumber in {city}, {abbr}</h2>
          <div class="divider"></div>
          {body}
        </article>
        <aside>
          <div class="card" style="margin-bottom:20px">
            <h3 style="margin-bottom:14px;font-size:1.1rem">Request Service in {city}</h3>
            <form class="lead-form" method="post" action="#">
              <div class="form-success">✅ Received. We'll call you shortly.</div>
              <div class="form-field"><label>Name</label><input type="text" name="name" autocomplete="name"></div>
              <div class="form-field"><label>Phone *</label><input type="tel" name="phone" required autocomplete="tel"></div>
              <div class="form-field"><label>Service Needed</label>
                <select name="service"><option>Select a service…</option><option>Emergency / Burst Pipe</option><option>Drain Cleaning</option><option>Water Heater</option><option>Well Pump</option><option>Leak Detection</option><option>Backflow Testing</option><option>Fixture Install/Repair</option><option>Other</option></select>
              </div>
              <div class="form-field"><label>Describe the Issue</label><textarea name="message" style="min-height:72px"></textarea></div>
              <button type="submit" class="btn btn-green" style="width:100%;justify-content:center">Send Request →</button>
            </form>
          </div>
          <div style="background:var(--blue-xlt);border-radius:var(--r2);padding:32px;text-align:center;border:2px solid #90CAF9">
            <div style="font-family:var(--ff-head);font-weight:800;font-size:1.05rem;color:var(--blue-dk);margin-bottom:8px">Serving {city}, {abbr} &amp; surrounding area</div>
            {city_map}
            <p style="font-size:.85rem;color:var(--blue);margin:14px 0 16px">Dispatched from our Abbeville shop at 13 Callaway Dr.</p>
            <a href="{gbp_url}" target="_blank" rel="noopener" class="btn btn-blue btn-sm">View Us on Google Maps</a>
          </div>
        </aside>
      </div>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container">
      <div style="text-align:center;margin-bottom:28px">
        <span class="label">Services available in {city}</span>
        <h2>Every plumbing service you need — local to {city}</h2>
      </div>
      <div class="grid-4">
        <a class="nav-card" href="/services/24-7-emergency-plumbing/"><h3>🚨 Emergency Plumbing</h3><p>24/7 dispatch.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/drain-cleaning/"><h3>🚿 Drain Cleaning</h3><p>Augering &amp; hydro jetting.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/water-heater-repair-replacement/"><h3>🔥 Water Heater</h3><p>Tank, tankless, heat-pump.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/leak-detection/"><h3>💦 Leak Detection</h3><p>Slab, wall, underground.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/plumbing-fixture-installation-repair/"><h3>🚰 Fixtures</h3><p>Toilets, faucets, disposals.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/well-pump-repair/"><h3>💧 Well Pump</h3><p>Pumps, tanks, filtration.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/backflow-prevention-testing/"><h3>🛡️ Backflow Testing</h3><p>Annual compliance.</p><span class="arrow">Learn more →</span></a>
        <a class="nav-card" href="/services/commercial-plumbing/"><h3>🏢 Commercial</h3><p>Restaurants &amp; offices.</p><span class="arrow">Learn more →</span></a>
      </div>
    </div>
  </section>

{membership_promo}

{seasonal_promo}

  <section class="section">
    <div class="container" style="max-width:820px">
      <span class="label">FAQ — {city}, {abbr}</span>
      <h2 style="margin-bottom:28px">Common questions from {city} homeowners</h2>
      {faqs_html}
    </div>
  </section>

  <section style="background:linear-gradient(135deg,var(--green-dk),var(--green));padding:64px 0">
    <div class="container" style="text-align:center">
      <h2 style="color:white;margin-bottom:10px">{city} plumbing problem? We're just a call away.</h2>
      <p style="color:rgba(255,255,255,.9);margin-bottom:24px">Upfront flat-rate pricing. 2-year workmanship warranty. 24/7 dispatch.</p>
      <a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""


def render_city_page(slug: str, c: dict) -> str:
    path = f"/service-areas/{slug}/"
    breadcrumb_items = [("Home","/"),("Service Areas","/service-areas/"),(f"{c['city']}, {c['abbr']}", path)]
    breadcrumb_h = breadcrumb_html(breadcrumb_items)
    h1 = c.get("h1") or f"Plumber in {c['city']}, {c['abbr']}"
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":c["title"],"isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US","speakable":{"@type":"SpeakableSpecification","cssSelector":[".speakable-headline",".speakable-summary",".speakable-phone"]}},
        {
            "@type":"Service",
            "@id":BASE_URL+path+"#plumbing-service",
            "name":f"Plumbing services in {c['city']}, {c['abbr']}",
            "serviceType":"Residential and commercial plumbing",
            "url":BASE_URL+path,
            "provider":{"@id":BASE_URL+"/#localbusiness"},
            "areaServed":{"@type":"City","name":c["city"],"sameAs":c["wiki"]}
        },
        breadcrumb_ld(breadcrumb_items),
        faq_ld(city_faqs(c)),
    ]
    # The WebPage and Service nodes above point at #localbusiness and
    # #website. The nodes themselves ride along on every city page, so a
    # crawler reading one city page alone resolves the business, its address,
    # its hours and its owner instead of two dangling pointers.
    extra = extra + business_ld()
    h = head(c["title"], c["description"], path, og_image=c["og"], extra_jsonld=extra, body_page=f"city-{slug}")
    n = nav("areas")
    body = CITY_PAGE_TPL.format(
        breadcrumb=breadcrumb_h,
        city=c["city"], abbr=c["abbr"], response=c["response"],
        h1=h1, intro=c["intro"], body=c["body"],
        city_q=c["city"].replace(" ","+"),
        city_map=map_embed(f"https://maps.google.com/maps?q={c['city'].replace(' ','+')}%2C+{c['abbr']}&amp;z=12&amp;output=embed", f"Map of {c['city']}, {c['abbr']} — Plumbing Paramedic 911 service area", 260),
        gbp_url=GBP_MAPS_URL,
        faqs_html=faq_html(city_faqs(c)),
        seasonal_promo=city_winterization_promo(slug, c["city"]),
        membership_promo=city_membership_promo(slug, c["city"]),
    )
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_mccormick_well_pump_page() -> str:
    """High-intent local/service page for McCormick County well owners."""
    path = "/service-areas/mccormick-sc/well-pump-repair/"
    title = "Well Pump &amp; Pressure Tank Repair in McCormick, SC | Plumbing Paramedic 911"
    description = "McCormick, SC well pump repair, pressure tank replacement and no-water diagnostics. Upfront price ranges, 24/7 dispatch and a 2-year workmanship warranty. Call (864) 446-8911."
    faqs = [
        ("How much does well pump repair cost in McCormick, SC?", "A diagnostic or smaller well-system repair typically starts at $349. Jet pump replacement is $499–$999, submersible pump replacement is $1,499–$2,299 for most wells up to 200 feet (deeper wells from $2,299), and pressure tank replacement is $499–$899. Well depth, horsepower, access, pipe and wiring condition affect the written quote."),
        ("Do you charge extra to travel to McCormick?", "No per-mile or distance surcharge is added for McCormick service. We give you a written flat-rate quote before work starts."),
        ("Can you service a 360-foot well?", "Yes. We diagnose and replace deep-well submersible pump systems, including wells around 360 feet. The final equipment and price depend on measured depth, pump horsepower, pipe, wire and site access."),
        ("Do you provide emergency no-water service?", "Yes. No-water calls in McCormick and surrounding McCormick County can be dispatched 24/7. Call (864) 446-8911 for the fastest response."),
        ("What is included with a pump replacement?", "The quoted scope can include pulling the old pump, a correctly sized replacement, splice kit, safety line, check valve or seal as needed, system reset, pressure testing and a 2-year labor warranty. Your written estimate will list the exact included work."),
        ("Do you repair pressure switches and pressure tanks?", "Yes. We test the switch, tank air charge, control components and pump before recommending replacement. Pressure tank replacement generally runs $499–$899 depending on size and access."),
    ]
    crumbs = [("Home", "/"), ("McCormick, SC", "/service-areas/mccormick-sc/"), ("Well Pump Repair", path)]
    service_id = BASE_URL + path + "#service"
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":title.replace("&amp;", "&"),"about":{"@id":service_id},"isPartOf":{"@id":BASE_URL+"/#website"},"inLanguage":"en-US","speakable":{"@type":"SpeakableSpecification","cssSelector":[".speakable-headline",".speakable-summary",".speakable-phone"]}},
        {"@type":"Service","@id":service_id,"name":"Well Pump and Pressure Tank Repair in McCormick, SC","serviceType":["Well Pump Repair","Pressure Tank Replacement","No-Water Diagnostics"],"url":BASE_URL+path,"description":"Local well pump, pressure tank, pressure switch and deep-well submersible pump service for McCormick, South Carolina and surrounding McCormick County.","provider":{"@id":BASE_URL+"/#localbusiness"},"areaServed":{"@type":"AdministrativeArea","name":"McCormick County, South Carolina"},"offers":{"@type":"AggregateOffer","lowPrice":"349","highPrice":"1599","priceCurrency":"USD","offerCount":"4"},"hoursAvailable":{"@type":"OpeningHoursSpecification","dayOfWeek":["https://schema.org/Monday","https://schema.org/Tuesday","https://schema.org/Wednesday","https://schema.org/Thursday","https://schema.org/Friday","https://schema.org/Saturday","https://schema.org/Sunday"],"opens":"00:00","closes":"23:59"}},
        breadcrumb_ld(crumbs), faq_ld(faqs),
    ]
    h = head(title, description, path, og_image="/images/og/well-pump-1200x630.jpg", extra_jsonld=extra, body_page="mccormick-well-pump")
    body = f"""
<main id="main-content">
  <section class="service-hero">
    <div class="container">
      <nav class="city-breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(crumbs)}</nav>
      <div class="chip chip-live" style="margin-bottom:14px">● 24/7 No-Water Dispatch</div>
      <h1 class="speakable-headline" style="color:white">Well Pump &amp; Pressure Tank Repair in McCormick, SC</h1>
      <p class="lead lead-white speakable-summary" style="max-width:720px;margin-bottom:28px">No water, low pressure, rapid cycling or a failed deep-well pump? Eric Callaway, a South Carolina Master Plumber in the plumbing trade since 1998, services McCormick County well systems—including deep submersible installations around 360 feet.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap"><a href="tel:+18644468911" class="btn btn-green btn-xl speakable-phone">📞 Call (864) 446-8911</a><a href="/contact/" class="btn btn-outline-white btn-xl">Request Service Online →</a></div>
    </div>
  </section>

  <section class="section">
    <div class="container content-sidebar">
      <div class="prose">
        <span class="label">Local well-system specialist</span>
        <h2>McCormick well problems diagnosed before parts are replaced</h2>
        <p>A no-water call does not automatically mean the pump is dead. We test the breaker and controls, pressure switch, tank air charge, wiring and system pressure before recommending a repair. That separates a smaller electrical or tank problem from a pump that actually needs to be pulled.</p>
        <h3>Well pump and pressure services</h3>
        <ul>
          <li>Submersible and jet pump diagnosis, repair and replacement</li>
          <li>Deep-well service, including systems around 360 feet</li>
          <li>Pressure tank, pressure switch and control-box replacement</li>
          <li>Low-pressure, short-cycling and constantly running pump diagnosis</li>
          <li>Well-water sediment, iron and sulfur troubleshooting</li>
          <li>Emergency no-water dispatch for McCormick County</li>
        </ul>
        <h3>What affects your final price</h3>
        <p>Well depth and pump horsepower are only part of the job. Access to the well head, pipe and wire condition, failed check valves, damaged fittings and the size of the pressure tank can change the scope. We inspect first and put the exact price in writing before work begins.</p>
        <h3>Real local capability, not a referral directory</h3>
        <p>Plumbing Paramedic 911 is an Abbeville-based plumbing company serving McCormick—not a contractor-matching website. Eric Callaway is a licensed South Carolina Master Plumber, and completed work carries a 2-year labor warranty, and we are just a call away.</p>
      </div>
      <aside>
        <div class="price-box">
          <div class="price-label">Published McCormick price ranges</div>
          <div class="price-big">$349–$2,299+</div>
          <p style="font-size:.9rem;margin:8px 0 16px">Written flat-rate quote before work. No per-mile McCormick surcharge.</p>
          <ul style="font-size:.88rem;margin-bottom:18px">
            <li>Well-system repair: from $349</li>
            <li>Jet pump replacement: $499–$999</li>
            <li>Submersible pump, up to 200 ft: $1,499–$2,299</li>
            <li>Submersible pump, 200 ft+: from $2,299</li>
            <li>Pressure tank: $499–$899</li>
          </ul>
          <a href="/pricing/" class="btn btn-blue" style="width:100%;justify-content:center">See Pricing Details →</a>
        </div>
        <div class="card" style="margin-top:20px"><h3>Why homeowners call us</h3><ul><li>SC Master Plumber</li><li>In the plumbing trade since 1998</li><li>24/7 emergency dispatch</li><li>2-year labor warranty</li><li>Upfront flat-rate quote</li></ul></div>
      </aside>
    </div>
  </section>

  <section class="section section-alt">
    <div class="container" style="max-width:820px"><span class="label">McCormick well pump FAQ</span><h2 style="margin-bottom:28px">Clear answers before you schedule</h2>{faq_html(faqs)}</div>
  </section>
  <section style="background:linear-gradient(135deg,var(--green-dk),var(--green));padding:64px 0"><div class="container" style="text-align:center"><h2 style="color:white;margin-bottom:10px">No water in McCormick?</h2><p style="color:rgba(255,255,255,.9);margin-bottom:24px">Call for 24/7 dispatch or send a service request online.</p><div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">📞 (864) 446-8911</a><a href="/contact/" class="btn btn-outline-white btn-xl">Request Service Online →</a></div></div></section>
</main>
"""
    return h + nav("areas") + body + FOOTER_HTML + "</body>\n</html>\n"


# ─── Services hub page ─────────────────────────────────────────────────────
def render_services_hub():
    path = "/services/"
    title = "Plumbing Services in Abbeville &amp; Upstate SC | Plumbing Paramedic 911"
    description = "Every plumbing service in Abbeville, Greenwood, Anderson, Laurens, McCormick &amp; Upstate SC — emergency, drain cleaning, water heaters, leak detection, well pumps, backflow, commercial. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("Services", path)]
    extra = [
        {"@type":"CollectionPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Plumbing Services","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, og_image="/og-image.jpg", extra_jsonld=extra, body_page="services-hub")
    n = nav("services")
    cards = [
        ("24-7-emergency-plumbing","🚨","24/7 Emergency Plumbing","Burst pipes, sewer backups, flooding — dispatched 24/7."),
        ("drain-cleaning","🚿","Drain Cleaning","Augering, hydro jetting, camera inspection."),
        ("water-heater-repair-replacement","🔥","Water Heater Services","Tank, tankless, heat-pump — repair &amp; install."),
        ("tankless-water-heater-installation-repair","🔥","Tankless Water Heaters","Endless hot water, lower energy bills. Install &amp; repair."),
        ("leak-detection","💦","Leak Detection","Slab, wall, underground — find &amp; fix hidden leaks."),
        ("slab-leak-repair","💦","Slab Leak Repair","Pinpoint &amp; fix leaks under your foundation."),
        ("plumbing-fixture-installation-repair","🚰","Fixture Install &amp; Repair","Toilets, faucets, sinks, disposals, showers."),
        ("water-filtration-softener-systems","💧","Water Filtration &amp; Softeners","Whole-house softeners, filters, well-water treatment."),
        ("well-pump-repair","💧","Well Pump Repair","Pumps, tanks, filtration, water testing."),
        ("backflow-prevention-testing","🛡️","Backflow Testing","Annual SC-certified testing &amp; repair."),
        ("commercial-plumbing","🏢","Commercial Plumbing","Restaurants, offices, retail, multi-family."),
    ]
    cards_html = "\n".join(
        f'<a class="nav-card" href="/services/{slug}/"><div style="font-size:1.8rem;margin-bottom:8px">{icon}</div><h3>{name}</h3><p>{desc}</p><span class="arrow">Learn more →</span></a>'
        for slug,icon,name,desc in cards
    )
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Plumbing Services in Abbeville &amp; Upstate SC</h1>
      <p class="speakable-summary">Need drain cleaning, a water heater repaired, a well pump diagnosed, or a leaking pipe fixed? Choose a service below to see what the visit involves, common causes, and our upfront pricing process.</p>
    </div>
  </section>
  <section class="section">
    <div class="container">
      <div class="grid-4">
        {cards_html}
      </div>
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container" style="text-align:center;max-width:680px">
      <span class="label">Not sure which service you need?</span>
      <h2>Call us and describe what you're seeing.</h2>
      <p class="lead" style="margin:14px auto 24px">Tell us which fixtures are affected, when the problem started, and whether water is still running. We'll explain the next step and the service-call price; a technician will confirm the repair quote after diagnosis.</p>
      <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


# ─── Service areas hub ────────────────────────────────────────────────────
def render_areas_hub():
    path = "/service-areas/"
    title = "Service Areas — Plumbing Paramedic 911 across Upstate SC"
    description = "Plumbing Paramedic 911 serves 10 Upstate SC communities, from Abbeville, Greenwood and Anderson to Lake Secession and Savannah Lakes Village. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("Service Areas", path)]
    extra = [
        {"@type":"CollectionPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Service Areas","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, og_image="/og-image.jpg", extra_jsonld=extra, body_page="areas-hub")
    n = nav("areas")
    cards = []
    for slug,c in CITIES.items():
        cards.append(f'<a class="nav-card" href="/service-areas/{slug}/"><h3>📍 {c["city"]}, {c["abbr"]}</h3><p>{c["response"]}.</p><span class="arrow">{c["city"]} plumber →</span></a>')
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Service Areas Across Upstate South Carolina</h1>
      <p class="speakable-summary">Ten communities, one phone number. Based at 13 Callaway Dr in Abbeville — we dispatch to every city below 24/7.</p>
    </div>
  </section>
  <section class="section">
    <div class="container">
      <div class="grid-4">
        {chr(10).join(cards)}
      </div>
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container" style="text-align:center;max-width:680px">
      <span class="label">Don't see your city?</span>
      <h2>Call — we likely serve your area too.</h2>
      <p class="lead" style="margin:14px auto 24px">We also routinely service Donalds, Hodges, Antreville, Bradley, Cokesbury, Honea Path, Iva, and Promised Land.</p>
      <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


# ─── Utility pages ────────────────────────────────────────────────────────
def render_about():
    path = "/about/"
    title = "About Eric Callaway, SC Master Plumber | Plumbing Paramedic 911"
    description = "Plumbing Paramedic 911 owner Eric Callaway is a South Carolina Master Plumber with 25+ years in the plumbing trade. Family-owned, founded 2015, A+ BBB. Abbeville SC. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("About", path)]
    extra = [
        {"@type":"AboutPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"About Plumbing Paramedic 911","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"mainEntity":{"@id":BASE_URL+"/#eric-callaway"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="about")
    n = nav("about")
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">About Plumbing Paramedic 911</h1>
      <p class="speakable-summary">Family-owned. SC Master Plumber-led. 25+ years in the plumbing trade. Headquartered in Abbeville, South Carolina.</p>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px" class="prose">
      <article class="prose">
        <span class="label">Our Story</span>
        <h2>Eric Callaway, SC Master Plumber</h2>
        <div class="divider"></div>
        <p>Eric Callaway started in the plumbing trade in 1998 — apprenticing, learning the craft, eventually earning his South Carolina Master Plumber license. In 2015, he founded Plumbing Paramedic 911 in Abbeville. The shop has been at 13 Callaway Drive ever since.</p>
        <p>The "911" in the name is intentional. From day one, the company has been organized around the idea that plumbing emergencies don't wait — and a real human, with real licensure, should be on the other end of the phone when something goes wrong at 2 AM. There's no answering service. You call (864) 446-8911 and you reach someone who can dispatch.</p>
        <h3>What we believe</h3>
        <ul>
          <li><strong>Pricing should be transparent before we arrive.</strong> The traditional plumbing industry asks you to take it on faith — wait for a truck to show up, then wait for a verbal quote. We publish flat-rate prices online and confirm them in writing before any work begins.</li>
          <li><strong>The service call is posted, not hidden.</strong> The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays, with no mileage or distance charge on top. The repair price is quoted in writing and approved before work begins.</li>
          <li><strong>Quality should be warrantied.</strong> Equipment carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty, except drain stoppage calls. If our work isn't right, we come back and fix it at no charge.</li>
          <li><strong>Honesty about scope.</strong> If we find something hidden mid-job (extra leak behind a wall, rotted subfloor, a second issue upstream), we stop, explain, and re-quote before continuing.</li>
        </ul>
        <h3>Credentials &amp; recognition</h3>
        <ul>
          <li>South Carolina Master Plumber license — issued by SC Contractor's Licensing Board (LLR)</li>
          <li>BBB A+ Rating</li>
          <li>30+ Google reviews from local homeowners</li>
          <li>Licensed and insured for residential and commercial work statewide</li>
          <li>Certified for backflow prevention assembly testing across South Carolina</li>
        </ul>
        <h3>The team</h3>
        <p>Plumbing Paramedic 911 is family-run. Eric leads the shop. Blake and Dylan — Eric's sons — work alongside him and represent the next generation of plumbers being trained the right way: apprenticing, learning code, taking pride in clean work.</p>
        <h3>Where we work</h3>
        <p>We serve ten communities in Upstate South Carolina from Abbeville: <a href="/service-areas/abbeville-sc/">Abbeville</a>, <a href="/service-areas/greenwood-sc/">Greenwood</a>, <a href="/service-areas/anderson-sc/">Anderson</a>, <a href="/service-areas/laurens-sc/">Laurens</a>, <a href="/service-areas/mccormick-sc/">McCormick</a>, <a href="/service-areas/ninety-six-sc/">Ninety Six</a>, <a href="/service-areas/calhoun-falls-sc/">Calhoun Falls</a>, <a href="/service-areas/due-west-sc/">Due West</a>, <a href="/service-areas/iva-lake-secession-sc/">Iva &amp; Lake Secession</a>, and <a href="/service-areas/savannah-lakes-village-sc/">Savannah Lakes Village</a> — plus surrounding small towns and rural areas.</p>
        <h3>Want to talk?</h3>
        <p>Call (864) 446-8911 — emergencies are 24/7. For routine inquiries, we are just a call away during business hours. Or <a href="/contact/">drop us a message</a> and we'll call you back.</p>
      </article>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_contact():
    path = "/contact/"
    title = "Contact Plumbing Paramedic 911 — (864) 446-8911 | Abbeville SC"
    description = "Call (864) 446-8911 for 24/7 plumbing service in Abbeville, Greenwood, Anderson, Laurens, McCormick &amp; Upstate SC. Or email plumbingparamedic911@gmail.com. Visit 13 Callaway Dr, Abbeville, SC."
    breadcrumb_items = [("Home","/"),("Contact", path)]
    extra = [
        {"@type":"ContactPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Contact","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="contact")
    n = nav("contact")
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Contact Plumbing Paramedic 911</h1>
      <p class="speakable-summary">Available 24 hours a day, 365 days a year for emergencies. Routine inquiries get a callback during business hours — we are just a call away.</p>
    </div>
  </section>
  <section class="section">
    <div class="container">
      <div class="grid-2" style="align-items:start;gap:48px">
        <div>
          <span class="label">Reach us</span>
          <h2>How to get in touch</h2>
          <div class="divider"></div>
          <div style="display:flex;flex-direction:column;gap:18px">
            <div style="display:flex;gap:14px;align-items:flex-start"><div style="font-size:1.6rem">📞</div><div><strong style="display:block;font-size:1.1rem">Phone (24/7)</strong><a href="tel:+18644468911" class="speakable-phone" style="font-family:var(--ff-head);font-weight:900;font-size:1.4rem;color:var(--blue);text-decoration:none">(864) 446-8911</a></div></div>
            <div style="display:flex;gap:14px;align-items:flex-start"><div style="font-size:1.6rem">✉</div><div><strong style="display:block;font-size:1.1rem">Email</strong><a href="mailto:plumbingparamedic911@gmail.com" style="color:var(--blue);font-weight:600">plumbingparamedic911@gmail.com</a></div></div>
            <div style="display:flex;gap:14px;align-items:flex-start"><div style="font-size:1.6rem">📍</div><div><strong style="display:block;font-size:1.1rem">Address</strong>13 Callaway Dr<br>Abbeville, SC 29620</div></div>
            <div style="display:flex;gap:14px;align-items:flex-start"><div style="font-size:1.6rem">⏰</div><div><strong style="display:block;font-size:1.1rem">Hours</strong>24 hours a day, 7 days a week<br>Every holiday — including Christmas Day</div></div>
          </div>
          <h3 style="margin-top:32px;font-size:1.2rem">Service area</h3>
          <p style="color:var(--ink2);line-height:1.8">Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, Due West, and surrounding Upstate South Carolina towns.</p>
          <h3 style="margin-top:32px;font-size:1.2rem">Find us on Google Maps</h3>
          {map_embed(GBP_MAP_EMBED, "Plumbing Paramedic 911 — 13 Callaway Dr, Abbeville, SC 29620 on Google Maps")}
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
            <a href="{GBP_MAPS_URL}" target="_blank" rel="noopener" class="btn btn-blue btn-sm">View Our Google Business Profile</a>
            <a href="{GBP_MAPS_URL}" target="_blank" rel="noopener" class="btn btn-green btn-sm">Review Us on Google</a>
          </div>
        </div>
        <div>
          <div class="card">
            <h3 style="margin-bottom:14px">Send us a message</h3>
            <form class="lead-form" method="post" action="#">
              <div class="form-success">✅ Thanks — we'll be in touch during business hours.</div>
              <div class="form-row-2">
                <div class="form-field"><label>Name</label><input type="text" name="name" autocomplete="name"></div>
                <div class="form-field"><label>Phone *</label><input type="tel" name="phone" required autocomplete="tel"></div>
              </div>
              <div class="form-field"><label>Email</label><input type="email" name="email" autocomplete="email"></div>
              <div class="form-field"><label>City / Town</label><input type="text" name="city"></div>
              <div class="form-field"><label>Service Needed</label>
                <select name="service"><option>Select…</option><option>Emergency</option><option>Drain Cleaning</option><option>Water Heater</option><option>Well Pump</option><option>Leak Detection</option><option>Backflow Testing</option><option>Fixture Install/Repair</option><option>Commercial</option><option>Other</option></select>
              </div>
              <div class="form-field"><label>Message</label><textarea name="message" style="min-height:90px"></textarea></div>
              <button type="submit" class="btn btn-green" style="width:100%;justify-content:center">Send →</button>
            </form>
            <p style="font-size:.78rem;color:var(--ink3);text-align:center;margin-top:12px">For active emergencies, please call (864) 446-8911 directly.</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_membership():
    path = "/membership/"
    title = "VIP Plumbing Membership | $179/Year | Plumbing Paramedic 911"
    description = "Join the VIP Diamond plumbing membership for $179/year or $17.99/month. Priority service, annual whole-home inspection, no overtime charges and 15% off covered repairs in Abbeville, Greenwood, Anderson and McCormick, SC."
    faqs = [
        ("How much is the VIP Diamond Plan?", "The plan is $179 per year or $17.99 per month. Annual billing saves $36.88 compared with twelve monthly payments."),
        ("What does the plumbing membership include?", "Members receive priority scheduling, no overtime charges, 15% off covered plumbing repairs, and one annual whole-home plumbing inspection."),
        ("Where is the membership available?", "The VIP Diamond Plan is available to homeowners in Abbeville, Greenwood, Anderson, McCormick, and the surrounding Plumbing Paramedic 911 service area."),
        ("Is there a new-member promotion?", "Yes. New members choosing monthly billing receive their first monthly payment free. Annual members receive the lowest total price from the start."),
        ("Can I use the repair discount immediately?", "Yes. Membership benefits begin when enrollment is confirmed. Discounts apply to covered work and cannot be combined with another promotion on the same service."),
    ]
    breadcrumb_items = [("Home", "/"), ("VIP Diamond Plan", path)]
    offer = {
        "@type": "Service",
        "@id": BASE_URL + path + "#membership",
        "name": "VIP Diamond Plumbing Membership",
        "serviceType": "Residential plumbing maintenance membership",
        "provider": {"@id": BASE_URL + "/#localbusiness"},
        "areaServed": [{"@type": "City", "name": city} for city in ["Abbeville", "Greenwood", "Anderson", "McCormick"]],
        "offers": [
            {"@type": "Offer", "name": "Annual VIP Diamond Plan", "price": "179.00", "priceCurrency": "USD", "url": BASE_URL + path},
            {"@type": "Offer", "name": "Monthly VIP Diamond Plan", "price": "17.99", "priceCurrency": "USD", "url": BASE_URL + path},
        ],
    }
    extra = [
        {"@type": "WebPage", "@id": BASE_URL + path + "#webpage", "url": BASE_URL + path, "name": title, "isPartOf": {"@id": BASE_URL + "/#website"}, "about": {"@id": BASE_URL + path + "#membership"}, "inLanguage": "en-US"},
        offer,
        breadcrumb_ld(breadcrumb_items),
        faq_ld(faqs),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="membership")
    n = nav()
    body = f"""\
<main>
  <div class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>VIP Diamond Plan</span></nav>
      <div class="chip chip-live" style="margin-bottom:14px">First Monthly Payment Free</div>
      <h1 class="speakable-headline">VIP Diamond Plumbing Membership</h1>
      <p class="speakable-summary">Priority care, preventive inspections and straightforward member savings across Abbeville, Greenwood, Anderson and McCormick.</p>
    </div>
  </div>

  <section class="section">
    <div class="container">
      <div class="grid-2" style="gap:48px;align-items:start">
        <div>
          <span class="label">Membership Benefits</span>
          <h2>Protect the plumbing in your home</h2>
          <div class="divider"></div>
          <ul class="check-list">
            <li>Priority scheduling when you need service</li>
            <li>No overtime charges on covered service calls</li>
            <li>15% off covered plumbing repairs</li>
            <li>One annual whole-home plumbing inspection</li>
            <li>Written pricing before work begins</li>
            <li>Service from an SC Master Plumber</li>
          </ul>
          <p style="font-size:.86rem;color:var(--ink3);margin-top:18px">Benefits apply after enrollment is confirmed. Repair discounts cannot be combined with another promotion on the same service.</p>
        </div>
        <aside class="card" style="border:3px solid var(--green);text-align:center">
          <div style="font-size:2.6rem;margin-bottom:8px">💎</div>
          <h2 style="font-size:1.55rem">Choose your payment option</h2>
          <div style="font-family:var(--ff-head);font-size:2.6rem;font-weight:900;color:var(--blue-dk);margin-top:18px">$179/year</div>
          <p style="font-weight:700;color:var(--green-dk);margin:3px 0 14px">Best value — save $36.88</p>
          <div style="font-family:var(--ff-head);font-size:1.7rem;font-weight:800;color:var(--ink)">$17.99/month</div>
          <p style="font-size:.88rem;color:var(--ink3);margin:5px 0 20px">New monthly members get the first payment free.</p>
          <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone" style="width:100%;justify-content:center">Call to Join: (864) 446-8911</a>
          <a href="/contact/" class="btn btn-blue" style="width:100%;justify-content:center;margin-top:10px">Request Enrollment Online →</a>
        </aside>
      </div>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container" style="max-width:920px">
      <div style="text-align:center;margin-bottom:30px">
        <span class="label">Available Across Our Core Markets</span>
        <h2>One plan. The same benefits in every market.</h2>
      </div>
      <div class="grid-4">
        <a class="nav-card" href="/service-areas/abbeville-sc/"><h3>📍 Abbeville</h3><p>Home-base coverage.</p></a>
        <a class="nav-card" href="/service-areas/greenwood-sc/"><h3>📍 Greenwood</h3><p>County-wide coverage.</p></a>
        <a class="nav-card" href="/service-areas/anderson-sc/"><h3>📍 Anderson</h3><p>Anderson County service.</p></a>
        <a class="nav-card" href="/service-areas/mccormick-sc/"><h3>📍 McCormick</h3><p>Rural and lake-area service.</p></a>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:820px">
      <span class="label">Membership FAQ</span>
      <h2 style="margin-bottom:28px">VIP Diamond Plan questions</h2>
      {faq_html(faqs)}
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_repipe_page():
    """Evergreen whole-home repipe pricing page.

    This was the October 2026 "$250 off" promotion page. That offer expired on
    2026-10-31, so the dated discount, the countdown chip and the expired
    priceValidUntil offer have been removed. The published $3,499-$8,999 range
    and the repipe decision content stay, because that is what the page ranks
    for. A future promotion can be layered back on top of this page.
    """
    path = "/specials/whole-home-repipe/"
    title = "Whole-Home Repipe Cost in Upstate SC | Plumbing Paramedic 911"
    description = "Whole-home repiping in Abbeville, Greenwood and McCormick, SC. Published typical range $3,499-$8,999, written flat-rate price before work starts."
    faqs = [
        ("How much does a whole-home repipe typically cost?", "Our published typical range is $3,499-$8,999. Home size, fixture count, access, pipe material and restoration needs affect the final written flat-rate price."),
        ("Do I get the price in writing before work starts?", "Yes. We inspect the piping, count fixtures and review access first, then give you a written flat-rate price for the whole project. You approve that number before anything is opened up."),
        ("Where do you repipe homes?", "Abbeville, Greenwood and McCormick, South Carolina, along with the surrounding Upstate areas we normally serve. There is no distance surcharge inside our service area."),
        ("What is not included in a repipe quote?", "Unless your written scope specifically lists them, a repipe quote excludes drain or sewer repiping, exterior water-service lines, permits, and drywall, paint or carpentry restoration."),
        ("Does a VIP Diamond Plan membership discount a repipe?", "The 15% member discount applies to covered repairs. A whole-home repipe is a planned project priced on its own written scope, so call us and we will tell you exactly what applies to your job."),
        ("Can I repair instead of repiping the whole house?", "Often, yes. One split fitting or pinhole leak is a spot repair, not a repipe. We only recommend a full repipe when the failure pattern, material and flow show the rest of the system is going the same way."),
    ]
    breadcrumb_items = [("Home", "/"), ("Whole-Home Repiping", path)]
    service_id = BASE_URL + path + "#service"
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":title,"isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":service_id},"inLanguage":"en-US"},
        {"@type":"Service","@id":service_id,"name":"Whole-Home Water-Supply Repiping","serviceType":"Residential whole-home water-supply repiping","provider":{"@id":BASE_URL+"/#localbusiness"},"areaServed":[{"@type":"City","name":city+", South Carolina"} for city in ["Abbeville","Greenwood","McCormick"]],"offers":{"@type":"AggregateOffer","name":"Whole-Home Water-Supply Repipe","description":"Published typical range for a residential whole-home water-supply repipe, quoted as a written flat-rate price after an on-site assessment","priceCurrency":"USD","lowPrice":"3499","highPrice":"8999","url":BASE_URL+path}},
        breadcrumb_ld(breadcrumb_items),
        faq_ld(faqs),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="whole-home-repipe")
    body = f"""\
<main>
  <section class="service-hero">
    <div class="container">
      <nav class="city-breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Whole-Home Repiping</span></nav>
      <div class="chip chip-live" style="margin-bottom:14px">Published Range $3,499-$8,999</div>
      <h1 class="speakable-headline" style="color:white">Whole-Home Repiping in Upstate South Carolina</h1>
      <p class="lead lead-white speakable-summary" style="max-width:720px;margin-bottom:26px">A written flat-rate price for the whole project before we open a wall. Serving Abbeville, Greenwood, McCormick and the surrounding Upstate.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap"><a href="/contact/?service=whole-home-repipe" class="btn btn-green btn-xl">Request a Repipe Quote</a><a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">&#128222; (864) 446-8911</a></div>
    </div>
  </section>
  <section class="section">
    <div class="container grid-2" style="gap:48px;align-items:start">
      <article class="prose">
        <span class="label">Transparent Repipe Pricing</span>
        <h2>What a whole-home repipe costs here</h2>
        <p>Our published typical whole-home repipe range is <strong>$3,499-$8,999</strong>. Where your home lands in that range comes down to square footage, how many fixtures are fed, how reachable the existing runs are, the material we repipe in, and how much wall and ceiling has to be opened.</p>
        <p>We inspect the existing piping, count fixtures, review access and explain the recommended material before you approve any work. The quote lists what is included and the final price before the project begins. No hourly meter running while we work.</p>
        <h3>When a spot repair is the better answer</h3>
        <p>A single split fitting, a freeze break or one pinhole leak is a repair, not a repipe. We would rather fix the one failure than sell you a project you do not need. A repipe earns its cost when leaks keep showing up in different parts of the house, when corroded galvanized pipe has choked your flow down, or when the material itself has a failure history.</p>
        <p>More on the difference, and what a single pipe repair runs: <a href="/services/pipe-repair-repiping/">pipe repair and repiping</a>.</p>
        <h3>Where we repipe</h3>
        <div style="display:flex;gap:10px;flex-wrap:wrap"><a class="btn btn-blue btn-sm" href="/service-areas/abbeville-sc/">Abbeville &#8594;</a><a class="btn btn-blue btn-sm" href="/service-areas/greenwood-sc/">Greenwood &#8594;</a><a class="btn btn-blue btn-sm" href="/service-areas/mccormick-sc/">McCormick &#8594;</a></div>
      </article>
      <aside class="card" style="border:3px solid var(--green)">
        <div style="font-family:var(--ff-head);font-size:2rem;font-weight:900;color:var(--green-dk);text-align:center">$3,499-$8,999</div>
        <h2 style="font-size:1.3rem;text-align:center;margin:8px 0 18px">Published range, whole-home water-supply repipe</h2>
        <ul class="check-list"><li>Written flat-rate price before work</li><li>On-site assessment first, no phone guesses</li><li>2-year warranty on our work</li><li>SC Master Plumber, in the plumbing trade since 1998</li></ul>
        <a href="/contact/?service=whole-home-repipe" class="btn btn-green btn-lg" style="width:100%;justify-content:center;margin-top:18px">Request Your Quote</a>
      </aside>
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container" style="max-width:860px">
      <span class="label">How The Price Is Set</span>
      <h2>What the written quote covers</h2>
      <p>Your quote covers the water-supply repipe scope we list on it: the new runs, fittings, valves, connections at each fixture, pressure testing and the 2-year warranty on our work. Unless your scope specifically includes them, it does not cover drain or sewer repiping, the exterior water-service line, permits, or drywall, paint and carpentry restoration. Final price and scope are confirmed after an on-site assessment, and you see that number before we start.</p>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px"><span class="label">Whole-Home Repipe FAQ</span><h2 style="margin-bottom:28px">Repiping questions Upstate homeowners ask</h2>{faq_html(faqs)}</div>
  </section>
</main>
"""
    return h + nav() + body + FOOTER_HTML + "</body>\n</html>\n"


def render_winterization_promotion():
    path = "/specials/winterization/"
    title = "Frozen Pipe Prevention: $50 Off | Plumbing Paramedic 911"
    description = "Prevent frozen pipes in Upstate SC: $50 off frost-proof outdoor faucets, crawlspace pipe insulation or winterization, completed by February 28, 2027. Call (864) 446-8911."
    faqs = [
        ("How much does it cost to winterize a house in South Carolina?",
         "Our published flat rates are $225 for a half-bath home, $295 for one bath, $345 for two baths, $395 for three baths and $595 for four baths. With the current $50 offer, winterizing a two-bath home is $295. A hydronic heating system is winterized separately at $295 for up to three zones or $395 for up to five."),
        ("What does winterizing actually include?",
         "We shut off and drain the water supply, drain the water heater, blow out the supply lines, drain and treat the traps so sewer gas cannot come back up, handle the toilets and tanks, and deal with outside hose bibs and any exposed or crawlspace piping. You get a written note of what was shut off and what has to happen before the water goes back on."),
        ("Who actually needs this?",
         "Anyone leaving a house without heat through a freeze: lake houses and second homes closed for the season, vacant rentals between tenants, a property listed over the winter, an estate nobody is living in, and homeowners travelling for several weeks. If the house stays heated and occupied, you do not need full winterization \u2014 you need the outdoor faucets and crawlspace lines handled, which is a much smaller job."),
        ("What happens if I skip it and a pipe freezes?",
         "Thawing a frozen line starts at $165 for a minor thaw and runs $285 per hour for the rest. That is before any repair, and before whatever the water did to the floors, ceilings and belongings while nobody was in the house. Winterizing a two-bath home at $295 is the cheaper side of that bet."),
        ("Do you come back in the spring to turn it on?",
         "Yes. De-winterization is a separate visit and a separate flat rate \u2014 $165 for a half-bath home, $225 for one bath, $425 for three baths, $595 for four. We re-pressurize the system, check every fixture and connection under pressure, refill and restart the water heater, and look for anything that let go over the winter before you find it the hard way."),
        ("How does the $50 offer work?",
         "It comes off the written flat-rate price of one freeze-protection job per property, completed by February 28, 2027, anywhere in our normal service area: a frost-proof outdoor faucet, crawlspace pipe insulation, or a full winterization for a house that will sit empty. It does not apply to thawing a line that has already frozen, and it does not combine with another promotion or a membership discount on the same visit."),
        ("My house is lived in. Is this for me?",
         "Yes. Most frozen pipes we see in Upstate SC are in occupied homes: an outdoor faucet that splits inside the wall, or a supply line in a cold crawlspace. A frost-proof faucet is $345 installed, or $295 with this offer, and it ends that problem for good. Full winterization is only for a house that will sit without heat."),
        ("Can you stop this from being an annual expense?",
         "Sometimes. If the same outdoor faucets freeze every year, a 14-inch frost-proof faucet is $345 installed and ends that problem permanently. Exposed runs in a crawlspace can be insulated at $125 per six feet. We will tell you which of those is worth doing on your house and which is not."),
    ]
    breadcrumb_items = [("Home", "/"), ("Frozen Pipe Prevention Offer", path)]
    service_id = BASE_URL + path + "#service"
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":title,"isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":service_id},"inLanguage":"en-US",
         "speakable":{"@type":"SpeakableSpecification","cssSelector":[".speakable-headline",".speakable-summary",".speakable-phone"]}},
        {"@type":"Service","@id":service_id,"name":"Home Winterization","serviceType":"Residential plumbing winterization and de-winterization",
         "provider":{"@id":BASE_URL+"/#localbusiness"},
         "areaServed":[{"@type":"City","name":city+", South Carolina"} for city in ["Abbeville","Greenwood","Anderson","Laurens","McCormick","Ninety Six","Calhoun Falls","Due West"]],
         "offers":{"@type":"Offer","name":"Frozen Pipe Prevention Promotion","description":"$50 off one residential freeze-protection job (frost-proof outdoor faucet, crawlspace pipe insulation or winterization) completed by February 28, 2027","priceCurrency":"USD","priceValidUntil":"2027-02-28","url":BASE_URL+path},
         "hasOfferCatalog":{"@type":"OfferCatalog","@id":BASE_URL+path+"#prices","name":"Published winterization flat rates","itemListElement":[
             {"@type":"Offer","itemOffered":{"@type":"Service","name":name},
              "priceSpecification":{"@type":"UnitPriceSpecification","price":str(price),"priceCurrency":"USD","valueAddedTaxIncluded":False},
              "seller":{"@id":BASE_URL+"/#localbusiness"}}
             for name, price in [
                 ("Winterization for a half-bath home",225),("Winterization for a 1-bath home",295),
                 ("Winterization for a 2-bath home",345),("Winterization for a 3-bath home",395),
                 ("Winterization for a 4-bath home",595),("Winterize a hydronic system up to 3 zones",295),
                 ("Winterize a hydronic system up to 5 zones",395),
                 ("De-winterization for a half-bath home",165),("De-winterization for a 1-bath home",225),
                 ("De-winterization for a 3-bath home",425),("De-winterization for a 4-bath home",595),
                 ("Thaw frozen pipes, minor",165),("Install a 14-inch frost-proof faucet",345),
             ]]}},
        breadcrumb_ld(breadcrumb_items),
        faq_ld(faqs),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="winterization-promotion")
    rows = [
        ("Half-bath home", 225, 191), ("1-bath home", 295, 251), ("2-bath home", 345, 293),
        ("3-bath home", 395, 336), ("4-bath home", 595, 506),
        ("Hydronic heating system, up to 3 zones", 295, 251),
        ("Hydronic heating system, up to 5 zones", 395, 336),
    ]
    spring = [
        ("Half-bath home", 165, 140), ("1-bath home", 225, 191),
        ("3-bath home", 425, 361), ("4-bath home", 595, 506),
    ]
    def table(caption, data):
        body = "".join(
            f'<tr><td class="job-cell">{name}</td>'
            f'<td class="price-cell" data-label="Flat rate">${std:,}</td>'
            f'<td class="price-cell" data-label="Member">${mem:,}</td></tr>'
            for name, std, mem in data)
        return (f'<h3 style="margin:26px 0 10px">{caption}</h3>'
                f'<div class="table-wrap"><table class="price-table">'
                f'<thead><tr><th scope="col">Property</th><th scope="col">Flat-rate price</th>'
                f'<th scope="col">VIP Diamond member</th></tr></thead><tbody>{body}</tbody></table></div>')
    body = f"""\
<main>
  <section class="service-hero">
    <div class="container">
      <nav class="city-breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Frozen Pipe Prevention Offer</span></nav>
      <div class="chip chip-live" style="margin-bottom:14px">Completed by February 28, 2027</div>
      <h1 class="speakable-headline" style="color:white">Stop Frozen Pipes Before They Burst. Save $50.</h1>
      <p class="lead lead-white speakable-summary" style="max-width:720px;margin-bottom:26px">Upstate SC freezes hard for a few nights at a time, and that is when an outdoor faucet or a crawlspace line splits. Take $50 off a frost-proof outdoor faucet, crawlspace pipe insulation, or a full winterization for a house that will sit empty, completed by February 28, 2027, anywhere we normally serve.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap"><a href="/contact/?service=winterization&amp;offer=freeze-50" class="btn btn-green btn-xl">Book Freeze Protection</a><a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">📞 (864) 446-8911</a></div>
    </div>
  </section>

  <section class="section">
    <div class="container grid-2" style="gap:48px;align-items:start">
      <article class="prose">
        <span class="label">Why it matters here</span>
        <h2>Three cold nights is all it takes</h2>
        <p>Upstate South Carolina does not freeze all winter — it freezes for three days in January, hard, and then warms back up. Lived-in homes freeze at the weak spots: the outdoor faucet on the north wall, the supply line in a vented crawlspace. Empty houses are worse, because nobody is there when the line lets go and nobody notices until the water has been running for a week.</p>
        <p>Lake properties around Thurmond, Secession, Greenwood and Russell are the clearest case: closed for the season, power often down to a trickle, heat off. Vacant rentals between tenants and homes sitting on the market are the same risk with no one checking on them.</p>
        <h3>What the offer covers</h3>
        <ul class="check-list">
          <li><strong>Frost-proof outdoor faucet:</strong> $345 installed, $295 with the offer, built so the faucet does not freeze</li>
          <li><strong>Crawlspace pipe insulation:</strong> $125 per six feet of exposed line</li>
          <li><strong>Full winterization</strong> for a house sitting empty, priced by bathroom count below</li>
        </ul>
        <h3>What winterizing an empty house includes</h3>
        <ul class="check-list">
          <li>Shut off and drain the supply, then blow out the lines</li>
          <li>Drain the water heater and shut down its power or gas</li>
          <li>Drain and treat the traps so sewer gas cannot come back up</li>
          <li>Handle toilets, tanks and any appliance holding water</li>
          <li>Deal with hose bibs and exposed or crawlspace runs</li>
          <li>Leave you a written note of what is off and what has to happen before the water goes back on</li>
        </ul>
      </article>
      <aside class="card" style="border:3px solid var(--green)">
        <div style="font-family:var(--ff-head);font-size:2.5rem;font-weight:900;color:var(--green-dk);text-align:center">$50 OFF</div>
        <h2 style="font-size:1.3rem;text-align:center;margin:8px 0 18px">Any freeze-protection job</h2>
        <p>We also winterize lake homes in <a href="/service-areas/savannah-lakes-village-sc/">Savannah Lakes Village</a>.</p>
        <ul class="check-list"><li>Completed by February 28, 2027</li><li>Frost-proof faucets, pipe insulation or winterization</li><li>Written flat-rate price before we start</li><li>One per property</li></ul>
        <a href="/contact/?service=winterization&amp;offer=freeze-50" class="btn btn-green btn-lg" style="width:100%;justify-content:center;margin-top:18px">Book Freeze Protection</a>
      </aside>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container">
      <span class="label">Published flat rates</span>
      <h2>What it costs before the $50 comes off</h2>
      <p class="lead">Priced by the number of bathrooms, because that is what decides how many fixtures, traps and supply runs have to be drained. These are flat rates for the job, not estimates.</p>
      {table("Winterizing a house that will sit empty", rows)}
      {table("Turning it back on in the spring", spring)}
      <p style="font-size:.88rem;color:var(--ink3);margin-top:16px">De-winterization is a separate visit in the spring and is not discounted by this offer. Prices assume normal access to the shutoff, water heater and crawlspace. VIP Diamond Plan members pay the member column; the $50 offer does not stack on top of the member price.</p>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:900px">
      <span class="label">The other side of the math</span>
      <h2>What skipping it costs</h2>
      <p>A minor thaw on a frozen line is <strong>$165</strong>. Past that it is <strong>$285 per hour</strong>, and that is only to get the ice out — the repair, and whatever the water did while the house was empty, is separate. Winterizing a two-bath home is <strong>$345</strong>, or <strong>$295</strong> with this offer.</p>
      <p>If the same outdoor faucet freezes every year, stop renting the problem: a 14-inch frost-proof faucet is <strong>$345</strong> installed and ends it. Exposed crawlspace runs can be insulated at <strong>$125</strong> per six feet. We will tell you which of those is worth doing on your house and which is not.</p>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container" style="max-width:860px">
      <span class="label">Offer terms</span>
      <h2>Clear terms before you schedule</h2>
      <p>Valid on one residential freeze-protection job per property (a frost-proof outdoor faucet, crawlspace pipe insulation, or a winterization), scheduled and completed by February 28, 2027, within the service area we normally cover. The $50 comes off the written flat-rate price. It does not apply to de-winterization, thawing a frozen line, repairs found during the visit, or commercial property. It cannot be combined with another promotion or a membership discount on the same visit. Final price and eligibility are confirmed on site before any work starts.</p>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:820px"><span class="label">Winterization FAQ</span><h2 style="margin-bottom:28px">Questions before you close the house up</h2>{faq_html(faqs)}</div>
  </section>

  <section style="background:linear-gradient(135deg,var(--blue-dk),var(--blue));padding:64px 0">
    <div class="container" style="text-align:center;max-width:760px">
      <h2 style="color:white;margin-bottom:10px">Fix it before the next hard freeze</h2>
      <p style="color:rgba(255,255,255,.9);margin-bottom:24px">Call and we will tell you on the phone what freeze protection your house needs and the flat rate for it.</p>
      <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
        <a href="tel:+18644468911" class="btn btn-outline-white btn-xl speakable-phone">📞 (864) 446-8911</a>
        <a href="/contact/?service=winterization&amp;offer=freeze-50" class="btn btn-outline-white">Schedule Online</a>
      </div>
    </div>
  </section>
</main>
"""
    return h + nav() + body + FOOTER_HTML + "</body>\n</html>\n"


def render_pricing():
    path = "/pricing/"
    # This is the whole-service-area pricing hub; the city pricing pages
    # (/plumbing-prices-greenwood-sc/, /plumbing-prices-anderson-sc/) are its
    # spokes. Naming one city here fought both of them for the same term.
    title = "Plumbing Prices in Upstate SC | Plumbing Paramedic 911"
    description = "Real flat-rate plumbing prices online — drain cleaning from $199, 40-gallon water heater replacement from $1,800, well pump replace from $1,499. No hourly billing. Upstate SC. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("Pricing", path)]
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Pricing","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
        faq_ld([
            ("Is this price final or just an estimate?",
             "The ranges shown are honest estimates based on typical jobs across our Upstate SC service area. When we arrive, we give you an exact written price before any work starts. That price doesn't change — if the job goes longer than expected, that's on us, not you."),
            ("What is the service / diagnostic call charge?",
             "The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays. Repair or installation work is priced separately and approved before we proceed."),
            ("What is the after-hours service-call charge?",
             "After-hours and weekend service / diagnostic calls are $99. After-midnight and holiday service / diagnostic calls are $158. Repair or installation work is quoted separately before it begins."),
            ("What if my job is more complicated than expected?",
             "If we discover additional issues during the job, we stop, explain what we found, quote any additional work, and get your approval before proceeding. We never add costs without your sign-off."),
            ("How does in-house financing work?",
             "For jobs over $500, we offer in-house financing with low interest rates regardless of your credit score. Ask us about financing options when you call or when our technician arrives."),
        ]),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="pricing")
    n = nav("pricing")
    body = """\
<main>
  <div class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Pricing Calculator</span></nav>
      <h1 class="speakable-headline">Upfront Plumbing Pricing</h1>
      <p class="speakable-summary">Know your price before you book. Flat-rate pricing — no hourly guessing, no hidden fees.</p>
    </div>
  </div>

  <section class="section">
    <div class="container">
      <div class="grid-2" style="gap:48px;margin-bottom:56px;align-items:start">
        <div>
          <span class="label">Why We Do This</span>
          <h2>Transparent pricing that flips the industry</h2>
          <div class="divider"></div>
          <p class="lead" style="margin-bottom:16px">Most plumbers won't tell you what something costs until they're already in your home. We believe that's wrong.</p>
          <p style="color:var(--ink2);line-height:1.75;margin-bottom:20px">Our flat-rate pricing calculator gives you a real estimate for your specific job — before you make a single call. Every price includes labor and standard materials. There are no hourly rates, no travel fees, and no surprises on your invoice.</p>
          <ul class="check-list">
            <li>Same price regardless of how long the job takes</li>
            <li>After-hours &amp; emergency pricing shown upfront</li>
            <li>In-house financing on jobs over $500</li>
            <li>Labor and workmanship on anything we install backed by a 2-year warranty, except drain stoppage calls</li>
            <li>Military, senior, police, fire &amp; EMS discounts apply</li>
          </ul>
        </div>
        <div style="background:var(--bg);border-radius:var(--r2);padding:28px;border:1.5px solid var(--line)">
          <div style="font-size:2.5rem;margin-bottom:12px;text-align:center">🏆</div>
          <h3 style="text-align:center;font-size:1.2rem;margin-bottom:16px">Our pricing promise</h3>
          <div style="display:flex;flex-direction:column;gap:14px">
            <div style="display:flex;align-items:flex-start;gap:12px"><div style="font-size:1.2rem">💎</div><div><strong style="display:block;font-size:.9rem">Price-Lock Guarantee</strong><span style="font-size:.82rem;color:var(--ink3)">The price you see is the price you pay. Period.</span></div></div>
            <div style="display:flex;align-items:flex-start;gap:12px"><div style="font-size:1.2rem">📋</div><div><strong style="display:block;font-size:.9rem">Written quote before we start</strong><span style="font-size:.82rem;color:var(--ink3)">You approve the price in writing before any work begins.</span></div></div>
            <div style="display:flex;align-items:flex-start;gap:12px"><div style="font-size:1.2rem">🛡️</div><div><strong style="display:block;font-size:.9rem">2-Year warranty included</strong><span style="font-size:.82rem;color:var(--ink3)">Our workmanship is covered for 2 years.</span></div></div>
            <div style="display:flex;align-items:flex-start;gap:12px"><div style="font-size:1.2rem">🏦</div><div><strong style="display:block;font-size:.9rem">In-house financing</strong><span style="font-size:.82rem;color:var(--ink3)">Flexible payments regardless of credit score on jobs $500+.</span></div></div>
          </div>
        </div>
      </div>

      <section class="jax-wizard" id="jax-diagnostic" aria-labelledby="jax-diagnostic-heading">
        <div class="jax-wizard-head">
          <div>
            <span class="label" style="color:var(--green-lt)">Cutter Jax &amp; Primer</span>
            <h2 id="jax-diagnostic-heading">AI Diagnostic Pricing Calculator</h2>
            <p>Starting-at prices first. Answer a few straight questions, add optional photos, then unlock Good / Better / Best flat-rate packages. The service / diagnostic call stays separate: $79 weekday, $99 after hours and weekends, $158 after midnight or holidays.</p>
          </div>
        </div>
        <div id="jax-diagnostic-app">Loading the diagnostic wizard…</div>
      </section>
      <link rel="stylesheet" href="/css/diagnostic-wizard.css?v=20261223-jax4">

      <div id="current-service-call-pricing" style="background:var(--blue-xlt);border:1.5px solid #90CAF9;border-radius:var(--r2);padding:24px;margin-bottom:28px">
        <span class="label">Current service / diagnostic call</span>
        <h3 style="margin:6px 0 10px">$79 weekday · $99 after-hours/weekend · $158 after midnight/holiday</h3>
        <p style="margin:0;color:var(--ink2)">Repair and installation prices are quoted separately. The estimator below is for planning; access, equipment, materials, code-required upgrades and hidden conditions can change the final written quote.</p>
      </div>

      <div class="calc-wrapper">
        <div class="calc-header">
          <h2>💰 Plumbing Price Estimator</h2>
          <p>Select your service → choose your options → get your upfront price estimate instantly.</p>
        </div>
        <div class="calc-tabs">
          <button class="calc-tab active" onclick="setCalcTab('common',this)">Common Repairs</button>
          <button class="calc-tab" onclick="setCalcTab('water-heater',this)">Water Heaters</button>
          <button class="calc-tab" onclick="setCalcTab('drain',this)">Drains &amp; Sewer</button>
          <button class="calc-tab" onclick="setCalcTab('well',this)">Well &amp; Pump</button>
          <button class="calc-tab" onclick="setCalcTab('remodel',this)">Remodel &amp; Install</button>
        </div>
        <div class="calc-body">
          <div id="calc-common" class="calc-tab-content">
            <h3 style="margin-bottom:16px;font-size:1rem">Select the service</h3>
            <div class="calc-service-grid">
              <button class="calc-service-btn selected" onclick="selectService(this,'Toilet Repair',89,149)"><span class="icon">🚽</span><span class="name">Toilet Repair</span><span class="range">$89 – $149</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Toilet Replace',349,599)"><span class="icon">🚽</span><span class="name">Toilet Replace</span><span class="range">$349 – $599</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Faucet Repair',89,169)"><span class="icon">🚰</span><span class="name">Faucet Repair</span><span class="range">$89 – $169</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Faucet Install',249,429)"><span class="icon">🚰</span><span class="name">Faucet Install</span><span class="range">$249 – $429</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Garbage Disposal',149,299)"><span class="icon">🔩</span><span class="name">Disposal Install</span><span class="range">$149 – $299</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Pipe Leak Repair',149,399)"><span class="icon">💦</span><span class="name">Pipe Leak Repair</span><span class="range">$149 – $399</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Burst Pipe Emergency',349,699)"><span class="icon">🚨</span><span class="name">Burst Pipe (Emergency)</span><span class="range">$349 – $699</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Shut-off Valve',149,249)"><span class="icon">🔧</span><span class="name">Shut-off Valve</span><span class="range">$149 – $249</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Plumbing Inspection',149,199)"><span class="icon">🔍</span><span class="name">Plumbing Inspection</span><span class="range">$149 – $199</span></button>
            </div>
          </div>
          <div id="calc-water-heater" class="calc-tab-content" style="display:none">
            <h3 style="margin-bottom:16px;font-size:1rem">Select water heater service</h3>
            <div class="calc-service-grid">
              <button class="calc-service-btn" onclick="selectService(this,'WH Repair',149,349)"><span class="icon">🔧</span><span class="name">Water Heater Repair</span><span class="range">$149 – $349</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'WH Replace 40gal',1800,null)"><span class="icon">🔥</span><span class="name">Replace 40-Gal Tank</span><span class="range">From $1,800</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'WH Replace 50gal',2065,null)"><span class="icon">🔥</span><span class="name">Replace 50-Gal Tank</span><span class="range">From $2,065</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Tankless Install',3100,null)"><span class="icon">⚡</span><span class="name">Tankless Install</span><span class="range">From $3,100</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Tankless Repair',199,499)"><span class="icon">⚡</span><span class="name">Tankless Repair</span><span class="range">$199 – $499</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Anode Rod',149,199)"><span class="icon">🛡️</span><span class="name">Anode Rod Replace</span><span class="range">$149 – $199</span></button>
            </div>
          </div>
          <div id="calc-drain" class="calc-tab-content" style="display:none">
            <h3 style="margin-bottom:16px;font-size:1rem">Select drain / sewer service</h3>
            <div class="calc-service-grid">
              <button class="calc-service-btn" onclick="selectService(this,'Drain Clean (1 drain)',199,349)"><span class="icon">🚿</span><span class="name">Single Drain Clean</span><span class="range">$199 – $349</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Main Line Clean',249,449)"><span class="icon">🌊</span><span class="name">Main Line Clean</span><span class="range">$249 – $449</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Hydro Jetting',399,699)"><span class="icon">💪</span><span class="name">Hydro Jetting</span><span class="range">$399 – $699</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Sewer Inspection',199,299)"><span class="icon">🔍</span><span class="name">Sewer Camera Inspect</span><span class="range">$199 – $299</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Sewer Line Repair',899,2499)"><span class="icon">🛠️</span><span class="name">Sewer Line Repair</span><span class="range">$899 – $2,499</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Sewer Line Replace',2499,5999)"><span class="icon">⚠️</span><span class="name">Sewer Line Replace</span><span class="range">$2,499 – $5,999</span></button>
            </div>
          </div>
          <div id="calc-well" class="calc-tab-content" style="display:none">
            <h3 style="margin-bottom:16px;font-size:1rem">Select well / pump service</h3>
            <div class="calc-service-grid">
              <button class="calc-service-btn" onclick="selectService(this,'Well Pump Repair',349,699)"><span class="icon">🔧</span><span class="name">Well Pump Repair</span><span class="range">$349 – $699</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Well Pump Replace',1499,2299)"><span class="icon">💧</span><span class="name">Well Pump Replace (to 200 ft)</span><span class="range">$1,499 – $2,299</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Well Pump Replace (200 ft+)',2299,null)"><span class="icon">🕳️</span><span class="name">Deep Well Pump (200 ft+)</span><span class="range">From $2,299</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Pressure Tank',499,899)"><span class="icon">⚙️</span><span class="name">Pressure Tank Replace</span><span class="range">$499 – $899</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Water Test',99,199)"><span class="icon">🧪</span><span class="name">Water Quality Test</span><span class="range">$99 – $199</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Water Filtration',599,1499)"><span class="icon">🌿</span><span class="name">Filtration System</span><span class="range">$599 – $1,499</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Sump Pump',349,699)"><span class="icon">🪣</span><span class="name">Sump Pump Install</span><span class="range">$349 – $699</span></button>
            </div>
          </div>
          <div id="calc-remodel" class="calc-tab-content" style="display:none">
            <h3 style="margin-bottom:16px;font-size:1rem">Select remodel / install service</h3>
            <div class="calc-service-grid">
              <button class="calc-service-btn" onclick="selectService(this,'Shower Install',599,1499)"><span class="icon">🚿</span><span class="name">Shower Install</span><span class="range">$599 – $1,499</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Bathtub Install',799,1999)"><span class="icon">🛁</span><span class="name">Bathtub Install</span><span class="range">$799 – $1,999</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Sink Install',149,349)"><span class="icon">🚰</span><span class="name">Sink Install</span><span class="range">$149 – $349</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Full Bath Remodel (plumbing)',1499,3999)"><span class="icon">🏠</span><span class="name">Full Bath Remodel (plumbing)</span><span class="range">$1,499 – $3,999</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Whole House Repipe',3499,8999)"><span class="icon">🔩</span><span class="name">Whole-House Repipe</span><span class="range">$3,499 – $8,999</span></button>
              <button class="calc-service-btn" onclick="selectService(this,'Water Line Install',499,1499)"><span class="icon">🏗️</span><span class="name">Water Line Install</span><span class="range">$499 – $1,499</span></button>
            </div>
          </div>
          <div class="calc-options">
            <h3 style="font-size:1rem;margin-bottom:6px">Customize your estimate</h3>
            <p style="font-size:.8rem;color:var(--ink3);margin-bottom:16px">Adjust options to match your situation for a more accurate estimate.</p>
            <div style="margin-bottom:20px">
              <div style="font-weight:700;font-size:.88rem;margin-bottom:10px;color:var(--ink)">🏠 Property Type</div>
              <div class="option-group">
                <div class="option-radio selected" onclick="selectOption(this,'property','residential',0)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">Residential Home</div><div class="option-radio-desc">Single-family, townhome, or manufactured home</div></div></div><div class="option-radio-price">Base price</div></div>
                <div class="option-radio" onclick="selectOption(this,'property','commercial',150)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">Commercial / Business</div><div class="option-radio-desc">Office, retail, restaurant, or other commercial property</div></div></div><div class="option-radio-price">+$150</div></div>
              </div>
            </div>
            <div style="margin-bottom:20px">
              <div style="font-weight:700;font-size:.88rem;margin-bottom:10px;color:var(--ink)">🕐 Timing</div>
              <div class="calc-timing">
                <button class="timing-btn active" onclick="selectTiming(this,'regular',79)"><strong>Regular Hours — $79</strong><span>Mon–Fri · 9 AM–5 PM</span></button>
                <button class="timing-btn" onclick="selectTiming(this,'after',99)"><strong>After Hours / Weekend — $99</strong><span>Weekdays after 5 PM + weekends</span></button>
                <button class="timing-btn" onclick="selectTiming(this,'midnight',158)"><strong>After Midnight — $158</strong><span>Midnight until regular hours</span></button>
                <button class="timing-btn" onclick="selectTiming(this,'holiday',158)"><strong>Holiday Service — $158</strong><span>Any holiday service call</span></button>
              </div>
            </div>
            <div>
              <div style="font-weight:700;font-size:.88rem;margin-bottom:10px;color:var(--ink)">🎖️ Discount (if applicable)</div>
              <div class="option-group">
                <div class="option-radio selected" onclick="selectOption(this,'discount','none',0)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">No discount</div></div></div><div class="option-radio-price">—</div></div>
                <div class="option-radio" onclick="selectOption(this,'discount','military',-50)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">Military / Veteran</div><div class="option-radio-desc">Active duty or honorably discharged veteran</div></div></div><div class="option-radio-price" style="color:var(--red)">−$50</div></div>
                <div class="option-radio" onclick="selectOption(this,'discount','senior',-50)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">Senior Citizen (65+)</div></div></div><div class="option-radio-price" style="color:var(--red)">−$50</div></div>
                <div class="option-radio" onclick="selectOption(this,'discount','first-responder',-50)"><div class="option-radio-left"><div class="option-radio-dot"></div><div><div class="option-radio-name">Police / Fire / EMS</div></div></div><div class="option-radio-price" style="color:var(--red)">−$50</div></div>
              </div>
            </div>
          </div>
          <div class="calc-result">
            <div class="calc-result-label">Your flat-rate estimate</div>
            <div class="calc-price-row">
              <div>
                <div class="calc-price-main" id="calcPriceDisplay">$89 – $149</div>
                <div class="calc-price-sub" id="calcPriceSub">Toilet Repair · Business Hours · Residential</div>
              </div>
              <div style="text-align:right">
                <div style="font-family:var(--ff-head);font-size:.82rem;font-weight:700;opacity:.7;letter-spacing:1px">Includes</div>
                <div style="font-size:.82rem;opacity:.8;margin-top:3px">Labor + standard materials</div>
                <div style="font-size:.82rem;opacity:.8">2-year warranty</div>
              </div>
            </div>
            <div class="calc-breakdown">
              <div class="breakdown-row"><span>Base service</span><span id="bd-base">$89 – $149</span></div>
              <div class="breakdown-row"><span>Service / diagnostic call</span><span id="bd-surcharge">$79</span></div>
              <div class="breakdown-row"><span>Commercial adjustment</span><span id="bd-commercial">$0</span></div>
              <div class="breakdown-row"><span id="bd-discount-label">Discount</span><span id="bd-discount">$0</span></div>
              <div class="breakdown-row"><span>Estimated total</span><span id="bd-total">$89 – $149</span></div>
            </div>
            <div class="calc-disclaimer">* Estimate based on typical job conditions in the Abbeville, SC area. Final price confirmed before any work begins. Prices may vary for complex jobs, hard-to-reach areas, or special materials. Call for a free phone estimate on larger projects.</div>
            <div class="calc-actions">
              <a href="tel:+18644468911" class="btn btn-green">📞 Call to book: (864) 446-8911</a>
              <button class="btn btn-outline-white btn-sm" onclick="printEstimate()">🖨️ Print estimate</button>
            </div>
          </div>
          <div class="calc-trust">
            <div class="calc-trust-item"><div class="calc-trust-icon">💎</div><span class="calc-trust-label">Price-Lock Guarantee</span><span class="calc-trust-sub">Quoted price is final price</span></div>
            <div class="calc-trust-item"><div class="calc-trust-icon">🛡️</div><span class="calc-trust-label">2-Year Warranty</span><span class="calc-trust-sub">On our workmanship</span></div>
            <div class="calc-trust-item"><div class="calc-trust-icon">🏦</div><span class="calc-trust-label">In-House Financing</span><span class="calc-trust-sub">Jobs $500+ · any credit</span></div>
          </div>
        </div>
      </div>

      <div style="margin-top:56px;max-width:900px">
        <span class="label">Flat Rate vs. the Hourly Clock</span>
        <h2 style="margin-bottom:12px">Why our price is the price</h2>
        <p style="color:var(--ink2);line-height:1.75;margin-bottom:20px">Many plumbing companies bill by the hour, often with a separate trip fee and higher emergency hourly rates, so you don't know the total until the job is done. We work from a flat-rate price book instead. You approve the repair price before we start, and it doesn't change because a job runs long.</p>
        <div class="calc-trust">
          <div class="calc-trust-item"><div class="calc-trust-icon">⏱️</div><span class="calc-trust-label">No Hourly Billing</span><span class="calc-trust-sub">Repair price approved before work begins</span></div>
          <div class="calc-trust-item"><div class="calc-trust-icon">🛡️</div><span class="calc-trust-label">2-Year Workmanship Warranty</span><span class="calc-trust-sub">Many contractors only cover labor for 30–90 days</span></div>
          <div class="calc-trust-item"><div class="calc-trust-icon">🏦</div><span class="calc-trust-label">Financing Over $500</span><span class="calc-trust-sub">Replace it right instead of patching it</span></div>
          <div class="calc-trust-item"><div class="calc-trust-icon">🎖️</div><span class="calc-trust-label">SC Master Plumber</span><span class="calc-trust-sub">In the plumbing trade since 1998</span></div>
        </div>
        <p style="font-size:.85rem;color:var(--ink3);margin-top:14px">Service / diagnostic call: $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, $158 after midnight or on holidays.</p>
      </div>

      <div style="margin-top:56px;max-width:760px">
        <span class="label">Pricing FAQ</span>
        <h2 style="margin-bottom:28px">Common pricing questions</h2>
        <div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>Is this price final or just an estimate?</span><span class="faq-arrow">+</span></button><div class="faq-a">The ranges shown are honest estimates based on typical jobs in the Abbeville area. When we arrive, we give you an exact written price before any work starts. That price doesn't change — if the job goes longer than expected, that's on us, not you.</div></div>
        <div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>What is the service / diagnostic call charge?</span><span class="faq-arrow">+</span></button><div class="faq-a">The service / diagnostic call is $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays. Repair or installation work is priced separately and approved before we proceed.</div></div>
        <div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>What is the after-hours service-call charge?</span><span class="faq-arrow">+</span></button><div class="faq-a">After-hours and weekend service / diagnostic calls are $99. After-midnight and holiday service / diagnostic calls are $158. Repair or installation work is quoted separately before it begins.</div></div>
        <div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>What if my job is more complicated than expected?</span><span class="faq-arrow">+</span></button><div class="faq-a">If we discover additional issues during the job, we'll stop, explain what we found, quote any additional work, and get your approval before proceeding. We never add costs without your sign-off.</div></div>
        <div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>How does in-house financing work?</span><span class="faq-arrow">+</span></button><div class="faq-a">For jobs over $500, we offer in-house financing with low interest rates regardless of your credit score. Ask us about financing options when you call or when our technician arrives.</div></div>
      </div>
    </div>
  </section>
</main>
"""
    scripts = (
        '<script>window.PP911_STRIPE_DEPOSIT={enabled:false,checkoutUrl:"",depositAmount:79,label:"Pay service-call deposit"};</script>\n'
        '<script src="/js/diagnostic-engine.js?v=20261223-jax4" defer></script>\n'
        '<script src="/js/diagnostic-wizard.js?v=20261223-jax4" defer></script>\n'
    )
    return h + n + body + FOOTER_HTML + scripts + "</body>\n</html>\n"


def render_faq():
    path = "/faq/"
    title = "Plumbing FAQ — Abbeville, Greenwood &amp; Upstate SC | Plumbing Paramedic 911"
    description = "Common questions about plumbing service in Abbeville, Greenwood, Anderson, Laurens &amp; Upstate SC. Pricing, warranty, licensing, financing, emergencies. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("FAQ", path)]
    faqs = [
        ("Who is the best 24-hour emergency plumber near me in Abbeville, SC?",
         "Plumbing Paramedic 911, owned by SC Master Plumber Eric Callaway, offers 24/7 emergency plumbing in Abbeville, Greenwood, Anderson, Laurens, McCormick, Ninety Six, Calhoun Falls, and Due West. Call (864) 446-8911 any time."),
        ("What plumbing services does Plumbing Paramedic 911 offer?",
         "Drain cleaning, water heater repair and replacement, leak detection, fixture installation and repair, well pump repair, backflow prevention testing, commercial plumbing, and 24/7 emergency plumbing for residential and commercial customers."),
        ("Are you a licensed Master Plumber in South Carolina?",
         "Yes. Owner Eric Callaway is a licensed South Carolina Master Plumber. He has worked in the plumbing trade since 1998 and founded Plumbing Paramedic 911 in 2015."),
        ("How much does an emergency plumber cost in Abbeville SC?",
         "Plumbing Paramedic 911 gives free up-front estimates before any work begins. Standard service visits are quoted at flat-rate prices; emergency dispatch fees apply for after-hours calls. Call (864) 446-8911 for a no-obligation quote."),
        ("Do you test backflow preventers in South Carolina?",
         "Yes. We are certified to perform backflow prevention assembly testing, repair, and installation for residential and commercial properties throughout South Carolina, meeting state and municipal cross-connection control requirements."),
        ("Do you repair well pumps in rural Upstate SC?",
         "Yes. We repair submersible and jet well pumps, replace pressure tanks, and troubleshoot well water systems across rural Abbeville, McCormick, and Anderson counties. Same-day service is available in most cases."),
        ("Do you offer financing?",
         "Yes. In-house financing is available on any job over $500. We work with all credit profiles — there is no credit-score minimum. Ask at quote time and we'll walk you through the options."),
        ("What is your warranty?",
         "Equipment such as water heaters, well pumps, water filters and RO systems carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty, except drain stoppage (clog) calls. If our work fails within that window, we come back and fix it at no charge."),
        ("Do you charge for travel?",
         "No. Our flat-rate pricing includes travel within our normal service area — Abbeville, Greenwood, Anderson, Laurens, McCormick, and surrounding cities. There is no per-mile or distance surcharge."),
        ("Do you offer military, senior, or first-responder discounts?",
         "Yes. We offer $50 off for active-duty military, honorably discharged veterans, seniors aged 65+, and active police, fire, or EMS personnel. Mention the discount when scheduling."),
        ("How fast can you get to my house?",
         "We are just a call away, in Abbeville and across the surrounding cities — Greenwood, Anderson, Laurens and McCormick. Call (864) 446-8911 for a current ETA; active jobs, weather and time of day all change it."),
        ("Do you handle commercial accounts?",
         "Yes. We work with property management companies, restaurants, offices, retail, and multi-family properties across Upstate SC. Monthly statement billing and net-30 terms available for established accounts."),
        ("What if you don't serve my area?",
         "Call (864) 446-8911 — we likely do. In addition to our 8 named service-area cities, we routinely service Donalds, Hodges, Antreville, Bradley, Cokesbury, Honea Path, Iva, and Promised Land. If we can't help, we'll point you to someone who can."),
        ("Can I get a price over the phone?",
         "In most cases, yes. We'll give you a flat-rate range based on what you describe before we dispatch. The exact price is confirmed in writing on-site, before any work begins."),
        ("Why is my water bill suddenly high?",
         "Most sudden water-bill jumps come from a hidden leak — a running toilet, an underground supply-line leak, a slab leak, or a leaking irrigation system. Check your meter with all fixtures off; if it spins, you have a leak. We can find it in 30–60 minutes."),
    ]
    extra = [
        {"@type":"FAQPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"FAQ","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faqs]},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="faq")
    n = nav()
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Plumbing FAQ</h1>
      <p class="speakable-summary">The questions we get every week — answered straight, with prices and details where they help.</p>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px">
      {faq_html(faqs)}
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container" style="text-align:center;max-width:680px">
      <h2>Still have a question?</h2>
      <p class="lead" style="margin:14px auto 24px">Call (864) 446-8911 or <a href="/contact/">send a message</a>. We answer fast.</p>
      <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_reviews():
    """Reviews page.

    Deliberately carries no testimonial quotes. Six attributed testimonials
    exist in the legacy 8911 archive, but nothing here establishes that they
    are real customers, and the FTC's Consumer Reviews and Testimonials Rule
    (16 CFR 465, effective 2024-10-21) makes disseminating a fabricated
    testimonial a civil-penalty matter. They go in only once the owner
    confirms they are genuine.

    No Review or AggregateRating markup either: Google stopped showing review
    stars in 2019 for a business marking up reviews about itself, so it would
    add risk and no rich result.
    """
    path = "/reviews/"
    title = "Reviews &amp; Our Guarantees | Plumbing Paramedic 911"
    description = "Where to read real reviews of Plumbing Paramedic 911, and the guarantees behind them: a written price before work, a 2-year warranty, and a direct line to Eric."
    breadcrumb_items = [("Home","/"),("Reviews", path)]
    faqs = [
        ("Where can I read your reviews?",
         "On our Google Business Profile, which is where most Upstate SC homeowners leave them, and on our BBB profile and Facebook page. We link all three below. We do not reprint reviews on this page \u2014 you should read them where they were written, with the reviewer attached."),
        ("How many reviews do you have?",
         "30-plus on Google and growing, with an A+ BBB rating. We are a one-truck operation, not a franchise with a call centre, so the count grows at the speed of actual jobs."),
        ("What is your warranty?",
         "Equipment such as water heaters, well pumps, water filters and RO systems carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty, except drain stoppage (clog) calls. If our work fails within that window, we come back and fix it at no charge."),
        ("Do I get the price before the work starts?",
         "Yes, in writing, and you approve it before anything begins. If we find something that changes the job \u2014 access, a code-required upgrade, a hidden condition \u2014 we stop, explain it and get your approval rather than putting it on the invoice afterward."),
        ("What happens if I am not happy with the work?",
         "Call (864) 446-8911 and ask for Eric. You will reach the person who did the work or sent the technician, not a dispatcher in another state. We would rather fix it than read about it."),
        ("Who actually shows up?",
         "Eric Callaway is a South Carolina Master Plumber and has been in the plumbing trade since 1998, running Plumbing Paramedic 911 since 2015. The licence, the warranty and the phone number all belong to the same person."),
    ]
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Reviews","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US","speakable":{"@type":"SpeakableSpecification","cssSelector":[".speakable-headline",".speakable-summary"]}},
        breadcrumb_ld(breadcrumb_items),
        faq_ld(faqs),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="reviews")
    n = nav()
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Reviews &amp; What We Guarantee</h1>
      <p class="speakable-summary">30-plus Google reviews and an A+ BBB rating. Read them where they were written \u2014 and here is what stands behind them.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:24px">
        <a href="{GBP_MAPS_URL}" target="_blank" rel="noopener" class="btn btn-blue btn-lg">Read our Google reviews</a>
        <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">&#128222; (864) 446-8911</a>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:900px">
      <div class="card" style="border-left:5px solid var(--green)">
        <span class="label">Why this page has no quotes on it</span>
        <h2 style="font-size:1.35rem;margin:7px 0 10px">We would rather you read the real ones</h2>
        <p style="margin:0">Any plumber can print five glowing paragraphs on their own website, and you have no way to tell whether a real person wrote them. So we do not. Our reviews live on Google, the BBB and Facebook, with the reviewer's name attached and out of our control. That is the version worth reading, and all three are linked on this page.</p>
      </div>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container">
      <div style="text-align:center;max-width:660px;margin:0 auto 32px">
        <span class="label">The Promises Behind The Reviews</span>
        <h2>Four things we commit to on every job</h2>
      </div>
      <div class="grid-2" style="gap:24px;max-width:960px;margin:0 auto">
        <div class="card"><h3 style="margin:0 0 8px">A written price first</h3><p style="margin:0">You see the number and approve it before work starts. If the job changes, we stop and explain before going further \u2014 not afterwards on the invoice.</p></div>
        <div class="card"><h3 style="margin:0 0 8px">A 2-year warranty</h3><p style="margin:0">Labor and workmanship on anything we install, except drain stoppage calls. If our work fails inside two years we come back and fix it at no charge. Equipment carries the manufacturer's warranty.</p></div>
        <div class="card"><h3 style="margin:0 0 8px">A licensed Master Plumber</h3><p style="margin:0">Eric Callaway, SC Master Plumber, in the plumbing trade since 1998. The licence and the phone number belong to the same person.</p></div>
        <div class="card"><h3 style="margin:0 0 8px">Published prices</h3><p style="margin:0">Our flat rates are <a href="/pricing/">on the website</a>, including the after-hours column. You can check the number before you call.</p></div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:860px">
      <span class="label">If Something Goes Wrong</span>
      <h2>Call the same number and ask for Eric</h2>
      <p class="lead">There is no regional office and no ticket queue. If a repair did not hold, or the bill did not match what you were told, you reach the person who did the work or sent the technician. Most complaints a homeowner has about a plumber come from not being able to get hold of anyone afterwards. That is the part we can actually promise.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:20px">
        <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">&#128222; (864) 446-8911</a>
        <a href="/contact/" class="btn btn-blue btn-lg">Send us a message</a>
      </div>
    </div>
  </section>

  <section class="section bg-alt">
    <div class="container" style="text-align:center;max-width:720px">
      <span class="label">Where To Read Them</span>
      <h2>Three places, none of them us</h2>
      <p class="lead" style="margin:14px auto 26px">Reviews on these profiles are written by customers and we cannot edit them. That is the point.</p>
      <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
        <a href="{GBP_MAPS_URL}" target="_blank" rel="noopener" class="btn btn-blue">Google</a>
        <a href="https://www.bbb.org/us/sc/abbeville/profile/plumber/plumbing-paramedic-911-0673-90010577" target="_blank" rel="noopener" class="btn btn-blue">BBB (A+ rated)</a>
        <a href="https://www.facebook.com/PlumbingParamedic911/" target="_blank" rel="noopener" class="btn btn-blue">Facebook</a>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container" style="max-width:820px">
      <span class="label">Reviews FAQ</span>
      <h2 style="margin-bottom:28px">Questions about our reviews and guarantees</h2>
      {faq_html(faqs)}
    </div>
  </section>

  <section style="background:linear-gradient(135deg,var(--blue-dk),var(--blue));padding:64px 0">
    <div class="container" style="text-align:center;max-width:760px">
      <h2 style="color:white;margin-bottom:10px">Had us out? Leave an honest review.</h2>
      <p style="color:rgba(255,255,255,.9);margin-bottom:24px">Good or bad, it helps the next Upstate SC homeowner decide. We do not offer anything in exchange for a review and we never will \u2014 that would make every other review on the profile worth less.</p>
      <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap">
        <a href="{GBP_MAPS_URL}" target="_blank" rel="noopener" class="btn btn-outline-white btn-xl">Review us on Google</a>
      </div>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_financing():
    path = "/financing/"
    title = "Plumbing Financing — Abbeville SC | Plumbing Paramedic 911"
    description = "In-house plumbing financing on jobs over $500. All credit profiles welcome. Flexible payments for water heaters, repipes, sewer line, and emergency repairs in Upstate SC. Call (864) 446-8911."
    breadcrumb_items = [("Home","/"),("Financing", path)]
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":"Financing","isPartOf":{"@id":BASE_URL+"/#website"},"about":{"@id":BASE_URL+"/#localbusiness"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(title, description, path, extra_jsonld=extra, body_page="financing")
    n = nav()
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1 class="speakable-headline">Plumbing Financing</h1>
      <p class="speakable-summary">A plumbing emergency shouldn't push you into financial stress. We offer in-house financing on any job over $500 — flexible payments, any credit profile.</p>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px">
      <article class="prose">
        <span class="label">How It Works</span>
        <h2>Straightforward, in-house, no third-party paperwork</h2>
        <div class="divider"></div>
        <p>For jobs over $500 — water heater replacements, sewer line repairs, repipes, emergency repairs, well-pump replacements, full bathroom remodels — we offer in-house financing. That means no separate finance company, no hard credit check, no application that can drag on for days.</p>
        <h3>What we offer</h3>
        <ul>
          <li>Available on any job over $500</li>
          <li>All credit profiles welcome — there is no minimum score</li>
          <li>Fixed monthly payments — you know exactly what you owe each month</li>
          <li>Flexible terms — choose what works for your budget</li>
          <li>No prepayment penalty — pay it off early without fees</li>
          <li>Quick approval — usually same-day, often during the initial quote</li>
        </ul>
        <h3>What you'll need</h3>
        <p>To start, we need basic information: name, address, ID, and a way to verify income (pay stub, bank statement, or SSI/disability documentation if applicable). That's it. Most approvals happen within the first hour of the service visit.</p>
        <h3>What jobs are commonly financed</h3>
        <ul>
          <li>Water heater replacement — starts around $1,800 (40 gallon), $2,065 (50 gallon), or $3,100 (tankless)</li>
          <li>Whole-house repipe — $3,499 to $8,999</li>
          <li>Sewer line repair or replacement — $899 to $5,999</li>
          <li>Well pump replacement — $1,499 to $2,299 (deeper than 200 ft from $2,299)</li>
          <li>Full bath remodel (plumbing) — $1,499 to $3,999</li>
          <li>Backflow assembly replacement — $399 to $599</li>
        </ul>
        <h3>How to apply</h3>
        <p>Easiest path: call (864) 446-8911 and let us know you want to discuss financing during the quote. We'll work through the numbers with you on-site. You'll know exactly what your monthly payment is before you sign off on any work.</p>
        <p>You can also <a href="/contact/">send us a message</a> with the details and we'll call back to walk you through options.</p>
      </article>
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container" style="text-align:center;max-width:680px">
      <h2>Need to schedule and finance a job?</h2>
      <p class="lead" style="margin:14px auto 24px">Call us. We'll walk through the work and the payment plan in one conversation.</p>
      <a href="tel:+18644468911" class="btn btn-green btn-lg speakable-phone">📞 (864) 446-8911</a>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


def render_legal(slug: str, title_str: str, body_html: str):
    path = f"/{slug}/"
    description = f"{title_str} for Plumbing Paramedic 911, an Abbeville, SC plumbing company."
    breadcrumb_items = [("Home","/"),(title_str, path)]
    extra = [
        {"@type":"WebPage","@id":BASE_URL+path+"#webpage","url":BASE_URL+path,"name":title_str,"isPartOf":{"@id":BASE_URL+"/#website"},"inLanguage":"en-US"},
        breadcrumb_ld(breadcrumb_items),
    ]
    h = head(f"{title_str} | Plumbing Paramedic 911", description, path, extra_jsonld=extra, body_page=slug)
    n = nav()
    body = f"""\
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{breadcrumb_html(breadcrumb_items)}</nav>
      <h1>{title_str}</h1>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px">
      <article class="prose">
        {body_html}
      </article>
    </div>
  </section>
</main>
"""
    return h + n + body + FOOTER_HTML + "</body>\n</html>\n"


# ─── Main entry ────────────────────────────────────────────────────────────
def write(path_rel: str, html: str):
    target = os.path.join(ROOT, path_rel)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"wrote {path_rel}")


def main():
    # Services (10 — the 11th, emergency-plumbing, is hand-authored)
    for slug, s in SERVICES.items():
        write(f"services/{slug}/index.html", render_service_page(slug, s))
    # Cities
    for slug, c in CITIES.items():
        write(f"service-areas/{slug}/index.html", render_city_page(slug, c))
    write("service-areas/mccormick-sc/well-pump-repair/index.html", render_mccormick_well_pump_page())
    # Hubs
    write("services/index.html", render_services_hub())
    write("service-areas/index.html", render_areas_hub())
    # Utilities
    write("about/index.html", render_about())
    write("contact/index.html", render_contact())
    write("pricing/index.html", render_pricing())
    write("membership/index.html", render_membership())
    write("specials/whole-home-repipe/index.html", render_repipe_page())
    write("specials/winterization/index.html", render_winterization_promotion())
    write("faq/index.html", render_faq())
    write("reviews/index.html", render_reviews())
    write("financing/index.html", render_financing())
    # Legal
    privacy_body = """\
<p><em>Last updated: December 2026</em></p>
<p>Plumbing Paramedic 911, LLC ("we," "us," or "our") respects your privacy. This Privacy Policy explains how we collect, use, and protect information when you visit plumbingparamedic911.com or use our plumbing services.</p>
<h3>Information we collect</h3>
<ul>
  <li><strong>Contact details</strong> you provide through forms or by phone — name, phone number, email, address, and service description</li>
  <li><strong>Service records</strong> — what work we performed, parts used, dates, and warranty information</li>
  <li><strong>Payment information</strong> — for jobs paid by card or financed, processed by our payment processor</li>
  <li><strong>Site analytics</strong> — through Google Analytics 4: pages viewed, time on site, browser type, approximate location. No personally identifying information is collected in this stream.</li>
  <li><strong>First-party analytics</strong> — PP911 Insights, our own analytics, records pages viewed, clicks on call and contact actions, recommended-equipment links, pricing-calculator use, and campaign parameters such as a utm source. It stores an anonymous visitor id in local storage on this site. It does not use a cookie, and it does not record your name, phone number, email, or street address. If your browser sends Do Not Track or Global Privacy Control, this recording does not run. A city name is saved only when our host already supplies one. We do not look up a precise location.</li>
  <li><strong>Cookies</strong> — Google Analytics and Microsoft Clarity are optional and load only when you allow analytics using the Privacy choices controls. Analytics cookies may then be set. Declining optional analytics does not affect service requests or booking. PP911 Insights does not use cookies and respects Do Not Track and Global Privacy Control. Advertising consent remains disabled.</li>
</ul>
<h3>How we use information</h3>
<ul>
  <li>To dispatch plumbers, complete service, and bill correctly</li>
  <li>To follow up on warranty claims or scheduled service</li>
  <li>To respond to questions you send through forms or email</li>
  <li>To improve the website (anonymous analytics only)</li>
</ul>
<h3>How we don't use information</h3>
<ul>
  <li>We do not sell your information to anyone, for any reason</li>
  <li>We do not share your information with advertisers</li>
  <li>We do not send you marketing emails unless you explicitly request them</li>
</ul>
<h3>Third parties</h3>
<p>If you allow optional analytics, Google Analytics 4 measures site usage, and Microsoft Clarity measures interactions such as clicks, scrolling and session playback. These tools are governed by their respective privacy policies. You can change your choice at any time with Privacy choices in the footer. PP911 Insights is separate: those events stay in our own database and are not sold. Our payment processor handles card transactions under its own privacy policy.</p>
<h3>Your rights</h3>
<p>You may request a copy of any personal information we hold about you, request correction, or request deletion, by emailing <a href="mailto:plumbingparamedic911@gmail.com">plumbingparamedic911@gmail.com</a> or calling (864) 446-8911.</p>
<h3>Contact</h3>
<p>Plumbing Paramedic 911, LLC<br>13 Callaway Dr<br>Abbeville, SC 29620<br>(864) 446-8911<br>plumbingparamedic911@gmail.com</p>
"""
    terms_body = """\
<p><em>Last updated: May 2026</em></p>
<h3>Service terms</h3>
<p>By scheduling service with Plumbing Paramedic 911, LLC, you agree to the following:</p>
<ul>
  <li><strong>Quotes</strong> are provided in writing before any work begins. The quoted price is the final price unless we discover hidden conditions, in which case we will stop, explain, and re-quote before continuing.</li>
  <li><strong>Payment</strong> is due on completion of work for cash, check, and card transactions. Financed jobs are governed by the financing agreement signed at the time of service.</li>
  <li><strong>Warranty</strong>: equipment carries the manufacturer's warranty. Labor and workmanship on anything we install carries a 2-year warranty from the date of service, except drain stoppage (clog) calls. It does not cover damage caused by misuse, unrelated future failures, or work performed by others on the same system after our visit.</li>
  <li><strong>Access</strong>: you authorize Plumbing Paramedic 911 staff to access the work area at the time of the appointment.</li>
  <li><strong>Permits</strong>: where municipal permits are required, we pull the permit at our standard rate; the permit fee is your responsibility.</li>
</ul>
<h3>Limitation of liability</h3>
<p>Plumbing Paramedic 911, LLC's liability is limited to the amount paid for the work in question. We are not liable for incidental or consequential damages.</p>
<h3>Website terms</h3>
<p>Content on this website is provided for general information. Prices shown are estimates; final quotes are provided on-site.</p>
<h3>Governing law</h3>
<p>These terms are governed by the laws of the State of South Carolina. Any disputes will be resolved in the courts of Abbeville County, SC.</p>
<h3>Contact</h3>
<p>Plumbing Paramedic 911, LLC<br>13 Callaway Dr<br>Abbeville, SC 29620<br>(864) 446-8911<br>plumbingparamedic911@gmail.com</p>
"""
    write("privacy/index.html", render_legal("privacy","Privacy Policy", privacy_body))
    write("terms/index.html", render_legal("terms","Terms of Service", terms_body))


if __name__ == "__main__":
    main()
