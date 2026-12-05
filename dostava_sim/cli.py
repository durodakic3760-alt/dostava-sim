"""Pokretanje iz naredbenog retka.

py -m dostava_sim --seed 42 --narudzbe 100 --vozila 5 --dispecer pametni --hladnjace 0

Ispiše izvještaj u terminal i zapiše dostave.csv i vozila.csv u mapu --izlaz.
Sa zastavicom --dashboard u istu mapu zapiše i dashboard.html.
Izlazni kod: 0 ako je raspored ispravan, 1 ako provjera nađe kršenja,
2 ako su argumenti krivi.
"""

import argparse
from pathlib import Path

from dostava_sim.dashboard import zapisi_html
from dostava_sim.dispecer import naivni, pametni, ravnomjerni
from dostava_sim.generator import generiraj
from dostava_sim.izvjestaj import tekst, zapisi_csv
from dostava_sim.provjera import provjeri

DISPECERI = {"naivni": naivni, "pametni": pametni, "ravnomjerni": ravnomjerni}
ZADANO_VOZILA = 5
ZADANI_DISPECER = "pametni"
ZADANA_MAPA = Path("izlaz")


def napravi_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="py -m dostava_sim",
        description="Simulacija jednog radnog dana dostavne firme.",
    )
    parser.add_argument("--seed", type=int, required=True, help="početni broj generatora")
    parser.add_argument("--narudzbe", type=int, required=True, help="broj narudžbi, 30–150")
    parser.add_argument(
        "--vozila", type=int, default=ZADANO_VOZILA,
        help=f"broj vozila, 3–8 (zadano {ZADANO_VOZILA})",
    )
    parser.add_argument(
        "--hladnjace", type=int, default=0,
        help="koliko od tih vozila su hladnjače, 0 do vozila − 2 (zadano 0)",
    )
    parser.add_argument(
        "--dispecer", choices=sorted(DISPECERI), default=ZADANI_DISPECER,
        help=f"strategija raspodjele (zadano {ZADANI_DISPECER})",
    )
    parser.add_argument(
        "--izlaz", type=Path, default=ZADANA_MAPA,
        help=f"mapa za CSV datoteke (zadano {ZADANA_MAPA})",
    )
    parser.add_argument(
        "--dashboard", action="store_true",
        help="u mapu --izlaz zapiši i dashboard.html",
    )
    return parser


def _od_toga_hladnjaca(broj: int) -> str:
    """Dodatak naslovu; bez hladnjača prazan, da ispis ostane kao prije razine 6."""
    if broj == 0:
        return ""
    oblik = "hladnjače" if broj % 10 in (2, 3, 4) and broj % 100 not in (12, 13, 14) else "hladnjača"
    return f", od toga {broj} {oblik}"


def main(argv: list[str] | None = None) -> int:
    parser = napravi_parser()
    args = parser.parse_args(argv)
    try:
        scenarij = generiraj(args.seed, args.narudzbe, args.vozila, args.hladnjace)
    except ValueError as greska:
        parser.error(str(greska))  # ispiše poruku i izađe s kodom 2

    raspored = DISPECERI[args.dispecer].rasporedi(scenarij)
    krsenja = provjeri(scenarij, raspored)

    naslov = (
        f"Simulacija dostave: seed {args.seed}, {args.narudzbe} narudžbi, "
        f"{args.vozila} vozila{_od_toga_hladnjaca(args.hladnjace)}, dispečer {args.dispecer}"
    )
    print(tekst(raspored, naslov, krsenja))
    dostave, vozila = zapisi_csv(raspored, args.izlaz)
    print(f"\nCSV: {dostave}, {vozila}")
    if args.dashboard:
        print(f"Dashboard: {zapisi_html(raspored, args.izlaz, naslov)}")
    return 1 if krsenja else 0
