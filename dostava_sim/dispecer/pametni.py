"""Pametni dispečer: najbliža sljedeća po vremenu, zatim 2-opt.

Vozila se popunjavaju jedno po jedno, kamioni prvi jer više stane u njih.
Iz trenutnog mjesta vozilo bira narudžbu koja stane i koju može najranije
početi isporučivati (vožnja + čekanje prozora). Prednost imaju narudžbe koje
neće kasniti. Hladnjača prvo bira narudžbe koje traže hladnjaču, jer ih
nijedno drugo vozilo ne smije uzeti. Kad ništa više ne stane po teretu, vozilo se vraća u depo po
novu turu. Kad ništa ne stane u radni dan, ruta je gotova.

Na kraju 2-opt okreće dijelove tura dok god to smanjuje km, a da broj
kašnjenja ne poraste i radni dan ostane unutar 9 h.
"""

from dostava_sim.modeli import DEPO, HLADNJACA, KAMION, Narudzba, Raspored, Ruta, Scenarij, Vozilo
from dostava_sim.pravila import RADNI_DAN_MIN
from dostava_sim.simulacija import (
    Stanje,
    broj_kasnjenja,
    pocni,
    radno_vrijeme,
    simuliraj,
    stane,
    vrati_u_depo,
)
from dostava_sim.udaljenost import km


def rasporedi(scenarij: Scenarij) -> Raspored:
    preostale = {n.id: n for n in sorted(scenarij.narudzbe, key=lambda n: n.id)}
    rute_po_vozilu = {}

    for vozilo in sorted(scenarij.vozila, key=lambda v: (v.tip != KAMION, v.id)):
        ture = _slozi_ture(vozilo, preostale)
        rute_po_vozilu[vozilo.id] = _dva_opt(vozilo, ture)

    return Raspored(
        rute=tuple(rute_po_vozilu[v.id] for v in scenarij.vozila),
        neisporucene=tuple(preostale.values()),
    )


def _najbolja(stanje: Stanje, preostale: dict[str, Narudzba]) -> tuple[Narudzba, Stanje] | None:
    """Narudžba koja stane i najranije počinje, s prednošću onima koje ne kasne.

    Hladnjača prvo uzima narudžbe koje traže hladnjaču. Za ostala vozila prvi dio
    ključa je uvijek False, pa se njihov izbor ne mijenja.
    """
    hladnjaca = stanje.vozilo.tip == HLADNJACA
    najbolja = None
    najbolji_kljuc = None
    for narudzba in preostale.values():
        novo = stane(stanje, narudzba)
        if novo is None:
            continue
        dostava = novo.koraci[-1]
        kljuc = (
            hladnjaca and not narudzba.hladnjaca,
            dostava.kasnjenje_min > 0,
            dostava.pocetak,
            km(stanje.lokacija, narudzba.lokacija),
            narudzba.id,  # da izbor bude jednoznačan
        )
        if najbolji_kljuc is None or kljuc < najbolji_kljuc:
            najbolja, najbolji_kljuc = (narudzba, novo), kljuc
    return najbolja


def _slozi_ture(vozilo: Vozilo, preostale: dict[str, Narudzba]) -> list[list[Narudzba]]:
    """Pohlepno slaganje tura jednog vozila. Uzete narudžbe miče iz preostale."""
    stanje = pocni(vozilo)
    ture: list[list[Narudzba]] = []
    tura: list[Narudzba] = []
    while preostale:
        izbor = _najbolja(stanje, preostale)
        if izbor is None and tura:
            # U trenutnu turu ništa ne stane: probaj novu turu.
            u_depou = vrati_u_depo(stanje)
            izbor = _najbolja(u_depou, preostale)
            if izbor is not None:
                ture.append(tura)
                tura = []
        if izbor is None:
            break
        narudzba, stanje = izbor
        tura.append(narudzba)
        del preostale[narudzba.id]
    if tura:
        ture.append(tura)
    return ture


def _dva_opt(vozilo: Vozilo, ture: list[list[Narudzba]]) -> Ruta:
    """Okreći dijelove tura dok to smanjuje km bez više kašnjenja i bez kršenja 9 h."""
    ture = [list(t) for t in ture]
    najbolja = simuliraj(vozilo, ture)
    najmanje_kasnjenja = broj_kasnjenja(najbolja)

    poboljsano = True
    while poboljsano:
        poboljsano = False
        for t, tura in enumerate(ture):
            tocke = [DEPO] + [n.lokacija for n in tura] + [DEPO]
            for i in range(len(tura) - 1):
                for j in range(i + 1, len(tura)):
                    # Okretanje tura[i..j]: veze (i-1, i) i (j, j+1) postaju (i-1, j) i (i, j+1).
                    a, b, c, d = tocke[i], tocke[i + 1], tocke[j + 1], tocke[j + 2]
                    usteda = km(a, b) + km(c, d) - km(a, c) - km(b, d)
                    if usteda <= 1e-9:
                        continue
                    nova_tura = tura[:i] + tura[i : j + 1][::-1] + tura[j + 1 :]
                    kandidat = ture[:t] + [nova_tura] + ture[t + 1 :]
                    ruta = simuliraj(vozilo, kandidat)
                    if radno_vrijeme(ruta) > RADNI_DAN_MIN:
                        continue
                    if broj_kasnjenja(ruta) > najmanje_kasnjenja:
                        continue
                    ture, najbolja = kandidat, ruta
                    najmanje_kasnjenja = broj_kasnjenja(ruta)
                    poboljsano = True
                    break
                if poboljsano:
                    break
            if poboljsano:
                break
    return najbolja
