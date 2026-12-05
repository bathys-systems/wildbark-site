#!/usr/bin/env python3
"""Playbook engine: build a brand's web playbook from its kit.

    python3 engine/playbook/build.py --kit ../wildbark-kit --out site/playbook --images site/img

This is a Product file: the same for every brand. It knows nothing about any one brand.
Everything brand-specific comes from the kit's system/playbook-site.yaml (the manifest) and
the foundation files it points to. A new brand gets a playbook by writing its own manifest.

The manifest's contract (see the head of any playbook-site.yaml):
  a plain string                    a line that lives in the manifest
  {t: "...", src: path}             a line that must also appear, word for word, in that kit file
  {md: path, section: X, field: Y}  the "- **Y:** value" bullet under "## X"
  {md: path, row: X, col: n}        column n of the table row whose first cell is X
The build stops if a checked line or a reference doesn't resolve.

Writes: one page per chapter, a home page, pb.css, pb.js, digital.css, js/, kit/ (download zips).
Needs: PyYAML, Pillow; rsvg-convert for PNG wordmarks (skipped with a warning if missing).
"""
import argparse, datetime, hashlib, html, io, json, re, shutil, struct, subprocess, sys, zipfile
from pathlib import Path
import yaml
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--kit", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--images", help="folder the manifest's picture names live in (for downloads and checks)")
ap.add_argument("--manifest", default="system/playbook-site.yaml")
ap.add_argument("--local-images", help="folder of pictures made for the playbook itself (slide exports), copied to <out>/img")
A = ap.parse_args()
KIT, OUT = Path(A.kit).resolve(), Path(A.out).resolve()
IMGDIR = Path(A.images).resolve() if A.images else None
M = yaml.safe_load((KIT / A.manifest).read_text())
e = html.escape
problems, tally = [], {"kit": 0, "local": 0}

# ---------------- resolving words and values ----------------
def norm(s):
    return re.sub(r"\s+", " ", str(s).replace("’", "'").replace("‘", "'").replace("**", "")).strip()
_files = {}
def kitfile(p):
    if p not in _files:
        f = KIT / p
        if not f.exists():
            problems.append(f"Missing kit file: {p}"); _files[p] = ""
        else:
            _files[p] = f.read_text()
    return _files[p]

def md_field(p, section, field):
    m = re.search(rf"^## {re.escape(section)}\n(.*?)(?=^## |\Z)", kitfile(p), re.S | re.M)
    if m:
        f = re.search(rf"^- \*\*{re.escape(field)}:\*\* (.+)$", m.group(1), re.M)
        if f: return f.group(1).strip()
    problems.append(f"No '{field}' under '## {section}' in {p}"); return ""

def md_rows(p):
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in kitfile(p).splitlines() if l.startswith("|") and not re.match(r"^\|\s*-", l)]

def md_row(p, first, col):
    for r in md_rows(p):
        if r and r[0] == first and len(r) > col: return r[col]
    problems.append(f"No table row '{first}' (column {col}) in {p}"); return ""

def md_table(p, header):
    """Rows of the first table whose header's first cell is `header`."""
    out, on = [], False
    for l in kitfile(p).splitlines():
        if l.startswith("|"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if not on and cells and cells[0] == header: on = True; continue
            if on and not re.match(r"^\|\s*-", l): out.append(cells)
        elif on and out: break
    if not out: problems.append(f"No table headed '{header}' in {p}")
    return out

CUR = None   # the section being built: collects its sources for status and "Why this?"
def track(kind, path=None):
    if CUR is not None:
        CUR["n_" + kind] += 1
        if path: CUR["files"].add(path)
def R(v):
    """Resolve a manifest value to plain text."""
    if isinstance(v, dict):
        if "t" in v: track("kit" if v.get("src") else "local", v.get("src"))
        elif "md" in v: track("kit", v["md"])
        if "t" in v:
            src = v.get("src")
            if src:
                tally["kit"] += 1
                if norm(v["t"]).rstrip(".").lower() not in norm(kitfile(src)).lower():
                    problems.append(f"Not in {src}: {v['t']}")
            else:
                tally["local"] += 1
            return v["t"]
        if "md" in v and "section" in v: tally["kit"] += 1; return md_field(v["md"], v["section"], v["field"])
        if "md" in v and "row" in v: tally["kit"] += 1; return md_row(v["md"], v["row"], v["col"])
        problems.append(f"Unknown value: {v}"); return ""
    if isinstance(v, str): tally["local"] += 1; track("local")
    return "" if v is None else str(v)
T = lambda v: e(R(v))

# ---------------- status: file headers and decisions ----------------
def fileinfo(p):
    t = kitfile(p)
    m = re.match(r"^---\n(.*?)\n---", t, re.S)
    if m: d = dict(re.findall(r"^(\w+):\s*(.+)$", m.group(1), re.M))
    else: d = dict(re.findall(r"(\w+):\s*([^·\n]+?)\s*(?:·|$)", t.split("\n", 1)[0]))
    return {"status": d.get("status", "unknown").strip(), "version": d.get("version", "").strip(), "updated": d.get("updated", "").strip()}
ST = M.get("status", {})
DECISIONS = {}
if ST.get("decisions"):
    for m in re.finditer(r"^(D-\d{3}) · (\d{4}-\d{2}-\d{2}) · (\w+)\nDecision: (.+?)\n(.*?)(?=^D-\d{3} · |\Z)", kitfile(ST["decisions"]), re.S | re.M):
        did, date, state, dec, rest = m.groups()
        lane = re.search(r"^Lane: (\w+)", rest, re.M); by = re.search(r"^Decided by: (.+)$", rest, re.M)
        DECISIONS.setdefault(did, {"id": did, "date": date, "state": state, "title": re.split(r"(?<=\.)\s", dec, maxsplit=1)[0][:200],
                                   "lane": lane.group(1) if lane else "", "by": by.group(1).strip() if by else ""})
SIGNED = set(ST.get("signed_off_states", ["signed off", "approved", "final"]))
MANIFEST_INFO = fileinfo(A.manifest)
SECTIONS = []   # every section's status, for the contents page

# ---------------- brand data ----------------
B, TH = M["brand"], M["theme"]
ver = "?"
if B.get("version_from"):
    m = re.search(r'version:\s*"?([0-9.]+)', (KIT / B["version_from"]).read_text()); ver = m.group(1) if m else "?"
IMG = B.get("images", "img/")
def img(name, local=False): return ("img/" if local else IMG) + name

def mark_svg(key, cls="wm", fill=None):
    p = M["marks"].get(key)
    if not p: problems.append(f"No mark '{key}' in the manifest"); return ""
    s = kitfile(p)
    s = re.sub(r'fill="#[0-9A-Fa-f]{6}"', f'fill="{fill or "currentColor"}"', s)
    s = re.sub(r'\s(width|height|preserveAspectRatio|overflow|style)="[^"]*"', "", s, count=5)
    return s.replace("<svg", f'<svg class="{cls}" aria-hidden="true" focusable="false"', 1)
WM = mark_svg("wordmark")

PRODUCTS = []
for it in (M.get("products") or {}).get("items", []):
    p = {k: (R(v) if k not in ("renders", "parts", "pictures", "render_scale") else v) for k, v in it.items()}
    PRODUCTS.append(p)
PLABEL = (M.get("products") or {}).get("label", "product")

STYLES = []
if M.get("type"):
    st = M["type"]["styles"]; c = st["cols"]
    for r in md_table(st["md"], st["table"]):
        try:
            STYLES.append({"n": r[c["name"]], "face": "serif" if M["type"]["serif_match"] in r[c["face"]] else "sans",
                           "w": 500 if "Medium" in r[c["face"]] else 400, "size": int(r[c["size"]]),
                           "lh": float(r[c["lh"]].rstrip("%")), "tr": float(r[c["tr"]].rstrip("%")),
                           "caps": r[c["case"]] == "caps", "use": r[c["use"]], "facename": r[c["face"]]})
        except (ValueError, IndexError):
            continue  # combined or descriptive rows are skipped
    tally["kit"] += len(STYLES)

# ---------------- licensed web fonts, served from the brand's own font host (never from the repo) ----------------
WEBFONTS = []
for wf in (TH.get("webfonts") or []):
    src = str(wf.get("src", ""))
    if not re.fullmatch(r"https://[a-z0-9.-]+/[A-Za-z0-9._/-]+\.woff2", src) or not re.fullmatch(r"[A-Za-z0-9 ]{1,40}", str(wf.get("family", ""))):
        problems.append(f"theme.webfonts: {wf!r} needs a family and an https .woff2 src"); continue
    WEBFONTS.append({"family": wf["family"], "src": src, "weight": int(wf.get("weight", 400)), "style": "italic" if wf.get("style") == "italic" else "normal"})
FONTFACE = "".join(f"@font-face{{font-family:'{w['family']}';src:url('{w['src']}') format('woff2');font-weight:{w['weight']};font-style:{w['style']};font-display:swap}}\n" for w in WEBFONTS)

# ---------------- the playbook's look (D-093): grid, type roles and surfaces from the kit ----------------
LOOK = M.get("look") or {}
LOOK_CSS = ""
if LOOK:
    lsrc = kitfile(LOOK["from"]) if LOOK.get("from") else ""
    frame = int(LOOK.get("frame_width", 1920))
    byname = {x["n"]: x for x in STYLES}
    rules = []
    for role, sn in (LOOK.get("type_roles") or {}).items():
        st_ = byname.get(sn)
        if not st_: problems.append(f"look.type_roles.{role}: no saved style {sn!r} in the type file"); continue
        if lsrc and sn not in lsrc: problems.append(f"look.type_roles.{role}: {sn} is not in {LOOK['from']}"); continue
        mn = max(int((LOOK.get("min_px") or {}).get(role, 0)) or round(st_["size"] * 0.42), 13)
        fs = f"clamp({min(mn, st_['size'])}px,{st_['size'] * 100 / frame:.3f}vw,{st_['size']}px)"
        ff = "var(--serif)" if st_["face"] == "serif" else "var(--sans)"
        tt = "uppercase" if st_["caps"] else "none"
        rules.append(f"--f-{role}:{st_['w']} {fs}/{st_['lh'] / 100:.2f} {ff};--l-{role}:{st_['tr'] / 100:.3f}em;--c-{role}:{tt}")
        tally["kit"] += 1
    surf = []
    for frame_name, key in (LOOK.get("surfaces") or {}).items():
        if key == "photo": val = "var(--photo)"
        elif key in TH: val = R(TH[key])
        else: problems.append(f"look.surfaces.{frame_name}: {key!r} is not a theme colour"); continue
        surf.append(f"--s-{frame_name}:{val}")
    g = LOOK.get("grid") or {}
    root_l = [f"--cols:{int(g.get('columns', 12))}", f"--mg:clamp(16px,{float(g.get('margin', 59)) * 100 / frame:.3f}vw,{g.get('margin', 59)}px)",
              f"--gt:clamp(8px,{float(g.get('gutter', 15)) * 100 / frame:.3f}vw,{g.get('gutter', 15)}px)", f"--cs:{int(LOOK.get('content_start', 4))}",
              f"--ls:{int(LOOK.get('label_span', 3))}", f"--is:{int(LOOK.get('intro_span', 4))}", f"--rw:{LOOK.get('rule', '1px')}",
              f"--grain:{'1' if LOOK.get('grain') else '0'}"] + surf
    roles = list((LOOK.get("type_roles") or {}).keys())
    LOOK_CSS = ":root{" + ";".join(root_l + rules) + "}\n" + "\n".join(f".r-{r}{{font:var(--f-{r});letter-spacing:var(--l-{r});text-transform:var(--c-{r})}}" for r in roles) + "\n"

def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def is_dark(h): r, g, b = rgb(h); return (0.299 * r + 0.587 * g + 0.114 * b) < 150
def slug(n): return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")

# ---------------- page furniture ----------------
_tok = B.get("analytics", {}).get("cloudflare_token", "") if isinstance(B.get("analytics"), dict) else ""
if _tok and not re.fullmatch(r"[0-9a-f]{32}", _tok): problems.append("brand.analytics.cloudflare_token must be 32 hex characters")
BEACON = f"""<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{_tok}"}}'></script>""" if _tok else ""
CH = M["chapters"]
for i, c in enumerate(CH): c["num"] = f"{i:02d}"
SEARCH = []

def head(title, desc, extra=""):
    robots = '<meta name="robots" content="noindex">' if B.get("noindex") else ""
    gf = "&".join("family=" + f.replace(" ", "+") for f in TH.get("google_fonts", []))
    fonts = f'<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?{e(gf)}&amp;display=swap" rel="stylesheet">' if gf else ""
    for wf in WEBFONTS: fonts = f'<link rel="preload" href="{e(wf["src"])}" as="font" type="font/woff2" crossorigin>' + fonts
    return f'''<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · {e(B["name"])} {e(B["title"].lower())}</title><meta name="description" content="{e(desc)}">{robots}{fonts}
<link rel="stylesheet" href="pb.css?v=@V@">{'<link rel="stylesheet" href="digital.css?v=@V@">' if LOOK and "digital.css" not in extra else ""}{extra}<link rel="icon" href="../favicon.ico" sizes="any"></head><body{' class="look"' if LOOK else ""}>'''

def dock_nav():
    """The site's dock menu (navigation-03), shown after the page header, with search added (D-093)."""
    pages = "".join(f'<li><a href="{c["id"]}.html" data-nav-page-word><span class="word">{e(c["title"])}</span></a></li>' for c in CH)
    smalls = [("contents.html", "Contents and status"), ("downloads.html", "Downloads")]
    if B.get("site"): smalls.append((B["site"]["href"], B["site"]["label"]))
    if B.get("credit"): smalls.append((B["credit"]["href"], B["credit"]["label"] + " ↗"))
    sm = "".join(f'<li><a href="{e(h)}" data-nav-social-word><span class="word">{e(t)}</span></a></li>' for h, t in smalls)
    return f'''<div class="pbprog" aria-hidden="true"><i></i></div>
<div class="navigation-03 pbnav" data-navigation-03 data-open="false"><button class="backdrop" type="button" data-nav-backdrop aria-label="Close menu" tabindex="-1"></button>
<nav class="dock" aria-label="Playbook"><div class="menu-shell" id="pb-panel" data-nav-panel aria-hidden="true" inert><div class="surface" data-nav-surface><div class="menu-content" data-nav-content>
<ul class="pages">{pages}</ul><span class="divider" data-nav-divider aria-hidden="true"></span><ul class="socials">{sm}</ul></div></div></div>
<div class="bar"><a class="logo" href="index.html" aria-label="{e(B["name"])} playbook, home">{WM}</a><span class="bar-r"><button class="nsearch" type="button" data-search-open aria-label="Search the playbook">Search</button>
<button class="toggle" type="button" data-nav-toggle aria-label="Open menu" aria-expanded="false" aria-controls="pb-panel"><span class="label-clip" aria-hidden="true"><span class="label-track"><span>Menu</span><span>Close</span></span></span></button></span></div></nav></div>'''

def topbar():
    if LOOK:
        return '<a class="skip" href="#main">Skip to content</a>' + (f'<div class="demo-line">{e(B["demo_line"])}</div>' if B.get("demo_line") else "") + dock_nav()
    links = [(c["id"], c["title"]) for c in CH if c["group"] != "Assets"][:4]
    nav = "".join(f'<a href="{i}.html">{e(t)}</a>' for i, t in links) + '<a href="downloads.html">Downloads</a>' + \
        (f'<a href="{e(B["site"]["href"])}">{e(B["site"]["label"])} ↗</a>' if B.get("site") else "")
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="top"><a class="brand" href="index.html" aria-label="{e(B["name"])} playbook, home">{WM}<span>Playbook</span></a>
<button class="search-btn" type="button" data-search-open><span>Search the playbook</span><kbd>⌘K</kbd></button>
<nav class="toplinks" aria-label="Playbook">{nav}</nav>
<button class="menu-btn" type="button" data-side-toggle aria-expanded="false">{"Index" if LOOK else "Chapters"}</button></header>''' + \
        (f'<div class="demo-line">{e(B["demo_line"])}</div>' if B.get("demo_line") else "")

def sidebar(cur):
    on_c = ' aria-current="page"' if cur == "contents" else ""
    out, group = [f'<aside class="side" data-side><nav aria-label="Chapters"><ol><li><a href="contents.html"{on_c}><b>··</b>Contents and status</a></li>'], None
    for c in CH:
        if c["group"] != group: out.append(f'<li class="grp">{e(c["group"])}</li>'); group = c["group"]
        on = ' aria-current="page"' if cur != "contents" and c["id"] == cur["id"] else ""
        out.append(f'<li><a href="{c["id"]}.html"{on}><b>{c["num"]}</b>{e(c["title"])}</a>')
        if cur != "contents" and c["id"] == cur["id"]:
            out.append('<ol class="secs">' + "".join(f'<li><a href="#{s["id"]}">{e(s.get("nav", s["title"]))}</a></li>' for s in c["sections"]) + "</ol>")
        out.append("</li>")
    out.append(f'</ol></nav><p class="side-foot">Kit {ver}<br>Built from the kit. Never edited by hand.</p></aside>')
    return "".join(out)

DOCKJS = '<script src="js/gsap.min.js"></script><script src="js/CustomEase.min.js"></script><script src="js/dock.js?v=@V@"></script>'
def foot(js=""):
    credit = f' · <a href="{e(B["credit"]["href"])}" target="_blank" rel="noopener">{e(B["credit"]["label"])} ↗</a>' if B.get("credit") else ""
    site = f' · <a href="{e(B["site"]["href"])}">{e(B["site"]["label"])}</a>' if B.get("site") else ""
    band = f'<div class="foot3"><span>{e(B["name"])}</span><span>{e(B["title"])}</span><span>Kit {e(ver)}</span></div>' if LOOK else ""
    return band + f'''<footer class="pbfoot"><div>{WM}</div><p>{e(B.get("demo_line", ""))} {e(B["title"])}, built from the {e(B["name"])} kit {ver}.</p>
<p><a href="downloads.html">Downloads</a>{site}{credit}</p></footer>
<div class="search" data-search hidden><div class="search-box" role="dialog" aria-modal="true" aria-label="Search the playbook">
<input type="search" placeholder="Search the playbook…" data-search-input autocomplete="off"><ol data-search-results></ol>
<p class="search-hint"><kbd>↑</kbd><kbd>↓</kbd> to move, <kbd>↵</kbd> to open, <kbd>esc</kbd> to close</p></div></div>
<div class="toast" data-toast role="status" aria-live="polite"></div>{DOCKJS if LOOK and "dock.js" not in js else ""}<script src="pb.js?v=@V@"></script>{js}{BEACON}</body></html>'''

# ---------------- blocks ----------------
def note(b): return f'<p class="note">{T(b["note"])}</p>' if b.get("note") else ""
def chips(xs): return '<ul class="chips">' + "".join(f"<li>{T(x)}</li>" for x in xs) + "</ul>"
NEEDS = set()

def b_statement(b): return f'<blockquote class="statement{" display" if b.get("size") == "display" else ""}">' + "".join(f'<span class="ln">{T(l)}</span>' for l in b["lines"]) + "</blockquote>" + (f'<p class="tag">{T(b["tag"])}</p>' if b.get("tag") else "")
def b_mark(b): return f'<div class="desc-plate{" dark" if b.get("dark") else ""}">{mark_svg(b["mark"], "desc")}</div>'
def b_marks(b): return '<div class="grid2">' + "".join(b_mark({"mark": m, "dark": b.get("dark")}) for m in b["marks"]) + "</div>"
def b_stairs(b): return '<ol class="stairs">' + "".join(f"<li>{T(w)}</li>" for w in b["items"]) + "</ol>"
def b_cards(b):
    cols = b.get("cols", 3)
    def card(it):
        return '<article class="card mech">' + (f'<span class="num">{e(it["num"])}</span>' if it.get("num") else "") + \
            (f'<span class="eyebrow">{T(it["eyebrow"])}</span>' if it.get("eyebrow") else "") + \
            (f'<h3>{T(it["title"])}</h3>' if it.get("title") else "") + (f'<p>{T(it["text"])}</p>' if it.get("text") else "") + \
            (chips(it["chips"]) if it.get("chips") else "") + "</article>"
    return f'<div class="grid{cols}{" numbered" if b.get("numbered") else ""}">' + "".join(card(i) for i in b["items"]) + "</div>" + note(b)
def b_pair(b):
    n = len(b["items"]); cls = "two big" if n == 2 else "grid3 fit"
    return f'<div class="{cls}">' + "".join(f'<div><span class="eyebrow">{T(i["label"])}</span><p>{T(i["text"])}</p></div>' for i in b["items"]) + "</div>"
def b_callout(b): return f'<div class="fitline"><span class="eyebrow">{T(b["label"])}</span><p>{T(b["text"])}</p></div>'
def b_hero_line(b): return f'<div class="idea" style="--img:url({img(b["image"])})"><p>{T(b["text"])}</p></div>'
def b_persona(b): return '<dl class="persona">' + "".join(f"<div><dt>{T(a)}</dt><dd>{T(d)}</dd></div>" for a, d in b["items"]) + "</dl>" + note(b)
def b_rows(b):
    dd = "<dd class='serif'>" if b.get("serif") else "<dd>"
    return '<dl class="rows">' + "".join(f"<div><dt>{T(a)}</dt>{dd}{T(d)}</dd></div>" for a, d in b["items"]) + "</dl>" + note(b)
def b_people(b):
    out = ""
    for it in b["items"]:
        out += f'<details class="aud" id="{e(it["id"])}"><summary><h3>{T(it["title"])}</h3><p>{T(it["sub"])}</p><span aria-hidden="true">+</span></summary><dl>' + \
            "".join(f"<div><dt>{T(k)}</dt><dd>{T(v)}</dd></div>" for k, v in zip(b["fields"], it["values"])) + "</dl></details>"
    return f'<div class="auds">{out}</div>'
def b_not_say(b):
    a, c = b["head"]
    return f'<table class="stn"><thead><tr><th>{T(a)}</th><th>{T(c)}</th></tr></thead><tbody>' + "".join(f"<tr><td><s>{T(x)}</s></td><td>{T(y)}</td></tr>" for x, y in b["rows"]) + "</tbody></table>"
def b_claims(b):
    return '<ol class="stackclaims">' + "".join(f'<li><b>{T(n)}</b><span>{T(t)}</span><button class="copy" type="button" data-copy="{T(t)}">Copy</button></li>' for n, t in b["items"]) + "</ol>" + note(b)
def b_tags(b): return '<dl class="tags">' + "".join(f"<div><dt>{T(a)}</dt><dd>{T(d)}</dd></div>" for a, d in b["items"]) + "</dl>"
def b_quote(b): return f'<blockquote class="manifesto">{T(b["text"])}' + (f'<span>{T(b["sign"])}</span>' if b.get("sign") else "") + "</blockquote>"
def b_note(b): return f'<p class="note">{T(b["text"])}</p>'
def b_button(b): return f'<p><a class="btn" href="{e(b["href"])}">{T(b["label"])}</a></p>'
def b_image(b): return f'<figure class="shot"><img src="{img(b["src"], b.get("local"))}" alt="{T(b.get("alt", ""))}" loading="lazy"></figure>'
def b_posts(b): return '<div class="posts">' + "".join(f'<figure><img src="img/{e(f)}" alt="{T(c)}" loading="lazy"><figcaption>{T(c)}</figcaption></figure>' for f, c in b["items"]) + "</div>"

def prod_note(p, lower): n = p.get("note", ""); return (n[0].lower() + n[1:]) if lower and n else n
def b_product_notes(b):
    tabs = "".join(f'<button type="button" role="tab" data-tn="{p["id"]}" aria-selected="{str(i == 0).lower()}" style="--t:{p["top"]};--b:{p["bottom"]}">{e(p["name"])}</button>' for i, p in enumerate(PRODUCTS))
    panes = "".join(f'<div class="tn-pane" data-tn-pane="{p["id"]}" style="--t:{p["top"]};--b:{p["bottom"]}"{"" if i == 0 else " hidden"}><p class="tn-note">{e(prod_note(p, b.get("lower")))}</p>'
                    f'<p class="tn-meta">{" · ".join(e(p.get(k, "")) for k in b.get("meta", []))}</p><button class="copy" type="button" data-copy="{e(prod_note(p, b.get("lower")))}">{T(b.get("copy", "Copy"))}</button></div>' for i, p in enumerate(PRODUCTS))
    return f'<div class="tn"><div class="tabs" role="tablist" aria-label="Choose a {e(PLABEL)}">{tabs}</div>{panes}</div>'

def plate_bg(bg): return "" if bg == "photo" else f"background:{bg};"
def b_logo_stage(b):
    btns = "".join(f'<button type="button" data-bg="{e(bg)}" data-fg="{e(fg)}" aria-pressed="{str(i == 0).lower()}">{T(n)}</button>' for i, (n, bg, fg) in enumerate(b["grounds"]))
    k = next((x for x in M["downloads"]["kits"] if x["id"] == b.get("download")), None)
    dl = f'<a class="btn" href="kit/{e(k["file"])}" download>Download the {e(k["title"].lower())}</a>' if k else ""
    return f'<div class="stage" data-stage><div class="stage-art">{WM}</div><div class="stage-ctl"><span class="eyebrow">Try it on</span>{btns}{dl}</div></div>'
def b_logo_scale(b): return '<div class="scale">' + "".join(f'<div style="--w:{w}px"><div class="wmwrap">{WM}</div><span>{w} px</span></div>' for w in b["sizes"]) + "</div>"
def b_logo_plates(b):
    return '<div class="grid4 plates">' + "".join(f'<figure class="plate{" photo" if bg == "photo" else ""}" style="{plate_bg(bg)}color:{fg}"><div class="wmwrap">{WM}</div><figcaption>{T(l)}</figcaption></figure>' for l, bg, fg in b["items"]) + "</div>"
def b_misuse(b):
    grad = WM.replace('fill="currentColor"', 'fill="url(#pbgrad)"').replace(">", '><defs><linearGradient id="pbgrad"><stop offset="0" stop-color="#be4a3c"/><stop offset=".5" stop-color="#e2cb6a"/><stop offset="1" stop-color="#5e7f57"/></linearGradient></defs>', 1)
    def art(k):
        if k == "retype": return f'<span class="retyped">{T(b.get("retype_as", B["name"]))}</span>'
        if k == "gradient": return grad
        if k == "crowd": return WM + f'<i>{T(b.get("crowd_with", ""))}</i>'
        return WM
    return f'<div class="misuse" style="--bad:{e(b.get("bad_colour", "#c00"))}">' + "".join(f'<figure class="mis m-{k}"><div class="wmwrap">{art(k)}</div><figcaption>{T(t)}</figcaption></figure>' for k, t in b["items"]) + "</div>"
def b_clearspace(b): return f'<div class="clear"><div class="wmwrap">{WM}</div></div>'

PALETTE = []
def swatch(name, hexv, use, tag):
    r, g, bb = rgb(hexv); fg = "var(--page)" if is_dark(hexv) else "var(--ink)"
    PALETTE.append((name, hexv))
    return f'''<article class="sw" style="--c:{hexv};--fg:{fg}"><div class="chip"><span>{e(name)}</span>{f"<em>{e(tag)}</em>" if tag else ""}</div>
<div class="sw-b"><p>{e(use)}</p><button type="button" data-copy="{hexv.upper()}">HEX {hexv.upper()}</button><button type="button" data-copy="{r} {g} {bb}">RGB {r} {g} {bb}</button></div></article>'''
def b_swatches(b): return '<div class="sws">' + "".join(swatch(R(n), R(h), R(u), t) for n, h, u, t in b["items"]) + "</div>" + note(b)
def b_ramp(b):
    f = b["from"]; rows = [r for r in md_table(f["md"], f["table"]) if any(r[0].startswith(p) for p in f["prefix"])]
    tally["kit"] += len(rows)
    for r in rows: PALETTE.append((r[0], r[1]))
    return '<div class="ramp">' + "".join(f'<button type="button" data-copy="{r[1].upper()}" style="--c:{r[1]};--fg:{"var(--page)" if is_dark(r[1]) else "var(--ink)"}"><b>{e(r[0])}</b><span>{r[1].upper()}</span><small>{e(r[2] if len(r) > 2 else "")}</small></button>' for r in rows) + "</div>"
def b_product_colours(b):
    out = ""
    for p in PRODUCTS:
        for k in ("swatch", "top", "bottom"): PALETTE.append((f'{p["name"]} {k}', p[k]))
        rnd = f'<img src="{img(p["renders"][0])}" alt="" loading="lazy">' if p.get("renders") else ""
        st = p.get("status", "")
        out += f'''<article class="fc" style="--t:{p['top']};--b:{p['bottom']};--rs:{p.get('render_scale', 1)}"><div class="grad">{rnd}<span>{e(p['name'])}</span></div>
<div class="sw-b"><button type="button" data-copy="{p['swatch'].upper()}">Swatch {p['swatch'].upper()}</button><button type="button" data-copy="{p['top'].upper()}">Top {p['top'].upper()}</button><button type="button" data-copy="{p['bottom'].upper()}">Bottom {p['bottom'].upper()}</button>
<button type="button" data-copy="linear-gradient(180deg, {p['top']} 0%, {p['bottom']} 100%)">Copy CSS gradient</button>{'' if not st or st.startswith('From') else f'<p class="note">{e(st)}</p>'}</div></article>'''
    return f'<div class="grid4 fcs">{out}</div>' + note(b)
def b_contrast(b):
    pick = lambda a: "".join(f'<button type="button" data-{a}="{h}" style="--c:{h}" aria-label="{e(n)}" aria-pressed="false"><i></i>{e(n)}</button>' for n, h in b["palette"])
    return f'''<div class="contrast" data-contrast data-fg="{b["start"][0]}" data-bg="{b["start"][1]}"><div class="cx-prev"><p class="cx-big">Aa</p><p>{T(b["sample"])}</p></div>
<div class="cx-ctl"><span class="eyebrow">Type</span><div class="pick">{pick("fg")}</div><span class="eyebrow">Background</span><div class="pick">{pick("bg")}</div>
<p class="cx-out"><b data-cx-ratio>–</b><span data-cx-verdict></span></p></div></div>'''
def b_faces(b):
    g = "ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp; .,;:?"
    return '<div class="grid2 faces">' + "".join(f'<article class="face {i["face"]}"><span class="eyebrow">{T(i["eyebrow"])}</span><p class="aa">Aa</p><h3>{T(i["name"])}</h3><p>{T(i["text"])}</p><p class="glyphs">{g}</p></article>' for i in b["items"]) + "</div>" + note(b)
def b_type_tester(b):
    data = {"styles": STYLES, "start": b.get("start"), "start_sans": b.get("start_sans")}
    sample = e(M["type"].get("sample", B["strapline"]))
    return f'''<div class="tester" data-tester><script type="application/json" data-styles>{json.dumps(data)}</script><div class="t-ctl"><div class="seg" role="group" aria-label="Face"><button type="button" data-face="serif" aria-pressed="true">{e(next((s["facename"] for s in STYLES if s["face"] == "serif"), "Serif"))}</button><button type="button" data-face="sans" aria-pressed="false">{e(next((s["facename"].replace(" Medium", "") for s in STYLES if s["face"] == "sans"), "Sans"))}</button></div>
<div class="sizes" role="group" aria-label="Size" data-sizes></div><p class="t-spec" data-spec></p></div>
<p class="t-out" contenteditable="true" spellcheck="false" data-out data-sample="{sample}">{sample}</p></div>'''
def b_type_scale(b):
    rows = [s for s in STYLES if not b.get("only") or s["n"] in b["only"]]
    return '<table class="scale-t"><thead><tr><th>Style</th><th>Face</th><th>Size / line / tracking</th><th>Use for</th></tr></thead><tbody>' + \
        "".join(f'<tr data-style="{e(s["n"])}"><th>{e(s["n"])}</th><td>{e(s["facename"])}</td><td>{s["size"]} / {s["lh"]:g}% / {s["tr"]:+g}%</td><td>{e(s["use"])}</td></tr>' for s in rows) + "</tbody></table>"
def b_rules(b): return '<ol class="rules">' + "".join(f"<li>{T(r)}</li>" for r in b["items"]) + "</ol>"
GRID = {}
def b_grid_tool(b):
    GRID.update(b)
    fb = "".join(f'<button type="button" data-w="{w}" data-h="{h}" aria-pressed="{str(i == b.get("start", 0)).lower()}">{T(n)}<small>{w} × {h}</small></button>' for i, (n, w, h) in enumerate(b["formats"]))
    return f'''<div class="gridtool" data-gridtool data-cols="{b["columns"]}" data-rows="{b["rows"]}" data-margin="{b["margin"]}" data-gutter="{b["gutter"]}" data-mark-rows="{b.get("mark_rows", 6)}"><div class="g-ctl"><span class="eyebrow">Format</span><div class="fmts">{fb}</div>
<span class="eyebrow">Show</span><label><input type="checkbox" checked data-show="cols"> Columns and rows</label><label><input type="checkbox" checked data-show="mark"> Wordmark</label>
<dl class="g-read"><div><dt>Margin</dt><dd data-g="m">–</dd></div><div><dt>Gutter</dt><dd data-g="g">–</dd></div><div><dt>Module</dt><dd data-g="mod">–</dd></div></dl></div>
<div class="g-stage"><svg data-gsvg role="img" aria-label="The grid on the chosen format"></svg></div></div>'''
def b_formats_table(b):
    g = GRID
    return '<table class="scale-t"><thead><tr><th>Format</th><th>Size</th><th>Margin</th><th>Gutter</th></tr></thead><tbody>' + \
        "".join(f"<tr><th>{T(n)}</th><td>{w} × {h}</td><td>{round(min(w, h) * g['margin'])} px</td><td>{round(min(w, h) * g['margin'] * g['gutter'])} px</td></tr>" for n, w, h in g["formats"]) + "</tbody></table>"
GALLERY = []
def b_gallery(b):
    items = []
    for s in b["series"]:
        if s.get("from_products"):
            for p in PRODUCTS:
                v = p.get(s["from_products"]); vs = v if isinstance(v, list) else [v] if v else []
                for i, f in enumerate(vs):
                    part = (p.get("parts") or [p["name"]] * len(vs))[i] if i < len(p.get("parts") or []) else p["name"]
                    items.append((s["key"], f, s["caption"].format(name=p["name"], part=part)))
        for f, c in s.get("items", []): items.append((s["key"], f, R(c)))
    GALLERY.extend(items)
    fl = [("all", "All")] + [(s["key"], R(s["label"])) for s in b["series"]]
    out = '<div class="filters" role="group" aria-label="Filter by series">' + "".join(f'<button type="button" data-filter="{k}" aria-pressed="{str(k == "all").lower()}">{e(v)} <small>{sum(1 for g in items if k in ("all", g[0]))}</small></button>' for k, v in fl) + "</div>"
    return out + '<ul class="gallery">' + "".join(f'<li data-series="{s}"><button type="button" data-lb="{img(f)}" data-cap="{e(c)}"><img src="{img(f)}" alt="{e(c)}" loading="lazy"></button><span>{e(c)}</span></li>' for s, f, c in items) + "</ul>"
def b_product_viewer(b):
    tabs = "".join(f'<button type="button" role="tab" data-can="{p["id"]}" aria-selected="{str(i == 0).lower()}">{e(p["name"])}</button>' for i, p in enumerate(PRODUCTS))
    val = lambda p, k: " · ".join(p[k]) if isinstance(p.get(k), list) else (p.get(k, "").upper() if k == "swatch" else p.get(k, ""))
    panes = "".join(f'''<div class="can-pane" data-can-pane="{p['id']}" style="--t:{p['top']};--b:{p['bottom']};--rs:{p.get('render_scale', 1)}"{'' if i == 0 else ' hidden'}>
<div class="angles">{''.join(f'<img src="{img(r)}" alt="{e(p["name"])}, view {n + 1}" loading="lazy">' for n, r in enumerate(p.get("renders", [])))}</div>
<div class="can-info"><p class="tn-note">{e(prod_note(p, True))}</p><dl>{''.join(f'<div><dt>{T(l)}</dt><dd>{e(val(p, k))}</dd></div>' for l, k in b["fields"])}</dl></div></div>''' for i, p in enumerate(PRODUCTS))
    return f'<div class="cans"><div class="tabs" role="tablist" aria-label="Choose a {e(PLABEL)}">{tabs}</div>{panes}</div>' + note(b)

# digital specimens
def b_dock(b):
    NEEDS.add("digital")
    pages = "".join(f'<li><a href="#{e(a)}" data-nav-page-word><span class="word">{T(t)}</span></a></li>' for a, t in b["pages"])
    smalls = "".join(f'<li><a href="{e(a)}" data-nav-social-word><span class="word">{T(t)}</span></a></li>' for a, t in b.get("smalls", []))
    return f'''<div class="dg-frame dg-menu-frame" style="--img:url({img(b["image"])})"><div class="navigation-03 shown" data-navigation-03 data-open="false">
<button class="backdrop" type="button" data-nav-backdrop aria-label="Close menu" tabindex="-1"></button><nav class="dock" aria-label="Menu specimen">
<div class="menu-shell" id="dg-panel" data-nav-panel aria-hidden="true" inert><div class="surface" data-nav-surface><div class="menu-content" data-nav-content>
<ul class="pages">{pages}</ul><span class="divider" data-nav-divider aria-hidden="true"></span><ul class="socials">{smalls}</ul></div></div></div>
<div class="bar"><a class="logo" href="#{e(b["pages"][0][0])}" aria-label="{e(B["name"])}">{WM}</a><button class="toggle" type="button" data-nav-toggle aria-label="Open menu" aria-expanded="false" aria-controls="dg-panel"><span class="label-clip" aria-hidden="true"><span class="label-track"><span>Menu</span><span>Close</span></span></span></button></div>
</nav></div><p class="dg-hint">Press Menu</p></div>''' + (f'<p class="dg-spec"><b>Built from</b>{T(b["spec"])}</p>' if b.get("spec") else "")
def b_product_list(b):
    NEEDS.add("digital")
    def run(n): n = e(n.rstrip(".")); r = "".join(f"<span>{n}</span><i>•</i>" for _ in range(3)); return f'<div class="dtn" aria-hidden="true"><div class="dtnrun">{r}{r}</div></div>'
    bgs = "".join(f'<div class="dbg" data-bg="{p["id"]}" style="background-image:url({img(p["key_visual"])})"></div>' for p in PRODUCTS if p.get("key_visual"))
    lis = "".join(f'<li data-can="{p["id"]}"><button type="button" class="dname"><span>{e(p["name"])}</span><em class="explore">{T(b.get("action", "Explore"))} <i>↗</i></em></button>{run(prod_note(p, True))}</li>' for p in PRODUCTS)
    return f'<div class="dg-frame dg-selt">{bgs}<div class="dveil"></div><h3>{T(b["title"])}</h3><ul>{lis}</ul></div>'
def b_buttons(b):
    NEEDS.add("digital")
    t = b.get("text_link")
    tl = f'<div class="dg-cell"><p class="dtext">{T(t[0])} <a href="{e(t[2])}" target="_blank" rel="noopener">{T(t[1])}</a> {T(t[3])}</p><span>Text link</span></div>' if t else ""
    return f'''<div class="dg-btns"><div class="dg-cell"><a class="dbtn" href="#">{T(b["primary"])}</a><span>Primary</span></div>
<div class="dg-cell dark"><a class="dbtn sap" href="#">{T(b["primary"])}</a><span>Primary on dark</span></div>
<div class="dg-cell dark"><a class="dbtn ghost" href="#">{T(b["ghost"])}</a><span>Ghost on dark</span></div>
<div class="dg-cell dark"><span class="explore show">{T(b["action"])} <i>↗</i></span><span>Action, on a {e(PLABEL)}</span></div>
<div class="dg-cell"><ul class="dlinks">{"".join(f'<li><a href="#"><span>{T(l)}</span></a></li>' for l in b["links"])}</ul><span>Menu links</span></div>{tl}</div>'''
def b_accordion(b):
    NEEDS.add("digital")
    return '<div class="dfaq">' + "".join(f'<details><summary>{T(q)}<span aria-hidden="true">+</span></summary><p>{T(a)}</p></details>' for q, a in b["items"]) + "</div>"
def b_running_line(b):
    NEEDS.add("digital")
    return f'<div class="dg-last"><div class="dtrack">{"".join(f"<span>{T(b["text"])}</span>" for _ in range(4))}</div><a class="dbtn sap" href="#">{T(b["button"])}</a></div>'
def b_ease(b):
    NEEDS.add("digital")
    return f'''<div class="dg-ease" data-ease><svg viewBox="0 0 100 100" aria-hidden="true"><path d="M0 100 C20 30 20 0 100 0" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>
<div class="lanes"><div><span>{T(b["label"])}</span><i class="dot brand"></i></div><div><span>Linear, for comparison</span><i class="dot lin"></i></div></div><button class="dbtn" type="button" data-play>Play</button></div>'''

def b_downloads(b): return "@DOWNLOADS@"

BLOCKS = {k[2:]: v for k, v in globals().items() if k.startswith("b_")}

def section(ch, s):
    global CUR
    CUR = {"n_kit": 0, "n_local": 0, "files": set()}
    lead_r, rule_r = (R(s["lead"]) if s.get("lead") else ""), (R(s["rule"]) if s.get("rule") else "")
    lead, rule = e(lead_r), e(rule_r)
    num = f'{int(ch["num"])}.{ch["sections"].index(s) + 1}'
    body = ""
    for blk in s.get("blocks", []):
        fn = BLOCKS.get(blk["type"])
        if not fn: problems.append(f'Unknown block type "{blk["type"]}" in {ch["id"]}/{s["id"]}'); continue
        body += fn(blk)
    info, CUR = CUR, None
    # decisions named in the section, or listed on it
    txt = json.dumps(s, ensure_ascii=False)
    dids = sorted(set(re.findall(r"D-\d{3}", txt)) | set(s.get("decisions", [])))
    decs = [DECISIONS[d] for d in dids if d in DECISIONS]
    files = sorted(info["files"])
    finfo = {f: fileinfo(f) for f in files}
    open_decs = [d for d in decs if d["state"].lower() in ("proposed", "open", "pending")]
    empty = not body and not lead
    if empty: state = "open"
    elif open_decs: state = "waiting"
    elif info["n_local"] == 0 and files and all(finfo[f]["status"] in SIGNED for f in files): state = "signed"
    elif info["n_local"] and MANIFEST_INFO["status"] in SIGNED and all(finfo[f]["status"] in SIGNED for f in files): state = "signed"
    else: state = "draft"
    label = {"open": "Not written yet", "waiting": f"Waiting on {open_decs[0]['id']}" if open_decs else "Waiting", "signed": "Signed off", "draft": "Draft"}[state]
    SECTIONS.append({"ch": ch["id"], "chn": ch["num"], "cht": ch["title"], "grp": ch["group"], "id": s["id"], "t": s["title"], "num": num, "state": state})
    SEARCH.append({"t": s["title"], "c": ch["title"], "u": f'{ch["id"]}.html#{s["id"]}', "x": norm(lead_r + " " + rule_r)[:220], "n": num})
    # why this?
    src_rows = "".join(f'<li><b>{e(f)}</b><span>{e(finfo[f]["status"])}{" · v" + e(finfo[f]["version"]) if finfo[f]["version"] else ""}{" · updated " + e(finfo[f]["updated"]) if finfo[f]["updated"] else ""}</span></li>' for f in files)
    if info["n_local"]:
        mi = MANIFEST_INFO
        src_rows += f'<li><b>{e(A.manifest)}</b><span>{info["n_local"]} line{"s" if info["n_local"] != 1 else ""} written for the playbook · {e(mi["status"])}{" · updated " + e(mi["updated"]) if mi["updated"] else ""}</span></li>'
    dec_rows = "".join(f'<li><b>{d["id"]}</b><span>{e(d["title"])}</span><small>{e(d["state"])} · {e(d["date"])}{" · " + e(d["by"]) if d["by"] else ""}</small></li>' for d in decs)
    sug = ""
    if B.get("suggest_to"):
        from urllib.parse import quote
        subj = quote(f'{B["name"]} playbook: {ch["title"]} / {s["title"]} ({num})')
        sug = f'<a class="suggest" href="mailto:{e(B["suggest_to"])}?subject={subj}">Suggest a change</a>'
    # The portal (Bathys): an Edit link per section, only once the brand turns it on in its manifest (brand.portal).
    po = B.get("portal") or {}
    if isinstance(po, dict) and po.get("url") and po.get("brand"):
        import re as _re
        from urllib.parse import quote
        pu, pb = str(po["url"]).rstrip("/"), str(po["brand"])
        if not _re.fullmatch(r"https://[a-z0-9.-]+", pu) or not _re.fullmatch(r"[a-z0-9-]{1,40}", pb):
            sys.exit(f"brand.portal must be an https origin and a brand slug, got {pu!r} {pb!r}")
        sug += f'<a class="suggest" href="{e(pu)}/b/{quote(pb)}/edit?c={quote(ch["id"])}&amp;s={quote(s["id"])}" rel="noopener">Edit</a>'
    why = f'''<details class="why"><summary>Why this?</summary><div class="why-b">
<p class="why-sum">{info["n_kit"]} value{"s" if info["n_kit"] != 1 else ""} read from or checked against the kit, {info["n_local"]} line{"s" if info["n_local"] != 1 else ""} written for the playbook.</p>
{f'<span class="eyebrow">Sources</span><ul class="why-l">{src_rows}</ul>' if src_rows else ""}
{f'<span class="eyebrow">Decisions</span><ul class="why-l dec">{dec_rows}</ul>' if dec_rows else ""}</div></details>'''
    meta = f'<div class="sec-meta"><span class="state s-{state}"><i></i>{e(label)}</span>{why}{sug}</div>'
    lr = f'<div class="lr"><p>{lead}</p>' + (f"<p>{rule}</p>" if rule else "") + "</div>" if lead or rule else ""
    first = (s.get("blocks") or [{}])[0].get("type")
    surf = f' data-surface="statement"' if LOOK and first in (LOOK.get("statement_blocks") or ["statement", "quote"]) else ""
    if LOOK:
        lr = (f'<p class="lead r-intro">{lead}</p>' if lead else "") + (f'<p class="rule r-intro">{rule}</p>' if rule else "")
        return f'<section class="sec" id="{s["id"]}"{surf}><div class="sec-h"><div class="lab r-label"><span class="num">{e(ch["title"])} · {num}</span><h2>{e(s["title"])}</h2></div>{lr}{meta}</div><div class="blocks">{body}</div></section>'
    return f'<section class="sec" id="{s["id"]}"><div class="sec-h"><span class="num">{num}</span><h2>{e(s["title"])}</h2>{meta}{lr}</div>{body}</section>'

OUT.mkdir(parents=True, exist_ok=True)
pages = {}
for i, ch in enumerate(CH):
    NEEDS.clear()
    secs = "".join(section(ch, s) for s in ch["sections"])
    prev, nxt = (CH[i - 1] if i else None), (CH[i + 1] if i + 1 < len(CH) else None)
    pn = '<nav class="pn">' + (f'<a href="{prev["id"]}.html"><small>Previous</small>{prev["num"]} {e(prev["title"])}</a>' if prev else "<span></span>") + \
         (f'<a class="nx" href="{nxt["id"]}.html"><small>Next</small>{nxt["num"]} {e(nxt["title"])}</a>' if nxt else "<span></span>") + "</nav>"
    SEARCH.append({"t": ch["title"], "c": "Chapter", "u": f'{ch["id"]}.html', "x": R(ch["blurb"]), "n": ch["num"]})
    extra_css = '<link rel="stylesheet" href="digital.css?v=@V@">' if "digital" in NEEDS else ""
    extra_js = '<script src="js/gsap.min.js"></script><script src="js/CustomEase.min.js"></script><script src="js/dock.js?v=@V@"></script>' if "digital" in NEEDS and not LOOK else ""
    opener = (f'<header class="ch-open"><a class="ch-home" href="index.html" aria-label="{e(B["name"])} playbook, home">{WM}<span>{e(B["title"])}</span></a><h1 class="r-chapter_title">{e(ch["title"])}</h1><ol class="ch-secs r-label">' +
         "".join(f'<li><a href="#{x["id"]}"><span>{int(ch["num"])}.{j + 1}</span>{e(x.get("nav", x["title"]))}</a></li>' for j, x in enumerate(ch["sections"])) +
         f'</ol><p class="ch-blurb r-intro">{T(ch["blurb"])}</p><span class="ch-num r-chapter_numeral" aria-hidden="true">{ch["num"]}</span></header>') if LOOK else ""
    pages[ch["id"]] = head(ch["title"], R(ch["blurb"]), extra_css) + topbar() + opener + '<div class="shell">' + sidebar(ch) + \
        ('<main id="main">' if LOOK else
         f'<main id="main"><header class="ch-hero" style="--img:url({img(ch["image"])})"><div><span class="num">{ch["num"]} · {e(ch["group"])}</span><h1>{e(ch["title"])}</h1><p>{T(ch["blurb"])}</p></div></header>') + \
        secs + pn + "</main></div>" + foot(extra_js)

# ---------------- contents and status ----------------
cnt = {k: sum(1 for x in SECTIONS if x["state"] == k) for k in ("signed", "draft", "waiting", "open")}
rows, group = "", None
for c in CH:
    secs = [x for x in SECTIONS if x["ch"] == c["id"]]
    if c["group"] != group: rows += f'<li class="c-grp">{e(c["group"])}</li>'; group = c["group"]
    sq = "".join(f'<a class="sq q-{x["state"]}" href="{c["id"]}.html#{x["id"]}" title="{e(x["num"] + " " + x["t"])}: {e({"signed": "signed off", "draft": "draft", "waiting": "waiting on a decision", "open": "not written yet"}[x["state"]])}"></a>' for x in secs)
    done = sum(1 for x in secs if x["state"] == "signed")
    rows += f'<li class="c-row"><span class="num">{c["num"]}</span><a class="c-t" href="{c["id"]}.html">{e(c["title"])}</a><span class="c-sq">{sq}</span><span class="c-n">{done}/{len(secs)}</span></li>'
dec_open = [d for d in DECISIONS.values() if d["state"].lower() in ("proposed", "open", "pending")]
dec_html = "".join(f'<li><b>{d["id"]}</b><span>{e(d["title"])}</span><small>{e(d["state"])} · {e(d["date"])}</small></li>' for d in sorted(dec_open, key=lambda d: d["id"], reverse=True)[:12])
legend = "".join(f'<span><i class="sq q-{k}"></i>{cnt[k]} {l}</span>' for k, l in (("signed", "signed off"), ("draft", "draft"), ("waiting", "waiting on a decision"), ("open", "not written yet")))
contents = head("Contents and status", "What the playbook holds and how settled each part is.") + topbar() + '<div class="shell">' + sidebar("contents") + f'''<main id="main"><section class="sec contents">
<div class="sec-h"><span class="num">Contents</span><h1 class="c-h1">Contents and status</h1>
<p class="c-sum">{cnt["signed"]} of {len(SECTIONS)} sections signed off · kit {ver}</p>
<div class="legend">{legend}</div></div>
<ol class="c-list">{rows}</ol>
<p class="note">A section is signed off when every file it draws on is signed off in the kit and it has no open decision. Draft means it can be used, and says so. The squares link to each section. Status is read from the kit at build time, never set by hand.</p>
{f'<h2 class="c-h2">Open decisions</h2><ul class="why-l dec">{dec_html}</ul>' if dec_html else ""}
</section></main></div>''' + foot()

# ---------------- downloads ----------------
KD = OUT / "kit"; KD.mkdir(exist_ok=True)
DL = M.get("downloads", {})
today = datetime.date.today().isoformat()
readme = f'{B["name"]} · {{label}}\n{B.get("demo_line", "")}\nFrom the {B["name"]} kit {ver}, built {today}.\n\n' + DL.get("readme", "")
def zipit(name, files, label):
    with zipfile.ZipFile(KD / name, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", readme.format(label=label))
        for arc, data in files: z.writestr(arc, data)
def ase(colors):
    blocks = b""
    for n, h in colors:
        nm = (n + "\0").encode("utf-16-be"); r_, g_, b_ = [v / 255 for v in rgb(h)]
        body = struct.pack(">H", len(n) + 1) + nm + b"RGB " + struct.pack(">fff", r_, g_, b_) + struct.pack(">H", 2)
        blocks += struct.pack(">HI", 1, len(body)) + body
    return b"ASEF" + struct.pack(">HHI", 1, 0, len(colors)) + blocks
have_rsvg = shutil.which("rsvg-convert")
seen = set(); PAL = [(n, h) for n, h in PALETTE if not (n in seen or seen.add(n))]
cards = []
for k in DL.get("kits", []):
    files = []
    if k["id"] == "logo":
        for key, nm, hx in M["marks"]["tones"]:
            for mk in [m for m in M["marks"] if m not in ("tones",)]:
                s = re.sub(r'fill="#[0-9A-Fa-f]{6}"', f'fill="{hx}"', kitfile(M["marks"][mk]))
                files.append((f"{mk}/svg/{slug(B['name'])}_{mk}_{key}.svg", s))
                if mk == "wordmark" and have_rsvg:
                    files.append((f"{mk}/png/{slug(B['name'])}_{mk}_{key}.png", subprocess.run(["rsvg-convert", "-w", "2400", "-f", "png"], input=s.encode(), capture_output=True).stdout))
        if k.get("badge") and (KIT / k["badge"]).exists():
            sq = Image.open(KIT / k["badge"]).convert("RGB").resize((1200, 1200), Image.LANCZOS)
            bio = io.BytesIO(); sq.save(bio, "PNG", optimize=True); files.append(("badge/badge_square.png", bio.getvalue()))
            m_ = Image.new("L", sq.size, 0); ImageDraw.Draw(m_).ellipse((0, 0, 1199, 1199), fill=255); r_ = sq.convert("RGBA"); r_.putalpha(m_)
            bio = io.BytesIO(); r_.save(bio, "PNG", optimize=True); files.append(("badge/badge_round.png", bio.getvalue()))
        if not have_rsvg: print("Note: rsvg-convert not found, so the logo kit has SVGs only.")
    elif k["id"] == "colour":
        css = ":root{\n" + "".join(f"  --{slug(B['name'])}-{slug(n)}: {h.lower()};\n" for n, h in PAL) + "}\n"
        files = [(f"{slug(B['name'])}-colours.ase", ase(PAL)), (f"{slug(B['name'])}-colours.css", css), (f"{slug(B['name'])}-colours.json", json.dumps({slug(n): h.lower() for n, h in PAL}, indent=2))]
    elif k["id"] == "renders" and IMGDIR:
        for p in PRODUCTS:
            for n, r in enumerate(p.get("renders", []), 1):
                bio = io.BytesIO(); Image.open(IMGDIR / r).save(bio, "PNG", optimize=True)
                files.append((f"{slug(B['name'])}_{slug(p['name'])}_{PLABEL}-render-{n}.png", bio.getvalue()))
    elif k["id"] == "pictures" and IMGDIR:
        files = [(f"{s}/{slug(B['name'])}_{Path(f).stem}{Path(f).suffix}", (IMGDIR / f).read_bytes()) for s, f, c in GALLERY if s in k.get("series", [])]
    if not files: continue
    zipit(k["file"], files, k["title"])
    size = (KD / k["file"]).stat().st_size / 1e6
    cards.append(f'<article class="dl"><div class="dl-img" style="--img:url({img(k["image"])})"></div><div><h3>{T(k["title"])}</h3><p>{T(k["text"])}</p><p class="meta">{e(k["formats"])} · {size:.1f} MB · {len(files)} files</p><a class="btn" href="kit/{e(k["file"])}" download>Download</a></div></article>')
for pid in pages: pages[pid] = pages[pid].replace("@DOWNLOADS@", '<div class="dls">' + "".join(cards) + "</div>")

# ---------------- home ----------------
def pop_art(a):
    if a == "wordmark": return WM, "pop-logo"
    if a == "palette": return '<div class="mini-pal">' + "".join(f'<i style="background:{h}"></i>' for _, h in PAL[:7]) + "</div>", "pop-col"
    if a == "type": return '<p class="pop-aa">Aa</p>', "pop-type"
    return f'<div class="pop-img" style="--img:url({img(a)})"></div>', "pop-pic"
pops = ""
for p in M.get("popular", []):
    art, cls = pop_art(p["art"]); pops += f'<a class="pop {cls}" href="{e(p["to"])}"><div class="pop-art">{art}</div><h3>{T(p["title"])}</h3><p>{T(p["text"])}</p></a>'
chs = "".join(f'<a class="chc" href="{c["id"]}.html"><div class="chc-img" style="--img:url({img(c["image"])})"></div><span class="grp-tag">{e(c["group"])}</span><span class="num">{c["num"]}</span><h3>{e(c["title"])}</h3><p>{T(c["blurb"])}</p></a>' for c in CH)
mos = "".join(f'<div style="--img:url({img(m)})"></div>' for m in B.get("hero_images", []))
hero_look = f'''<section class="lhero"><div class="lh-bg" style="--img:url({img(B.get("hero_images", [TH.get("photo", "")])[0])})"></div>
<div class="lh-top"><span>{e(B["title"])}</span><span>Kit {e(ver)}</span></div><h1 class="lh-wm" aria-label="{e(B["name"])} {e(B["title"].lower())}">{WM}</h1>
<div class="lh-foot"><p class="lh-strap r-statement_small">{T(B["strapline"])}</p>
<button class="search-hero" type="button" data-search-open><span>Search the playbook</span><kbd>⌘K</kbd></button><p class="lh-intro r-intro">{T(B["intro"])}</p></div></section>'''
home = head(B["title"], R(B["strapline"])) + topbar() + f'''<main id="main" class="home">{hero_look if LOOK else ""}{"" if LOOK else '<section class="hhero"><div class="mosaic">' + mos + '</div>'}
{"" if LOOK else f'<div class="hh-txt"><span class="eyebrow">{e(B["title"])} · kit {ver}</span><h1>{T(B["strapline"])}</h1><p>{T(B["intro"])}</p>'}
{"" if LOOK else '<button class="search-big" type="button" data-search-open>Search the playbook <kbd>⌘K</kbd></button></div></section>'}
{f'<section class="wrap"><h2 class="eyebrow">Popular assets</h2><div class="pops">{pops}</div></section>' if pops else ""}
<section class="wrap"><section class="grp-s"><h2 class="eyebrow">Chapters</h2><div class="chs all">{chs}</div></section></section>
<section class="wrap status"><p><b>Kit {ver}</b> · built {today} · {cnt["signed"]} of {len(SECTIONS)} sections signed off · {tally["kit"]} values and lines read from or checked against the kit · <a href="contents.html">Contents and status</a></p></section></main>''' + foot()
pages["index"] = home
pages["contents"] = contents

if problems:
    print("Build stopped:\n  " + "\n  ".join(problems)); sys.exit(1)
if IMGDIR:
    used = set(re.findall(re.escape(IMG) + r"([\w.-]+\.(?:jpg|jpeg|png|webp))", "".join(pages.values())))
    missing = sorted(u for u in used if not (IMGDIR / u).exists())
    if missing: print("Build stopped: pictures missing from --images:\n  " + "\n  ".join(missing)); sys.exit(1)

# ---------------- write ----------------
mute = TH.get("mute", ["#666", "#888", "#bbb", "#ddd"])
root = (f':root{{--ink:{R(TH["ink"])};--page:{R(TH["page"])};--paper:{R(TH["paper"])};--dark:{R(TH["dark"])};--dark2:{R(TH.get("dark2", TH["dark"]))};'
        f'--m7:{mute[0]};--m5:{mute[1]};--m3:{mute[2]};--m1:{mute[3]};--danger:{TH.get("danger", "#c33")};--shade:color-mix(in srgb,var(--ink) 55%,#000);'
        f'--line:color-mix(in srgb,var(--ink) 14%,transparent);--serif:{TH["serif"]};--sans:{TH["sans"]};--radius:{TH.get("radius", "2px")};--ease:{TH.get("ease", "ease")};'
        f'--texture:{"url(" + img(TH["texture"]) + ")" if TH.get("texture") else "none"};--photo:{"url(" + img(TH["photo"]) + ")" if TH.get("photo") else "var(--dark)"}}}\n')
(OUT / "pb.css").write_text(FONTFACE + root + (HERE / "pb.css").read_text() + ("\n/* look (D-093) */\n" + LOOK_CSS + (HERE / "look.css").read_text() if LOOK else ""))
(OUT / "digital.css").write_text((HERE / "digital.css").read_text())
if A.local_images:
    (OUT / "img").mkdir(exist_ok=True)
    for f in Path(A.local_images).iterdir(): shutil.copy(f, OUT / "img" / f.name)
(OUT / "js").mkdir(exist_ok=True)
for f in (HERE / "assets").iterdir(): shutil.copy(f, OUT / "js" / f.name)
js = (HERE / "pb.js").read_text().replace("/*SEARCH*/[]", json.dumps(SEARCH, ensure_ascii=False))
(OUT / "pb.js").write_text(js)
V = hashlib.sha1((OUT / "pb.css").read_bytes() + (OUT / "digital.css").read_bytes() + js.encode()).hexdigest()[:8]
for pid, html_ in pages.items(): (OUT / f"{pid}.html").write_text(html_.replace("@V@", V))
print(f"Playbook built for {B['name']}: {len(pages)} pages, kit {ver}. {tally['kit']} kit values and checked lines, {tally['local']} manifest lines, {len(cards)} download kits.")
