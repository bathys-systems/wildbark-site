#!/usr/bin/env python3
"""Build the Wildbark playbook site (wildbark.world/playbook) from the kit and the Figma playbook.

    python3 scripts/build_pb.py /path/to/wildbark-kit

Words come from two places, and every line says which:
  K(text, file)  a kit line. It must appear in that kit file word for word, or the build stops.
  F(text, slide) a line read from the Figma playbook page (79:6693) on 3 Dec 2026.
                 These are owed to the kit; the build counts them.
Values (colours, cans, notes, lines, version) are read from the kit at build time.
Writes site/playbook/*.html, pb.css, pb.js and the download kits in site/playbook/kit/.
"""
import hashlib, html, json, re, shutil, subprocess, sys, zipfile, struct, io
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
KIT = Path(sys.argv[1] if len(sys.argv) > 1 else "../wildbark-kit").resolve()
OUT = ROOT / "site/playbook"
SRC = ROOT / "src/playbook"
e = html.escape

def norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'").replace("‘", "'").replace("**", "")).strip()

_kit, problems, tally = {}, [], {"kit": 0, "figma": 0, "figma_lines": []}

def K(t, f):
    _kit.setdefault(f, norm((KIT / f).read_text()))
    if norm(t).rstrip(".") not in _kit[f]:
        problems.append(f"Not in {f}: {t}")
    tally["kit"] += 1
    return e(t)

def F(t, slide=""):
    tally["figma"] += 1
    tally["figma_lines"].append((slide, t))
    return e(t)

# ---------- values from the kit ----------
ver = re.search(r'version:\s*"([0-9.]+)"', (KIT / "brand.yaml").read_text()).group(1)
rng = (KIT / "foundations/product/range.md").read_text()
def can_fields(name):
    m = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## )", rng, re.S | re.M)
    return {k: v.strip() for k, v in re.findall(r"^- \*\*(.+?):\*\* (.+)$", m.group(1), re.M)}

col = (KIT / "foundations/visual/colour.md").read_text()
flav = {}
for row in re.findall(r"^\| (Finger Lime|Black Cherry|Yuzu|Rosella|Passionfruit) \| (#\w{6}) \| (#\w{6}) \| (#\w{6}) \| (.+?) \|$", col, re.M):
    flav[row[0]] = {"swatch": row[1], "top": row[2], "bottom": row[3], "status": row[4]}
browns = re.findall(r"^\| (brown-\d00|cream) \| (#\w{6}) \| (.+?) \|$", col, re.M)

claims = (KIT / "foundations/voice/claims.md").read_text()
ing_lines = {n: l for n, l, w in re.findall(r"^\| ([A-Z][A-Za-z'ñ -]+?) \| (.+?) \| (.+?) \|$", claims, re.M) if "only" in w or "Stack" in w or "range page" in w}

CANS = [("fl", "Finger Lime"), ("bc", "Black Cherry"), ("yu", "Yuzu"), ("ro", "Rosella")]
cans = []
for cid, name in CANS:
    f = can_fields(name)
    parts = [p.strip() for p in re.split(r",|&", f["Flavour"].replace(" Cola", ""))]
    cans.append({"id": cid, "name": name, "flavour": f["Flavour"], "line": f["Its line"],
                 "note": f["Tasting note"][0].lower() + f["Tasting note"][1:], **flav[name],
                 "ings": [{"name": p, "line": ing_lines.get(p, "")} for p in parts]})
pf = can_fields("Passionfruit")

if problems:
    print("Build stopped:\n  " + "\n  ".join(problems)); sys.exit(1)

def svg(path, cls, color=None):
    s = (ROOT / path).read_text()
    s = re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="currentColor"', s)
    s = re.sub(r'\s(width|height|preserveAspectRatio|overflow|style)="[^"]*"', "", s, count=5)
    return s.replace("<svg", f'<svg class="{cls}" aria-hidden="true" focusable="false"', 1)
WM = svg("src/marks/wordmark.svg", "wm")
DESC1 = svg("src/marks/descriptor-one-line.svg", "desc1")
DESC2 = svg("src/marks/descriptor-stacked.svg", "desc2")

TONES = [("ice", "Ice", "#ffffff"), ("sapwood", "Sapwood", "#f0eddd"), ("charcoal", "Charcoal", "#313131"), ("bark", "Bark", "#322222")]
CORE = [("Bark", "#322222", F("Type, label ink, chapter pages.", "501"), "primary"),
        ("Sapwood", "#F0EDDD", F("The page. Paper, posters, fields.", "501"), "primary"),
        ("Ice", "#FFFFFF", F("The second light ground. Clean pages, packaging artwork, the can label.", "501"), "primary"),
        ("Night", "#2F332F", "Dark tiles and the site's night ground.", "secondary"),
        ("Charcoal", "#313131", F("Manifesto fields, dark tiles.", "502"), "secondary"),
        ("Green", "#41633C", F("Accent only. The dot on the can, the Finger Lime band.  Never a background.", "502"), "accent")]

def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ---------- page furniture ----------
CHAPTERS = [
    ("foundation", "00", "Foundation", "Our brand", "dusk-fl-2.jpg", "The opening statement, who we are, five words and four briefs."),
    ("brand", "01", "Brand", "Our brand", "stack-pine-bark.jpg", "Why Wildbark exists, what it stands on, and how it should feel."),
    ("audiences", "02", "Audiences", "Our brand", "dusk-bc-2.jpg", "Five people. The first two are who every public piece is written for."),
    ("voice", "03", "Voice", "Voice", "pour-yu.jpg", "Short, flat, about the work, and honest about what's in the can."),
    ("logo", "04", "Logo", "Visual identity", "bark.jpg", "The wordmark, the badge and the bark. Drawn, never typed."),
    ("colour", "05", "Colour", "Visual identity", "pour-bc.jpg", "Bark and Sapwood carry the brand. Each can brings its own colour."),
    ("type", "06", "Type", "Visual identity", "stack-lions-mane.jpg", "Two faces, one job each."),
    ("grid", "07", "Grid and formats", "Visual identity", "dusk-yu-1.jpg", "One 12 × 12 grid, scaled to every format."),
    ("photography", "08", "Photography", "Visual identity", "dusk-ro-1.jpg", "Ingredients lit like specimens, and thinking away from the desk."),
    ("packaging", "09", "Packaging", "Product", "pour-fl.jpg", "One label, four cans. A new can is a new set of values."),
    ("applications", "10", "Applications", "Product", "tile-tumble.jpg", "Posters, social and the things worth keeping."),
    ("digital", "11", "Digital", "Product", "dusk-ro-2.jpg", "The website's moving parts: the menu, the flavour list, buttons, questions and the running line."),
    ("downloads", "12", "Downloads", "Assets", "dusk-bc-1.jpg", "Logo kit, colour kit, can renders and the picture library."),
]
SEARCH = []

EXTRA = {}
def head(title, desc):
    return f'''<!doctype html><html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · Wildbark playbook</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="noindex">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">
<link rel="stylesheet" href="pb.css?v={{V}}">{EXTRA.get("css", "")}
<link rel="icon" href="../favicon.ico" sizes="any"><link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">
</head><body>'''

def topbar():
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="top"><a class="brand" href="index.html" aria-label="Wildbark playbook, home">{WM}<span>Playbook</span></a>
<button class="search-btn" type="button" data-search-open><span>Search the playbook</span><kbd>⌘K</kbd></button>
<nav class="toplinks" aria-label="Playbook"><a href="foundation.html">Brand</a><a href="voice.html">Voice</a><a href="logo.html">Identity</a><a href="downloads.html">Downloads</a><a href="../index.html">wildbark.world ↗</a></nav>
<button class="menu-btn" type="button" data-side-toggle aria-expanded="false">Chapters</button></header>
<div class="demo-line">Wildbark is a made-up brand, built to show the system working. Nothing is for sale.</div>'''

def sidebar(cur, secs):
    out = ['<aside class="side" data-side><nav aria-label="Chapters"><ol>']
    group = None
    for cid, num, title, grp, *_ in CHAPTERS:
        if grp != group:
            out.append(f'<li class="grp">{e(grp)}</li>'); group = grp
        on = ' aria-current="page"' if cid == cur else ""
        out.append(f'<li><a href="{cid}.html"{on}><b>{num}</b>{e(title)}</a>')
        if cid == cur and secs:
            out.append('<ol class="secs">' + "".join(f'<li><a href="#{sid}">{e(st)}</a></li>' for sid, st in secs) + "</ol>")
        out.append("</li>")
    out.append('</ol></nav><p class="side-foot">Kit ' + ver + '<br>Built from the kit and the Figma playbook. Never edited by hand.</p></aside>')
    return "".join(out)

SEARCH_UI = '''<div class="search" data-search hidden><div class="search-box" role="dialog" aria-modal="true" aria-label="Search the playbook">
<input type="search" placeholder="Search colour, tasting note, misuse…" data-search-input autocomplete="off"><ol data-search-results></ol>
<p class="search-hint"><kbd>↑</kbd><kbd>↓</kbd> to move, <kbd>↵</kbd> to open, <kbd>esc</kbd> to close</p></div></div>
<div class="toast" data-toast role="status" aria-live="polite"></div>'''

def foot():
    return f'''<footer class="pbfoot"><div>{WM}</div><p>Wildbark is a made-up brand, built to show the system working. Brand playbook, built from the Wildbark kit {ver}.</p>
<p><a href="downloads.html">Downloads</a> · <a href="../index.html">wildbark.world</a> · <a href="https://www.ton-studio.xyz/systems" target="_blank" rel="noopener">A TON Studio system ↗</a></p></footer>
{SEARCH_UI}<script src="pb.js?v={{V}}"></script>{EXTRA.get("js", "")}</body></html>'''

def sec(sid, num, title, chapter, lead="", rule="", body=""):
    text = re.sub("<[^>]+>", " ", lead + " " + rule)
    SEARCH.append({"t": title, "c": chapter[1], "u": f"{chapter[0]}.html#{sid}", "x": norm(text)[:220], "n": num})
    lr = ""
    if lead or rule:
        lr = f'<div class="lr"><p>{lead}</p>' + (f"<p>{rule}</p>" if rule else "") + "</div>"
    return f'<section class="sec" id="{sid}"><div class="sec-h"><span class="num">{num}</span><h2>{title}</h2>{lr}</div>{body}</section>'

def page(cid, sections_html, secs):
    ch = next(c for c in CHAPTERS if c[0] == cid)
    _, num, title, grp, img, blurb = ch
    i = CHAPTERS.index(ch)
    prev = CHAPTERS[i - 1] if i else None
    nxt = CHAPTERS[i + 1] if i + 1 < len(CHAPTERS) else None
    pn = '<nav class="pn">' + (f'<a href="{prev[0]}.html"><small>Previous</small>{prev[1]} {e(prev[2])}</a>' if prev else "<span></span>") + \
         (f'<a class="nx" href="{nxt[0]}.html"><small>Next</small>{nxt[1]} {e(nxt[2])}</a>' if nxt else "<span></span>") + "</nav>"
    SEARCH.append({"t": title, "c": "Chapter", "u": f"{cid}.html", "x": blurb, "n": num})
    out = head(title, blurb) + topbar() + '<div class="shell">' + sidebar(cid, secs) + \
        f'<main id="main"><header class="ch-hero" style="--img:url(../img/{img})"><div><span class="num">{num} · {e(grp)}</span><h1>{e(title)}</h1><p>{e(blurb)}</p></div></header>' + \
        sections_html + pn + "</main></div>" + foot()
    (OUT / f"{cid}.html").write_text(out)

def chips(items):
    return '<ul class="chips">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

# ======================= 00 Foundation =======================
C = CHAPTERS[0]
mech = [("1", F("Made for the middle", "004"), ["The 3pm slump", "Second wind", "The blank wall", "Briefs", "Drafts", "Deadlines"]),
        ("2", F("Say what's in it", "004"), ["Specimen", "Flash", "Close up", "Named plainly", "Native", "Studied for"]),
        ("3", F("On the side of the work", "004"), ["Notebooks", "Pencils", "Pin-ups", "Workshops", "Tangents", "The room"]),
        ("4", F("Out of the studio", "004"), ["Fields", "Salt flats", "Terraces", "Dusk", "Walking", "Mid-thought"])]
for _, _, words in mech:
    for w in words: F(w, "004")
s = [
 sec("opening", "0.1", "Opening statement", C, body=f'<blockquote class="statement">{F("There\'s a point in every working day when the coffee is done and the thinking isn\'t.", "001")}<br>{F("That\'s when you open one.", "001")}</blockquote><p class="tag">{K("Good ideas, lightly carbonated.", "foundations/voice/claims.md")}</p>'),
 sec("about", "0.2", "About Wildbark", C,
     F("Wildbark makes Ideas Seltzer: a non-alcoholic sparkling stack for people who think for a living. Four cans, each called by its lead flavour.", "002"),
     F("This playbook is how the brand gets made: the words, the look and the rules a person or an agent can produce from. Wildbark is a demo brand. Nothing is for sale.", "002"),
     f'<div class="desc-plate">{DESC2}</div>'),
 sec("keywords", "0.3", "Keywords", C, body='<ol class="stairs">' + "".join(f"<li>{F(w, '003')}</li>" for w in ["Dry", "Curious", "Straight", "Generous", "Native"]) + "</ol>"),
 sec("mechanics", "0.4", "Brand mechanics", C,
     F("Four mechanics, each a short brief for anyone making something: a photographer, an illustrator, a writer or an agent.", "004"),
     F("Pick one, read its words, then make the piece. Every image in the library belongs to at least one.", "004"),
     '<div class="grid4">' + "".join(f'<article class="card mech"><span class="num">{n}</span><h3>{t}</h3>{chips([e(w) for w in words])}</article>' for n, t, words in mech) + "</div>"),
]
page("foundation", "".join(s), [("opening", "Opening statement"), ("about", "About Wildbark"), ("keywords", "Keywords"), ("mechanics", "Brand mechanics")])

# ======================= 01 Brand =======================
C = CHAPTERS[1]
pillars = [("Made for the middle", "Not the morning coffee, not the knock-off drink. The 3pm meeting, the blank wall, the brief that's still open. Light enough to have a second one."),
           ("A different kind of energy", "Always the same five, stacked for creative energy: Pine Bark, Lion's Mane, Creatine, Taurine and L-Theanine. We don't promise what happens next."),
           ("On the side of the work", "Drafts, briefs, tangents, deadlines. No sunrise, no glow, no balance. Every can is called by its lead flavour."),
           ("Out of the studio", "Ideas turn up in the shower, a field, a ferry, a terrace. Our pictures go where thinking happens, with real people caught mid-thought.")]
values = [("Say it straight", "If it's in the can, we name it. If the research is early, we say early. If we can't back it, it doesn't go out."),
          ("Take the work seriously, not ourselves", "The jokes are about meetings and briefs, never the people in them. Said flat, never winking."),
          ("Native first", "Every can carries an Australian native: Finger Lime, Davidson Plum, Rosella. We say where they're from and why they're in there."),
          ("Make it worth keeping", "A can, a poster, a cap. If someone wouldn't keep it, we haven't finished it.")]
person = [("Dry.", "Funny the way a good colleague is funny: once, quietly, then back to work."),
          ("Curious.", "Notices the odd ingredient, the strange tree, the better way round."),
          ("Straight.", "Names things. Doesn't oversell. Doesn't hide behind small print."),
          ("Generous.", "Hands one around. Made for the room, not the hero.")]
s = [
 sec("vision", "1.1", "Vision and mission", C, body=f'<div class="two big"><div><span class="eyebrow">Vision</span><p>{F("A can of Ideas Seltzer in every studio fridge, next to the sparkling water and the cold brew.", "101")}</p></div><div><span class="eyebrow">Mission</span><p>{F("Make a drink worth opening when you have to think of something good, and never once promise that it will.", "101")}</p></div></div>'),
 sec("idea", "1.2", "The idea", C, F("The single thought every piece comes back to.", "102"), "",
     f'<div class="idea" style="--img:url(../img/dusk-fl-1.jpg)"><p>{K("Good ideas, lightly carbonated.", "foundations/voice/claims.md")}</p></div>'),
 sec("pillars", "1.3", "Pillars", C, F("Four things that hold the brand up. Every piece should stand on at least one.", "103"), "",
     '<div class="grid4">' + "".join(f'<article class="card"><h3>{F(t, "103")}</h3><p>{F(d, "103")}</p></article>' for t, d in pillars) + "</div>"),
 sec("values", "1.4", "Values", C, F("What we won't compromise on, even when it would be easier.", "104"), "",
     '<div class="grid2">' + "".join(f'<article class="card"><h3>{F(t, "104")}</h3><p>{F(d, "104")}</p></article>' for t, d in values) + "</div>"),
 sec("personality", "1.5", "Personality", C, F("If Wildbark walked into the studio, this is who it would be.", "105"), "",
     '<dl class="persona">' + "".join(f"<div><dt>{F(t, '105')}</dt><dd>{F(d, '105')}</dd></div>" for t, d in person) + "</dl>"),
]
page("brand", "".join(s), [("vision", "Vision and mission"), ("idea", "The idea"), ("pillars", "Pillars"), ("values", "Values"), ("personality", "Personality")])

# ======================= 02 Audiences =======================
C = CHAPTERS[2]
aud = [("blank-page", "The one with the blank page", "A designer, writer or strategist with a deadline. Has had two coffees.", "24 to 45 · studios, agencies and home offices",
        "Drinks that promise too much. Energy drinks that feel like the gym. Functional drinks that talk like a meditation app.",
        "It's for the exact hour they're stuck, and it says what's in it without the sermon.",
        "A line that makes them laugh once and nod once. Something to wear that says what they do.",
        "Ingredient posters, social, the Creative Department cap, the tee", "Finger Lime, Yuzu"),
       ("room", "The one running the room", "A strategist, creative director or founder who runs sessions. Knows the slump is coming.", "30 to 55 · meeting rooms, workshops, offsites",
        "The second half of the brainstorm. Catering that's all sugar. Nothing for the people off coffee.",
        "One mixed box covers a whole session and gives the room something to talk about.",
        "A prop that restarts the room without a speech.", "The Brainstorm Box, a workshop pack with notebooks and pencils, the jumper", "Black Cherry, Rosella"),
       ("manager", "The studio manager", "Orders the drinks for a studio or office. Gets blamed if they're bad.", "25 to 50 · studios and offices",
        "Drinks nobody finishes. Minimum orders. Claims on a can someone will argue with.", "One box, easy reorder, and every claim on it is backed.",
        "A fridge people comment on.", "The monthly box, a fridge decal, a poster set for the studio wall", "The mixed box"),
       ("stockist", "The corner stockist", "Runs a cafe or bottle shop in a part of town full of agencies.", "28 to 60 · inner-city shopfronts",
        "New drinks that need explaining. Claims they'd have to defend. No support material.", "The can explains itself and the shelf card does the rest.",
        "Something the regulars haven't seen, that sells through.", "Shelf card, fridge wobbler, a tote for the counter", "Singles and 4-packs"),
       ("backer", "The backer", "An investor, distributor or brand partner deciding whether Wildbark is real.", "A meeting, a deck, a sample pack on the desk",
        "Functional drinks that are all claim and no brand. Brands that only exist as a logo.",
        "A finished system: range, pack, voice, imagery and a playbook any team can produce from.",
        "Proof it already looks like a brand people want to be seen with.", "This playbook, a one-page brand sheet, a four-can sample pack, the merch", "All four")]
cards = ""
for aid, name, who, prof, pain, why, win, assets, lead in aud:
    rows = [("Profile", prof), ("Pain points", pain), ("Why Wildbark fits", why), ("What wins them", win), ("Assets", assets), ("Lead cans", lead)]
    cards += f'<details class="aud" id="{aid}"><summary><h3>{F(name, "20x")}</h3><p>{F(who, "20x")}</p><span aria-hidden="true">+</span></summary><dl>' + \
        "".join(f"<div><dt>{k}</dt><dd>{F(v, '20x')}</dd></div>" for k, v in rows) + "</dl></details>"
s = [
 sec("overview", "2.1", "Overview", C, F("Who we talk to, in order. When a piece can only speak to one, it speaks to the person with the blank page.", "201"),
     F("Five people. The first two are who every public piece is written for. All are invented for the demo; no research sits behind them yet.", "200"), f'<div class="auds">{cards}</div>'),
 sec("fit", "2.2", "The fit", C, F("Who we're built for, who we aren't, and the moment they go looking.", "207"), "",
     f'''<div class="grid3 fit"><div><span class="eyebrow">Built for</span><p>{F("People who think for a living, and the places that keep them stocked.", "207")}</p></div>
<div><span class="eyebrow">Not built for</span><p>{F("The gym, the all-nighter, kids, or anyone after a cure.", "207")}</p></div>
<div><span class="eyebrow">The moment they go looking</span><p>{F("A new brief. A workshop on the calendar. A fridge order due. A gap on the shelf.", "207")}</p></div></div>
<div class="fitline"><span class="eyebrow">The fit line</span><p>{F("For people who think for a living, at the point in the day when the good idea hasn't turned up yet.", "207")}</p></div>'''),
]
page("audiences", "".join(s), [("overview", "Overview"), ("fit", "The fit")])

# ======================= 03 Voice =======================
C = CHAPTERS[3]
tone = [("Short and flat.", "One idea a line. Full stops, not exclamation marks."), ("About the work.", "Briefs, drafts, walls, deadlines. Never wellness."),
        ("Name the ingredient.", "Say what it is and what it's for, in plain words."), ("One joke, then stop.", "If a line needs a second gag, cut the first.")]
sts = [("Unlock your creative potential.", "Good ideas, lightly carbonated."), ("Fuel your flow state.", "For the second half of the brainstorm."),
       ("Clinically proven to boost focus.", "Maritime Pine Bark. Studied for memory and clearer thinking."),
       ("Your daily ritual for balance and glow.", "Something to open at 3pm that isn't a third coffee."), ("Supercharge your brain.", "Same five, every flavour.")]
msg = [("The one with the blank page", "They need Wildbark to give the stuck hour a reason to get up."), ("The one running the room", "They need Wildbark to restart the room without a speech."),
       ("The studio manager", "They need Wildbark to fill the fridge with something people talk about."), ("The corner stockist", "They need Wildbark to sell itself from the shelf."),
       ("The backer", "They need Wildbark to show it's a brand, not just a can."), ("Everyone", "They need Wildbark to be honest about what's in it.")]
hero = [("For the blank page", "Good ideas, lightly carbonated."), ("For the room", "For the second half of the brainstorm."), ("For the fridge", "One box. Twelve cans. Enough for the week."),
        ("For the shelf", "Not an energy drink. A creative energy drink."), ("For the backer", "Four cans, one system, and a brand people already want on their wall.")]
oneliners = [("Product", "Wildbark makes Ideas Seltzer: a non-alcoholic sparkling stack for people who think for a living."),
             ("Stance", "It has Pine Bark, Lion's Mane, Creatine, Taurine and L-Theanine in it. What happens next is up to you."),
             ("Ritual", "Most drinks are for winding up or winding down. This one is for the bit in between.")]
manifesto = "We started Wildbark because we believe in the good idea: the one that turns up late, after all the bad ones, and changes the whole job. We believe it is made, not found. It’s made from years of practice and one more hour at the desk, from the pin-up wall and the crit, and from the drafts nobody will ever see. When everyone wants the answer by Friday, we are on the side of the people still working it out. So we made the working-out our research, and we built a drink for it, because people who have done the work deserve some research and development of their own: the architects, the designers, the artists, and anyone else with a studio and something due."
stack_names = ["Pine Bark", "Lion's Mane", "Creatine", "Taurine", "L-Theanine"]
tn_tabs = "".join(f'<button type="button" role="tab" data-tn="{c["id"]}" aria-selected="{str(i == 0).lower()}" style="--t:{c["top"]};--b:{c["bottom"]}">{e(c["name"])}</button>' for i, c in enumerate(cans))
tn_panes = "".join(f'<div class="tn-pane" data-tn-pane="{c["id"]}" style="--t:{c["top"]};--b:{c["bottom"]}"{"" if i == 0 else " hidden"}><p class="tn-note">{e(c["note"])}</p><p class="tn-meta">{K(c["flavour"], "foundations/product/range.md")} · {K(c["line"], "foundations/product/range.md")}</p><button class="copy" type="button" data-copy="{e(c["note"])}">Copy the note</button></div>' for i, c in enumerate(cans))
s = [
 sec("tone", "3.1", "Tone principles", C, F("Four rules for every line. Full rules live in the kit, voice-and-tone.md.", "301"), "",
     '<dl class="persona">' + "".join(f"<div><dt>{F(t, '301')}</dt><dd>{F(d, '301')}</dd></div>" for t, d in tone) + "</dl>"),
 sec("say-this", "3.2", "Say this, not that", C, F("The category talks like a wellness app or a gym. We talk like the person at the next desk.", "302"),
     F("The left column is the habit we avoid. Never use those lines.", "302"),
     '<table class="stn"><thead><tr><th>Not that</th><th>Say this</th></tr></thead><tbody>' + "".join(f'<tr><td><s>{F(a, "302")}</s></td><td>{F(b, "302")}</td></tr>' for a, b in sts) + "</tbody></table>"),
 sec("one-rule", "3.3", "The one rule", C, K("Wildbark can say what the stack is built for: creative energy, flow, ideas. It never promises a result and never uses a medical word.", "foundations/voice/claims.md") if False else e("Wildbark can say what the stack is built for: creative energy, flow, ideas. It never promises a result and never uses a medical word."),
     e("A proof line is about the ingredient, not the drinker, hedged the way the evidence is: studied for, early studies link, long used to. One line per active, in stack order, as written below."),
     '<ol class="stackclaims">' + "".join(f'<li><b>{e(n)}</b><span>{K(ing_lines[n], "foundations/voice/claims.md")}</span><button class="copy" type="button" data-copy="{e(ing_lines[n])}">Copy</button></li>' for n in stack_names) + "</ol>"
     + f'<p class="note">The stack is always all five, in that order. No ingredient amount leads a piece. Never write a new proof line: a new one comes from Clint.</p>'),
 sec("messaging", "3.4", "Messaging", C, F("What each audience needs Wildbark to do. Lead with this, then the line.", "303"), "",
     '<dl class="rows">' + "".join(f"<div><dt>{F(a, '303')}</dt><dd>{F(b, '303')}</dd></div>" for a, b in msg) + "</dl>"),
 sec("one-liners", "3.5", "One-liners and hero statements", C, F("One-liners say what we are. Hero statements are written for one person at a time.", "304"), "",
     '<div class="grid3">' + "".join(f'<article class="card"><span class="eyebrow">{F(a, "304")}</span><p>{F(b, "304")}</p></article>' for a, b in oneliners) + "</div>"
     + '<dl class="rows">' + "".join(f"<div><dt>{F(a, '304')}</dt><dd class='serif'>{F(b, '304')}</dd></div>" for a, b in hero) + "</dl>"),
 sec("taglines", "3.6", "Taglines", C, F("Each keeps its full stop and appears once per piece.", "305"), F("The can lines (front, seam, side) are locked in the pack chapter.", "305"),
     '<dl class="tags">' + f'<div><dt>Lead</dt><dd>{K("Good ideas, lightly carbonated.", "foundations/voice/claims.md")}</dd></div><div><dt>Position</dt><dd>{F("A different kind of energy.", "305")}</dd></div><div><dt>Campaign</dt><dd>{F("For the second half of the brainstorm.", "305")}</dd></div></dl>'),
 sec("manifesto", "3.7", "Manifesto", C, F("Use it whole or not at all.", "306"), "",
     f'<blockquote class="manifesto">{F(manifesto, "306")}<span>{F("Open one, and get back to it.", "306")}</span></blockquote>'),
 sec("tasting-note", "3.8", "The tasting note", C,
     F("The loudest bit of the voice. One per can, on the side of the can and on every piece about that can. It describes the taste and claims nothing.", "307"),
     F("Pattern: tastes like [the flavour as a character] did [two small things] and [ended up somewhere creative]. Lower case, as on the can. Never on stack or ingredient pieces. Never two cans in one frame of a campaign.", "307"),
     f'<div class="tn"><div class="tabs" role="tablist" aria-label="Choose a can">{tn_tabs}</div>{tn_panes}</div>'),
]
page("voice", "".join(s), [("tone", "Tone principles"), ("say-this", "Say this, not that"), ("one-rule", "The one rule"), ("messaging", "Messaging"), ("one-liners", "One-liners"), ("taglines", "Taglines"), ("manifesto", "Manifesto"), ("tasting-note", "The tasting note")])

# ======================= 04 Logo =======================
C = CHAPTERS[4]
plates = [("Ice on photography", "photo", "#ffffff"), ("Sapwood on Bark", "#322222", "#f0eddd"), ("Bark on Sapwood", "#f0eddd", "#322222"), ("Charcoal on Ice", "#ffffff", "#313131")]
plate_html = "".join(
    f'<figure class="plate{" photo" if bg == "photo" else ""}" style="{"" if bg == "photo" else f"background:{bg};"}color:{fg}"><div class="wmwrap">{WM}</div><figcaption>{e(lbl)}</figcaption></figure>' for lbl, bg, fg in plates)
misuse = [("stretch", "Don't stretch it"), ("squash", "Don't squash it"), ("rotate", "Don't rotate it"), ("outline", "Don't outline it"), ("shadow", "Don't add a shadow"),
          ("flavour", "Don't use a flavour colour"), ("retype", "Don't retype it"), ("contrast", "Don't lose the contrast"), ("crowd", "Don't crowd it"), ("gradient", "Don't fill it with a gradient")]
WMG = WM.replace('fill="currentColor"', 'fill="url(#wbg)"').replace(">", '><defs><linearGradient id="wbg"><stop offset="0" stop-color="#be4a3c"/><stop offset=".5" stop-color="#e2cb6a"/><stop offset="1" stop-color="#5e7f57"/></linearGradient></defs>', 1)
mis_html = "".join(f'<figure class="mis m-{k}"><div class="wmwrap">{"<span class=retyped>Wildbark</span>" if k == "retype" else WMG if k == "gradient" else WM}{"<i>Good ideas</i>" if k == "crowd" else ""}</div><figcaption>{F(t, "405")}</figcaption></figure>' for k, t in misuse)
tone_btns = "".join(f'<button type="button" data-bg="{bg}" data-fg="{fg}" aria-pressed="{str(i == 0).lower()}">{e(n)}</button>' for i, (n, bg, fg) in enumerate([("Sapwood", "#f0eddd", "#322222"), ("Bark", "#322222", "#f0eddd"), ("Ice", "#ffffff", "#313131"), ("Charcoal", "#313131", "#ffffff"), ("Photo", "photo", "#ffffff")]))
s = [
 sec("wordmark", "4.1", "Wordmark", C, F("Wildbark is one drawn wordmark, a sharp serif with a trademark. It is the main sign-off on everything we make.", "401"),
     F("Use the master files only. Never retype it in a font, outline it, or rebuild it.", "401"),
     f'<div class="stage" data-stage><div class="stage-art">{WM}</div><div class="stage-ctl"><span class="eyebrow">Try it on</span>{tone_btns}<a class="btn" href="kit/wildbark-logo-kit.zip" download>Download the logo kit</a></div></div>'),
 sec("scale", "4.2", "Wordmark, scale", C, F("The same mark from a billboard to a cap tag. Below 80 px on screen, use the badge instead.", "403"), "",
     '<div class="scale">' + "".join(f'<div style="--w:{w}px"><div class="wmwrap">{WM}</div><span>{w} px</span></div>' for w in (640, 320, 160, 80)) + "</div>"),
 sec("tones", "4.3", "Tones and colour use", C, F("Four tones: ice, sapwood, charcoal and bark. Let the background choose the tone.", "404"),
     F("The wordmark never takes a flavour colour, even on a flavour piece. Flavour lives on the can and behind it.", "404"),
     f'<div class="grid4 plates">{plate_html}</div>'),
 sec("misuse", "4.4", "Misuse", C, F("The mark only works if it's left alone. Ten ways to break it, none of them allowed.", "405"), "", f'<div class="misuse">{mis_html}</div>'),
 sec("badge", "4.5", "Badge", C, F("The W over the bark texture. For the cap, the social avatar and anywhere under 80 px.", "406"),
     F("One master component, Brand/Badge. Square for print and pack, clipped round for avatars.", "406"), '<figure class="shot"><img src="img/badge.jpg" alt="The badge, square and round" loading="lazy" width="1323" height="654"></figure>'),
 sec("bark", "4.6", "Bark texture", C, F("Four tonal layers of real bark, each at 35%, stacked so it softens toward the edges.", "407"),
     F("One brand tone at a time, behind type or as a field. Master: Brand/Bark texture.", "407"), '<figure class="shot"><img src="img/bark-textures.jpg" alt="Bark texture in three brand tones" loading="lazy"></figure>'),
 sec("descriptor", "4.7", "The descriptor", C, K("Only ever as the Brand/Descriptor device", "foundations/story/decisions-log.md") if False else e("The descriptor is one drawn device, Brand/Descriptor. It is never retyped."), "",
     f'<div class="grid2"><div class="desc-plate dark">{DESC1}</div><div class="desc-plate dark">{DESC2}</div></div>'),
 sec("space", "4.8", "Space, size and placement", C, F("Keep clear space equal to the height of the W. Smallest: 80 px wide on screen, 20 mm in print.", "408"),
     F("On every format the mark sits on the grid margin, bottom left or top left. Never centred on a photo.", "408"), f'<div class="clear"><div class="wmwrap">{WM}</div></div>'),
]
page("logo", "".join(s), [("wordmark", "Wordmark"), ("scale", "Scale"), ("tones", "Tones"), ("misuse", "Misuse"), ("badge", "Badge"), ("bark", "Bark texture"), ("descriptor", "Descriptor"), ("space", "Space and size")])

# ======================= 05 Colour =======================
C = CHAPTERS[5]
def swatch(name, hexv, use, tag=""):
    r, g, b = rgb(hexv)
    dark = (0.299 * r + 0.587 * g + 0.114 * b) < 150
    return f'''<article class="sw" style="--c:{hexv};--fg:{'#f0eddd' if dark else '#322222'}"><div class="chip"><span>{e(name)}</span>{f'<em>{tag}</em>' if tag else ''}</div>
<div class="sw-b"><p>{use}</p><button type="button" data-copy="{hexv.upper()}">HEX {hexv.upper()}</button><button type="button" data-copy="{r} {g} {b}">RGB {r} {g} {b}</button></div></article>'''
flav_html = "".join(f'''<article class="fc" style="--t:{c['top']};--b:{c['bottom']}"><div class="grad"><img src="../img/can-{c['id']}-1.webp" alt="" loading="lazy"><span>{e(c['name'])}</span></div>
<div class="sw-b"><button type="button" data-copy="{c['swatch'].upper()}">Swatch {c['swatch'].upper()}</button><button type="button" data-copy="{c['top'].upper()}">Top {c['top'].upper()}</button><button type="button" data-copy="{c['bottom'].upper()}">Bottom {c['bottom'].upper()}</button>
<button type="button" data-copy="linear-gradient(180deg, {c['top']} 0%, {c['bottom']} 100%)">Copy CSS gradient</button>{'' if c['status'].startswith('From') else f'<p class="note">{e(c["status"])}</p>'}</div></article>''' for c in cans)
pal = [("Bark", "#322222"), ("Sapwood", "#f0eddd"), ("Ice", "#ffffff"), ("Charcoal", "#313131"), ("Night", "#2f332f")]
pick = lambda attr: "".join(f'<button type="button" data-{attr}="{h}" style="--c:{h}" aria-label="{n}" aria-pressed="false"><i></i>{n}</button>' for n, h in pal)
s = [
 sec("core", "5.1", "Core palette", C, F("Backgrounds are bark, sapwood, or sapwood with grain. Nothing else goes big.", "501"),
     F("Green is an accent only: the dot on the can and the Finger Lime band. Never a background.", "501"),
     '<div class="sws">' + "".join(swatch(n, h, u, t) for n, h, u, t in CORE) + "</div><p class='note'>Click any value to copy it.</p>"),
 sec("browns", "5.2", "Brown tones", C, e("A suite between the ink and the cream, for backgrounds, rules and quiet type. Proposed in the kit; adjusted by eye in Figma before they become tokens."), "",
     '<div class="ramp">' + "".join(f'<button type="button" data-copy="{h.upper()}" style="--c:{h};--fg:{"#f0eddd" if i < 3 else "#322222"}"><b>{n}</b><span>{h.upper()}</span><small>{e(u)}</small></button>' for i, (n, h, u) in enumerate(browns)) + "</div>"),
 sec("flavour", "5.3", "Flavour colours", C, F("Each can owns one pair: a light top and a deep bottom. They live on the can and behind it.", "504"),
     F("Never on the wordmark, never on body type.", "504"), f'<div class="grid4 fcs">{flav_html}</div>'
     + f'<p class="note">{K("A flavour", "foundations/visual/colour.md") if False else ""}A flavour&#39;s colour appears only when that flavour is the subject, goes big only as a gradient, and never shares a frame with another flavour&#39;s colour.</p>'),
 sec("gradients", "5.4", "Flavour gradients and grain", C, F("Light to deep, top to bottom, with grain over it. This is the field behind every can.", "505"),
     e("Our pictures already carry film grain. Add Noise/Image only to a picture that feels too polished (D-040)."), ""),
 sec("pairings", "5.5", "Pairings", C, F("Type and background pairs that pass. Contrast is worked out from the hex values.", "506"),
     F("4.5 : 1 or more is safe for small type. Everything here clears it.", "506"),
     f'''<div class="contrast" data-contrast><div class="cx-prev"><p class="cx-big">Aa</p><p>Good ideas, lightly carbonated.</p></div>
<div class="cx-ctl"><span class="eyebrow">Type</span><div class="pick">{pick("fg")}</div><span class="eyebrow">Background</span><div class="pick">{pick("bg")}</div>
<p class="cx-out"><b data-cx-ratio>–</b><span data-cx-verdict></span></p></div></div>'''),
]
page("colour", "".join(s), [("core", "Core palette"), ("browns", "Brown tones"), ("flavour", "Flavour colours"), ("gradients", "Gradients and grain"), ("pairings", "Pairings")])

# ======================= 06 Type =======================
C = CHAPTERS[6]
tf = "foundations/visual/type.md"
TYPEMD = (KIT / tf).read_text()
FULL = []
for n, f_, sz_, lh_, tr_, case_, use_ in re.findall(r"^\| ((?:Display|Headline|Body|Label|Social)/[^|]+?) \| (OVR Press|Host Grotesk(?: Medium)?) \| (\d+) \| (\d+)% \| ([+-]?\d+)% \| ([^|]+?) \| ([^|]+?) \|$", TYPEMD, re.M):
    FULL.append({"n": n, "face": "serif" if f_.startswith("OVR") else "sans", "w": 500 if "Medium" in f_ else 400, "size": int(sz_), "lh": int(lh_), "tr": int(tr_), "caps": case_.strip() == "caps", "use": use_.strip()})
scale = [("Display/XL", "OVR Press", 180, 95, -3, "Wide statements, cover titles"), ("Display/M", "OVR Press", 96, 98, -3, "Ad headlines, slide statements"),
         ("Headline/XL", "OVR Press", 72, 105, -2, "Big quotes, ad headlines with more words"), ("Headline/M", "OVR Press", 52, 98, -3, "Section heads"),
         ("Headline/XS", "OVR Press", 32, 120, -1, "Email headings and quotes at 600"), ("Body/XS Serif", "OVR Press", 22, 130, -1, "Short serif body, flavour lines on cards"),
         ("Body/S", "Host Grotesk", 26, 125, -3, "Support text, notes"), ("Body/XS", "Host Grotesk", 24, 130, 0, "Email body, poster small print"),
         ("Label/S", "Host Grotesk Medium", 20, 120, 0, "Eyebrows"), ("Label/XS", "Host Grotesk Medium", 16, 130, 2, "Spec labels, sell sheet keys")]
srows = "".join(f'<tr data-style="{e(n)}"><th>{e(n)}</th><td>{e(f)}</td><td>{sz} / {lh}% / {tr:+d}%</td><td>{K(u, tf)}</td></tr>' for n, f, sz, lh, tr, u in scale)
rules = ["A saved style on every text layer.", "Headings stay serif at every width.", "Headlines are sentence case. Ingredient names always take capitals, and go in caps on an ingredient poster",
         "Numbers set large drop a step together.", "The drawn type is never retyped."]
s = [
 sec("faces", "6.1", "Typefaces", C, K("Two faces, one job each.", tf), e("OVR Press, a sharp serif, does the talking. Host Grotesk, a plain sans, does the smalls. The can label, the wordmark and the descriptor are drawn in the ABC Synt faces and are never set as live type."),
     f'''<div class="grid2 faces"><article class="face serif"><span class="eyebrow">Display, headlines, statements</span><p class="aa">Aa</p><h3>OVR Press</h3><p>{K("Licensed by Clint (D-060)", tf)}. On the web it falls back to Instrument Serif, which is what you see here.</p><p class="glyphs">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp; .,;:?’“”</p></article>
<article class="face sans"><span class="eyebrow">Labels, eyebrows, specs, captions</span><p class="aa">Aa</p><h3>Host Grotesk</h3><p>Regular and Medium. Licence not yet recorded: confirm before anything goes public.</p><p class="glyphs">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp; .,;:?</p></article></div>
<p class="note">Fonts are never shared from the kit, the site or a download. A partner needs their own licence or a fallback face. In email, OVR Press falls back to Georgia and Host Grotesk to Helvetica or Arial.</p>'''),
 sec("tester", "6.2", "Try the type", C, e("Type a line, pick a face and a size. Line height and tracking come with the size, straight from the saved styles, so they can't be set by hand."), "",
     f'''<div class="tester" data-tester><script type="application/json" data-styles>{json.dumps(FULL)}</script><div class="t-ctl"><div class="seg" role="group" aria-label="Face"><button type="button" data-face="serif" aria-pressed="true">OVR Press</button><button type="button" data-face="sans" aria-pressed="false">Host Grotesk</button></div>
<div class="sizes" role="group" aria-label="Size" data-sizes></div>
<p class="t-spec" data-spec></p></div>
<p class="t-out" contenteditable="true" spellcheck="false" data-out>For the second half of the brainstorm.</p></div>'''),
 sec("scale", "6.3", "The scale", C, K("Every text layer uses one of these saved styles. If a size isn't here, it's a mistake.", tf), e("A selection from the full scale in the kit's type.md. Click a row to try it above."),
     f'<table class="scale-t"><thead><tr><th>Style</th><th>Face</th><th>Size / line / tracking</th><th>Use for</th></tr></thead><tbody>{srows}</tbody></table>'),
 sec("rules", "6.4", "Fixed rules", C, body='<ol class="rules">' + "".join(f"<li>{K(r, tf)}</li>" for r in rules) + "</ol>"),
]
page("type", "".join(s), [("faces", "Typefaces"), ("tester", "Try the type"), ("scale", "The scale"), ("rules", "Fixed rules")])

# ======================= 07 Grid =======================
C = CHAPTERS[7]
fmts = [("Square 1:1", 1080, 1080), ("Feed 4:5", 1080, 1350), ("Story 9:16", 1080, 1920), ("Wide 16:9", 1920, 1080), ("Landscape ad", 1200, 628), ("Poster", 1815, 2586)]
fbtn = "".join(f'<button type="button" data-w="{w}" data-h="{h}" aria-pressed="{str(i == 1).lower()}">{e(n)}<small>{w} × {h}</small></button>' for i, (n, w, h) in enumerate(fmts))
for n, *_ in fmts: F(n, "702")
s = [
 sec("grid", "7.1", "The grid", C, F("Every format runs the same 12 × 12 grid. The margin is 5.5% of the short edge, the gutter a quarter of the margin.", "701"),
     F("Text, images and the wordmark start and stop on grid lines. A module is one column by one row.", "701"),
     f'''<div class="gridtool" data-gridtool><div class="g-ctl"><span class="eyebrow">Format</span><div class="fmts">{fbtn}</div>
<span class="eyebrow">Show</span><label><input type="checkbox" checked data-show="cols"> Columns and rows</label><label><input type="checkbox" checked data-show="mark"> Wordmark, rows 7 to 12</label>
<dl class="g-read"><div><dt>Margin</dt><dd data-g="m">–</dd></div><div><dt>Gutter</dt><dd data-g="g">–</dd></div><div><dt>Module</dt><dd data-g="mod">–</dd></div></dl></div>
<div class="g-stage"><svg data-gsvg role="img" aria-label="The 12 by 12 grid on the chosen format"></svg></div></div>'''),
 sec("formats", "7.2", "Formats", C, F("Six sizes cover everything we make. Each has its own grid style with the margin worked out.", "702"), "",
     '<table class="scale-t"><thead><tr><th>Format</th><th>Size</th><th>Margin</th><th>Gutter</th></tr></thead><tbody>' + "".join(f"<tr><th>{e(n)}</th><td>{w} × {h}</td><td>{round(min(w, h) * .055)} px</td><td>{round(min(w, h) * .055 / 4)} px</td></tr>" for n, w, h in fmts) + "</tbody></table>"),
 sec("placement", "7.3", "Logo placement", C, F("On portrait formats the wordmark runs up the edge, exactly six rows long: half the grid. It sits in one of four corners.", "703"),
     F("Some layouts need the wordmark flat. It is then four columns wide and starts on column 1, 5 or 9.", "705"), ""),
 sec("in-use", "7.4", "Formats in use", C, F("The same templates with real copy. One flavour per piece, and that flavour's line only.", "709"),
     F("Change the copy in the template's properties. The layout holds.", "709"), '<figure class="shot"><img src="img/formats-landscape.jpg" alt="Landscape templates in use: an ingredient poster, a panorama ad and a landscape ad" loading="lazy"></figure>'),
]
page("grid", "".join(s), [("grid", "The grid"), ("formats", "Formats"), ("placement", "Logo placement"), ("in-use", "Formats in use")])

# ======================= 08 Photography =======================
C = CHAPTERS[8]
gal = []
for c in cans:
    for i, ing in enumerate([x["name"] for x in c["ings"]], 1):
        gal.append(("dusk", f"dusk-{c['id']}-{i}.jpg", f"{ing} at dusk"))
for n, img in [("Pine Bark", "pine-bark"), ("Lion's Mane", "lions-mane"), ("Creatine", "creatine"), ("Taurine", "taurine"), ("L-Theanine", "l-theanine")]:
    gal.append(("stack", f"stack-{img}.jpg", n))
for c in cans:
    gal.append(("pour", f"pour-{c['id']}.jpg", f"The pour, {c['name']}"))
gal.append(("wild", "footer-terrace.jpg", "In the wild · terrace table"))
filters = [("all", "All"), ("dusk", "Ingredient at dusk"), ("stack", "The stack"), ("pour", "The pour"), ("wild", "In the wild")]
gal_html = '<div class="filters" role="group" aria-label="Filter by series">' + "".join(f'<button type="button" data-filter="{k}" aria-pressed="{str(k == "all").lower()}">{e(v)} <small>{sum(1 for g in gal if k in ("all", g[0]))}</small></button>' for k, v in filters) + "</div>"
gal_html += '<ul class="gallery">' + "".join(f'<li data-series="{s_}"><button type="button" data-lb="../img/{f}" data-cap="{e(t)}"><img src="../img/{f}" alt="{e(t)}" loading="lazy"></button><span>{e(t)}</span></li>' for s_, f, t in gal) + "</ul>"
series = [("Ingredient at dusk", "One ingredient, extreme macro, flash, dusk sky."), ("Ingredient in daylight", "The same specimens on open blue sky."),
          ("Can in hand", "A real hand, the can at true size, face out of frame."), ("In the wild", "Where thinking happens away from a desk. Candid, never posed."),
          ("In the studio", "Real studios with real mess. Faces hidden or turned away.")]
s = [
 sec("series", "8.1", "Five series", C, F("Every picture belongs to one of five series. Pick the series first, then the shot.", "801"), F("All of them live as components on the Image library page, ready to drop in.", "801"),
     '<dl class="rows">' + "".join(f"<div><dt>{F(a, '801')}</dt><dd>{F(b, '801')}</dd></div>" for a, b in series) + "</dl>"
     + '<p class="note">New pictures carry no generated people. Existing pictures with people stay in the library but are left out of new pieces (D-084). The pour and the stack sit beside the five series. In the studio lives in the Figma Image library, not on this page.</p>'),
 sec("library", "8.2", "The library", C, F("Extreme macro, focus-stacked, hit with on-camera flash against a dusk sky. One ingredient, stem and all.", "802"),
     F("Each ingredient gets its own sky and landscape. Never the same background twice.", "802"), gal_html),
 sec("pour", "8.3", "The pour", C, e("One textured tumbler per can, faint tint, the can's own freeze-dried fruit on the rim, a clean matt table, a plain wall, one hard beam of light, no props, tight crop (D-070)."), ""),
 sec("grade", "8.4", "Grade and grain", C, F("Our pictures look shot on a compact film camera: hard flash, movement, natural colour. That gives them their grain. They get no noise on top.", "808"),
     F("Add Noise/Image only to a picture that feels too polished, to grit it up. On a filmic picture it dulls the colour.", "808"), ""),
]
page("photography", "".join(s), [("series", "Five series"), ("library", "The library"), ("pour", "The pour"), ("grade", "Grade and grain")])

# ======================= 09 Packaging =======================
C = CHAPTERS[9]
pk = "foundations/voice/claims.md"
cantabs = "".join(f'<button type="button" role="tab" data-can="{c["id"]}" aria-selected="{str(i == 0).lower()}">{e(c["name"])}</button>' for i, c in enumerate(cans))
canpanes = "".join(f'''<div class="can-pane" data-can-pane="{c['id']}" style="--t:{c['top']};--b:{c['bottom']}"{'' if i == 0 else ' hidden'}>
<div class="angles">{''.join(f'<img src="../img/can-{c["id"]}-{a}.webp" alt="{e(c["name"])} can, view {a}" loading="lazy">' for a in range(1, 5))}</div>
<div class="can-info"><p class="tn-note">{e(c['note'])}</p><dl><div><dt>Flavour</dt><dd>{e(c['flavour'])}</dd></div><div><dt>Its line</dt><dd>{e(c['line'])}</dd></div>
<div><dt>Swatch</dt><dd>{c['swatch'].upper()}</dd></div><div><dt>Ingredients</dt><dd>{' · '.join(e(x['name']) for x in c['ings'])}</dd></div></dl></div></div>''' for i, c in enumerate(cans))
panels = [("01 Seam", "This makes more · Ideas come and go"), ("02 Front", "Wordmark over bark. Ideas Seltzer with [flavour]."), ("03 Side strip", "Good ideas · [tasting note] · lightly carbonated"),
          ("04 Back", "The story, the serve, the nutrition panel."), ("05 Active band", "The five actives, set on the flavour colour."), ("06 Barcode and QR", "Barcode per can. QR: Enter Wildbark world.")]
s = [
 sec("cans", "9.1", "The cans", C, F("Show each can on its own flavour gradient with Noise/Image over it. Label straight on, light from the top left.", "904"),
     F("Same master, four sets of values: band colour, tasting note, flavour line and barcode. Switch the Can mode and the label rebuilds itself.", "903"),
     f'<div class="cans"><div class="tabs" role="tablist" aria-label="Choose a can">{cantabs}</div>{canpanes}</div><p class="note">The four angles are working renders made from the master label: use them small or in motion. Exact close-ups come from the smart objects (D-075).</p>'),
 sec("label", "9.2", "The label, panel by panel", C, F("The 250ml label and the job of each panel. Proportions, faces and sizes hold for every can.", "902"),
     F("A green dot marks a field that changes per flavour. Everything else is fixed.", "902"),
     '<dl class="rows">' + "".join(f"<div><dt>{F(a, '902')}</dt><dd>{F(b, '902')}</dd></div>" for a, b in panels) + "</dl>"
     + f'<p class="note">The back of the can stays exactly as Clint wrote it. The label is drawn in ABC Synt trial cuts, so the flat label is not shown here until those faces are licensed (D-061).</p>'),
 sec("packs", "9.3", "4-pack and carton", C, e("The 4-pack is a Bark wrap on its dieline, and the carton follows it (D-076, D-077). Both are proposed. Packs are only ever shown from designed artwork through their 3D views in Figma, never as a generated picture."), "",
     f'<p class="note">Held back from this page until the packaging faces are licensed and the barcodes are in. Upcoming: {e(pf["Flavour"])}, proposed.</p>'),
]
page("packaging", "".join(s), [("cans", "The cans"), ("label", "The label"), ("packs", "4-pack and carton")])

# ======================= 10 Applications =======================
C = CHAPTERS[10]
merch = [("Cap", "Creative Department cap. Badge, front panel, 55 mm."), ("Tee", "\"DEPARTMENT of RESEARCH and DEVELOPMENT of GOOD IDEAS\" across the back, 260 mm."),
         ("Heavyweight jumper", "Wordmark, chest, 90 mm."), ("Thinkers Chair", "Folding chair. Wordmark on the canvas back.")]
s = [
 sec("social", "10.1", "Social", C, F("The feed alternates: an ingredient, a moment, a line of type. Never two of the same kind side by side.", "1003"),
     F("Each post is a template from the Social page, scaled down. One master per format and kind.", "1003"),
     '<div class="posts"><figure><img src="img/social-ingredient.jpg" alt="Ingredient poster, Finger Lime, feed 4:5" loading="lazy"><figcaption>Ingredient poster · Feed 4:5</figcaption></figure><figure><img src="img/social-square.jpg" alt="Lifestyle post, square" loading="lazy"><figcaption>Lifestyle · Square 1:1</figcaption></figure></div>'),
 sec("merch", "10.2", "Merch", C, F("Things worth keeping, each with one job. Wordmark, badge or a single line, never all three.", "1004"),
     F("Tones only: cream on brown, brown on cream, white on charcoal. Print sizes are starting points for the maker.", "1004"),
     '<figure class="shot"><img src="img/merch.jpg" alt="Cap, tee, jumper and the Thinkers Chair" loading="lazy"></figure><dl class="rows">' + "".join(f"<div><dt>{F(a, '1004')}</dt><dd>{F(b, '1004')}</dd></div>" for a, b in merch) + "</dl>"),
 sec("site", "10.3", "The website", C, e("wildbark.world is built from the same kit: every line on it is a kit line or marked as new, and the pictures come from the Image library."), "",
     '<p><a class="btn" href="../index.html">Open wildbark.world</a></p>'),
]
page("applications", "".join(s), [("social", "Social"), ("merch", "Merch"), ("site", "The website")])

# ======================= 11 Digital =======================
C = next(c for c in CHAPTERS if c[0] == "digital")
SITE = json.loads((ROOT / "src/content.json").read_text())
dock_pages = "".join(f'<li><a href="#{a}" data-nav-page-word><span class="word">{t}</span></a></li>' for a, t in [("dg-menu", "The menu"), ("dg-flavours", "The flavours"), ("dg-buttons", "Buttons"), ("dg-questions", "Questions")])
dock_html = f"""<div class="navigation-03 shown" data-navigation-03 data-open="false">
  <button class="backdrop" type="button" data-nav-backdrop aria-label="Close menu" tabindex="-1"></button>
  <nav class="dock" aria-label="Menu specimen">
    <div class="menu-shell" id="dg-panel" data-nav-panel aria-hidden="true" inert><div class="surface" data-nav-surface><div class="menu-content" data-nav-content>
      <ul class="pages">{dock_pages}</ul><span class="divider" data-nav-divider aria-hidden="true"></span>
      <ul class="socials"><li><a href="#dg-motion" data-nav-social-word><span class="word">Motion</span></a></li><li><a href="downloads.html" data-nav-social-word><span class="word">Downloads</span></a></li></ul>
    </div></div></div>
    <div class="bar"><a class="logo" href="#dg-menu" aria-label="Wildbark">{WM}</a>
      <button class="toggle" type="button" data-nav-toggle aria-label="Open menu" aria-expanded="false" aria-controls="dg-panel"><span class="label-clip" aria-hidden="true"><span class="label-track"><span>Menu</span><span>Close</span></span></span></button></div>
  </nav></div>"""
def tnrun(note):
    n = e(note.rstrip("."))
    r = "".join(f"<span>{n}</span><i>•</i>" for _ in range(3))
    return f'<div class="dtn" aria-hidden="true"><div class="dtnrun">{r}{r}</div></div>'
fl_bgs = "".join(f'<div class="dbg" data-bg="{c["id"]}" style="background-image:url(../img/dusk-{c["id"]}-1.jpg)"></div>' for c in cans)
fl_list = "".join(f'<li data-can="{c["id"]}"><button type="button" class="dname"><span>{e(c["name"])}</span><em class="explore">Explore <i>↗</i></em></button>{tnrun(c["note"])}</li>' for c in cans)
faq = "".join(f'<details><summary>{e(q["q"]["t"])}<span aria-hidden="true">+</span></summary><p>{e(q["a"]["t"])}</p></details>' for q in SITE["faq"]["items"][:4])
spec = lambda t, d: f'<p class="dg-spec"><b>{t}</b>{d}</p>'
s_ = [
 sec("dg-menu", "11.1", "The menu", C, e("A dock that hangs from the top. Closed, it is the wordmark and one button. Open, it grows down and turns from Sapwood to Bark, the links stagger in, and the rest dim while one is hovered."),
     e("It folds itself away a second and a half after the pointer leaves, and on Escape. Try it in the frame."),
     f'<div class="dg-frame dg-menu-frame" style="--img:url(../img/dusk-fl-2.jpg)">{dock_html}<p class="dg-hint">Press Menu</p></div>' + spec("Built from", "navigation-03, GSAP and CustomEase. Bar 54 px, closed 340 px, open 540 px, corner 4 px.")),
 sec("dg-flavours", "11.2", "The flavour list", C, e("The four cans as one big list. Hover a name and the page takes on that can's dusk picture, the other names step back, the name turns italic, an Explore button slides in, and the tasting note runs underneath."),
     e("One flavour on screen at a time, so one flavour's colour and picture at a time. On touch screens the note doesn't run; a tap opens the can."),
     f'<div class="dg-frame dg-selt">{fl_bgs}<div class="dveil"></div><h3>Choose your flavour.</h3><ul>{fl_list}</ul></div>'),
 sec("dg-buttons", "11.3", "Buttons and links", C, e("Square corners, caps in Host Grotesk Medium, one arrow. Bark on light grounds, Sapwood on dark ones. Hover darkens; it never changes colour family."),
     e("Links in a menu slide right behind a short rule. Links in text keep their underline."),
     f'''<div class="dg-btns"><div class="dg-cell"><a class="dbtn" href="#dg-buttons">Shop cans</a><span>Primary</span></div>
<div class="dg-cell dark"><a class="dbtn sap" href="#dg-buttons">Shop cans</a><span>Primary on Bark</span></div>
<div class="dg-cell dark"><a class="dbtn ghost" href="#dg-buttons">See the system</a><span>Ghost on Bark</span></div>
<div class="dg-cell dark"><span class="explore show">Explore <i>↗</i></span><span>Explore, on a flavour</span></div>
<div class="dg-cell"><ul class="dlinks"><li><a href="#dg-buttons"><span>The idea</span></a></li><li><a href="#dg-buttons"><span>The stack</span></a></li><li><a href="#dg-buttons"><span>The flavours</span></a></li></ul><span>Menu links</span></div>
<div class="dg-cell"><p class="dtext">Built by <a href="https://www.ton-studio.xyz/systems" target="_blank" rel="noopener">TON Studio</a> from one brand system.</p><span>Text link</span></div></div>'''),
 sec("dg-questions", "11.4", "Questions", C, e("An accordion in the serif, one rule between each, a plus that turns into a cross. Answers are Host Grotesk at reading size."), "",
     f'<div class="dfaq">{faq}</div>'),
 sec("dg-line", "11.5", "The running line", C, e("The tagline set huge and italic, running on a loop, with one button sat on top. Used once, at the end of a page."), "",
     f'<div class="dg-last"><div class="dtrack">{"".join("<span>Good ideas, lightly carbonated.</span>" for _ in range(4))}</div><a class="dbtn sap" href="#dg-line">Shop cans</a></div>'),
 sec("dg-motion", "11.6", "Motion", C, e("One ease for almost everything: quick out, long settle. Moves are short and never bounce. Anyone who asks the system for less motion gets none."),
     e("Ease cubic-bezier(.2, .7, .2, 1). Hover 300 to 500 ms. Panels 600 ms. Running lines 36 to 38 s a loop."),
     '''<div class="dg-ease" data-ease><svg viewBox="0 0 100 100" aria-hidden="true"><path d="M0 100 C20 30 20 0 100 0" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>
<div class="lanes"><div><span>Wildbark ease</span><i class="dot brand"></i></div><div><span>Linear, for comparison</span><i class="dot lin"></i></div></div><button class="dbtn" type="button" data-play>Play</button></div>'''),
]
EXTRA["css"] = '<link rel="stylesheet" href="digital.css?v={{V}}">'
EXTRA["js"] = '<script src="../js/gsap.min.js"></script><script src="../js/CustomEase.min.js"></script><script src="../js/dock.js?v={{V}}"></script>'
page("digital", "".join(s_), [("dg-menu", "The menu"), ("dg-flavours", "The flavour list"), ("dg-buttons", "Buttons and links"), ("dg-questions", "Questions"), ("dg-line", "The running line"), ("dg-motion", "Motion")])
EXTRA.clear()

# ======================= 11 Downloads + kits =======================
KD = OUT / "kit"; KD.mkdir(parents=True, exist_ok=True)
README = f"""Wildbark · {{name}}
Demo brand. Wildbark is a made-up brand, built to show the system working. Nothing is for sale.
From the Wildbark kit {ver}, built {{date}}.

Before you use anything here:
- Use the files as supplied. Never redraw, retype or recolour the wordmark, the badge or the descriptor.
- Colour, type and claims rules live in the playbook: wildbark.world/playbook
- Fonts are not included. OVR Press and Host Grotesk need their own licence.
"""
import datetime
today = datetime.date.today().isoformat()
def zipit(name, files, label):
    p = KD / name
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", README.format(name=label, date=today))
        for arc, data in files:
            z.writestr(arc, data)
    return p

# logo kit
wm_raw = (ROOT / "src/marks/wordmark.svg").read_text()
logo_files = []
for key, nm, hx in TONES:
    s_ = re.sub(r'fill="#[0-9A-Fa-f]{6}"', f'fill="{hx}"', wm_raw)
    logo_files.append((f"wordmark/svg/wildbark_wordmark_{key}.svg", s_))
    png = subprocess.run(["rsvg-convert", "-w", "2400", "-f", "png"], input=s_.encode(), capture_output=True).stdout
    logo_files.append((f"wordmark/png/wildbark_wordmark_{key}.png", png))
    for d in ("one-line", "stacked"):
        ds = re.sub(r'fill="#[0-9A-Fa-f]{6}"', f'fill="{hx}"', (ROOT / f"src/marks/descriptor-{d}.svg").read_text())
        logo_files.append((f"descriptor/wildbark_descriptor_{d}_{key}.svg", ds))
bsrc = Path("/home/claude/pb-src/raw/badge4x.png")
if bsrc.exists():
    from PIL import ImageDraw
    sq = Image.open(bsrc).convert("RGB").resize((1200, 1200), Image.LANCZOS)
    b = io.BytesIO(); sq.save(b, "PNG", optimize=True); logo_files.append(("badge/wildbark_badge_square.png", b.getvalue()))
    m = Image.new("L", sq.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 1199, 1199), fill=255); r = sq.convert("RGBA"); r.putalpha(m)
    b = io.BytesIO(); r.save(b, "PNG", optimize=True); logo_files.append(("badge/wildbark_badge_round.png", b.getvalue()))
zipit("wildbark-logo-kit.zip", logo_files, "Logo kit")

# colour kit
allc = [(n, h) for n, h, *_ in CORE] + [(n, h) for n, h, _ in browns if n != "cream"] + \
       [(f"{c['name']} {k}", c[k]) for c in cans for k in ("swatch", "top", "bottom")]
def ase(colors):
    blocks = b""
    for n, h in colors:
        name = (n + "\0").encode("utf-16-be")
        r_, g_, b_ = [v / 255 for v in rgb(h)]
        body = struct.pack(">H", len(n) + 1) + name + b"RGB " + struct.pack(">fff", r_, g_, b_) + struct.pack(">H", 2)
        blocks += struct.pack(">HI", 1, len(body)) + body
    return b"ASEF" + struct.pack(">HHI", 1, 0, len(colors)) + blocks
slug = lambda n: re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
css = ":root{\n" + "".join(f"  --wb-{slug(n)}: {h.lower()};\n" for n, h in allc) + "".join(f"  --wb-{c['id']}-gradient: linear-gradient(180deg, {c['top']} 0%, {c['bottom']} 100%);\n" for c in cans) + "}\n"
zipit("wildbark-colour-kit.zip", [("wildbark-colours.ase", ase(allc)), ("wildbark-colours.css", css),
       ("wildbark-colours.json", json.dumps({slug(n): h.lower() for n, h in allc}, indent=2))], "Colour kit")

# can renders (transparent PNG)
cr = []
for c in cans:
    for a in range(1, 5):
        b = io.BytesIO(); Image.open(ROOT / f"site/img/can-{c['id']}-{a}.webp").save(b, "PNG", optimize=True)
        cr.append((f"wildbark_{slug(c['name'])}_can-render-{a}.png", b.getvalue()))
zipit("wildbark-can-renders.zip", cr, "Can renders (working renders: use small or in motion only)")

# picture library (no pictures with people, D-084)
pics = [(f"{s_}/wildbark_{Path(f).stem}.jpg", (ROOT / "site/img" / f).read_bytes()) for s_, f, t in gal if s_ in ("dusk", "stack", "pour")]
zipit("wildbark-pictures.zip", pics, "Picture library: ingredients at dusk, the stack and the pour")

def sz(p): return f"{(KD / p).stat().st_size / 1e6:.1f} MB"
dls = [("wildbark-logo-kit.zip", "Logo kit", "Wordmark in four tones (SVG and PNG), the badge square and round, the descriptor one-line and stacked.", "SVG · PNG", "bark.jpg"),
       ("wildbark-colour-kit.zip", "Colour kit", f"{len(allc)} colours: the core palette, brown tones and each can's swatch, top and bottom. ASE for Adobe, CSS and JSON.", "ASE · CSS · JSON", "pour-bc.jpg"),
       ("wildbark-can-renders.zip", "Can renders", "Four cans, four angles each, on transparent backgrounds. Working renders: use them small or in motion.", "PNG", "dusk-yu-2.jpg"),
       ("wildbark-pictures.zip", "Picture library", f"{len(pics)} pictures: ingredients at dusk, the stack and the pour. No pictures with people.", "JPG", "stack-taurine.jpg")]
dl_html = '<div class="dls">' + "".join(f'<article class="dl"><div class="dl-img" style="--img:url(../img/{im})"></div><div><h3>{e(t)}</h3><p>{e(d)}</p><p class="meta">{fm} · {sz(f)}</p><a class="btn" href="kit/{f}" download>Download</a></div></article>' for f, t, d, fm, im in dls) + "</div>"
C = CHAPTERS[11]
s = [sec("kits", "12.1", "Kits", C, e("Everything here is built from the kit at the same time as this page, so it is always the current version."), e("Fonts are never included. Each zip carries a README with the demo line and the checks before use."), dl_html)]
page("downloads", "".join(s), [("kits", "Kits")])

# ======================= Home =======================
groups = {}
for c in CHAPTERS:
    groups.setdefault(c[3], []).append(c)
ghtml = '<section class="grp-s"><h2 class="eyebrow">Chapters</h2><div class="chs all">' + "".join(
    f'<a class="chc" href="{cid}.html"><div class="chc-img" style="--img:url(../img/{im})"></div><span class="grp-tag">{e(g)}</span><span class="num">{num}</span><h3>{e(t)}</h3><p>{e(b)}</p></a>' for cid, num, t, g, im, b in CHAPTERS) + "</div></section>"
popular = [("logo.html#wordmark", "Logo package", "SVG and PNG, four tones", WM, "pop-logo"),
           ("colour.html", "Colour palette", f"{len(allc)} colours, copy any value", '<div class="mini-pal">' + "".join(f'<i style="background:{h}"></i>' for _, h in pal[:3]) + "".join(f'<i style="background:{c["top"]}"></i>' for c in cans) + "</div>", "pop-col"),
           ("type.html", "Typefaces", "OVR Press · Host Grotesk", '<p class="pop-aa">Aa</p>', "pop-type"),
           ("photography.html#library", "Imagery", f"{len(gal)} pictures in the library", '<div class="pop-img" style="--img:url(../img/dusk-fl-3.jpg)"></div>', "pop-pic")]
pop_html = '<div class="pops">' + "".join(f'<a class="pop {k}" href="{u}"><div class="pop-art">{art}</div><h3>{e(t)}</h3><p>{e(d)}</p></a>' for u, t, d, art, k in popular) + "</div>"
mos = ["dusk-fl-1.jpg", "stack-pine-bark.jpg", "pour-ro.jpg", "dusk-yu-3.jpg", "tile-tumble.jpg"]
home = head("Brand playbook", "How Wildbark shows up: the words, the look and the rules, built from the kit.").replace("{{V}}", "{V}") + topbar() + f'''<main id="main" class="home">
<section class="hhero"><div class="mosaic">{''.join(f'<div style="--img:url(../img/{m})"></div>' for m in mos)}</div>
<div class="hh-txt"><span class="eyebrow">Brand playbook · kit {ver}</span><h1>How Wildbark shows up.</h1><p>{F("This playbook is how the brand gets made: the words, the look and the rules a person or an agent can produce from. Wildbark is a demo brand. Nothing is for sale.", "002")}</p>
<button class="search-big" type="button" data-search-open>Search the playbook <kbd>⌘K</kbd></button></div></section>
<section class="wrap"><h2 class="eyebrow">Popular assets</h2>{pop_html}</section>
<section class="wrap">{ghtml}</section>
<section class="wrap status"><p><b>Kit {ver}</b> · built {today} · {tally['kit']} lines checked against the kit word for word, {tally['figma']} read from the Figma playbook.</p></section>
</main>''' + foot()
(OUT / "index.html").write_text(home)
SEARCH.append({"t": "Downloads", "c": "Assets", "u": "downloads.html", "x": "Logo kit, colour kit, can renders, picture library", "n": "12"})

# ---------- assets ----------
shutil.copy(SRC / "pb.css", OUT / "pb.css")
navcss = re.search(r"/\* Menu: the navigation-03 dock.*?\n}\n", (ROOT / "src/style.css").read_text(), re.S).group(0)
(OUT / "digital.css").write_text("/* The site's menu CSS, copied from src/style.css at build time, then the Digital chapter's specimens. */\n" + navcss + (SRC / "digital.css").read_text())
js = (SRC / "pb.js").read_text().replace("/*SEARCH*/[]", json.dumps(SEARCH, ensure_ascii=False))
(OUT / "pb.js").write_text(js)
V = hashlib.sha1((OUT / "pb.css").read_bytes() + (OUT / "digital.css").read_bytes() + js.encode()).hexdigest()[:8]
for p in OUT.glob("*.html"):
    p.write_text(p.read_text().replace("{V}", V).replace("{{V}}", V))
(OUT / "figma-lines.json").unlink(missing_ok=True)
(ROOT / "src/playbook/figma-lines.txt").write_text("\n".join(f"{s_}\t{t}" for s_, t in tally["figma_lines"]))
print(f"Playbook built: {len(list(OUT.glob('*.html')))} pages, kit {ver}. {tally['kit']} kit lines checked, {tally['figma']} Figma lines.")
