"""Testovi naredbenog retka."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from dostava_sim.cli import main
from dostava_sim.izvjestaj import CSV_DOSTAVE, CSV_VOZILA


def test_zadano_5_vozila_i_pametni_dispecer(tmp_path, capsys):
    kod = main(["--seed", "42", "--narudzbe", "30", "--izlaz", str(tmp_path)])
    ispis = capsys.readouterr().out
    assert kod == 0
    assert "seed 42, 30 narudžbi, 5 vozila, dispečer pametni" in ispis
    assert "Provjera pravila: nema kršenja" in ispis
    assert (tmp_path / CSV_DOSTAVE).exists()
    assert (tmp_path / CSV_VOZILA).exists()


def test_naivni_dispecer_i_broj_vozila(tmp_path, capsys):
    kod = main([
        "--seed", "1", "--narudzbe", "40", "--vozila", "3",
        "--dispecer", "naivni", "--izlaz", str(tmp_path),
    ])
    assert kod == 0
    assert "3 vozila, dispečer naivni" in capsys.readouterr().out


def test_ravnomjerni_dispecer(tmp_path, capsys):
    kod = main([
        "--seed", "42", "--narudzbe", "100", "--dispecer", "ravnomjerni",
        "--izlaz", str(tmp_path),
    ])
    ispis = capsys.readouterr().out
    assert kod == 0
    assert "dispečer ravnomjerni" in ispis
    assert "Provjera pravila: nema kršenja" in ispis


@pytest.mark.parametrize("argumenti", [
    ["--seed", "42", "--narudzbe", "200"],  # izvan 30–150
    ["--seed", "42", "--narudzbe", "100", "--vozila", "9"],  # izvan 3–8
    ["--narudzbe", "100"],  # nema seeda
    ["--seed", "42", "--narudzbe", "100", "--dispecer", "nepoznati"],
    ["--seed", "42", "--narudzbe", "100", "--vozila", "5", "--hladnjace", "4"],  # treba kombi i kamion
])
def test_krivi_argumenti_izlaze_s_kodom_2(argumenti, tmp_path):
    with pytest.raises(SystemExit) as izlaz:
        main([*argumenti, "--izlaz", str(tmp_path)])
    assert izlaz.value.code == 2


def test_hladnjace(tmp_path, capsys):
    kod = main([
        "--seed", "42", "--narudzbe", "60", "--vozila", "6", "--hladnjace", "2",
        "--izlaz", str(tmp_path),
    ])
    ispis = capsys.readouterr().out
    assert kod == 0
    assert "6 vozila, od toga 2 hladnjače, dispečer pametni" in ispis
    assert "(hladno)" in ispis
    assert "hladnjaca" in (tmp_path / CSV_VOZILA).read_text(encoding="utf-8-sig")


def test_ispis_preusmjeren_u_datoteku_je_utf8(tmp_path):
    """CLI sam postavi UTF-8 izlaz, bez PYTHONIOENCODING.

    Kad je ispis preusmjeren u datoteku, Python bira kodnu stranicu sustava
    (na hrvatskom Windowsu cp1250, koja nema znak m³).
    """
    korijen = Path(__file__).resolve().parents[1]
    okolina = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    okolina["PYTHONPATH"] = str(korijen)
    datoteka = tmp_path / "ispis.txt"
    with open(datoteka, "wb") as izlaz:
        rezultat = subprocess.run(
            [sys.executable, "-m", "dostava_sim", "--seed", "42", "--narudzbe", "100",
             "--dispecer", "naivni", "--izlaz", str(tmp_path / "izlaz")],
            cwd=tmp_path, env=okolina, stdout=izlaz, stderr=subprocess.PIPE,
        )
    assert rezultat.returncode == 0, rezultat.stderr.decode("utf-8", "replace")
    ispis = datoteka.read_bytes().decode("utf-8")
    assert "m³" in ispis
    assert "Provjera pravila: nema kršenja" in ispis
