"""Naivni dispečer: narudžbe redom, svaka u prvo vozilo gdje stane.

Narudžba ide na kraj trenutne ture vozila. Ako tamo ne stane, pokuša se nova
tura istog vozila (povratak u depo i utovar). Ako ne stane ni u jedno vozilo,
prijavljuje se kao neisporučena.
"""

from dostava_sim.modeli import Raspored, Scenarij
from dostava_sim.simulacija import pocni, stane, vrati_u_depo, zavrsi


def rasporedi(scenarij: Scenarij) -> Raspored:
    stanja = [pocni(v) for v in scenarij.vozila]
    neisporucene = []

    for narudzba in sorted(scenarij.narudzbe, key=lambda n: n.id):
        for i, stanje in enumerate(stanja):
            novo = stane(stanje, narudzba)
            if novo is None and stanje.dostava_u_turi > 0:
                novo = stane(vrati_u_depo(stanje), narudzba)  # nova tura
            if novo is not None:
                stanja[i] = novo
                break
        else:
            neisporucene.append(narudzba)

    return Raspored(
        rute=tuple(zavrsi(s) for s in stanja),
        neisporucene=tuple(neisporucene),
    )
