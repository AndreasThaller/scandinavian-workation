#!/usr/bin/env python3
"""Baut aus 01_Manuskript/*/draft.md eine EPUB-Review-Fassung (ohne externe Pakete).

Aufruf:  python3 -I Export/build_epub.py
Ausgabe: Export/Workation-im-Wohnmobil_Review.epub

Pro Kapitel werden Kopf-Metadaten (Status/Quelle/...) und alles ab
"## Offene Punkte" (Prüfplan, Entscheidungsprotokoll) weggelassen.
Prüfmarker im Text (`[QUELLE PRÜFEN]` usw.) bleiben sichtbar und sind farbig hinterlegt.
"""
import re, sys, zipfile, uuid, html, datetime, pathlib, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "01_Manuskript"
RELEASE = "--release" in sys.argv
OHNE_COVER = "--ohne-cover" in sys.argv   # Buchblock für KDP-Taschenbuch: das Cover wird dort separat hochgeladen
IMPRESSUM = ROOT / "Export" / "impressum.md"   # nicht im Git (enthält die Anschrift)
OUT = ROOT / "Export" / (("release/Workation-im-Wohnmobil_ohne-Cover.epub" if OHNE_COVER else "release/Workation-im-Wohnmobil.epub") if RELEASE else "Workation-im-Wohnmobil_Review.epub")
TITLE = "Workation im Wohnmobil – Skandinavien als Homeoffice"
SUBTITLE = "Mobiles Arbeiten im Camper – der Praxisguide fürs Arbeiten unterwegs in Norwegen und Schweden, mit Abstecher nach Finnland"
SUB = "" if RELEASE else "Review-Fassung (Entwurf)"
AUTHOR = "Andreas Thaller"
STAMP = datetime.date.today().isoformat()

# Kapitelvignetten: Kapitel 00..09 -> Illustrationen/vignette_01..10.png
ILLU = ROOT / "Illustrationen"
COVER = ROOT / "05_Cover" / "Entwurf" / "Cover_Front_Entwurf.jpg"
GRAU = "/System/Library/ColorSync/Profiles/Generic Gray Gamma 2.2 Profile.icc"
ALT = (
    "Ein älteres Alkoven-Wohnmobil fährt auf einer schmalen Straße der tief stehenden Sonne entgegen.",
    "Laptop auf dem Tisch der Dinette, im Fenster ein See mit Wald.",
    "Reisepass, Kompass, Papiere und Stift auf einem Tisch.",
    "Flache Satellitenantenne auf der Heckbox des Wohnmobils.",
    "Das Alkoven-Wohnmobil von der Seite.",
    "Karte Skandinaviens mit der gestrichelt eingezeichneten Reiseroute.",
    "Zwei Personen arbeiten an der Dinette, unter dem Tisch schläft ein Hund.",
    "Das Wohnmobil auf dem Autodeck einer Fähre.",
    "Klemmbrett mit Checkliste, Stift und Kaffeebecher.",
    "Blick vom Fahrersitz in den linken Außenspiegel.",
)

def jpeg(src, qualitaet, kante=None, profil=None):
    """JPEG-Kopie über macOS sips; kante begrenzt die lange Seite. Das Original bleibt unverändert."""
    with tempfile.TemporaryDirectory() as td:
        out = pathlib.Path(td) / "v.jpg"
        cmd = ["sips"] + (["-m", profil] if profil else []) + (["-Z", str(kante)] if kante else [])
        subprocess.run(cmd + ["-s", "format", "jpeg", "-s", "formatOptions", str(qualitaet), str(src), "--out", str(out)],
                       check=True, capture_output=True)
        return out.read_bytes()

def graustufen(nr, qualitaet=85, kante=None):
    """Vignette als Graustufen-JPEG."""
    src = ILLU / f"vignette_{nr:02d}.png"
    if not src.exists():
        sys.exit(f"Abbruch: {src} fehlt.")
    return jpeg(src, qualitaet, kante, GRAU)

def mit_vignette(body, nr, pfad):
    """Setzt die Vignette direkt unter die Kapitelüberschrift."""
    klasse = "vignette karte" if nr == 6 else "vignette"
    bild = f'<div class="{klasse}"><img src="{pfad}" alt="{html.escape(ALT[nr - 1])}"/></div>'
    if "</h1>" not in body:
        sys.exit(f"Abbruch: Kapitel zu Vignette {nr} hat keine Überschrift.")
    return body.replace("</h1>", "</h1>\n" + bild, 1)

META = ("Status:", "Quelle:", "Recherche:", "Route:", "Vorlagen:")

def esc(s): return html.escape(s, quote=False)

def inline(s):
    codes = []
    def keep(m):
        codes.append(m.group(1)); return f"\u0000{len(codes)-1}\u0000"
    s = re.sub(r"`([^`]+)`", keep, s)
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"&lt;(https?://[^&\s]+)&gt;", r'<a href="\1">\1</a>', s)
    s = re.sub(r"\u0000(\d+)\u0000", lambda m: '<code class="marker">' + esc(codes[int(m.group(1))]) + "</code>", s)
    return s

def blocks(lines):
    out = []; i = 0; n = len(lines)
    while i < n:
        l = lines[i]
        if not l.strip(): i += 1; continue
        if re.match(r"^-{3,}\s*$", l): out.append("<hr/>"); i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)$", l)
        if m:
            lv = len(m.group(1)); out.append(f"<h{lv}>{inline(m.group(2))}</h{lv}>"); i += 1; continue
        if l.startswith(">"):
            q = []
            while i < n and lines[i].startswith(">"):
                q.append(re.sub(r"^>\s?", "", lines[i])); i += 1
            out.append("<blockquote>" + "\n".join(blocks(q)) + "</blockquote>"); continue
        if l.lstrip().startswith("|"):
            t = []
            while i < n and lines[i].lstrip().startswith("|"): t.append(lines[i]); i += 1
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in t]
            rows = [r for r in rows if not all(re.match(r"^:?-{2,}:?$", c) for c in r if c) or not any(r)]
            rows = [r for r in rows if not (all(re.match(r"^:?-{2,}:?$", c) for c in r if c) and any(r))]
            h = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"
            for r in rows[1:]: h += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(h + "</tbody></table>"); continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", l)
        if m:
            ordered = m.group(2)[0].isdigit(); items = []
            while i < n:
                mm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", lines[i])
                if mm: items.append(mm.group(3)); i += 1
                elif lines[i].startswith("  ") and lines[i].strip() and items: items[-1] += " " + lines[i].strip(); i += 1
                else: break
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        p = []
        while i < n and lines[i].strip() and not re.match(r"^(#{1,4}\s|>|\||-{3,}\s*$|\s*([-*]|\d+\.)\s+)", lines[i]):
            p.append(lines[i].strip()); i += 1
        if not p: p = [lines[i].strip()]; i += 1
        out.append("<p>" + inline(" ".join(p)) + "</p>")
    return out

def chapter_lines(path):
    txt = path.read_text(encoding="utf-8")
    txt = re.split(r"\n---\s*\n+\s*## Offene Punkte", txt)[0]
    lines = txt.split("\n"); res = []; seen_first_hr = False
    for l in lines:
        if l.startswith(META): continue
        if not seen_first_hr and re.match(r"^-{3,}\s*$", l): seen_first_hr = True; continue
        res.append(l)
    return res

def xhtml(title, body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="de" xml:lang="de">\n'
            f'<head><meta charset="utf-8"/><title>{esc(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
            f'<body>\n{body}\n</body></html>')

CSS = """
body { font-family: serif; line-height: 1.5; margin: 0 5%; }
h1 { font-size: 1.7em; margin: 1.2em 0 .6em; page-break-before: always; line-height: 1.2; }
h2 { font-size: 1.35em; margin: 1.4em 0 .4em; line-height: 1.25; }
h3 { font-size: 1.1em; margin: 1.2em 0 .3em; }
p { margin: .6em 0; text-align: left; }
blockquote { margin: 1em 0; padding: .1em 1em; border-left: .25em solid #999; background: #f3f3f3; }
blockquote p { margin: .5em 0; }
ul, ol { margin: .5em 0 .5em 1.3em; padding: 0; }
li { margin: .25em 0; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; font-size: .9em; }
th, td { border: 1px solid #bbb; padding: .3em .4em; vertical-align: top; }
th { background: #e8e8e8; }
hr { border: 0; border-top: 1px solid #aaa; margin: 1.5em 0; }
code.marker { font-family: sans-serif; font-size: .8em; background: #fff2b3; padding: 0 .2em; }
.titlepage { text-align: center; margin-top: 30%; }
.titlepage h1 { page-break-before: avoid; font-size: 2em; }
.titlepage p { text-align: center; }
.vignette { text-align: center; margin: .5em 0 1.5em; }
.vignette img { width: 100%; max-width: 40em; height: auto; }
.karte img { width: 70%; }
.cover { text-align: center; margin: 0; }
.cover img { max-width: 100%; max-height: 100%; }
"""

def impressum_html():
    """Impressumsseite für die Release-Fassung; ohne vollständige Angaben wird nicht gebaut."""
    if not IMPRESSUM.exists():
        sys.exit("Abbruch: Export/impressum.md fehlt (Vorlage: Export/impressum.vorlage.md).")
    txt = IMPRESSUM.read_text(encoding="utf-8")
    if "<<" in txt:
        sys.exit("Abbruch: Export/impressum.md enthält noch Platzhalter <<…>>.")
    out = []
    for para in re.split(r"\n\s*\n", txt.strip()):
        if para.startswith("## "): out.append(f"<h2>{inline(para[3:])}</h2>")
        else: out.append("<p>" + "<br/>".join(inline(l.strip()) for l in para.split("\n")) + "</p>")
    return "\n".join(out)

def main():
    imp = impressum_html() if RELEASE else None
    OUT.parent.mkdir(exist_ok=True)
    items = []  # (id, file, title, body)
    tp = (f'<div class="titlepage"><h1>{esc(TITLE)}</h1>'
          f'<p>{esc(SUBTITLE)}</p>'
          + ('' if RELEASE else f'<p><em>{esc(SUB)} · Stand {STAMP}</em></p>') + f'<p>{esc(AUTHOR)}</p>'
          '</div>')
    # Cover nur in der Review-Fassung: bei KDP wird es separat hochgeladen und wäre sonst doppelt.
    bilder = []  # (id, Datei, Daten, properties)
    if not OHNE_COVER:
        bilder.append(("coverbild", "img/cover.jpg", jpeg(COVER, 80, 1600), "cover-image"))
        items.append(("cover", "cover.xhtml", "Cover",
                      f'<div class="cover"><img src="img/cover.jpg" alt="Cover: {esc(TITLE)}"/></div>'))
    items.append(("titel", "titel.xhtml", "Titel", tp))
    if imp: items.append(("impressum", "impressum.xhtml", "Impressum", imp.replace("<h1>", "<h2>").replace("</h1>", "</h2>")))
    for d in sorted(p for p in SRC.iterdir() if p.is_dir()):
        f = d / "draft.md"
        if not f.exists(): continue
        body = "\n".join(blocks(chapter_lines(f)))
        m = re.search(r"<h1>(.*?)</h1>", body)
        title = re.sub(r"<[^>]+>", "", m.group(1)) if m else d.name
        cid = "k" + d.name.split("_")[0]
        nr = int(d.name.split("_")[0]) + 1
        datei = f"img/vignette_{nr:02d}.jpg"
        bilder.append((f"v{nr:02d}", datei, graustufen(nr, 70, 1200), ""))
        items.append((cid, cid + ".xhtml", title, mit_vignette(body, nr, datei)))
    uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "workation-im-wohnmobil"))
    manifest = "".join(f'<item id="{i}" href="{f}" media-type="application/xhtml+xml"/>' for i, f, _, _ in items)
    manifest += "".join(f'<item id="{i}" href="{f}" media-type="image/jpeg"' + (f' properties="{p}"' if p else "") + "/>"
                        for i, f, _, p in bilder)
    spine = "".join(f'<itemref idref="{i}"/>' for i, *_ in items)
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bid" xml:lang="de">\n'
           f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bid">{uid}</dc:identifier>'
           f'<dc:title>{esc(TITLE if RELEASE else f'{TITLE} ({SUB})')}</dc:title><dc:creator>{esc(AUTHOR)}</dc:creator><dc:language>de</dc:language>'
           f'<meta property="dcterms:modified">{datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}</meta>' + ('' if OHNE_COVER else '<meta name="cover" content="coverbild"/>') + '</metadata>\n'
           f'<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
           f'<item id="css" href="style.css" media-type="text/css"/>{manifest}</manifest>\n<spine>{spine}</spine>\n</package>')
    nav_items = "".join(f'<li><a href="{f}">{esc(t)}</a></li>' for _, f, t, _ in items)
    nav = xhtml("Inhalt", f'<nav epub:type="toc" id="toc"><h1>Inhalt</h1><ol>{nav_items}</ol></nav>')
    container = ('<?xml version="1.0"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    with zipfile.ZipFile(OUT, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)
        for _, f, daten, _ in bilder:
            z.writestr("OEBPS/" + f, daten, compress_type=zipfile.ZIP_STORED)
        for _, f, t, body in items:
            z.writestr("OEBPS/" + f, xhtml(t, body), compress_type=zipfile.ZIP_DEFLATED)
    print("geschrieben:", OUT)

if __name__ == "__main__":
    main()
