"""Ravnomjerni dispečer: sva vozila rade istodobno, zatim 2-opt i umetanje.

Rješava poznatu slabost 1 pametnog dispečera, koji puni vozilo po vozilo pa
zadnja vozila ostanu prazna dok prva kasne. Ovdje se dan odvija događajno:
na red uvijek dolazi vozilo s najranijim trenutnim satom (pri izjednačenju
ono s manjim id-om) i uzima jednu narudžbu.

Vozilo bira po istom ključu kao pametni: hladnjača prvo narudžbe za hladnjaču,
prednost onima koje neće kasniti, zatim najraniji početak dostave (vožnja +
čekanje prozora), pa km. Pritom preskače narudžbe koje neko drugo aktivno vozilo
iz svog trenutnog mjesta može početi ranije: te su „tuđe“, jer su tom vozilu
bliže. Ako su mu sve narudžbe koje stanu tuđe, ipak uzima najbolju, da ne stoji.
Bez toga se vozila križaju po cijeloj karti i km po narudžbi rastu.

Kad vozilu ništa više ne stane po teretu, vraća se u depo po novu turu.
Kad mu ništa ne stane u radni dan, ispada iz reda.

Zatim 2-opt (isti kao u pametnom) okreće dijelove tura dok god to smanjuje km,
a da broj kašnjenja ne poraste i radni dan ostane unutar 9 h.

Na kraju se svaka narudžba koja je ostala neraspoređena pokuša umetnuti na
bilo koje mjesto bilo koje ture bilo kojeg vozila, ili kao nova tura na kraju
dana. Bira se mjesto s najmanje novih kašnjenja, pa s najmanje dodatnih km.
Kašnjenje je dopušteno; neisporučena ostaje samo narudžba koja nigdje ne stane
po pravilima 1–9. Promijenjena vozila još jednom prolaze 2-opt.

Sva vremena računa simulacija.py; ovaj modul samo bira narudžbe i redoslijed.
Nema slučajnosti.
"""

from dostava_sim.dispecer.pametni import _dva_opt, _najbolja
from dostava_sim.modeli import HLADNJACA, Narudzba, Raspored, Ruta, Scenarij, Vozilo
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

Ture = list[list[Narudzba]]


def rasporedi(scenarij: Scenarij) -> Raspored:
    preostale = {n.id: n for n in sorted(scenarij.narudzbe, key=lambda n: n.id)}
    ture = _slozi_istodobno(scenarij.vozila, preostale)
    rute = {v.id: _dva_opt(v, ture[v.id]) for v in scenarij.vozila}

    promijenjena = _umetni_preostale(scenarij.vozila, rute, preostale)
    for vozilo in scenarij.vozila:
        if vozilo.id in promijenjena:
            rute[vozilo.id] = _dva_opt(vozilo, _ture_rute(rute[vozilo.id]))

    return Raspored(
        rute=tuple(rute[v.id] for v in scenarij.vozila),
        neisporucene=tuple(preostale.values()),
    )


def _slozi_istodobno(vozila: tuple[Vozilo, ...], preostale: dict[str, Narudzba]) -> dict[str, Ture]:
    """Događajno slaganje tura svih vozila. Uzete narudžbe miče iz preostale."""
    stanja: dict[str, Stanje] = {v.id: pocni(v) for v in vozila}
    ture: dict[str, Ture] = {v.id: [[]] for v in vozila}
    aktivna = set(stanja)
    # Za svako vozilo: kad bi iz trenutnog stanja moglo početi koju narudžbu.
    # Računa se ponovno samo kad se vozilo pomakne.
    pocetci: dict[str, dict[str, int]] = {}

    def pocetci_vozila(vid: str) -> dict[str, int]:
        if vid not in pocetci:
            redak = {}
            for narudzba in preostale.values():
                novo = stane(stanja[vid], narudzba)
                if novo is not None:
                    redak[narudzba.id] = novo.koraci[-1].pocetak
            pocetci[vid] = redak
        return pocetci[vid]

    while aktivna and preostale:
        vid = min(aktivna, key=lambda i: (stanja[i].vrijeme, i))
        stanje = stanja[vid]

        moje = pocetci_vozila(vid)
        ostala = [pocetci_vozila(w) for w in sorted(aktivna) if w != vid]
        svoje = {
            nid: preostale[nid]
            for nid in moje
            if nid in preostale
            and not any(nid in tudje and tudje[nid] < moje[nid] for tudje in ostala)
        }
        izbor = _najbolja(stanje, svoje)
        if izbor is None:
            izbor = _najbolja(stanje, preostale)  # sve su tuđe: ipak ne stoji
        if izbor is None and stanje.dostava_u_turi > 0:
            # U trenutnu turu ništa ne stane: probaj novu turu.
            izbor = _najbolja(vrati_u_depo(stanje), preostale)
            if izbor is not None:
                ture[vid].append([])
        if izbor is None:
            aktivna.discard(vid)  # ništa više ne stane u radni dan
            continue

        narudzba, stanja[vid] = izbor
        pocetci.pop(vid, None)
        ture[vid][-1].append(narudzba)
        del preostale[narudzba.id]

    return {vid: [t for t in vozila_ture if t] for vid, vozila_ture in ture.items()}


def _ture_rute(ruta: Ruta) -> Ture:
    return [[d.narudzba for d in tura] for tura in ruta.ture]


def _tura_stane(vozilo: Vozilo, tura: list[Narudzba]) -> bool:
    """Pravilo 1: teret ture ne prelazi nosivost ni volumen vozila."""
    return (
        sum(n.masa_kg for n in tura) <= vozilo.nosivost_kg
        and sum(n.volumen_m3 for n in tura) <= vozilo.volumen_m3
    )


def _umetni_preostale(
    vozila: tuple[Vozilo, ...], rute: dict[str, Ruta], preostale: dict[str, Narudzba]
) -> set[str]:
    """Umetni neraspoređene narudžbe gdje god stanu. Vraća id-ove promijenjenih vozila."""
    promijenjena: set[str] = set()
    for narudzba in list(preostale.values()):
        najbolje = None  # (ključ, id vozila, nova ruta)
        for vozilo in vozila:
            if narudzba.hladnjaca and vozilo.tip != HLADNJACA:
                continue  # pravilo 9
            stara = rute[vozilo.id]
            stara_kasnjenja = broj_kasnjenja(stara)
            ture = _ture_rute(stara)
            kandidati = [ture + [[narudzba]]]  # nova tura na kraju dana
            for t, tura in enumerate(ture):
                for i in range(len(tura) + 1):
                    nova_tura = tura[:i] + [narudzba] + tura[i:]
                    if _tura_stane(vozilo, nova_tura):
                        kandidati.append(ture[:t] + [nova_tura] + ture[t + 1 :])
            for kandidat in kandidati:
                if not _tura_stane(vozilo, kandidat[-1]):
                    continue
                ruta = simuliraj(vozilo, kandidat)
                if radno_vrijeme(ruta) > RADNI_DAN_MIN:
                    continue
                kljuc = (
                    broj_kasnjenja(ruta) - stara_kasnjenja,
                    ruta.ukupno_km - stara.ukupno_km,
                    vozilo.id,
                )
                if najbolje is None or kljuc < najbolje[0]:
                    najbolje = (kljuc, vozilo.id, ruta)
        if najbolje is not None:
            _, vid, ruta = najbolje
            rute[vid] = ruta
            promijenjena.add(vid)
            del preostale[narudzba.id]
    return promijenjena
