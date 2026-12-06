#!/usr/bin/env python3
"""Vignette 06: skizzierte Routenkarte (nur Küstenlinien). Aufruf: python3 -I Illustrationen/build_karte.py
Küsten: Natural Earth 1:50m Land (gemeinfrei). Stationen: Reihenfolge aus 'Route 2026 realitaet.md',
Koordinaten sind gerundete Ortslagen (keine GPS-Spur).
Näsviken = Ort in Hälsingland bei Hudiksvall (von Andreas bestätigt, 04.12.2026)."""
import json, math, pathlib, subprocess

HERE = pathlib.Path(__file__).resolve().parent
LAND = HERE / "daten" / "ne_50m_land.geojson"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1200, 1600

# (Breite, Länge, Punkt zeichnen)
P = {
 "rostock": (54.15, 12.10, 1), "gedser": (54.57, 11.93, 1), "helsingor": (56.04, 12.60, 1), "helsingborg": (56.05, 12.70, 0),
 "odeshog": (58.23, 14.65, 1), "enkoping": (59.64, 17.08, 1), "jattendal": (61.97, 17.28, 1), "skule": (63.00, 18.40, 1),
 "gidea": (63.48, 18.96, 1), "vindeln": (64.20, 19.72, 1), "auktsjaur": (65.77, 19.65, 1), "vittangi": (67.68, 21.64, 1),
 "skarsvag": (71.11, 25.82, 1), "kaamanen": (69.10, 27.17, 1), "sodankyla": (67.42, 26.59, 1), "nederlulea": (65.64, 22.02, 1),
 "mardsele": (64.45, 19.90, 1), "amsele": (64.53, 19.34, 1), "vilhelmina": (64.62, 16.65, 1), "nasviken": (61.75, 16.87, 1),
 "sveg": (62.03, 14.36, 1), "alvdalen": (61.23, 14.04, 1), "yttermalung": (60.59, 13.83, 1), "grythyttan": (59.71, 14.53, 1),
 "lungsund": (59.49, 14.25, 1), "askersund": (58.88, 14.90, 1), "tiveden": (58.72, 14.60, 1), "falkenberg": (56.90, 12.49, 1),
}
ROUTE = ("rostock gedser helsingor helsingborg odeshog enkoping jattendal skule gidea vindeln auktsjaur vittangi skarsvag "
         "kaamanen sodankyla nederlulea auktsjaur mardsele amsele vilhelmina nasviken sveg alvdalen yttermalung grythyttan "
         "lungsund askersund tiveden falkenberg helsingborg helsingor").split()   # Rückweg schließt an die Hinfahrt an

# Lambert-Kegelprojektion
p1, p2, l0 = math.radians(56), math.radians(68), math.radians(17)
n = math.log(math.cos(p1) / math.cos(p2)) / math.log(math.tan(math.pi/4 + p2/2) / math.tan(math.pi/4 + p1/2))
F = math.cos(p1) * math.tan(math.pi/4 + p1/2) ** n / n
def roh(lat, lon):
    rho = F / math.tan(math.pi/4 + math.radians(max(min(lat, 89), -80))/2) ** n
    th = n * (math.radians(lon) - l0)
    return rho * math.sin(th), rho * math.cos(th)

pts = [roh(a, b) for a, b, _ in P.values()]
x0, x1 = min(x for x, _ in pts), max(x for x, _ in pts)
y0, y1 = min(y for _, y in pts), max(y for _, y in pts)
s = min((W - 360) / (x1 - x0), (H - 170) / (y1 - y0))
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
def xy(lat, lon):
    x, y = roh(lat, lon)
    return W/2 + (x - cx) * s, H/2 + (y - cy) * s

def ringe():
    for f in json.loads(LAND.read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            for ring in poly:
                if any(-25 < lo < 60 and 40 < la < 80 for lo, la in ring):
                    yield ring

land = "".join("M" + "L".join("%.1f,%.1f" % xy(la, lo) for lo, la in r) + "Z" for r in ringe())

def kurve(q, t=1/8):
    d = "M%.1f,%.1f" % q[0]
    for i in range(len(q) - 1):
        a, b, c, e = q[max(i-1, 0)], q[i], q[i+1], q[min(i+2, len(q)-1)]
        d += "C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (b[0]+(c[0]-a[0])*t, b[1]+(c[1]-a[1])*t,
                                                 c[0]-(e[0]-b[0])*t, c[1]-(e[1]-b[1])*t, *c)
    return d

route = kurve([xy(*P[k][:2]) for k in ROUTE])
punkte = "".join('<circle cx="%.1f" cy="%.1f" r="11"/>' % xy(a, b) for a, b, z in P.values() if z)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><path id="l" d="{land}" stroke-linejoin="round"/>
<radialGradient id="g" cx="50%" cy="50%" r="62%"><stop offset="72%" stop-color="#fff"/><stop offset="100%" stop-color="#000"/></radialGradient>
<mask id="m"><rect width="{W}" height="{H}" fill="url(#g)"/></mask></defs>
<rect width="{W}" height="{H}" fill="#fff"/>
<g mask="url(#m)" fill="none"><use href="#l" fill="#e4e4e4" stroke="#000" stroke-width="4" stroke-linecap="round"/></g>
<path d="{route}" fill="none" stroke="#fff" stroke-width="22" stroke-linecap="round"/>
<path d="{route}" fill="none" stroke="#000" stroke-width="10" stroke-linecap="round" stroke-dasharray="16 21"/>
<g fill="#000" stroke="#fff" stroke-width="3.5">{punkte}</g></svg>'''

out = HERE / "vignette_06.svg"
out.write_text(svg, encoding="utf-8")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--force-device-scale-factor=1", "--hide-scrollbars",
                f"--window-size={W},{H}", f"--screenshot={out.with_suffix('.png')}", out.as_uri()],
               check=True, capture_output=True, timeout=120)
print(out.with_suffix(".png"))
