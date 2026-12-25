#!/usr/bin/env python3
"""Production release builder for Plumbing Paramedic 911.

Loads the existing generator, applies production SEO/AEO overrides, regenerates
all generator-owned pages, builds high-intent local service pages, applies the
current pricing policy, strengthens static internal linking, restores selected
legacy authority assets into the canonical source tree, and validates critical
search requirements before deployment.

Run:
    python3 tools/release_build.py
"""
from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BUILD_FILE = ROOT / "tools" / "build.py"
MONEY_FILE = ROOT / "tools" / "local_money_pages.py"
PRICING_POLICY_FILE = ROOT / "tools" / "current_pricing_overrides.py"
SUPER_SITE_FILE = ROOT / "tools" / "super_site_content.py"
LOCAL_AI_CLEANUP_FILE = ROOT / "tools" / "local_ai_visibility_cleanup.py"
BASE_URL = "https://plumbingparamedic911.com"

TITLE_OVERRIDES = {
    ("CITIES", "abbeville-sc"): "Plumber Abbeville SC | Plumbing Paramedic 911",
    ("CITIES", "greenwood-sc"): "Plumber Greenwood SC | Plumbing Paramedic 911",
    ("CITIES", "anderson-sc"): "Plumber Anderson SC | Plumbing Paramedic 911",
    ("SERVICES", "well-pump-repair"): "Well Pump Repair Abbeville SC | Plumbing Paramedic 911",
    ("SERVICES", "plumbing-fixture-installation-repair"): "Fixture Repair Abbeville SC | Plumbing Paramedic 911",
    ("SERVICES", "backflow-prevention-testing"): "Backflow Testing Upstate SC | Plumbing Paramedic 911",
    ("SERVICES", "sewer-line-repair"): "Sewer Line Repair Upstate SC | Plumbing Paramedic 911",
    ("CITIES", "mccormick-sc"): "McCormick SC Plumber & Well Pumps | Plumbing Paramedic 911",
    ("CITIES", "calhoun-falls-sc"): "Calhoun Falls SC Plumber | Plumbing Paramedic 911",
}
DESCRIPTION_OVERRIDES = {
    ("CITIES", "abbeville-sc"): "Need an Abbeville SC plumber? Local drain cleaning, sewer repairs, water heaters, leak detection and well pumps. 24/7 emergency dispatch. Call (864) 446-8911.",
    ("CITIES", "greenwood-sc"): "Plumber serving Greenwood SC for drain cleaning, water heaters, well pumps, leak detection and emergency repairs. Upfront pricing. Call (864) 446-8911.",
    ("CITIES", "anderson-sc"): "Anderson SC plumbing service for drain cleaning, water heaters, leak repair, sewer backups and well pumps. Upfront pricing and 24/7 dispatch. (864) 446-8911.",
    ("SERVICES", "well-pump-repair"): "Same-day well pump repair, pressure tanks and no-water service in Abbeville, McCormick and Upstate SC. Upfront pricing. Call (864) 446-8911.",
    ("SERVICES", "plumbing-fixture-installation-repair"): "Faucet, toilet, sink, disposal and fixture repair or installation in Abbeville and Upstate SC. Upfront flat-rate pricing. Call (864) 446-8911.",
    ("SERVICES", "backflow-prevention-testing"): "Certified backflow testing, repair and installation for irrigation, fire and commercial systems across Upstate SC. Call (864) 446-8911.",
    ("SERVICES", "sewer-line-repair"): "Sewer line diagnosis, camera inspection, repair and replacement planning across Abbeville, Greenwood and Upstate SC. Call (864) 446-8911.",
    ("CITIES", "mccormick-sc"): "24/7 plumber in McCormick SC for well pumps, lake homes, water heaters, drains and leaks. Upfront pricing. Call (864) 446-8911.",
    ("CITIES", "calhoun-falls-sc"): "24/7 plumber in Calhoun Falls SC for well pumps, lake homes, water heaters, drains and leaks. Upfront pricing. Call (864) 446-8911.",
}
CRITICAL_TITLE_PATHS = {
    "service-areas/abbeville-sc/index.html", "service-areas/greenwood-sc/index.html",
    "service-areas/anderson-sc/index.html", "services/well-pump-repair/index.html", "services/plumbing-fixture-installation-repair/index.html",
    "services/backflow-prevention-testing/index.html", "service-areas/mccormick-sc/index.html",
    "service-areas/calhoun-falls-sc/index.html", "well-pump-repair-mccormick-sc/index.html",
    "well-pump-repair-iva-lake-secession-sc/index.html", "drain-cleaning-greenwood-sc/index.html",
    "water-heater-repair-abbeville-sc/index.html", "water-heater-repair-greenwood-sc/index.html", "water-heater-repair-anderson-sc/index.html",
    "emergency-plumber-abbeville-sc/index.html", "drain-cleaning-abbeville-sc/index.html",
    "emergency-plumber-anderson-sc/index.html", "drain-cleaning-anderson-sc/index.html",
    "plumbing-prices-abbeville-sc/index.html", "plumbing-prices-greenwood-sc/index.html", "plumbing-prices-anderson-sc/index.html",
    "specials/winterization/index.html",
    "sewer-line-repair-abbeville-sc/index.html", "emergency-plumber-greenwood-sc/index.html",
}
LAKE_AREA_LINKS = ('<a href="/service-areas/iva-lake-secession-sc/">📍 Iva &amp; Lake Secession, SC</a>' '<a href="/service-areas/savannah-lakes-village-sc/">📍 Savannah Lakes Village, SC</a>')
LAKE_AREA_MOBILE_LINKS = ('  <a href="/service-areas/iva-lake-secession-sc/">📍 Iva &amp; Lake Secession, SC</a>\n' '  <a href="/service-areas/savannah-lakes-village-sc/">📍 Savannah Lakes Village, SC</a>\n')
LAKE_AREA_FOOTER_LINKS = ('<li><a href="/service-areas/iva-lake-secession-sc/">Iva &amp; Lake Secession, SC</a></li>' '<li><a href="/service-areas/savannah-lakes-village-sc/">Savannah Lakes Village, SC</a></li>')
AREA_CARDS = '''\
<a class="nav-card" href="/service-areas/iva-lake-secession-sc/"><h3>💧 Iva &amp; Lake Secession, SC</h3><p>Well pumps, lake homes and rural plumbing.</p><span class="arrow">Iva &amp; Lake Secession plumber →</span></a>
<a class="nav-card" href="/service-areas/savannah-lakes-village-sc/"><h3>🏡 Savannah Lakes Village, SC</h3><p>Water heaters, leaks and second-home plumbing.</p><span class="arrow">Savannah Lakes Village plumber →</span></a>
'''
WELL_PUMP_MARKET_BLOCK = '''\
<section id="lake-area-well-pump-focus" class="section" style="padding-top:34px;padding-bottom:34px"><div class="container"><div style="background:var(--blue-xlt);border:1.5px solid #90CAF9;border-radius:var(--r2);padding:26px"><span class="label">Priority Well-Pump Markets</span><h2 style="font-size:1.45rem;margin:6px 0 10px">Lake Secession, Iva &amp; rural McCormick County</h2><p style="color:var(--ink2);margin-bottom:16px">Extra focus on lake and rural properties where a failed well pump or pressure system can shut the entire home down.</p><div style="display:flex;gap:10px;flex-wrap:wrap"><a class="btn btn-blue btn-sm" href="/service-areas/iva-lake-secession-sc/">Iva &amp; Lake Secession →</a><a class="btn btn-blue btn-sm" href="/service-areas/mccormick-sc/">McCormick →</a></div></div></div></section>
'''
SUPER_SERVICE_SECTION = '''\
<section id="complete-service-directory" class="section bg-alt">
  <div class="container">
    <div style="text-align:center;margin-bottom:28px"><span class="label">Complete Service Directory</span><h2>More Plumbing Paramedic 911 Services</h2><p>Restored from the former production site and normalized to the current pricing, schema and design system.</p></div>
    <div class="grid-4">
      <a class="nav-card" href="/services/sewer-line-repair/"><h3>🛠️ Sewer Line Repair</h3><p>Camera-first diagnosis, repair and replacement planning.</p><span class="arrow">Sewer service →</span></a>
      <a class="nav-card" href="/services/pipe-repair-repiping/"><h3>🔩 Pipe Repair &amp; Repiping</h3><p>Spot repairs through whole-home repiping.</p><span class="arrow">Pipe service →</span></a>
      <a class="nav-card" href="/services/toilet-repair-installation/"><h3>🚽 Toilet Repair</h3><p>Running, leaking, rocking and replacement.</p><span class="arrow">Toilet service →</span></a>
      <a class="nav-card" href="/services/gas-line-services/"><h3>🔥 Gas Line Services</h3><p>Leak repair, testing, caps and appliance piping.</p><span class="arrow">Gas piping →</span></a>
      <a class="nav-card" href="/services/hydro-jetting/"><h3>💦 Hydro Jetting</h3><p>High-pressure cleaning for suitable drain and sewer lines.</p><span class="arrow">Hydro jetting →</span></a>
      <a class="nav-card" href="/services/sump-pump-services/"><h3>🪣 Sump Pumps</h3><p>Pumps, switches, check valves and backup options.</p><span class="arrow">Sump pump service →</span></a>
      <a class="nav-card" href="/services/garbage-disposal-repair/"><h3>⚙️ Garbage Disposals</h3><p>Jams, leaks, failures and replacement.</p><span class="arrow">Disposal service →</span></a>
      <a class="nav-card" href="/guides/"><h3>📚 Homeowner Guides</h3><p>Emergency, well, water-heater and drain references.</p><span class="arrow">View guides →</span></a>
    </div>
  </div>
</section>
'''


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None: raise RuntimeError(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module

def load_build_module(): return load_module(BUILD_FILE, "pp911_build")
def load_money_module(): return load_module(MONEY_FILE, "pp911_money_pages")
def load_pricing_policy_module(): return load_module(PRICING_POLICY_FILE, "pp911_pricing_policy")
def load_super_site_module(): return load_module(SUPER_SITE_FILE, "pp911_super_site")


def apply_overrides(build) -> None:
    for (group_name, slug), title in TITLE_OVERRIDES.items():
        group = getattr(build, group_name)
        if slug not in group: raise KeyError(f"Missing {group_name}[{slug!r}]")
        group[slug]["title"] = title; group[slug]["description"] = DESCRIPTION_OVERRIDES[(group_name, slug)]
    desktop_needle = '<a href="/service-areas/due-west-sc/">📍 Due West, SC</a></div></li>'
    if desktop_needle in build.NAV_HTML and "/service-areas/iva-lake-secession-sc/" not in build.NAV_HTML:
        build.NAV_HTML = build.NAV_HTML.replace(desktop_needle, '<a href="/service-areas/due-west-sc/">📍 Due West, SC</a>' + LAKE_AREA_LINKS + '</div></li>')
    mobile_needle = '  <a href="/service-areas/due-west-sc/">📍 Due West, SC</a>\n'
    if mobile_needle in build.NAV_HTML and "Iva &amp; Lake Secession" not in build.NAV_HTML: build.NAV_HTML = build.NAV_HTML.replace(mobile_needle, mobile_needle + LAKE_AREA_MOBILE_LINKS)
    footer_needle = '<li><a href="/service-areas/due-west-sc/">Due West, SC</a></li></ul></div>'
    if footer_needle in build.FOOTER_HTML and "Iva &amp; Lake Secession" not in build.FOOTER_HTML: build.FOOTER_HTML = build.FOOTER_HTML.replace(footer_needle, '<li><a href="/service-areas/due-west-sc/">Due West, SC</a></li>' + LAKE_AREA_FOOTER_LINKS + '</ul></div>')


def strengthen_internal_links() -> None:
    area_file = ROOT / "service-areas" / "index.html"; text = area_file.read_text(encoding="utf-8")
    if '/service-areas/iva-lake-secession-sc/' not in text:
        text, count = re.subn(r'(<div class="grid-4">)', r'\1\n' + AREA_CARDS, text, count=1)
        if count != 1: raise RuntimeError("Could not locate service-area grid")
        area_file.write_text(text, encoding="utf-8")
    well_file = ROOT / "services" / "well-pump-repair" / "index.html"; text = well_file.read_text(encoding="utf-8")
    if 'id="lake-area-well-pump-focus"' not in text:
        text, count = re.subn(r'(<section class="service-hero".*?</section>)', r'\1\n' + WELL_PUMP_MARKET_BLOCK, text, count=1, flags=re.S)
        if count != 1: raise RuntimeError("Could not locate well-pump service hero")
        well_file.write_text(text, encoding="utf-8")


# The homepage linked four of the thirteen local pages and none of the rest, so
# nine pages got nothing from the strongest page on the site. Generating the
# block from MONEY_PAGES means adding a page links it automatically.
HOMEPAGE_DIRECTORY_START = "<!-- money-page-directory:start generated by tools/release_build.py from MONEY_PAGES -->"
HOMEPAGE_DIRECTORY_END = "<!-- money-page-directory:end -->"

# Shorter labels than service_type, for a dense list.
_DIRECTORY_LABELS = {
    "plumbing-prices": "Published prices",
    "water-quality": "Water quality",
    "water-heater-repair": "Water heaters",
    "emergency-plumber": "24/7 emergency",
    "drain-cleaning": "Drain cleaning",
    "well-pump-repair": "Well pumps",
    "sewer-line-repair": "Sewer lines",
}


def _directory_label(slug: str, page: dict) -> str:
    for prefix, label in _DIRECTORY_LABELS.items():
        if slug.startswith(prefix):
            return label
    return page["service_type"]


def inject_homepage_local_directory(money) -> None:
    file = ROOT / "index.html"
    text = file.read_text(encoding="utf-8")
    if HOMEPAGE_DIRECTORY_START not in text or HOMEPAGE_DIRECTORY_END not in text:
        raise RuntimeError(
            "index.html is missing the money-page-directory markers; the homepage "
            "would silently link none of the local pages"
        )
    by_city: dict[str, list[tuple[str, str]]] = {}
    for slug, page in money.MONEY_PAGES.items():
        by_city.setdefault(page["city"], []).append((slug, _directory_label(slug, page)))
    blocks = []
    for city, entries in sorted(by_city.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        links = "".join(
            f'<li><a href="/{slug}/">{label}</a></li>'
            for slug, label in sorted(entries, key=lambda e: e[1])
        )
        blocks.append(
            f'<div class="card"><h3 style="margin:0 0 10px;font-size:1.12rem">\U0001f4cd {html.escape(city)}</h3>'
            f'<ul class="link-list">{links}</ul></div>'
        )
    grid = '<div class="grid-3" style="gap:18px">' + "".join(blocks) + "</div>"
    # Replace between the markers and keep them, so every build regenerates the
    # block rather than consuming the marker on the first run.
    head_, _, rest = text.partition(HOMEPAGE_DIRECTORY_START)
    _, _, tail = rest.partition(HOMEPAGE_DIRECTORY_END)
    file.write_text(
        head_ + HOMEPAGE_DIRECTORY_START + "\n" + grid + "\n" + HOMEPAGE_DIRECTORY_END + tail,
        encoding="utf-8",
    )


def expand_super_service_hub() -> None:
    file = ROOT / "services" / "index.html"; text = file.read_text(encoding="utf-8")
    if 'id="complete-service-directory"' not in text:
        needle = '<section class="section bg-alt">'
        if needle not in text: raise RuntimeError("Could not locate services-hub secondary section")
        text = text.replace(needle, SUPER_SERVICE_SECTION + '\n' + needle, 1)
        file.write_text(text, encoding="utf-8")


def ensure_sitemap() -> None:
    sitemap = ROOT / "sitemap.xml"; text = sitemap.read_text(encoding="utf-8")
    urls = {
        "https://plumbingparamedic911.com/service-areas/iva-lake-secession-sc/": "2026-11-13",
        "https://plumbingparamedic911.com/service-areas/savannah-lakes-village-sc/": "2026-12-02",
        "https://plumbingparamedic911.com/specials/whole-home-repipe/": "2026-11-13",
        "https://plumbingparamedic911.com/specials/winterization/": "2026-11-12",
        "https://plumbingparamedic911.com/no-water-from-well/": "2026-11-25",
        "https://plumbingparamedic911.com/shop/": "2026-12-11",
    }
    for url, lastmod in urls.items():
        if url not in text: text = text.replace("</urlset>", f"  <url><loc>{url}</loc><lastmod>{lastmod}</lastmod></url>\n</urlset>")
    sitemap.write_text(text, encoding="utf-8")


def url_to_file(url: str) -> Path:
    path = urlparse(url).path; return ROOT / "index.html" if path == "/" else ROOT / path.lstrip("/") / "index.html"

def normalize_internal_href(href: str) -> str | None:
    href = href.strip()
    if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")): return None
    parsed = urlparse(href)
    if parsed.scheme and parsed.netloc not in {"plumbingparamedic911.com", "www.plumbingparamedic911.com"}: return None
    path = parsed.path or "/"
    if re.search(r"\.[A-Za-z0-9]{1,5}$", path): return None
    if not path.startswith("/"): path = "/" + path
    if path != "/" and not path.endswith("/"): path += "/"
    return path


def validate_release() -> None:
    errors: list[str] = []; html_files = sorted(ROOT.rglob("*.html")); title_to_files: dict[str, list[str]] = {}; desc_to_files: dict[str, list[str]] = {}; incoming: dict[str, int] = {}
    for file in html_files:
        rel = file.relative_to(ROOT).as_posix(); text = file.read_text(encoding="utf-8")
        title_match = re.search(r"<title>(.*?)</title>", text, re.S | re.I)
        if not title_match: errors.append(f"{rel}: missing <title>")
        else:
            title = html.unescape(re.sub(r"\s+", " ", title_match.group(1))).strip(); title_to_files.setdefault(title, []).append(rel)
            if rel in CRITICAL_TITLE_PATHS and len(title) > 62: errors.append(f"{rel}: critical title is too long ({len(title)} chars): {title}")
        desc_match = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', text, re.I)
        if not desc_match: errors.append(f"{rel}: missing meta description")
        else:
            desc = html.unescape(desc_match.group(1)).strip()
            if desc: desc_to_files.setdefault(desc, []).append(rel)
        if not re.search(r'<link\s+rel="canonical"\s+href="https://plumbingparamedic911\.com/', text, re.I): errors.append(f"{rel}: missing/non-canonical canonical URL")
        if "<h1" not in text.lower(): errors.append(f"{rel}: missing H1")
        if not rel.startswith("ops/") and "</body>" in text and "/js/insights.js" not in text:
            errors.append(f"{rel}: missing PP911 Insights tracker")
        if "schript" in text.lower(): errors.append(f"{rel}: contains broken 'schript' tag typo")
        for block in re.findall(r'<script\s+type="application/ld\+json"[^>]*>(.*?)</script>', text, re.S | re.I):
            try: json.loads(block)
            except json.JSONDecodeError as exc: errors.append(f"{rel}: invalid JSON-LD ({exc})")
        for href in re.findall(r'href=["\']([^"\']+)["\']', text, re.I):
            normalized = normalize_internal_href(href)
            if normalized: incoming[normalized] = incoming.get(normalized, 0) + 1
    for title, files in title_to_files.items():
        if len(files) > 1: errors.append(f"duplicate title {title!r}: {', '.join(files)}")
    for desc, files in desc_to_files.items():
        if len(files) > 1: errors.append(f"duplicate meta description: {', '.join(files)}")
    sitemap_text = (ROOT / "sitemap.xml").read_text(encoding="utf-8"); sitemap_urls = re.findall(r"<loc>(https://plumbingparamedic911\.com[^<]+)</loc>", sitemap_text)
    for url in sitemap_urls:
        target = url_to_file(url)
        if not target.exists(): errors.append(f"sitemap URL has no deployable file: {url}")
        path = urlparse(url).path
        if path != "/" and incoming.get(path, 0) == 0: errors.append(f"orphaned sitemap page (no static internal link): {url}")
    pricing = (ROOT / "pricing" / "index.html").read_text(encoding="utf-8")
    if 'id="current-service-call-pricing"' not in pricing: errors.append("pricing/index.html: missing current service-call disclosure")
    if "service call fee is waived" in pricing.lower(): errors.append("pricing/index.html: stale waived-service-call wording remains")
    if "$150 after-hours surcharge" in pricing: errors.append("pricing/index.html: stale after-hours surcharge wording remains")
    if "−$50" in pricing or "selectOption(this,'discount','military',-50)" in pricing: errors.append("pricing/index.html: stale fixed-$50 discount calculator remains")
    faq = (ROOT / "faq" / "index.html").read_text(encoding="utf-8")
    if "We offer $50 off" in faq: errors.append("faq/index.html: stale fixed-$50 discount wording remains")
    if "gives free up-front estimates" in faq: errors.append("faq/index.html: stale free-estimate wording remains")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    if "## High-Intent Local Service Pages" not in llms: errors.append("llms.txt: local money-page index missing")
    if "## Preserved Super Site Assets" not in llms: errors.append("llms.txt: preserved super-site asset index missing")
    if errors:
        print("SEO/AEO RELEASE VALIDATION FAILED", file=sys.stderr)
        for error in errors: print(f" - {error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"SEO/AEO release validation passed: {len(html_files)} HTML pages, {len(sitemap_urls)} sitemap URLs.")


# The two lake-area city pages are hand-authored and have no generator in
# build.py, so render_city_page() never reaches them. They still reference
# #localbusiness and #website without defining either, exactly as the
# generated city pages did. This injects the same nodes from the same source
# (build.business_ld(), itself read out of index.html) rather than letting a
# second copy of the NAP be typed into these two files by hand.
HAND_AUTHORED_CITY_PAGES = (
    "service-areas/iva-lake-secession-sc/index.html",
    "service-areas/savannah-lakes-village-sc/index.html",
)


def ensure_hand_authored_business_schema(build) -> None:
    for rel in HAND_AUTHORED_CITY_PAGES:
        file = ROOT / rel
        text = file.read_text(encoding="utf-8")
        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', text, re.S
        )
        if len(blocks) != 1:
            raise RuntimeError(f"{rel}: expected exactly one JSON-LD block, found {len(blocks)}")
        data = json.loads(blocks[0])
        graph = data.get("@graph")
        if graph is None:
            raise RuntimeError(f"{rel}: JSON-LD block has no @graph to extend")
        have = {node.get("@id") for node in graph}
        additions = [node for node in build.business_ld() if node.get("@id") not in have]
        if not additions:
            continue
        data["@graph"] = graph + additions
        # Re-emit in the file's own compact style, so the diff is the one line
        # that actually changed rather than a reformat of the whole block.
        rendered = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
        text = text.replace(blocks[0], "\n" + rendered + "\n", 1)
        file.write_text(text, encoding="utf-8")


INSIGHTS_SNIPPET = '<script src="/js/insights.js?v=20261211-shop1" defer></script>\n'

def inject_insights_tracker() -> None:
    """Public pages load the first-party tracker. /ops/ does not: it is the staff app."""
    for file in ROOT.rglob("*.html"):
        rel = file.relative_to(ROOT).as_posix()
        if rel.startswith("ops/"):
            continue
        text = file.read_text(encoding="utf-8")
        if "/js/insights.js" in text or "</body>" not in text:
            continue
        file.write_text(text.replace("</body>", INSIGHTS_SNIPPET + "</body>", 1), encoding="utf-8")


def publish_water_guide(build) -> None:
    path = "/guides/salt-free-water-conditioners/"
    service = "/services/water-filtration-softener-systems/"
    title = "Do Salt-Free Water Softeners Work? | Plumbing Paramedic 911"
    description = "Compare salt-free TAC conditioners and salt-based softeners. Learn why spots can remain, what to test on well water and how to choose for your home."
    crumbs = [("Home", "/"), ("Water treatment", service), ("Salt-free conditioners", path)]
    head = build.head(title, description, path, extra_jsonld=[build.breadcrumb_ld(crumbs)],
                      og_type="article", body_page="salt-free-conditioners")
    body = f"""<main>
<section class="page-header"><div class="container">
<nav class="breadcrumb" aria-label="Breadcrumb">{build.breadcrumb_html(crumbs)}</nav>
<h1 class="speakable-headline">Do salt-free water softeners work?</h1>
<p class="speakable-summary">If you want less hard scale inside your water heater, a salt-free conditioner can help. If you want softer water for washing clothes or getting soap to lather, a traditional softener is a better fit.</p>
</div></section>
<article class="section"><div class="container" style="max-width:780px;line-height:1.75">
<h2>Why do I still see white spots?</h2>
<p>Picture a drop of water drying on a black faucet. The water evaporates and leaves minerals behind. That can still happen after salt-free treatment. A spot on the faucet alone won’t tell you how much scale is building up inside your heater.</p>
<h2 style="margin-top:1.5em">What happens inside the tank?</h2>
<p>Many products sold as “salt-free softeners” use template-assisted crystallization (TAC). Water flows over specially designed beads. The bead surfaces give hardness minerals a place to form tiny crystals. Those crystals break free and travel with the water, making the minerals less likely to stick to hot surfaces as hard scale.</p>
<p>The minerals stay in the water, so a hardness test can still read high. If your heater already has a thick layer of scale, have it checked separately.</p>
<div class="grid-2" style="margin:2em 0;align-items:start">
<section class="card"><h2>For scale control</h2><p>Consider TAC if you want to protect plumbing without hauling bags of salt. The TAC stage needs no brine rinse. Budget for replacement media and any prefilters on the manufacturer’s schedule.</p></section>
<section class="card"><h2>For softer water</h2><p>An ion-exchange softener trades calcium and magnesium for sodium or potassium. Hardness drops and soap generally lathers more easily. You’ll need to refill the salt tank and provide a drain for regeneration.</p></section>
</div>
<h2>What should I check before buying?</h2>
<p><strong>On a private well?</strong> If you see orange streaks in the toilet along with white crust on the showerhead, check for more than hardness. Test for iron, manganese and pH. Iron and manganese can foul TAC media and may need separate treatment.</p>
<p><strong>On city water?</strong> Ask your utility for the hardness level or test at the tap. If chlorine taste is your main concern, ask about carbon filtration. A scale conditioner won’t address that complaint.</p>
<p><strong>Have a tankless heater?</strong> Check the manufacturer’s water quality limits and maintenance instructions. A conditioner won’t necessarily meet a specified hardness limit. Size equipment for the water you use when multiple fixtures run together.</p>
<section class="card" style="margin-top:2em"><h2>What we recommend for city water</h2>
<p>If scale is your main concern and you want to skip the salt tank, our pick is the Kind E-2000. Check your water quality and peak flow against the model’s limits before ordering.</p>
<a class="btn btn-green" href="/shop/#kind-e2000">See where to buy the Kind E-2000</a></section>
<section class="card" style="margin-top:2em"><h2>Tell us what you’re seeing</h2>
<p>Call Plumbing Paramedic 911 in Abbeville, SC. Tell us whether you’re on a well or city water, where the buildup shows up and what you’ve tried. Have a water test handy? We can talk through the numbers with you.</p>
<a class="btn btn-green" href="tel:+18644468911">Call (864) 446-8911</a>
<p><a href="{service}">Explore water filtration and softener installation</a></p></section>
</div></article></main>"""
    target = ROOT / path.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(head + build.nav() + body + build.FOOTER_HTML + "</body></html>", encoding="utf-8")
    for source in (service, "/guides/"):
        page = ROOT / source.strip("/") / "index.html"
        text = page.read_text(encoding="utf-8")
        if path not in text:
            link = f'<aside class="container card" style="margin-bottom:2em"><strong>Free homeowner guide</strong><p><a href="{path}">Do salt-free water softeners work? Compare scale control and softening.</a></p></aside>'
            page.write_text(text.replace("</main>", link + "</main>", 1), encoding="utf-8")
    sitemap = ROOT / "sitemap.xml"
    xml = sitemap.read_text(encoding="utf-8")
    url = "https://plumbingparamedic911.com" + path
    if url not in xml:
        sitemap.write_text(xml.replace("</urlset>", f"  <url><loc>{url}</loc></url>\\n</urlset>"), encoding="utf-8")


def main() -> None:
    build = load_build_module(); money = load_money_module(); pricing_policy = load_pricing_policy_module(); super_site = load_super_site_module()
    super_site.apply(build, money)
    apply_overrides(build)
    build.main()
    expand_super_service_hub()
    strengthen_internal_links()
    ensure_hand_authored_business_schema(build)
    money.generate(build)
    inject_homepage_local_directory(money)
    super_site.generate_guides(build)
    load_module(ROOT / "tools" / "customer_paths.py", "pp911_customer_paths").generate(build)
    load_module(ROOT / "tools" / "shop_page.py", "pp911_shop").publish(build)
    publish_water_guide(build)
    pricing_policy.apply()
    load_module(LOCAL_AI_CLEANUP_FILE, "pp911_local_ai_cleanup").apply()
    load_module(ROOT / "tools" / "address_privacy_pricebook.py", "pp911_privacy_pricebook").apply()
    ensure_sitemap()
    super_site.ensure_metadata()
    super_site.validate_migration()
    inject_insights_tracker()
    load_module(ROOT / "tools" / "analytics_consent.py", "pp911_analytics_consent").apply(ROOT)
    validate_release()


if __name__ == "__main__": main()
