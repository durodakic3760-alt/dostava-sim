"""Izlaz CLI-ja mora biti jednak snimljenoj referenci, do zadnjeg bajta.

Referenca je snimljena prije razine 6 (hladnjača), dakle bez hladnjača.
Ako se izlaz namjerno promijeni, referenca se ponovno snima s
py tests/referenca/napravi.py.
"""

import pytest

from tests.referenca.napravi import (
    CSV_DATOTEKE,
    DISPECERI,
    MAPA_REFERENCE,
    SEEDOVI,
    ime_kompleta,
    pokreni_cli,
)


@pytest.mark.parametrize("dispecer", DISPECERI)
@pytest.mark.parametrize("seed", SEEDOVI)
def test_izlaz_jednak_referenci(seed, dispecer, tmp_path):
    referenca = MAPA_REFERENCE / ime_kompleta(seed, dispecer)
    rezultat = pokreni_cli(seed, dispecer, tmp_path)

    assert rezultat.returncode == 0, rezultat.stderr.decode("utf-8", "replace")
    assert rezultat.stdout == (referenca / "ispis.txt").read_bytes()
    for ime in CSV_DATOTEKE:
        assert (tmp_path / "izlaz" / ime).read_bytes() == (referenca / ime).read_bytes(), ime
