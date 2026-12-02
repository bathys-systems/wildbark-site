"""Make a flat, self-contained copy of a built page for importing into Figma.

Inlines the stylesheet and every picture (as data URIs), removes scripts and
anything only scripts would show, and pins each scroll-driven section to the
state a visitor first sees, so one capture holds the whole page.
Usage: python3 scripts/flatten.py site/index.html out.html [width]
"""
import base64, mimetypes, pathlib, re, sys
from bs4 import BeautifulSoup

src = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2])
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1440
site = src.parent
soup = BeautifulSoup(src.read_text(), "html.parser")

def data_uri(rel):
    p = (site / rel).resolve()
    mime = mimetypes.guess_type(p.name)[0] or "image/webp"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

# Drop what only scripts reveal, and the extra frames of each sequence
for sel in ["script", "dialog", ".navigation-03", ".dimg", ".follow", ".veil",
            ".sbg:not(.on)", ".bigcan img:not(.on):not(.sizer)", ".slide:not(.on)",
            ".q:not(.on)", ".progress", ".chap", "link[rel=preconnect]",
            "link[href*='fonts.googleapis']", ".skip"]:
    for el in soup.select(sel):
        el.decompose()

for img in soup.find_all("img"):
    for a in ("srcset", "sizes", "loading"):
        img.attrs.pop(a, None)
    if img.get("src", "").startswith("img/"):
        img["src"] = data_uri(img["src"])

css = (site / "style.css").read_text()
css = re.sub(r"url\((['\"]?)(img/[^)'\"]+)\1\)", lambda m: f"url({data_uri(m.group(2))})", css)
vh = round(width * 900 / 1440)  # one screen, at the capture width
flat = f"""
/* flat capture: every section in its first state, one screen = {vh}px */
html,body{{scroll-behavior:auto}}
main{{margin-bottom:0;box-shadow:none}}
.hero,.selt,.sys-hero,.sys-hero.only{{height:{vh}px;min-height:0}}
.ph{{min-height:{round(vh*1.1)}px}}
.ingr{{height:{vh}px}}.stick{{position:relative;height:{vh}px}}
.card{{clip-path:none}}
.studio .pin{{position:relative;height:{vh}px}}
.foot-big,.foot-big.es{{position:relative;height:{vh}px}}
*{{transition:none!important;animation:none!important}}
"""
style = soup.new_tag("style")
style.string = css + flat
for link in soup.select("link[rel=stylesheet]"):
    link.decompose()
soup.head.append(style)

# The flavour staircase is placed by script on the live site; bake it in here
names = soup.select("#seltzers ul li")
if names:
    step = {1440: 275, 390: 0}.get(width, round(width * 0.19))
    for k, li in enumerate(names):
        li["style"] = f"--off:{step * k}px"

out.write_text(str(soup))
print(out, round(out.stat().st_size / 1e6, 1), "MB")
