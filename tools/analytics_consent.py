"""Make optional third-party analytics opt-in across the entire public release."""
import re
from pathlib import Path

ASSETS = '<link rel="stylesheet" href="/css/analytics-consent.css?v=1">\n<script src="/js/analytics-consent.js?v=1"></script>\n'
SCRIPT = re.compile(r'<script\b[^>]*>[\s\S]*?</script>|<noscript\b[^>]*>[\s\S]*?</noscript>', re.I)
DIRECT = re.compile(r'googletagmanager\.com/(?:gtm\.js|gtag/js|ns\.html)|clarity\.ms/tag|\bgtag\s*\(\s*[\'"]config[\'"]', re.I)

def transform(text):
    """Remove unconditional trackers, including no-JS iframes."""
    text = SCRIPT.sub(lambda m: '' if DIRECT.search(m.group(0)) else m.group(0), text)
    # Mask every form in Clarity, including service request inputs.
    text = re.sub(r'<form\b(?![^>]*\bdata-clarity-mask\b)([^>]*)>', r'<form data-clarity-mask="true"\1>', text, flags=re.I)
    if '/js/analytics-consent.js' not in text:
        text, count = re.subn(r'(<head\b[^>]*>)', lambda m: m[0] + '\n' + ASSETS, text, count=1, flags=re.I)
        if count != 1:
            raise ValueError('Public HTML has no head')
    if DIRECT.search(text):
        raise ValueError('Unconditional tracking URL or configuration remains outside expected script elements')
    return text

def apply(root: Path):
    count = 0
    for page in root.rglob('*.html'):
        rel = page.relative_to(root).as_posix()
        if rel.startswith('ops/') or rel.startswith('.git/'):
            continue
        source = page.read_text(encoding='utf-8')
        # Only pages already part of public site output (HTML document with head).
        if not re.search(r'<head\b', source, re.I):
            continue
        result = transform(source)
        if result != source:
            page.write_text(result, encoding='utf-8')
        count += 1
    print(f'Consent gate validated across {count} public HTML pages.')
