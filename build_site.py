"""Wrap deck.html into a standalone index.html for static hosting (Vercel/Pages).

deck.html is authored for the Claude Artifact renderer, which supplies the
<!doctype>/<html>/<head>/<body> scaffolding and a CSS reset. A static host does
not, so this script emits a complete, self-contained document.

One source of truth: edit deck.html, then run `python build_site.py`.
"""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "deck.html")
OUT = os.path.join(ROOT, "index.html")

DESC = ("On-chain forensics of 250 Virtuals Protocol launches: what a launch really "
        "costs, who controls graduated liquidity, and which vesting is actually enforced.")

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="color-scheme" content="light dark">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="article">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>%F0%9F%94%AC</text></svg>">
<style>
/* minimal reset - the Artifact renderer normally supplies this */
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{margin:0}}
img,svg{{max-width:100%}}
table{{border-collapse:collapse}}
</style>
</head>
<body>
"""

TAIL = "\n</body>\n</html>\n"


def main():
    with open(SRC, "r", encoding="utf-8") as fh:
        src = fh.read()

    m = re.search(r"<title>(.*?)</title>", src, re.S | re.I)
    title = m.group(1).strip() if m else "Virtuals Launch Forensics"
    body = re.sub(r"<title>.*?</title>\s*", "", src, count=1, flags=re.S | re.I)

    doc = HEAD.format(title=title, desc=DESC) + body.strip() + TAIL
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(doc)

    print(f"wrote {OUT}  ({len(doc):,} bytes)")
    for check, label in (
        ("<!doctype html>", "doctype"),
        ('<meta charset="utf-8">', "charset"),
        ("viewport", "viewport"),
        ("</body>", "body close"),
    ):
        print(f"  {'ok ' if check in doc else 'MISSING'} {label}")


if __name__ == "__main__":
    main()
