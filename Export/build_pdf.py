#!/usr/bin/env python3
"""Baut die PDF-Review-Fassung (5,5 × 8,5 Zoll) über Google Chrome (headless) aus denselben Manuskriptdateien wie die EPUB.

Aufruf:  python3 -I Export/build_pdf.py
Ausgabe: Export/Workation-im-Wohnmobil_Review.pdf
"""
import re, subprocess, pathlib, importlib.util, tempfile, html, datetime

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("build_epub", HERE / "build_epub.py")
be = importlib.util.module_from_spec(spec); spec.loader.exec_module(be)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = be.OUT.with_suffix(".pdf")

CSS = """
@page { size: 5.5in 8.5in; margin: 18mm 15mm 20mm 20mm; @bottom-center { content: counter(page); font: 9pt sans-serif; color: #666; } }
@page :left { margin-left: 15mm; margin-right: 20mm; }
@page :right { margin-left: 20mm; margin-right: 15mm; }
@page leer { @bottom-center { content: none; } }
.leer { page: leer; height: 1px; }
@page :first { @bottom-center { content: none; } }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 20pt; line-height: 1.2; margin: 0 0 .8em; page-break-before: always; page-break-after: avoid; }
h2 { font-size: 14pt; margin: 1.4em 0 .4em; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 1.2em 0 .3em; page-break-after: avoid; }
p, li, td { orphans: 3; widows: 3; }
p { margin: .55em 0; }
h1, h2, h3, h4 { break-after: avoid; }
blockquote { margin: .9em 0; padding: .1em .9em; border-left: 3px solid #999; background: #f3f3f3; page-break-inside: avoid; }
blockquote p { margin: .4em 0; }
ul, ol { margin: .5em 0 .5em 1.2em; padding: 0; } li { margin: .2em 0; }
table { border-collapse: collapse; width: 100%; margin: .9em 0; font-size: 8.5pt; }
th, td { border: 1px solid #bbb; padding: 2pt 4pt; vertical-align: top; } th { background: #e8e8e8; }
tr { page-break-inside: avoid; }
hr { border: 0; border-top: 1px solid #aaa; margin: 1.2em 0; }
code.marker { font-family: Helvetica, Arial, sans-serif; font-size: 7.5pt; background: #fff2b3; padding: 0 2pt; }
a { color: #111; text-decoration: none; }
.titlepage { text-align: center; padding-top: 38mm; page-break-after: always; }
.titlepage h1 { page-break-before: avoid; font-size: 24pt; }
.titlepage p { text-align: center; }
.toc { page-break-after: always; } .toc h1 { page-break-before: avoid; font-size: 16pt; }
.toc li { list-style: none; margin: .5em 0; } .toc ul { margin-left: 0; }
.vignette { text-align: center; margin: 0 0 1.4em; page-break-inside: avoid; page-break-after: avoid; }
.vignette img { width: 100%; height: auto; }
.karte img { width: 66%; }
@page cover { margin: 0; @bottom-center { content: none; } }
.cover { page: cover; width: 5.5in; height: 8.5in; background: #0c3453; text-align: center; overflow: hidden; page-break-after: always; }
.cover img { width: 5.5in; height: 8.5in; object-fit: cover; }
"""

def main():
    # Kapitel beginnen auf rechten (ungeraden) Seiten: Chrome kennt break-before:right nicht,
    # daher Leerseiten vor Kapiteln, die auf einer geraden Seite landen; neu bauen, bis alles passt.
    leer = set()
    with tempfile.TemporaryDirectory() as td:
        for _ in range(12):
            marken = baue(pathlib.Path(td), leer)
            seiten = [int(x) for x in subprocess.run(["swift", str(HERE / "kapitelseiten.swift"), str(OUT), *marken],
                      check=True, capture_output=True, text=True).stdout.split()]
            falsch = [m for m, sn in zip(marken, seiten) if sn and sn % 2 == 0 and m not in leer]
            if not falsch: break
            leer.add(falsch[0])
    print("Leerseiten vor:", sorted(leer) or "keine")

def baue(td, leer=frozenset()):
    parts = []; toc = []; marken = []
    imp = be.impressum_html() if be.RELEASE else None
    OUT.parent.mkdir(exist_ok=True)
    for d in sorted(p for p in be.SRC.iterdir() if p.is_dir()):
        f = d / "draft.md"
        if not f.exists(): continue
        body = "\n".join(be.blocks(be.chapter_lines(f)))
        cid = "k" + d.name.split("_")[0]
        m = re.search(r"<h1>(.*?)</h1>", body)
        title = re.sub(r"<[^>]+>", "", m.group(1)) if m else d.name
        body = body.replace("<h1>", f'<h1 id="{cid}">', 1)
        nr = int(d.name.split("_")[0]) + 1
        (td / f"vignette_{nr:02d}.jpg").write_bytes(be.graustufen(nr))
        body = be.mit_vignette(body, nr, f"vignette_{nr:02d}.jpg")
        marke = "Vorwort" if d.name.startswith("00") else f"Kapitel {int(d.name.split('_')[0])}:"
        marken.append(marke)
        if marke in leer: body = '<div class="leer"></div>' + body
        toc.append(f'<li><a href="#{cid}">{title}</a></li>'); parts.append(body)
    stamp = datetime.date.today().isoformat()
    title_page = (f'<div class="titlepage"><h1>{html.escape(be.TITLE)}</h1>'
                  f'<p>{html.escape(be.SUBTITLE)}</p>'
                  + ('' if be.RELEASE else f'<p><em>{be.SUB} · Stand {stamp}</em></p>') + f'<p>{be.AUTHOR}</p>'
                  '</div>')
    # Cover nur in der Review-Fassung: der Buchblock für den Druck enthält keines.
    cover = "" if be.OHNE_COVER else f'<div class="cover"><img src="{be.COVER.as_uri()}" alt="Cover"></div>'
    toc_html = '<div class="toc"><h1>Inhalt</h1><ul>' + "".join(toc) + "</ul></div>"
    doc = ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>' + html.escape(be.TITLE) + f'</title><style>{CSS}</style></head><body>'
           + cover + title_page + (f'<div class="toc">{imp}</div>' if imp else '') + toc_html + "\n".join(parts) + "</body></html>")
    h = td / "buch.html"; h.write_text(doc, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--print-to-pdf={OUT}", h.as_uri()], check=True, capture_output=True, timeout=300)
    print("geschrieben:", OUT)
    return marken

if __name__ == "__main__":
    main()
