"""Manja verzija široke provjere, za svaki pytest (oko 8 s).

Seedovi 1 i 2 sa svim veličinama mreže. Puna verzija: py -m tests.siroka_provjera
"""

import pytest

from tests.siroka_provjera import kombinacije, krsenja

SEEDOVI_ZA_PYTEST = (1, 2)


@pytest.mark.parametrize("seed, narudzbe, vozila, hladnjace", kombinacije(SEEDOVI_ZA_PYTEST))
def test_svi_dispeceri_bez_krsenja(seed, narudzbe, vozila, hladnjace):
    po_dispeceru = krsenja(seed, narudzbe, vozila, hladnjace)
    assert {ime: k for ime, k in po_dispeceru.items() if k} == {}
