"""Izlaz CLI-ja mora biti jednak snimljenoj referenci, do zadnjeg bajta.

Referenca je snimljena prije razine 6 (hladnjača), dakle bez hladnjača.
Ako se izlaz namjerno promijeni, referenca se ponovno snima s
py tests/referenca/napravi.py.

Iznimka vrijedi samo za ispis u terminalu (ispis.txt), a CSV datoteke se
uspoređuju točno do bajta. Referenca je snimljena na Windowsu, a testovi se
pokreću i na Linuxu (GitHub Actions). Ispis se tamo razlikuje u dvije stvari
koje ovise o sustavu, a ne o programu:
- krajevi redaka: na Windowsu Python pri ispisu pretvara \\n u \\r\\n,
- separator u putanjama u retku "CSV: ...": \\ na Windowsu, / na Linuxu.
Zato se prije usporedbe na obje strane \\r\\n svodi na \\n, a \\ na / samo u
retku koji počinje s "CSV: ". Ostatak ispisa se ne dira.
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

POCETAK_RETKA_CSV = b"CSV: "


def _bez_razlika_sustava(ispis: bytes) -> bytes:
    """Svedi krajeve redaka na \\n i separator putanja u retku "CSV: ..." na /."""
    redovi = ispis.replace(b"\r\n", b"\n").split(b"\n")
    return b"\n".join(
        red.replace(b"\\", b"/") if red.startswith(POCETAK_RETKA_CSV) else red
        for red in redovi
    )


def test_normalizacija_dira_samo_kraj_retka_i_redak_csv():
    ispis = b"a\\b\r\nCSV: izlaz\\dostave.csv, izlaz\\vozila.csv\r\n"
    assert _bez_razlika_sustava(ispis) == b"a\\b\nCSV: izlaz/dostave.csv, izlaz/vozila.csv\n"


@pytest.mark.parametrize("dispecer", DISPECERI)
@pytest.mark.parametrize("seed", SEEDOVI)
def test_izlaz_jednak_referenci(seed, dispecer, tmp_path):
    referenca = MAPA_REFERENCE / ime_kompleta(seed, dispecer)
    rezultat = pokreni_cli(seed, dispecer, tmp_path)

    assert rezultat.returncode == 0, rezultat.stderr.decode("utf-8", "replace")
    assert _bez_razlika_sustava(rezultat.stdout) == _bez_razlika_sustava(
        (referenca / "ispis.txt").read_bytes()
    )
    for ime in CSV_DATOTEKE:
        assert (tmp_path / "izlaz" / ime).read_bytes() == (referenca / ime).read_bytes(), ime
