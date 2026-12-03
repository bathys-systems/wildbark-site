#!/usr/bin/env python3
"""Build the Wildbark site from the kit.

    python3 scripts/build.py /path/to/wildbark-kit

1. Reads src/content.json. Every line marked kit:<file> must appear in that kit
   file word for word, or the build stops and says which line.
2. Reads each can (flavour, line, tasting note, how it tastes, drink it) from
   foundations/product/range.md, so a change there changes the site.
3. Fills src/index.html and src/system.html, copies src/style.css, and writes
   them to site/. Pictures live in site/img.
"""
import hashlib, html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = Path(sys.argv[1] if len(sys.argv) > 1 else "../wildbark-kit").resolve()
e = html.escape

def norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'").replace("‘", "'")).strip()

content = json.loads((ROOT / "src/content.json").read_text())
kit_text, problems, counts = {}, [], {"kit": 0, "new": 0}

def walk(node):
    if isinstance(node, dict):
        if "t" in node and "src" in node:
            if node["src"].startswith("kit:"):
                counts["kit"] += 1
                f = node["src"][4:]
                kit_text.setdefault(f, norm((KIT / f).read_text()))
                if norm(node["t"]).rstrip(".") not in kit_text[f]:
                    problems.append(f"Not in {f}: {node['t']}")
            else:
                counts["new"] += 1
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)
walk(content)

rng = (KIT / "foundations/product/range.md").read_text()
def can_fields(name):
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## )", rng, re.S | re.M)
    if not m:
        problems.append(f"No section for {name} in range.md")
        return {}
    return {k: v.strip() for k, v in re.findall(r"^- \*\*(.+?):\*\* (.+)$", m.group(1), re.M)}

C = content
S, I = C["seltzers"], C["ingredients"]
cans = []
for c in S["cans"]:
    f = can_fields(c["name"])
    cans.append({"id": c["id"], "name": c["name"], "tint": c["tint"], "dusk": c["dusk"],
                 "flavour": f.get("Flavour", ""), "line": f.get("Its line", ""), "note": f.get("Tasting note", ""),
                 "tastes": f.get("How it tastes", ""), "drink": f.get("Drink it", ""),
                 "serve": S["serve"]["t"].replace("{fruit}", c["fruit"]),
                 "status": S["rosella_note"]["t"] if c["name"] == "Rosella" else ""})
if problems:
    print("Build stopped:\n  " + "\n  ".join(problems)); sys.exit(1)

ver = re.search(r'version:\s*"([0-9.]+)"', (KIT / "brand.yaml").read_text()).group(1)

def svg(path, cls):
    s = (ROOT / path).read_text()
    s = re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="currentColor"', s)
    s = re.sub(r'\s(width|height|preserveAspectRatio|overflow|style)="[^"]*"', "", s, count=5)
    return s.replace("<svg", f'<svg class="{cls}" aria-hidden="true" focusable="false"', 1)

def text(node):
    t = e(node["t"]).replace("{KIT_COUNT}", str(counts["kit"]))
    if node.get("em"):
        t = t.replace(e(node["em"]), "<em>" + e(node["em"]) + "</em>", 1)
    if node.get("br"):
        t = t.replace(" " + e(node["br"]), "<br>" + e(node["br"]), 1)
    return t

def get(path):
    node = C
    for p in path.split("."):
        node = node[int(p)] if p.isdigit() else node[p]
    return text(node) if isinstance(node, dict) else e(str(node))

def hero_lines():
    t = C["hero"]["title"]; w = t["t"].split()
    if len(w) != 5:
        return get("hero.title")
    lines = [" ".join(w[:2]), " ".join(w[2:4]), w[4]]
    lines[0] = lines[0].replace(t.get("em", "\0"), "<em>" + t.get("em", "") + "</em>")
    return "".join(f'<span class="l{i+1}">{l}</span>' for i, l in enumerate(lines))

nav = C["nav"]
def links(prefix=""):
    return "".join(f'<a href="{prefix}#{l["id"]}">{e(l["t"])}</a>' for l in nav["links"])

chapters = "".join(
    f'<article class="chap" data-i="{i}"><p class="label">{e(I["of"]["t"])}, {i+1} of 5</p>'
    f'<h3>{e(it["name"])}</h3><p class="chap-line">{e(it["line"]["t"])}</p></article>'
    for i, it in enumerate(I["items"]))
stack_bgs = "".join(f'<img class="sbg{" on" if i == 0 else ""}" src="img/{it["img"]}.jpg" alt="" data-i="{i}"{"" if i == 0 else " loading=\"lazy\""}>'
                    for i, it in enumerate(I["items"]))
def marquee(c):
    """The can's tasting note, word for word from range.md, run as a loop under its name."""
    note = e(c["note"].rstrip("."))
    run = "".join(f'<span>{note}</span><i aria-hidden="true">\u2022</i>' for _ in range(4))
    return f'<div class="tn" aria-hidden="true"><div class="tnrun">{run}{run}</div></div>'


can_list = "".join(
    f'<li><button class="can-name" data-can="{c["id"]}" aria-haspopup="dialog"><span class="cn">{e(c["name"])}</span>'
    + f'<span class="explore"><span>{e(S["explore"]["t"])}</span><i aria-hidden="true">→</i></span></button>'
    + marquee(c) + '</li>' for c in cans)
dusk_imgs = "".join(f'<img class="dimg" src="img/dusk-{c["id"]}-{k}.jpg" alt="" data-can="{c["id"]}" data-k="{k}" loading="lazy">'
                    for c in cans for k in (1, 2, 3))
follow_cans = "".join(f'<img class="fcan" src="img/can-{c["id"]}-1.webp" alt="" data-can="{c["id"]}">' for c in cans)
shots = "".join(f'<img class="shot" src="img/{s}.jpg" alt="" loading="lazy">' for s in C["studio"]["shots"])
quotes = "".join(
    f'<blockquote class="q{" on" if i == 0 else ""}" data-i="{i}"><p class="stars" aria-label="Five stars">★★★★★</p>'
    f'<p class="qt">{e(r["q"]["t"])}</p><footer class="label">{e(r["who"]["t"])}</footer></blockquote>'
    for i, r in enumerate(C["reviews"]["items"]))
dots = "".join(f'<button class="dot{" on" if i == 0 else ""}" data-i="{i}" aria-label="Review {i+1}"></button>' for i in range(len(C["reviews"]["items"])))
faq = "".join(f'<details><summary>{e(x["q"]["t"])}<span aria-hidden="true">+</span></summary><p>{e(x["a"]["t"])}</p></details>' for x in C["faq"]["items"])
options = "".join(f'<label class="opt"><input type="radio" name="who" value="{o["id"]}"{" checked" if i == 0 else ""}><span>{e(o["t"])}</span></label>'
                  for i, o in enumerate(C["reveal"]["options"]))

def foot_links(page):
    out = []
    for g in C["footer"]["groups"]:
        items = []
        if g.get("cans"):
            for c in cans:
                if page == "index":
                    items.append(f'<li><button class="flink" data-open="{c["id"]}">{e(c["name"])}</button></li>')
                else:
                    items.append(f'<li><a class="flink" href="index.html#can-{c["id"]}">{e(c["name"])}</a></li>')
        for l in g.get("links", []):
            if l.get("soon"):
                items.append(f'<li><span class="flink soon">{e(l["t"]["t"])} <small class="label">{e(l["note"]["t"])}</small></span></li>')
            elif l.get("reveal"):
                items.append(f'<li><button class="flink" data-reveal>{e(l["t"]["t"])}</button></li>')
            else:
                href = l["href"].replace("index.html", "") if page == "index" and l["href"].startswith("index.html#") else l["href"]
                items.append(f'<li><a class="flink" href="{href}">{e(l["t"]["t"])}</a></li>')
        out.append(f'<div class="fcol"><p class="label">{e(g["t"]["t"])}</p><ul>{"".join(items)}</ul></div>')
    return "".join(out)

SY = C["system"]
steps = "".join(f'<li><span class="sn">{i+1}</span><h3>{e(s["n"]["t"])}</h3><p class="label ms">{e(s["m"]["t"])}</p><p>{e(s["p"]["t"])}</p></li>'
                for i, s in enumerate(SY["steps"]))
parts = "".join(f'<li><p class="label">{e(x["for"]["t"])}</p><h3>{e(x["n"]["t"])}</h3><p>{e(x["p"]["t"])}</p></li>' for x in SY["parts"])
lists = "".join(f'<div><p class="label">{e(x["h"]["t"])}</p><p class="items">{" · ".join(e(i) for i in x["items"])}</p></div>' for x in SY["lists"])

def box(x, y, w, h, k, t, d, dark=False):
    cls = ' class="dark"' if dark else ""
    return (f'<g{cls}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>'
            f'<text class="k" x="{x+20}" y="{y+28}">{e(k.upper())}</text>'
            f'<text class="t" x="{x+20}" y="{y+56}">{e(t)}</text>'
            f'<text class="d" x="{x+20}" y="{y+78}">{e(d)}</text></g>')
F = SY["flow"]
mk_y = [30, 135, 240, 345]; mid = 237
flow = ['<svg class="flowsvg" viewBox="0 0 1200 520" role="img" aria-hidden="true"><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" class="ah"/></marker></defs>']
flow.append(box(0, mid-47, 230, 94, *F["source"], dark=True))
flow.append(box(300, mid-47, 230, 94, *F["hub"]))
for y, m in zip(mk_y, F["make"]):
    flow.append(box(620, y, 260, 94, *m))
flow.append(box(970, mid-47, 230, 94, *F["check"]))
ln = lambda d, arrow=True: f'<path d="{d}" class="ln"{" marker-end=\"url(#ar)\"" if arrow else ""}/>'
flow.append(ln(f"M232 {mid}H296"))
flow.append(ln(f"M532 {mid}H575", False))
flow.append(ln(f"M575 {mk_y[0]+47}V{mk_y[-1]+47}", False))
for y in mk_y:
    flow.append(ln(f"M575 {y+47}H616"))
    flow.append(ln(f"M882 {y+47}H925", False))
flow.append(ln(f"M925 {mk_y[0]+47}V{mk_y[-1]+47}", False))
flow.append(ln(f"M925 {mid}H966"))
flow.append(f'<path d="M1085 {mid+50}V490H115V{mid+52}" class="ln dash" marker-end="url(#ar)"/>')
flow.append(f'<text class="d" x="160" y="478">{e(F["loop"])}</text></svg>')
flow_svg = "".join(flow)
flow_list = "".join(f'<li><p class="label">{e(k)}</p><h3>{e(t)}</h3><p>{e(d)}</p></li>' for k, t, d in [F["source"], F["hub"], *F["make"], F["check"]]) + f'<li class="loop"><p>{e(F["loop"])}</p></li>'

drift_svg = ('<svg class="driftsvg" viewBox="0 0 1200 420" role="img" aria-hidden="true">'
  '<path d="M60 30V370H1180" class="ax"/>'
  '<text class="k" x="60" y="20">BRAND STRENGTH</text><text class="k" x="1180" y="400" text-anchor="end">TIME</text>'
  '<path d="M60 330C140 300 170 120 230 110S420 250 560 280L600 130C640 120 800 250 960 290L1000 140C1050 135 1120 200 1180 230" class="usual"/>'
  '<path d="M230 110C460 105 820 70 1180 40" class="sys"/>'
  '<circle cx="230" cy="110" r="5" class="dot"/>'
  '<text class="d" x="230" y="92" text-anchor="middle">Launch</text>'
  '<text class="d" x="420" y="236">Drift</text>'
  '<text class="d" x="600" y="114" text-anchor="middle">Rebrand</text>'
  '<text class="d" x="1000" y="124" text-anchor="middle">Next launch</text>'
  '<text class="t2" x="760" y="300">The usual cycle</text>'
  '<text class="t2 strong" x="1180" y="28" text-anchor="end">With a system</text></svg>')

info = ". ".join(x["t"] for x in S["info"]) + "."
cans_json = json.dumps({c["id"]: c for c in cans}).replace("</", "<\\/")
labels_json = json.dumps({"lab": {k: v["t"] for k, v in S["labels"].items()}, "stack": S["stack"]["t"], "size": S["size"]["t"], "info": info,
    "groups": {k: v["t"] for k, v in S["groups"].items()}, "order": [c["id"] for c in cans],
    "prev": S["prev"]["t"], "next": S["next"]["t"],
    "flavourLines": {x["name"]: x["t"] for x in S["flavour_lines"]},
    "stackItems": [{"name": it["name"], "img": it["img"], "line": it["line"]["t"]} for it in I["items"]]})

def dock(page):
    pre = "" if page == "index" else "index.html"
    pages = "".join(f'<li><a href="{pre}#{l["id"]}" data-nav-page-word><span class="word">{e(l["t"])}</span></a></li>' for l in nav["links"])
    where = ('<a href="#where" data-reveal data-nav-social-word><span class="word">' if page == "index"
             else '<a href="index.html#where" data-nav-social-word><span class="word">') + e(nav["where"]["t"]) + '</span></a>'
    socials = (f'<li><a href="system.html" data-nav-social-word><span class="word">{e(nav["system"]["t"])}</span></a></li>'
               f'<li>{where}</li>'
               f'<li><a href="https://www.ton-studio.xyz/systems" target="_blank" rel="noopener" data-nav-social-word><span class="word">TON Studio \u2197</span></a></li>')
    home = "#top" if page == "index" else "index.html"
    return f'''<div class="navigation-03" data-navigation-03 data-open="false">
  <button class="backdrop" type="button" data-nav-backdrop aria-label="{e(nav["close"]["t"])} menu" tabindex="-1"></button>
  <nav class="dock" aria-label="Primary navigation">
    <div class="menu-shell" id="navigation-03-panel" data-nav-panel aria-hidden="true" inert>
      <div class="surface" data-nav-surface>
        <div class="menu-content" data-nav-content>
          <ul class="pages">{pages}</ul>
          <span class="divider" data-nav-divider aria-hidden="true"></span>
          <ul class="socials">{socials}</ul>
        </div>
      </div>
    </div>
    <div class="bar">
      <a class="logo" href="{home}" aria-label="Wildbark, home">{svg("src/marks/wordmark.svg", "wm")}</a>
      <button class="toggle" type="button" data-nav-toggle aria-label="Open menu" aria-expanded="false" aria-controls="navigation-03-panel">
        <span class="label-clip" aria-hidden="true"><span class="label-track"><span>{e(nav["menu"]["t"])}</span><span>{e(nav["close"]["t"])}</span></span></span>
      </button>
    </div>
  </nav>
</div>'''

blocks = {
    "CHAPTERS": chapters, "STACK_BGS": stack_bgs, "CAN_LIST": can_list, "DUSK": dusk_imgs, "FOLLOW": follow_cans,
    "SHOTS": shots, "QUOTES": quotes, "DOTS": dots, "FAQ": faq, "OPTIONS": options,
    "CANS_JSON": cans_json, "LABELS_JSON": labels_json, "KIT_VERSION": ver, "HERO_LINES": hero_lines(),
    "LINKS": links(), "LINKS_OUT": links("index.html"), "STEPS": steps, "PARTS": parts, "LISTS": lists, "FLOW_SVG": flow_svg, "FLOW_LIST": flow_list, "DRIFT_SVG": drift_svg,
    "WORDMARK": svg("src/marks/wordmark.svg", "wm"),
    "DESC_LINE": svg("src/marks/descriptor-one-line.svg", "desc-line"),
    "DESC_STACK": svg("src/marks/descriptor-stacked.svg", "desc-stack"),
}
(ROOT / "site").mkdir(exist_ok=True)
shutil.copy(ROOT / "src/style.css", ROOT / "site/style.css")
(ROOT / "site/js").mkdir(exist_ok=True)
shutil.copy(ROOT / "src/dock.js", ROOT / "site/js/dock.js")
shutil.copytree(ROOT / "src/icons", ROOT / "site/icons", dirs_exist_ok=True)
shutil.copy(ROOT / "src/icons/favicon.ico", ROOT / "site/favicon.ico")
shutil.copy(ROOT / "src/site.webmanifest", ROOT / "site/site.webmanifest")
for page in ("index", "system"):
    out = (ROOT / f"src/{page}.html").read_text()
    ASSET_V = hashlib.sha1(((ROOT / "src/style.css").read_bytes() + (ROOT / "src/dock.js").read_bytes())).hexdigest()[:8]
    out = out.replace('href="style.css"', f'href="style.css?v={ASSET_V}"').replace('src="js/dock.js"', f'src="js/dock.js?v={ASSET_V}"')
    out = out.replace("{{FOOT_LINKS}}", foot_links(page)).replace("{{DOCK}}", dock(page))
    for k, v in blocks.items():
        out = out.replace("{{" + k + "}}", v)
    out = re.sub(r"\{\{([a-z_.0-9]+)\}\}", lambda m: get(m.group(1)), out)
    left = re.findall(r"\{\{[^}]+\}\}", out)
    if left:
        print(page, "unfilled:", left); sys.exit(1)
    (ROOT / f"site/{page}.html").write_text(out)
print(f"Built site/index.html and site/system.html from kit {ver}: {counts['kit']} kit lines checked, {counts['new']} new lines (drafts).")
