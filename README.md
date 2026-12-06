# Workation im Wohnmobil – Skandinavien als Homeoffice

*Mobiles Arbeiten im Camper – der Praxisguide fürs Arbeiten unterwegs in Norwegen und Schweden, mit Abstecher nach Finnland.*

Ein Praxisbuch von Andreas Thaller über sechs Wochen Arbeiten aus dem Wohnmobil bis zum Nordkap: Recht und Organisation,
Internet und Technik, Ausstattung, Regionen und Routen, Arbeitsalltag, Kosten, Checklisten und ein Erfahrungsbericht.

**Auflage 1 ist kostenlos.** EPUB und PDF findest du unter **Releases** (rechte Spalte dieser Seite).

## Lizenz

Der Text steht unter [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.de). Illustrationen und
Cover sind nicht frei lizenziert. Lizenztext in [LICENSE](LICENSE), Erläuterung in [LIZENZHINWEISE.md](LIZENZHINWEISE.md).

## Aufbau

| Ordner | Inhalt |
|---|---|
| `01_Manuskript/` | Vorwort und Kapitel 1–9 als Markdown (`draft.md`) |
| `06_Checklisten_Vorlagen/` | Die Checklisten aus Kapitel 8 als einzelne Dateien |
| `Export/` | Build-Skripte für EPUB und PDF, Impressum-Vorlage |
| `Illustrationen/` | Kapitelvignetten und Routenkarte |
| `05_Cover/` | Cover-Front |

## Selbst bauen (macOS, Google Chrome)

```bash
python3 -I Export/build_epub.py
python3 -I Export/build_pdf.py
```

Die Fassung für die Veröffentlichung (`--release`) braucht eine lokale `Export/impressum.md` (Vorlage:
`Export/impressum.vorlage.md`), die nicht im Repository liegt. Mit `--ohne-cover` entsteht der Buchblock ohne Cover.

## Hinweis

Das Buch ist ein Praxisratgeber aus eigener Erfahrung. Es ist keine Rechts-, Steuer- oder Versicherungsberatung.
Regeln ändern sich: Prüfe die Angaben vor deiner Reise bei den offiziellen Stellen.
