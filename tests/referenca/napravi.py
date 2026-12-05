"""Snimi referentni izlaz CLI-ja.

Pokreni samo svjesno, kad se izlaz namjerno promijeni:
    py tests/referenca/napravi.py

Za svaki seed i dispečer pokrene pravi CLI kao zaseban proces u praznoj mapi i
spremi bajtove točno onakve kakve CLI ispiše: ispis u terminalu i obje CSV datoteke.
tests/test_referenca.py pokreće CLI na isti način i uspoređuje bajt po bajt.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KORIJEN = Path(__file__).resolve().parents[2]
MAPA_REFERENCE = Path(__file__).resolve().parent
SEEDOVI = (1, 42, 99)
DISPECERI = ("naivni", "pametni")
BROJ_NARUDZBI = 100
CSV_DATOTEKE = ("dostave.csv", "vozila.csv")


def ime_kompleta(seed: int, dispecer: str) -> str:
    return f"seed_{seed}_{dispecer}"


def pokreni_cli(seed: int, dispecer: str, mapa: Path) -> subprocess.CompletedProcess:
    """Pokreni CLI u mapi; CSV završi u mapa/izlaz. Ispis se hvata kao bajtovi."""
    okolina = {**os.environ, "PYTHONPATH": str(KORIJEN), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [
            sys.executable, "-m", "dostava_sim",
            "--seed", str(seed), "--narudzbe", str(BROJ_NARUDZBI), "--dispecer", dispecer,
        ],
        cwd=mapa,
        env=okolina,
        capture_output=True,
        check=False,
    )


def main() -> None:
    for seed in SEEDOVI:
        for dispecer in DISPECERI:
            with tempfile.TemporaryDirectory() as privremena:
                rezultat = pokreni_cli(seed, dispecer, Path(privremena))
                if rezultat.returncode != 0:
                    raise SystemExit(rezultat.stderr.decode("utf-8", "replace"))
                cilj = MAPA_REFERENCE / ime_kompleta(seed, dispecer)
                cilj.mkdir(exist_ok=True)
                (cilj / "ispis.txt").write_bytes(rezultat.stdout)
                for ime in CSV_DATOTEKE:
                    shutil.copyfile(Path(privremena) / "izlaz" / ime, cilj / ime)
                print(f"snimljeno: {cilj.relative_to(KORIJEN)}")


if __name__ == "__main__":
    main()
