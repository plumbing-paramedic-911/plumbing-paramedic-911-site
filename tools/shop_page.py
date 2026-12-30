#!/usr/bin/env python3
"""Render /shop/ from shop/catalog.json and keep the Shop link in site chrome.

Adding a product: edit shop/catalog.json, then run `python3 tools/shop_page.py`
(or the normal `python3 tools/release_build.py`, which calls this module).
Do not put prices in the catalog. Use a verified /dp/ URL only for a confirmed
ASIN; otherwise use an Amazon search URL that includes the affiliate tag.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "shop" / "catalog.json"
PAGE_PATH = ROOT / "shop" / "index.html"
BASE_URL = "https://plumbingparamedic911.com"
AFFILIATE_TAG = "plumbparamedi-20"
DISCLOSURE = "As an Amazon Associate, Plumbing Paramedic 911 earns from qualifying purchases."
VERIFIED_PRODUCT_URLS = {
    "https://www.amazon.com/dp/B0987FCQQW?tag=plumbparamedi-20",
    "https://www.amazon.com/dp/B07P1XFYJP?tag=plumbparamedi-20",
}
VISUALS = {"system", "filter", "combo", "mineral"}
SHOP_SCRIPT = '<script src="/js/shop.js?v=20261211-shop1" defer></script>'
APP_SCRIPT = '<script src="/js/app.js?v=20261211-shop1" defer></script>'

FAQS = [
    (
        "Are these products sold by Plumbing Paramedic 911?",
        "Order the E-2000 directly from Kind Water. Waterdrop checkout happens on Amazon. Plumbing Paramedic 911 recommends the equipment and can install it locally. As an Amazon Associate, Plumbing Paramedic 911 earns from qualifying purchases.",
    ),
    (
        "Can a Master Plumber install a system I buy?",
        "Yes. Call (864) 446-8911 or request installation for a home in Abbeville or the Upstate SC service area. Installation is approved before work begins and is priced separately from the equipment order.",
    ),
    (
        "Which replacement filter should I order?",
        "Match the cartridge to the Waterdrop G3 model you already have. The G3-N1CF is the 6-month cartridge and the G3-N3CB is the 12-month cartridge for compatible G3 systems. The combo pack includes two G3-N1CF cartridges and one G3-N3CB cartridge. The MNR35 adds minerals back after reverse osmosis — check fit before ordering.",
    ),
]


def load_catalog() -> dict:
    try:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"shop/catalog.json is not valid JSON: {exc}") from exc
    errors = validate_catalog(catalog)
    if errors:
        raise RuntimeError("SHOP CATALOG INVALID\n - " + "\n - ".join(errors))
    return catalog


def validate_catalog(catalog: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(catalog, dict):
        return ["catalog root must be an object"]
    if catalog.get("affiliateTag") != AFFILIATE_TAG:
        errors.append(f"affiliateTag must be {AFFILIATE_TAG}")
    if catalog.get("disclosure") != DISCLOSURE:
        errors.append("disclosure must be the exact Amazon Associates sentence")
    categories = catalog.get("categories")
    products = catalog.get("products")
    if not isinstance(categories, list) or not categories:
        errors.append("categories must be a non-empty list")
        return errors
    if not isinstance(products, list) or not products:
        errors.append("products must be a non-empty list")
        return errors
    category_ids = []
    for category in categories:
        if not isinstance(category, dict):
            errors.append("category entries must be objects")
            continue
        cid = category.get("id")
        label = category.get("label")
        if not isinstance(cid, str) or not re.fullmatch(r"[a-z0-9-]{2,40}", cid or ""):
            errors.append(f"bad category id: {cid!r}")
        elif cid in category_ids:
            errors.append(f"duplicate category id: {cid}")
        else:
            category_ids.append(cid)
        if not isinstance(label, str) or not label.strip():
            errors.append(f"category {cid!r} needs a label")
    seen = set()
    for product in products:
        if not isinstance(product, dict):
            errors.append("product entries must be objects")
            continue
        pid = str(product.get("id") or "")
        if not re.fullmatch(r"[a-z0-9-]{2,64}", pid):
            errors.append(f"bad product id: {pid!r}")
        elif pid in seen:
            errors.append(f"duplicate product id: {pid}")
        else:
            seen.add(pid)
        for key in ("name", "brand", "summary"):
            if not isinstance(product.get(key), str) or not product[key].strip():
                errors.append(f"{pid or '?'} missing {key}")
        if product.get("category") not in category_ids:
            errors.append(f"{pid} category is not in categories")
        if product.get("visual") not in VISUALS:
            errors.append(f"{pid} visual must be one of {sorted(VISUALS)}")
        highlights = product.get("highlights")
        if not isinstance(highlights, list) or not highlights or not all(isinstance(item, str) and item.strip() for item in highlights):
            errors.append(f"{pid} needs highlight strings")
        if any(key in product for key in ("price", "price_display", "asin")):
            errors.append(f"{pid} must not hardcode a price or ASIN field")
        blob = json.dumps(product)
        if re.search(r"\$\s*\d", blob):
            errors.append(f"{pid} contains a dollar price")
        errors.extend(_url_errors(pid, product.get("url")))
    return errors


def _url_errors(pid: str, url: object) -> list[str]:
    if not isinstance(url, str):
        return [f"{pid} url must be a string"]
    if not url.startswith("https://www.amazon.com/"):
        return [f"{pid} url must be an amazon.com https URL"]
    if f"tag={AFFILIATE_TAG}" not in url:
        return [f"{pid} url is missing tag={AFFILIATE_TAG}"]
    if "/dp/" in url and url not in VERIFIED_PRODUCT_URLS:
        return [f"{pid} uses an unverified Amazon /dp/ URL"]
    if url not in VERIFIED_PRODUCT_URLS and not url.startswith("https://www.amazon.com/s?"):
        return [f"{pid} must use a verified /dp/ URL or an Amazon search URL"]
    return []


def _svg(kind: str) -> str:
    common = 'viewBox="0 0 240 160" width="220" height="146" aria-hidden="true" focusable="false"'
    if kind == "system":
        return f'''<svg {common}><rect x="18" y="36" width="204" height="108" rx="14" fill="#E3F2FD" stroke="#1565C0" stroke-width="2.5"/><path d="M18 62h204" stroke="#1565C0" stroke-width="2.5"/><path d="M176 62V42a18 18 0 0 0-18-18h-14" stroke="#0D47A1" stroke-width="5" stroke-linecap="round"/><circle cx="144" cy="24" r="4" fill="#43A047"/><rect x="40" y="78" width="30" height="52" rx="9" fill="#1565C0"/><rect x="78" y="72" width="30" height="58" rx="9" fill="#0D47A1"/><rect x="116" y="84" width="30" height="46" rx="9" fill="#43A047"/><rect x="40" y="96" width="30" height="7" fill="#E3F2FD"/><rect x="78" y="92" width="30" height="7" fill="#90CAF9"/><rect x="116" y="100" width="30" height="7" fill="#E8F5E9"/></svg>'''
    if kind == "combo":
        return f'''<svg {common}><rect x="28" y="28" width="184" height="112" rx="16" fill="#E8F5E9" stroke="#2E7D32" stroke-width="2.5"/><rect x="48" y="48" width="36" height="76" rx="12" fill="#1565C0"/><rect x="102" y="40" width="36" height="84" rx="12" fill="#0D47A1"/><rect x="156" y="56" width="36" height="68" rx="12" fill="#43A047"/><rect x="48" y="70" width="36" height="8" fill="#E3F2FD"/><rect x="102" y="64" width="36" height="8" fill="#90CAF9"/><rect x="156" y="78" width="36" height="8" fill="#E8F5E9"/></svg>'''
    if kind == "mineral":
        return f'''<svg {common}><rect x="92" y="22" width="56" height="116" rx="22" fill="#1565C0"/><rect x="92" y="48" width="56" height="10" fill="#E3F2FD"/><rect x="92" y="78" width="56" height="10" fill="#43A047"/><rect x="92" y="108" width="56" height="10" fill="#E3F2FD"/><circle cx="70" cy="54" r="8" fill="#90CAF9"/><circle cx="176" cy="92" r="10" fill="#E8F5E9" stroke="#43A047" stroke-width="3"/><circle cx="64" cy="112" r="6" fill="#BBDEFB"/></svg>'''
    return f'''<svg {common}><rect x="92" y="18" width="56" height="124" rx="20" fill="#1565C0"/><rect x="92" y="46" width="56" height="10" fill="#E3F2FD"/><rect x="92" y="76" width="56" height="10" fill="#43A047"/><rect x="92" y="106" width="56" height="10" fill="#E3F2FD"/><circle cx="120" cy="18" r="8" fill="#0D47A1"/></svg>'''


def _category_labels(catalog: dict) -> dict[str, str]:
    return {item["id"]: item["label"] for item in catalog["categories"]}


def _product_card(product: dict, labels: dict[str, str]) -> str:
    pid = product["id"]
    featured = bool(product.get("featured"))
    classes = "card shop-card is-featured" if featured else "card shop-card"
    badge = product.get("badge")
    badge_html = f'<span class="chip chip-green">{html.escape(badge)}</span>' if isinstance(badge, str) and badge.strip() else ""
    highlights = "".join(f"<li>{html.escape(item)}</li>" for item in product["highlights"])
    url = html.escape(product["url"], quote=True)
    button = "btn btn-green" if featured else "btn btn-blue"
    return f'''<article class="{classes}" id="{html.escape(pid)}" data-shop-category="{html.escape(product["category"])}" data-shop-product="{html.escape(pid)}">
  <div class="shop-visual">{_svg(product["visual"])}</div>
  <div class="shop-copy">
    <span class="label">{html.escape(labels[product["category"]])}</span>
    {badge_html}
    <h3>{html.escape(product["name"])}</h3>
    <p>{html.escape(product["summary"])}</p>
    <ul class="check-list">{highlights}</ul>
    <a class="{button}" href="{url}" target="_blank" rel="sponsored noopener noreferrer" data-shop-product="{html.escape(pid)}">Check Price on Amazon</a>
    <p class="shop-amazon-note">Opens Amazon in a new tab. Price is shown there.</p>
  </div>
</article>'''


def _filters(catalog: dict) -> str:
    buttons = ['<button type="button" class="shop-filter" data-shop-filter="all" aria-pressed="true">All</button>']
    for category in catalog["categories"]:
        buttons.append(
            f'<button type="button" class="shop-filter" data-shop-filter="{html.escape(category["id"])}" aria-pressed="false">{html.escape(category["label"])}</button>'
        )
    return '<div class="shop-filters" role="toolbar" aria-label="Filter equipment">' + "".join(buttons) + "</div>"


def _json_ld(build, catalog: dict) -> list[dict]:
    labels = _category_labels(catalog)
    crumbs = [("Home", "/"), ("Shop", "/shop/")]
    products = []
    items = []
    for position, product in enumerate(catalog["products"], start=1):
        pid = product["id"]
        products.append({
            "@type": "Product",
            "@id": f"{BASE_URL}/shop/#{pid}",
            "name": product["name"],
            "description": product["summary"],
            "brand": {"@type": "Brand", "name": product["brand"]},
            "category": labels[product["category"]],
            "url": f"{BASE_URL}/shop/#{pid}",
            "offers": {
                "@type": "Offer",
                "url": product["url"],
                "seller": {"@type": "Organization", "name": "Amazon"},
                "description": "Current price is listed on Amazon.",
            },
        })
        items.append({"@type": "ListItem", "position": position, "name": product["name"], "url": f"{BASE_URL}/shop/#{pid}"})
    return [
        {
            "@type": "CollectionPage",
            "@id": f"{BASE_URL}/shop/#webpage",
            "url": f"{BASE_URL}/shop/",
            "name": "Recommended Plumbing Equipment | Plumbing Paramedic 911",
            "description": "Master Plumber-recommended Waterdrop tankless reverse osmosis systems and replacement filters, with local installation in Abbeville and Upstate SC.",
            "isPartOf": {"@id": f"{BASE_URL}/#website"},
            "about": {"@id": f"{BASE_URL}/#localbusiness"},
            "inLanguage": "en-US",
            "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".speakable-headline", ".speakable-summary", ".speakable-phone"]},
        },
        build.breadcrumb_ld(crumbs),
        {"@type": "ItemList", "name": "Plumbing Paramedic 911 recommended equipment", "itemListElement": items},
        *products,
        build.faq_ld(FAQS),
    ]


def _footer(build) -> str:
    footer = build.FOOTER_HTML
    if APP_SCRIPT not in footer:
        raise RuntimeError("shared footer is missing the app.js include")
    if SHOP_SCRIPT in footer:
        return footer
    return footer.replace(APP_SCRIPT, APP_SCRIPT + "\n" + SHOP_SCRIPT, 1)


def render(build, catalog: dict | None = None) -> str:
    catalog = catalog or load_catalog()
    labels = _category_labels(catalog)
    title = "Recommended Plumbing Equipment | Plumbing Paramedic 911"
    description = "Compare recommended whole-house scale control and Waterdrop reverse osmosis equipment. Check retailer pricing or call (864) 446-8911 for local installation."
    cards = "".join(_product_card(product, labels) for product in catalog["products"])
    faqs = "".join(
        f'<div class="faq-item"><button class="faq-q" type="button" aria-expanded="false"><span>{html.escape(question)}</span><span class="faq-arrow">+</span></button><div class="faq-a">{html.escape(answer)}</div></div>'
        for question, answer in FAQS
    )
    body = f'''<!-- Products are generated from /shop/catalog.json by tools/shop_page.py. -->
<main>
  <section class="page-header">
    <div class="container">
      <nav class="breadcrumb" aria-label="Breadcrumb">{build.breadcrumb_html([("Home", "/"), ("Shop", "/shop/")])}</nav>
      <span class="chip chip-green" style="margin-bottom:14px">Master Plumber picks</span>
      <h1 class="speakable-headline">Master Plumber-Recommended Equipment</h1>
      <p class="speakable-summary">For scale throughout the house, start with our city-water pick. For drinking water at the kitchen sink, see the Waterdrop systems below.</p>
    </div>
  </section>
  <section class="section" id="kind-e2000" aria-labelledby="city-scale">
    <div class="container"><div class="card">
      <span class="label">City water · Whole-house scale control</span>
      <h2 id="city-scale">Our pick for scale without salt — Kind E-2000</h2>
      <p>If you’re on city water and want less mineral buildup in your plumbing without filling a salt tank, this is the system we recommend. It leaves hardness minerals in the water, so spots can still appear.</p>
      <p style="margin:1em 0">Before ordering, check that your water chemistry and peak flow meet Kind’s specifications. On a private well or looking for softer laundry? Call us first.</p>
      <a class="btn btn-green" href="https://kindwater.com/collections/water-softener-system/products/whole-house-salt-free-water-softener" target="_blank" rel="noopener noreferrer">Buy the E-2000 from Kind Water</a>
      <p style="margin-top:1em"><a href="tel:+18644468911">Check fit and installation at (864) 446-8911</a></p>
      <p><a href="/guides/salt-free-water-conditioners/">How salt-free scale control works</a></p>
    </div></div>
  </section>
  <section class="section" aria-labelledby="shop-catalog-heading">
    <div class="container">
      <p class="shop-disclosure" role="note"><strong>Advertising disclosure.</strong> {html.escape(DISCLOSURE)} Waterdrop links below go to Amazon and may be affiliate links. Plumbing Paramedic 911 does not set Amazon's price, stock, or shipping.</p>
      <div class="shop-intro">
        <div>
          <span class="label">Equipment shop</span>
          <h2 id="shop-catalog-heading">Waterdrop systems and filters</h2>
          <p class="lead">Start with the two tankless RO systems, then keep them maintained with the matching G3 cartridges. More brands and categories can be added to this same catalog later.</p>
        </div>
        <p class="shop-fit-note">Replacement filters have to match the system you own. Search results open on Amazon so you can confirm the exact cartridge before you buy.</p>
      </div>
      {_filters(catalog)}
      <div class="shop-grid" id="shop-grid">{cards}</div>
    </div>
  </section>
  <section class="section bg-alt">
    <div class="container shop-install">
      <span class="label">Local installation</span>
      <h2>Need it installed by a Master Plumber?</h2>
      <p class="lead speakable-summary">Plumbing Paramedic 911 installs drinking-water equipment for homeowners in Abbeville and across Upstate South Carolina. Eric Callaway can set the system, check the connections, and leave it ready to use. Installation is approved before any work begins.</p>
      <div class="shop-install-actions">
        <a class="btn btn-green btn-lg" href="/contact/">Request installation</a>
        <a class="btn btn-blue btn-lg speakable-phone" href="tel:+18644468911">📞 (864) 446-8911</a>
      </div>
      <p class="shop-install-links"><a href="/services/water-filtration-softener-systems/">Water filtration service</a><span aria-hidden="true"> · </span><a href="/pricing/">Service call pricing</a></p>
    </div>
  </section>
  <section class="section">
    <div class="container" style="max-width:820px">
      <span class="label">Questions</span>
      <h2 style="margin-bottom:28px">Ordering and installation</h2>
      {faqs}
      <p class="shop-disclosure" role="note">{html.escape(DISCLOSURE)}</p>
    </div>
  </section>
</main>'''
    return build.head(title, description, "/shop/", extra_jsonld=_json_ld(build, catalog), body_page="shop") + build.nav("shop") + body + _footer(build) + "</body>\n</html>\n"


def generate(build) -> None:
    PAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAGE_PATH.write_text(render(build), encoding="utf-8")
    print("wrote shop/index.html")


def ensure_nav_links() -> None:
    """Insert the Shop link into pages that use the shared header, mobile menu, and footer."""
    desktop = re.compile(r'(<li>\s*<a href="/pricing/"(?: class="active")?>💰 Pricing</a>\s*</li>)(?!\s*<li><a href="/shop/")')
    mobile = re.compile(r'(<a href="/pricing/">💰 Pricing Calculator</a>)(?!\s*<a href="/shop/">)')
    compact_mobile = re.compile(r'(<a href="/pricing/">💰 Pricing</a>)(?=<a href="tel:)')
    footer = re.compile(r'(<li><a href="/pricing/">Pricing Calculator</a></li>)(?!<li><a href="/shop/">)')
    compact_footer = re.compile(r'(<li><a href="/pricing/">Pricing</a></li>)(?!<li><a href="/shop/">)')
    missing = []
    updated = 0
    for file in sorted(ROOT.rglob("*.html")):
        if "ops" in file.parts or ".git" in file.parts:
            continue
        text = file.read_text(encoding="utf-8")
        if "nav-links" not in text:
            continue
        original = text

        def add_mobile(match: re.Match) -> str:
            line_start = match.string.rfind("\n", 0, match.start()) + 1
            indent = re.match(r"[ \t]*", match.string[line_start:match.start()]).group(0)
            return match.group(1) + "\n" + indent + '<a href="/shop/">🛒 Shop</a>'

        def _one_shop_item(match: re.Match) -> str:
            active = ' class="active"' if 'class="active"' in match.group(0) else ''
            return f'<li><a href="/shop/"{active}>Shop</a></li>'

        text = re.sub(
            r'<li><a href="/shop/"(?: class="active")?>Shop</a></li>\s*<li><a href="/shop/"(?: class="active")?>Shop</a></li>',
            _one_shop_item,
            text,
        )
        text, count = desktop.subn(lambda match: match.group(1) + '<li><a href="/shop/">Shop</a></li>', text, count=1)
        text, mobile_count = mobile.subn(add_mobile, text, count=1)
        text, compact_mobile_count = compact_mobile.subn(lambda match: match.group(1) + '<a href="/shop/">🛒 Shop</a>', text, count=1)
        text, footer_count = footer.subn(lambda match: match.group(1) + '<li><a href="/shop/">Shop</a></li>', text, count=1)
        text, compact_footer_count = compact_footer.subn(lambda match: match.group(1) + '<li><a href="/shop/">Shop</a></li>', text, count=1)
        mobile_count += compact_mobile_count
        footer_count += compact_footer_count
        if text != original:
            file.write_text(text, encoding="utf-8")
            updated += 1
        has_menu = '<a href="/shop/">🛒 Shop</a>' in text
        has_bar = bool(re.search(r'<a href="/shop/"(?: class="active")?>Shop</a>', text))
        if not has_menu or not has_bar or text.count('href="/shop/"') < 3:
            missing.append(file.relative_to(ROOT).as_posix())
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    if home.count('href="/shop/"') < 3:
        raise RuntimeError("homepage is missing the Shop link in the header, mobile menu, or footer")
    if missing:
        raise RuntimeError("Shop link incomplete on: " + ", ".join(missing))
    print(f"Shop navigation ensured on {updated} existing pages.")


def publish(build) -> None:
    generate(build)
    ensure_nav_links()


def _standalone_build():
    import importlib.util
    release_path = Path(__file__).resolve().parent / "release_build.py"
    spec = importlib.util.spec_from_file_location("pp911_release_for_shop", release_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load release_build.py")
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    build = release.load_build_module()
    money = release.load_money_module()
    super_site = release.load_super_site_module()
    super_site.apply(build, money)
    release.apply_overrides(build)
    return build


if __name__ == "__main__":
    publish(_standalone_build())
