"""Provjera pravila iz ZADATAK.md na gotovom rasporedu.

Provjera ne ovisi o dispečeru i ne vjeruje zapisanim vremenima: vožnju između
koraka ponovno računa iz lokacija. Vraća popis kršenja; prazan popis znači da je
raspored ispravan.

Pravilo 0 nije u ZADATAK.md. Znači da se raspored ne slaže sam sa sobom:
vremena ne odgovaraju udaljenostima, vozilo ne postoji ili ima dvije rute.
"""

from collections import Counter
from dataclasses import dataclass

from dostava_sim.modeli import (
    DEPO,
    HLADNJACA,
    KAMION,
    Dostava,
    Pauza,
    Povratak,
    Raspored,
    Ruta,
    Scenarij,
    Utovar,
    hhmm,
)
from dostava_sim.pravila import (
    PAUZA_MIN,
    POCETAK_DANA,
    RADNI_DAN_MIN,
    UTOVAR_MIN,
    VOZNJA_DO_PAUZE_MIN,
    ZADRZAVANJE_MIN,
)
from dostava_sim.udaljenost import minute


@dataclass(frozen=True)
class Krsenje:
    pravilo: int  # broj pravila iz ZADATAK.md, 0 = raspored se ne slaže sam sa sobom
    vozilo: str | None  # None kad kršenje ne pripada jednom vozilu
    opis: str


def provjeri(scenarij: Scenarij, raspored: Raspored) -> list[Krsenje]:
    """Provjeri sva pravila i vrati popis kršenja."""
    krsenja = _pravilo_0_vozila(scenarij, raspored)
    for ruta in raspored.rute:
        for provjera_rute in _PROVJERE_RUTE:
            krsenja.extend(provjera_rute(ruta))
    krsenja.extend(_pravilo_6(scenarij, raspored))
    return krsenja


# --- Pravilo 0: dosljednost -------------------------------------------------


def _pravilo_0_vozila(scenarij: Scenarij, raspored: Raspored) -> list[Krsenje]:
    krsenja = []
    poznata = {v.id for v in scenarij.vozila}
    broj_ruta = Counter(r.vozilo.id for r in raspored.rute)
    for vozilo_id, broj in broj_ruta.items():
        if vozilo_id not in poznata:
            krsenja.append(Krsenje(0, vozilo_id, "vozilo ne postoji u scenariju"))
        if broj > 1:
            krsenja.append(Krsenje(0, vozilo_id, f"vozilo ima {broj} rute, smije imati jednu"))
    return krsenja


def _pravilo_0_vremena(ruta: Ruta) -> list[Krsenje]:
    """Svaki korak počinje točno kad prethodni završi, uvećano za vožnju.

    Jedino dopušteno čekanje je čekanje na početak prozora. Svaki korak se
    uspoređuje sa zapisanim krajem prethodnog, pa jedna greška ne povlači lanac.
    """
    krsenja = []
    v = ruta.vozilo.id
    lokacija = DEPO
    vrijeme = ruta.polazak
    for korak in ruta.koraci:
        if isinstance(korak, Dostava):
            n = korak.narudzba
            ocekivano = vrijeme + minute(lokacija, n.lokacija)
            if korak.dolazak != ocekivano:
                krsenja.append(Krsenje(0, v, (
                    f"{n.id}: zapisan dolazak {hhmm(korak.dolazak)}, "
                    f"a prema udaljenosti {hhmm(ocekivano)}"
                )))
            dopusteni_pocetak = {korak.dolazak, max(korak.dolazak, n.prozor_od)}
            if korak.pocetak not in dopusteni_pocetak:
                krsenja.append(Krsenje(0, v, (
                    f"{n.id}: početak {hhmm(korak.pocetak)} nije ni dolazak "
                    "ni početak prozora"
                )))
            lokacija = n.lokacija
            vrijeme = korak.kraj
        elif isinstance(korak, Povratak):
            ocekivano = vrijeme + minute(lokacija, DEPO)
            if korak.dolazak != ocekivano:
                krsenja.append(Krsenje(0, v, (
                    f"povratak u depo zapisan u {hhmm(korak.dolazak)}, "
                    f"a prema udaljenosti {hhmm(ocekivano)}"
                )))
            lokacija = DEPO
            vrijeme = korak.dolazak
        else:  # Utovar ili Pauza: na mjestu, odmah nakon prethodnog koraka
            if korak.pocetak != vrijeme:
                naziv = "utovar" if isinstance(korak, Utovar) else "pauza"
                krsenja.append(Krsenje(0, v, (
                    f"{naziv} počinje u {hhmm(korak.pocetak)}, "
                    f"a prethodni korak završava u {hhmm(vrijeme)}"
                )))
            vrijeme = korak.kraj
    return krsenja


# --- Pravila 1–9 -------------------------------------------------------------


def _pravilo_1(ruta: Ruta) -> list[Krsenje]:
    """Vozilo nikad nije preopterećeno. Teret se broji po turi."""
    krsenja = []
    vozilo = ruta.vozilo
    for broj, tura in enumerate(ruta.ture, start=1):
        masa = sum(d.narudzba.masa_kg for d in tura)
        volumen = sum(d.narudzba.volumen_m3 for d in tura)
        if masa > vozilo.nosivost_kg:
            krsenja.append(Krsenje(1, vozilo.id, (
                f"tura {broj}: {masa:g} kg, nosivost je {vozilo.nosivost_kg:g} kg"
            )))
        if volumen > vozilo.volumen_m3:
            krsenja.append(Krsenje(1, vozilo.id, (
                f"tura {broj}: {volumen:g} m³, volumen je {vozilo.volumen_m3:g} m³"
            )))
    return krsenja


def _pravilo_2(ruta: Ruta) -> list[Krsenje]:
    """Svaka tura se vraća u depo, dakle ruta s dostavama završava povratkom."""
    ima_dostava = any(isinstance(k, Dostava) for k in ruta.koraci)
    if ima_dostava and not isinstance(ruta.koraci[-1], Povratak):
        return [Krsenje(2, ruta.vozilo.id, "ruta ne završava povratkom u depo")]
    return []


def _pravilo_3(ruta: Ruta) -> list[Krsenje]:
    """Radni dan najviše 9 h. Pauza kamiona se ne broji, utovar se broji."""
    krsenja = []
    v = ruta.vozilo.id
    if ruta.polazak < POCETAK_DANA:
        krsenja.append(Krsenje(3, v, (
            f"polazak u {hhmm(ruta.polazak)}, najraniji je {hhmm(POCETAK_DANA)}"
        )))
    pauze = 0
    if ruta.vozilo.tip == KAMION:
        pauze = sum(k.kraj - k.pocetak for k in ruta.koraci if isinstance(k, Pauza))
    rad = ruta.kraj_dana - ruta.polazak - pauze
    if rad > RADNI_DAN_MIN:
        krsenja.append(Krsenje(3, v, (
            f"radni dan traje {rad} min, najviše je {RADNI_DAN_MIN} min"
        )))
    return krsenja


def _pravilo_4(ruta: Ruta) -> list[Krsenje]:
    """Zadržavanje na svakoj adresi je 5 minuta."""
    return [
        Krsenje(4, ruta.vozilo.id, (
            f"{k.narudzba.id}: zadržavanje {k.kraj - k.pocetak} min, "
            f"mora biti {ZADRZAVANJE_MIN} min"
        ))
        for k in ruta.koraci
        if isinstance(k, Dostava) and k.kraj - k.pocetak != ZADRZAVANJE_MIN
    ]


def _pravilo_5(ruta: Ruta) -> list[Krsenje]:
    """Dostava ne počinje prije prozora, a kašnjenje je točno zapisano."""
    krsenja = []
    v = ruta.vozilo.id
    for k in ruta.koraci:
        if not isinstance(k, Dostava):
            continue
        n = k.narudzba
        if k.pocetak < n.prozor_od:
            krsenja.append(Krsenje(5, v, (
                f"{n.id}: dostava u {hhmm(k.pocetak)}, prije prozora "
                f"{hhmm(n.prozor_od)}–{hhmm(n.prozor_do)}"
            )))
        stvarno = max(0, k.dolazak - n.prozor_do)
        if k.kasnjenje_min != stvarno:
            krsenja.append(Krsenje(5, v, (
                f"{n.id}: zapisano kašnjenje {k.kasnjenje_min} min, stvarno {stvarno} min"
            )))
    return krsenja


def _pravilo_6(scenarij: Scenarij, raspored: Raspored) -> list[Krsenje]:
    """Svaka narudžba je točno jednom isporučena ili prijavljena kao neisporučena."""
    krsenja = []
    pojave: Counter[str] = Counter()
    for ruta in raspored.rute:
        for k in ruta.koraci:
            if isinstance(k, Dostava):
                pojave[k.narudzba.id] += 1
    for n in raspored.neisporucene:
        pojave[n.id] += 1

    poznate = {n.id for n in scenarij.narudzbe}
    for n in scenarij.narudzbe:
        broj = pojave[n.id]
        if broj == 0:
            krsenja.append(Krsenje(6, None, (
                f"{n.id}: nije ni isporučena ni prijavljena kao neisporučena"
            )))
        elif broj > 1:
            krsenja.append(Krsenje(6, None, f"{n.id}: pojavljuje se {broj} puta"))
    for nepoznata in sorted(set(pojave) - poznate):
        krsenja.append(Krsenje(6, None, f"{nepoznata}: narudžba ne postoji u scenariju"))
    return krsenja


def _pravilo_7(ruta: Ruta) -> list[Krsenje]:
    """Kamion: 45 min pauze nakon najviše 4,5 h čiste vožnje. Kombi nema pauzu."""
    krsenja = []
    v = ruta.vozilo.id
    if ruta.vozilo.tip != KAMION:
        for k in ruta.koraci:
            if isinstance(k, Pauza):
                krsenja.append(Krsenje(7, v, (
                    f"pauza u {hhmm(k.pocetak)}: pauza je samo za kamion"
                )))
        return krsenja

    voznja = 0
    prijavljeno = False  # jedno kršenje po razdoblju bez pauze
    lokacija = DEPO
    for k in ruta.koraci:
        if isinstance(k, Pauza):
            trajanje = k.kraj - k.pocetak
            if trajanje != PAUZA_MIN:
                krsenja.append(Krsenje(7, v, (
                    f"pauza u {hhmm(k.pocetak)} traje {trajanje} min, mora {PAUZA_MIN} min"
                )))
            if trajanje >= PAUZA_MIN:  # prekratka pauza ne poništava vožnju
                voznja = 0
                prijavljeno = False
            continue
        if isinstance(k, Dostava):
            cilj, opis_cilja = k.narudzba.lokacija, k.narudzba.id
        elif isinstance(k, Povratak):
            cilj, opis_cilja = DEPO, "depo"
        else:  # utovar nije vožnja
            continue
        voznja += minute(lokacija, cilj)
        lokacija = cilj
        if voznja > VOZNJA_DO_PAUZE_MIN and not prijavljeno:
            krsenja.append(Krsenje(7, v, (
                f"{voznja} min vožnje bez pauze do {opis_cilja}, "
                f"najviše je {VOZNJA_DO_PAUZE_MIN} min"
            )))
            prijavljeno = True
    return krsenja


def _pravilo_8(ruta: Ruta) -> list[Krsenje]:
    """Ponovni utovar traje 20 min, samo u depou, i prije svake nove ture."""
    krsenja = []
    v = ruta.vozilo.id
    # Na početku dana vozilo je u depou i već utovareno (prvi utovar se ne broji).
    u_depou = True
    utovareno = True
    for k in ruta.koraci:
        if isinstance(k, Povratak):
            u_depou = True
            utovareno = False
        elif isinstance(k, Utovar):
            trajanje = k.kraj - k.pocetak
            if trajanje != UTOVAR_MIN:
                krsenja.append(Krsenje(8, v, (
                    f"utovar u {hhmm(k.pocetak)} traje {trajanje} min, mora {UTOVAR_MIN} min"
                )))
            if not u_depou:
                krsenja.append(Krsenje(8, v, f"utovar u {hhmm(k.pocetak)} nije u depou"))
            utovareno = True
        elif isinstance(k, Dostava):
            if u_depou and not utovareno:
                krsenja.append(Krsenje(8, v, (
                    f"tura koja počinje s {k.narudzba.id} nema utovar u depou"
                )))
            u_depou = False
        # Pauza ne mijenja mjesto ni teret.
    return krsenja


def _pravilo_9(ruta: Ruta) -> list[Krsenje]:
    """Narudžbu koja traži hladnjaču smije voziti samo hladnjača."""
    if ruta.vozilo.tip == HLADNJACA:
        return []  # hladnjača smije voziti i obične narudžbe
    return [
        Krsenje(9, ruta.vozilo.id, (
            f"{k.narudzba.id}: traži hladnjaču, a vozi je {ruta.vozilo.tip}"
        ))
        for k in ruta.koraci
        if isinstance(k, Dostava) and k.narudzba.hladnjaca
    ]


_PROVJERE_RUTE = (
    _pravilo_0_vremena,
    _pravilo_1,
    _pravilo_2,
    _pravilo_3,
    _pravilo_4,
    _pravilo_5,
    _pravilo_7,
    _pravilo_8,
    _pravilo_9,
)
