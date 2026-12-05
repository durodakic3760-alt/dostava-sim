"""Dashboard: jedna samostalna HTML datoteka s pregledom gotovog rasporeda.

Datoteka je samostalna: CSS je unutra, grafovi su inline SVG, nema JavaScripta
ni ijednog vanjskog URL-a. Zato se može objaviti kakva jest.

Dashboard ništa ne računa sam. Sve brojke uzima iz izvjestaj.py
(dnevni, po vozilu, stanice), a taj ih uzima iz simulacije i udaljenost.py.
Jedini račun ovdje je duljina stupca u grafu (omjer za crtanje).

Isti raspored daje bajt-isti HTML: nema datuma ni vremena generiranja.
"""

from html import escape
from pathlib import Path

from dostava_sim.izvjestaj import (
    DnevniIzvjestaj,
    _oznaka,
    _postotak,
    broj,
    dnevni,
    stanice,
)
from dostava_sim.modeli import Raspored, hhmm

HTML_DATOTEKA = "dashboard.html"
PORUKA_NEMA_KASNJENJA = "Nema kašnjenja."
PORUKA_NEMA_NEISPORUCENIH = "Nema neisporučenih narudžbi."

# Mjere grafa u jedinicama viewBoxa. SVG se rasteže na širinu stranice.
GRAF_SIRINA = 400
GRAF_OZNAKA = 44  # lijevi stupac s imenom vozila
GRAF_BROJ = 80  # desni stupac s brojkom
GRAF_RED = 26  # visina jednog reda
GRAF_STUPAC = 16  # debljina stupca

CSS = """
:root {
  color-scheme: light dark;
  --pozadina: #f6f7f9;
  --kartica: #ffffff;
  --tekst: #1d2330;
  --blijedo: #5b6475;
  --rub: #dde1e8;
  --stupac-1: #2f6fdf;
  --stupac-2: #e08a1e;
  --staza: #e9ecf1;
  --upozorenje: #b42318;
}
@media (prefers-color-scheme: dark) {
  :root {
    --pozadina: #12151b;
    --kartica: #1b2029;
    --tekst: #e6e9ef;
    --blijedo: #9aa3b5;
    --rub: #2c3340;
    --stupac-1: #6f9ff5;
    --stupac-2: #f0a548;
    --staza: #262c37;
    --upozorenje: #f97066;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  padding: 1rem;
  background: var(--pozadina);
  color: var(--tekst);
  font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  overflow-wrap: anywhere;
}
main { max-width: 960px; margin: 0 auto; }
h1 { font-size: 1.35rem; line-height: 1.3; margin: 0 0 1rem; }
h2 { font-size: 1.1rem; margin: 0 0 .75rem; }
section {
  background: var(--kartica);
  border: 1px solid var(--rub);
  border-radius: 10px;
  padding: 1rem;
  margin: 0 0 1rem;
}
.sazetak {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: .75rem;
  margin: 0;
}
.sazetak div { border: 1px solid var(--rub); border-radius: 8px; padding: .6rem .75rem; }
.sazetak dt { color: var(--blijedo); font-size: .85rem; }
.sazetak dd { margin: 0; font-size: 1.2rem; font-weight: 600; }
.sazetak dd small { display: block; font-size: .8rem; font-weight: 400; color: var(--blijedo); }
svg { display: block; width: 100%; max-width: 520px; height: auto; margin: 0 0 .75rem; }
svg text { fill: var(--tekst); font-size: 15px; }
.staza { fill: var(--staza); }
.s1 { fill: var(--stupac-1); }
.s2 { fill: var(--stupac-2); }
.legenda { display: flex; flex-wrap: wrap; gap: .25rem 1rem; margin: 0 0 .5rem; font-size: .9rem; }
.legenda span::before {
  content: ""; display: inline-block; width: .8em; height: .8em;
  margin-right: .35em; border-radius: 2px; vertical-align: -.05em;
}
.legenda .l1::before { background: var(--stupac-1); }
.legenda .l2::before { background: var(--stupac-2); }
.tablica { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: .9rem; }
th, td { padding: .35rem .5rem; border-bottom: 1px solid var(--rub); text-align: left; }
th { color: var(--blijedo); font-weight: 600; }
td.broj, th.broj { text-align: right; font-variant-numeric: tabular-nums; }
.kasni { color: var(--upozorenje); font-weight: 600; }
.prazno { color: var(--blijedo); font-style: italic; margin: 0; }
@media (max-width: 480px) {
  body { padding: .5rem; font-size: 14px; }
  section { padding: .75rem; }
  th, td { padding: .3rem .3rem; }
}
"""


def _e(tekst: object) -> str:
    """Escapani tekst za HTML."""
    return escape(str(tekst), quote=True)


def _k(vrijednost: float) -> str:
    """Koordinata u SVG-u, uvijek isti zapis (determinizam)."""
    return f"{vrijednost:.1f}"


# --- Grafovi -------------------------------------------------------------------


def _graf(redovi: list[tuple[str, list[tuple[float, str, str]]]], najvise: float, opis: str) -> str:
    """Vodoravni stupčasti graf kao inline SVG.

    redovi: (oznaka, [(vrijednost, natpis, css klasa), ...]); svaki niz u retku
    je jedan stupac. najvise je vrijednost pune duljine stupca.
    """
    sirina_stupca = GRAF_SIRINA - GRAF_OZNAKA - GRAF_BROJ
    stupaca = sum(len(nizovi) for _, nizovi in redovi)
    visina = stupaca * GRAF_RED + 4
    dijelovi = [
        f'<svg viewBox="0 0 {GRAF_SIRINA} {visina}" role="img" aria-label="{_e(opis)}">'
    ]
    y = 2
    for oznaka, nizovi in redovi:
        for i, (vrijednost, natpis, klasa) in enumerate(nizovi):
            vrh = y + (GRAF_RED - GRAF_STUPAC) / 2
            sredina = y + GRAF_RED / 2 + 4
            omjer = min(max(vrijednost / najvise, 0.0), 1.0) if najvise > 0 else 0.0
            if i == 0:
                dijelovi.append(f'<text x="0" y="{_k(sredina)}">{_e(oznaka)}</text>')
            dijelovi.append(
                f'<rect class="staza" x="{GRAF_OZNAKA}" y="{_k(vrh)}" '
                f'width="{sirina_stupca}" height="{GRAF_STUPAC}" rx="3"/>'
            )
            dijelovi.append(
                f'<rect class="{klasa}" x="{GRAF_OZNAKA}" y="{_k(vrh)}" '
                f'width="{_k(omjer * sirina_stupca)}" height="{GRAF_STUPAC}" rx="3"/>'
            )
            dijelovi.append(
                f'<text x="{GRAF_SIRINA}" y="{_k(sredina)}" text-anchor="end">'
                f"{_e(natpis)}</text>"
            )
            y += GRAF_RED
    dijelovi.append("</svg>")
    return "".join(dijelovi)


# --- Dijelovi stranice ---------------------------------------------------------


def _tablica(zaglavlje: list[tuple[str, bool]], redovi: list[list[str]]) -> str:
    """Tablica; zaglavlje je (naslov, je li stupac brojčani). Ćelije su već escapane."""
    brojcani = [b for _, b in zaglavlje]
    klasa = {True: ' class="broj"', False: ""}
    th = "".join(f'<th{klasa[b]} scope="col">{_e(n)}</th>' for n, b in zaglavlje)
    tijelo = "".join(
        "<tr>"
        + "".join(f"<td{klasa[b]}>{c}</td>" for c, b in zip(red, brojcani))
        + "</tr>"
        for red in redovi
    )
    return (
        f'<div class="tablica"><table><thead><tr>{th}</tr></thead>'
        f"<tbody>{tijelo}</tbody></table></div>"
    )


def _sazetak(izv: DnevniIzvjestaj) -> str:
    ukupno = izv.isporucene + len(izv.neisporucene)
    prosjek = (
        f"<small>prosjek {_e(broj(izv.prosjek_kasnjenja_min, 1))} min</small>"
        if izv.kasnjenja else "<small>nema kašnjenja</small>"
    )
    stavke = [
        ("Ukupno km", _e(broj(izv.ukupno_km, 1))),
        ("Isporučeno", f"{izv.isporucene} <small>od {ukupno}</small>"),
        ("Kašnjenja", f"{izv.kasnjenja}{prosjek}"),
        ("Neisporučene", f"{len(izv.neisporucene)}"),
        ("Radno vrijeme", f"{_e(_postotak(izv.radno_vrijeme_pct))}<small>od 9 h, prosjek vozila</small>"),
        ("Popunjenost (masa)", f"{_e(_postotak(izv.popunjenost_masa_pct))}<small>prosjek tura</small>"),
    ]
    dijelovi = "".join(f"<div><dt>{_e(n)}</dt><dd>{v}</dd></div>" for n, v in stavke)
    return f'<section><h2>Sažetak</h2><dl class="sazetak">{dijelovi}</dl></section>'


def _km_po_vozilu(izv: DnevniIzvjestaj) -> str:
    najvise = max((v.km for v in izv.vozila), default=0.0)
    graf = _graf(
        [(v.vozilo.id, [(v.km, f"{broj(v.km, 1)} km", "s1")]) for v in izv.vozila],
        najvise,
        "Km po vozilu",
    )
    tablica = _tablica(
        [("vozilo", False), ("tip", False), ("ture", True), ("dostave", True),
         ("km", True), ("kašnjenja", True)],
        [
            [_e(v.vozilo.id), _e(v.vozilo.tip), str(v.ture), str(v.dostave),
             _e(broj(v.km, 1)), str(v.kasnjenja)]
            for v in izv.vozila
        ],
    )
    return f"<section><h2>Km po vozilu</h2>{graf}{tablica}</section>"


def _iskoristenost(izv: DnevniIzvjestaj) -> str:
    graf = _graf(
        [
            (v.vozilo.id, [
                (v.radno_vrijeme_pct, _postotak(v.radno_vrijeme_pct), "s1"),
                (v.popunjenost_masa_pct or 0.0, _postotak(v.popunjenost_masa_pct), "s2"),
            ])
            for v in izv.vozila
        ],
        100.0,
        "Iskorištenost po vozilu",
    )
    legenda = (
        '<p class="legenda"><span class="l1">radno vrijeme, % od 9 h</span>'
        '<span class="l2">popunjenost tura po masi, % od nosivosti</span></p>'
    )
    tablica = _tablica(
        [("vozilo", False), ("radno vrijeme", True), ("popunjenost (masa)", True)],
        [
            [_e(v.vozilo.id), _e(_postotak(v.radno_vrijeme_pct)),
             _e(_postotak(v.popunjenost_masa_pct))]
            for v in izv.vozila
        ],
    )
    return f"<section><h2>Iskorištenost po vozilu</h2>{legenda}{graf}{tablica}</section>"


def _kasnjenja(raspored: Raspored) -> str:
    kasne = [
        s for ruta in raspored.rute for s in stanice(ruta) if s.dostava.kasnjenje_min > 0
    ]
    if not kasne:
        sadrzaj = f'<p class="prazno">{_e(PORUKA_NEMA_KASNJENJA)}</p>'
    else:
        sadrzaj = _tablica(
            [("vozilo", False), ("tura", True), ("narudžba", False),
             ("dolazak", True), ("kašnjenje min", True)],
            [
                [_e(s.vozilo), str(s.tura), _e(_oznaka(s.dostava.narudzba)),
                 _e(hhmm(s.dostava.dolazak)),
                 f'<span class="kasni">{s.dostava.kasnjenje_min}</span>']
                for s in kasne
            ],
        )
    return f"<section><h2>Kašnjenja</h2>{sadrzaj}</section>"


def _neisporucene(izv: DnevniIzvjestaj) -> str:
    if not izv.neisporucene:
        sadrzaj = f'<p class="prazno">{_e(PORUKA_NEMA_NEISPORUCENIH)}</p>'
    else:
        sadrzaj = _tablica(
            [("narudžba", False), ("prozor", True), ("kg", True), ("m³", True)],
            [
                [_e(_oznaka(n)), _e(f"{hhmm(n.prozor_od)}–{hhmm(n.prozor_do)}"),
                 _e(broj(n.masa_kg, 1)), _e(broj(n.volumen_m3, 2))]
                for n in izv.neisporucene
            ],
        )
    return f"<section><h2>Neisporučene narudžbe</h2>{sadrzaj}</section>"


# --- Javni API -----------------------------------------------------------------


def napravi_html(raspored: Raspored, naslov: str) -> str:
    """Cijeli dashboard kao jedan HTML dokument (string)."""
    izv = dnevni(raspored)
    dijelovi = [
        "<!DOCTYPE html>",
        '<html lang="hr">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{_e(naslov)}</title>",
        f"<style>{CSS}</style>",
        "</head>",
        "<body>",
        "<main>",
        f"<h1>{_e(naslov)}</h1>",
        _sazetak(izv),
        _km_po_vozilu(izv),
        _iskoristenost(izv),
        _kasnjenja(raspored),
        _neisporucene(izv),
        "</main>",
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(dijelovi)


def zapisi_html(raspored: Raspored, mapa: Path, naslov: str) -> Path:
    """Zapiši <mapa>/dashboard.html (UTF-8) i vrati putanju. Mapu napravi ako je nema."""
    mapa = Path(mapa)
    mapa.mkdir(parents=True, exist_ok=True)
    putanja = mapa / HTML_DATOTEKA
    # newline="\n" da datoteka bude bajt-ista i na Windowsima i drugdje.
    with putanja.open("w", encoding="utf-8", newline="\n") as datoteka:
        datoteka.write(napravi_html(raspored, naslov))
    return putanja
