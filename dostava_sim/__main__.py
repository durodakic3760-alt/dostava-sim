"""Omogućuje pokretanje s py -m dostava_sim.

Izlaz se postavlja na UTF-8 jer ispis sadrži znakove poput „m³“. Bez toga
Python za ispis preusmjeren u datoteku ili cijev bira kodnu stranicu sustava
(na hrvatskom Windowsu cp1250) i pada s UnicodeEncodeError. Postavlja se ovdje,
a ne u main(), da testovi koji hvataju ispis ostanu netaknuti.
"""

import sys

from dostava_sim.cli import main

for tok in (sys.stdout, sys.stderr):
    if hasattr(tok, "reconfigure"):
        tok.reconfigure(encoding="utf-8")

raise SystemExit(main())
