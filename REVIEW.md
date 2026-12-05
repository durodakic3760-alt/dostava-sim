# Code review: dostava-sim

## Uvod

Pregledan je cijeli kod u `dostava_sim/` i `tests/` iz commita **dc6e23b** („Razina 6: hladnjača
i pravilo 9, uz referencu izlaza“). Mjerila su ZADATAK.md, PLAN.md i CLAUDE.md (pravila 1–9 i
odluke iz razine 1). Brojevi redaka odnose se na taj commit. Datoteke koje su nastale poslije
(dashboard, ravnomjerni dispečer i njihovi testovi) nisu pregledane.

Svaki nalaz provjeren je malom skriptom nad kopijom commita izvan projekta (`git archive dc6e23b`).
Dodatno je napravljeno sljedeće:
- široki prolaz: 2.430 rasporeda (3–8 vozila, sve dopuštene hladnjače, 30/90/150 narudžbi,
  seedovi 1–15, oba dispečera), na kojima `provjera` nije našla nijedno kršenje;
- test mutacijama: namjerno pokvaren kod, da se vidi hvataju li ga testovi.

Na generiranim podacima nije nađena nijedna greška koja daje krivi izlaz. Zato nijedan nalaz nije
kritičan. Najozbiljniji nalazi su rupe u `provjera.py`: pogrešni rasporedi koje provjera prihvati.

**Ljestvica ozbiljnosti**
- **kritično**: program daje krive rezultate ili krši pravilo na uobičajenim ulazima;
- **visoko**: provjera ili dispečer propušta kršenje pravila ili gubi podatke, ali za to treba ulaz
  koji generator ne daje;
- **srednje**: rupa u testovima ili rubni slučaj koji može sakriti buduću grešku;
- **nisko**: lažno upozorenje, nedosljednost ili održavanje.

---

## 1. Provjera vjeruje vozilu i narudžbama iz rasporeda, a ne iz scenarija

- **Ozbiljnost:** visoko
- **Mjesto:** `dostava_sim/provjera.py:58-67` (`_pravilo_0_vozila`), `provjera.py:198-220`
  (`_pravilo_6`). Kapacitet se čita iz `ruta.vozilo` (`provjera.py:123-131`), a prozor i oznaka
  hladnjače iz `k.narudzba` (`provjera.py:184-190`, `305`).
- **Obrazloženje:** Pravilo 0 uspoređuje samo **id** vozila sa scenarijem. Pravilo 6 uspoređuje
  samo **id** narudžbe. Sve ostale provjere uzimaju nosivost, tip, prozor, masu i oznaku hladnjače
  iz kopija koje je zapisao dispečer. Dispečer koji promijeni te kopije prođe bez ijednog kršenja.
  To je u suprotnosti s idejom provjere iz CLAUDE.md: provjera ne smije vjerovati onome što dispečer
  zapiše.
  Primjer: scenarij ima kombi V1 i narudžbe N1 (5.000 kg), H1 (traži hladnjaču) i N2 (prozor
  08:00–08:01).
  - Ruta za `Vozilo("V1", HLADNJACA, 99999, 999)` koja vozi N1, H1 i N2 (s N2 kojoj je prozor
    produljen do 17:00) daje `provjeri(...) == []`.
  - Ruta pravog kombija s kopijama `replace(N1, masa_kg=10)`, `replace(H1, hladnjaca=False)` i
    `replace(N2, prozor_do=1020)` također daje `[]`.
  - S pravim narudžbama ista ruta daje kršenja pravila 1 i 9.
- **Prijedlog:** Na početku `provjeri` napraviti rječnike `id → Vozilo` i `id → Narudzba` iz
  scenarija. U pravilu 0 prijaviti svaku rutu kojoj `ruta.vozilo` nije jednak vozilu iz scenarija.
  Prijaviti i svaku dostavu ili neisporučenu narudžbu kojoj objekt nije jednak onome iz scenarija.
  Druga mogućnost: sve provjere neka koriste objekte iz scenarija.
- **Status:** potvrđeno primjerom.

## 2. Provjera ne može otkriti lažno „neisporučene“ narudžbe

- **Ozbiljnost:** visoko
- **Mjesto:** `dostava_sim/provjera.py:198-220` (`_pravilo_6`)
- **Obrazloženje:** CLAUDE.md kaže: „Neisporučena je samo narudžba koju nijedno vozilo ne može uzeti
  po pravilima 1–9.“ Provjera gleda samo je li svaka narudžba prijavljena točno jednom. Zato
  „dispečer“ koji ništa ne vozi i sve proglasi neisporučenim prolazi bez kršenja.
  Primjer (`generiraj(42, 100, 5)`): rute bez koraka i `neisporucene = sve narudžbe` daju
  `provjeri(...) == []`. Svaka od tih 100 narudžbi pritom bi stala u prazno vozilo
  (`stane(pocni(v), n)`).
  Isti problem vrijedi za kriterij uspjeha. Naivni dispečer na tom seedu ostavlja 62 od 100 narudžbi
  neisporučenima. Pametni ga zato lako pobijedi, a nijedan test ne gleda je li to opravdano.
  Dobra vijest: nijedan od dva postojeća dispečera ne krši pravilo ni uz strožu provjeru. Na
  seedovima 1–10 (100 narudžbi, 5 vozila) nijedna od 589 neisporučenih narudžbi naivnog dispečera
  ne stane kao nova zadnja tura nekog vozila.
- **Prijedlog:** U `provjera.py` dodati provjeru za pravilo 6 koja za svaku neisporučenu narudžbu
  pokaže da je ne može uzeti nijedno vozilo. Najmanje to znači: ne stane kao nova tura na kraju
  rute nijednog vozila (kapacitet, pravilo 9, `kraj_dana` + utovar + vožnja + čekanje + 5 min +
  povratak ≤ 9 h). Računati neovisno, preko `udaljenost.minute`. Prije toga treba pitati korisnika
  što točno znači „ne može uzeti“: samo dodavanje na kraj rute ili i umetanje u postojeću turu.
- **Status:** potvrđeno primjerom.

## 3. Pametni dispečer tiho gubi narudžbe i vozila s istim id-jem, a provjera to ne vidi

- **Ozbiljnost:** srednje
- **Mjesto:** `dostava_sim/dispecer/pametni.py:29` (`preostale = {n.id: n ...}`),
  `pametni.py:30-37` (`rute_po_vozilu[vozilo.id]`), `dostava_sim/provjera.py:201-217`
- **Obrazloženje:** `Scenarij` ne traži da id-jevi budu jedinstveni. Generator ih daje jedinstvene,
  ali ručno složeni scenarij (testovi, budući unos iz datoteke) ne mora.
  - Dvije različite narudžbe s id-jem `N1`: pametni dispečer isporuči jednu, a druga **nestane**
    (isporučeno 1, neisporučeno 0). Provjera ne prijavi ništa, jer broji pojave po id-ju: `N1` se
    pojavi jednom. To je točno ono što pravilo 6 zabranjuje.
  - Naivni dispečer obje isporuči ispravno, a provjera tada **lažno** prijavi „N1: pojavljuje se
    2 puta“, i to dvaput.
  - Dva vozila s id-jem `V1` (kombi i kamion): ruta kamiona prepiše rutu kombija, a narudžbe koje
    je kamion uzeo nestanu. Ovo provjera ipak uhvati (pravila 0 i 6).
- **Prijedlog:** U `Scenarij.__post_init__` (ili na početku `generiraj`, dispečera i `provjeri`)
  odbiti scenarij s ponovljenim id-jem narudžbe ili vozila. U `provjera.py` takav scenarij
  prijaviti kao pravilo 0.
- **Status:** potvrđeno primjerom.

## 4. Pauze kamiona bez ograničenja produljuju radni dan preko 9 h

- **Ozbiljnost:** srednje
- **Mjesto:** `dostava_sim/provjera.py:154-157` (pravilo 3 oduzima **sve** pauze kamiona),
  `provjera.py:239-247` (pravilo 7 provjerava samo trajanje pauze),
  `tests/test_pravila.py:98-102` (test smatra ispravnom pauzu u 08:00, prije ikakve vožnje)
- **Obrazloženje:** Pravilo 3 kaže da u 9 h ne ulazi „pauza iz pravila 7“, a to je pauza nakon
  4,5 h vožnje. Provjera oduzima svaku pauzu od 45 min, bez obzira na to koliko se prije nje vozilo.
  Primjer: kamion napravi 5 pauza u depou u 08:00 bez vožnje, zatim dostavi narudžbu s prozorom
  19:00–19:30 i vrati se u **19:13**. Bruto je to 673 min, a provjera vraća `[]`. Simulacija takve
  rute ne slaže, ali provjera mora biti neovisna o dispečeru.
- **Prijedlog:** Odluka za korisnika (CLAUDE.md: pitati prije promjene). Jedna mogućnost: od radnog
  dana oduzeti samo pauze ispred kojih je bila vožnja koja bez pauze prelazi 4,5 h, ili najviše
  `ukupna_voznja // VOZNJA_DO_PAUZE_MIN` pauza. Pauzu bez potrebe prijaviti kao pravilo 7. Test
  `test_pravilo_3_ispravan_pauza_se_ne_broji` zatim prilagoditi da pauza dođe nakon stvarne vožnje.
- **Status:** potvrđeno primjerom.

## 5. Više grana u `provjera.py` nema nijedan test

- **Ozbiljnost:** srednje
- **Mjesto:** `dostava_sim/provjera.py:65-66` (vozilo s dvije rute), `89-94` (početak dostave
  nije ni dolazak ni početak prozora), `107-112` (utovar ili pauza ne počinje odmah nakon
  prethodnog koraka), `218-219` (narudžba koja ne postoji u scenariju), `154-157` (utovar ulazi u
  9 h)
- **Obrazloženje:** Test mutacijama (`py -m pytest` bez `test_referenca.py`, 132 testa):
  - svaka od prve četiri grane zamijenjena je s `if False:` ili praznom petljom, i **svih 132
    testa i dalje prolazi**;
  - ako pravilo 3 počne oduzimati i utovar od radnog dana (suprotno odluci „ponovni utovar ulazi u
    9 h“), testovi i dalje prolaze;
  - ako se `!=` u provjerama trajanja pauze, utovara i zadržavanja zamijeni s `<`, testovi i dalje
    prolaze. Testirani su samo prekratki slučajevi, a ne predugi (npr. pauza od 60 min).
  ZADATAK.md traži da svako pravilo ima automatski test. PLAN.md (razina 3) traži da testovi padnu
  na lošem rasporedu.
- **Prijedlog:** U `tests/test_pravila.py` dodati po jedan loš raspored za svaku od tih grana:
  - dvije rute istog vozila;
  - `zamijeni_korak(..., pocetak=dolazak + 3)`;
  - `zamijeni_korak` na utovaru s pomaknutim `pocetak`;
  - neisporučena narudžba koje nema u scenariju;
  - kombi kojem samo zbog ponovnog utovara radni dan prijeđe 540 min;
  - pauza od 60 min i zadržavanje od 7 min.
- **Status:** potvrđeno primjerom (mutacije).

## 6. Kriterij uspjeha testiran je samo za 100 narudžbi, 5 vozila i bez hladnjača

- **Ozbiljnost:** srednje
- **Mjesto:** `tests/test_dispecer.py:63-66`, `dostava_sim/usporedba.py:57-60`
- **Obrazloženje:** `test_kriterij_uspjeha` uvijek koristi `usporedi(seed)` sa 100 narudžbi i
  5 vozila. Hladnjače, mali i veliki vozni park nisu pokriveni. U 1.080 kombinacija (3–8 vozila,
  sve dopuštene hladnjače, 30/60/100/150 narudžbi, seedovi 1–10) postoji jedan protuprimjer:
  `generiraj(1, 100, 3, broj_hladnjaca=1)`. Pametni tu isporuči 70 narudžbi, a naivni 24. Pametni
  ipak ima **6 kašnjenja, a naivni 5**. Time je doslovno prekršen uvjet „broj kašnjenja ne smije
  porasti“.
- **Prijedlog:** Proširiti parametre testa barem na konfiguracije s hladnjačama. Uz to s korisnikom
  dogovoriti mjeri li se kriterij apsolutnim brojem kašnjenja ili udjelom među isporučenima, i to
  zapisati u ZADATAK.md.
- **Status:** potvrđeno primjerom.

## 7. `test_pametni_hladnjaca_prvo_vozi_hladne` prolazi i bez onoga što testira

- **Ozbiljnost:** nisko
- **Mjesto:** `tests/test_dispecer.py:77-82`
- **Obrazloženje:** Test bi trebao uhvatiti hladnjaču koja potroši dan na obične narudžbe. Kad se
  prednost hladnih narudžbi izbaci iz ključa u `pametni.py:57` (`False,` umjesto
  `hladnjaca and not narudzba.hladnjaca,`), ovaj test i dalje prolazi. Pada samo
  `test_pametni_hladnjaca_bira_hladnu_prije_blize_obicne`. Na seedu 42 hladnjače ionako stignu
  odvesti sve hladne narudžbe, pa test ne može pasti.
- **Prijedlog:** Ručno složiti scenarij u kojem hladnjača bez prednosti doista ostavi hladnu
  narudžbu: jedna hladnjača, mnogo bližih običnih narudžbi s ranim prozorima, jedna daleka hladna.
  Druga mogućnost: tražiti seed na kojem test s mutacijom pada.
- **Status:** potvrđeno primjerom (mutacija).

## 8. Pravilo 2 lažno prijavljuje rutu koja nakon povratka završava pauzom ili utovarom

- **Ozbiljnost:** nisko
- **Mjesto:** `dostava_sim/provjera.py:138-143`
- **Obrazloženje:** Provjera gleda samo je li **zadnji korak** `Povratak`. Kamion s rutom
  `N1, depo, pauza` i kombi s rutom `N1, depo, utovar` vratili su se u depo, a dobiju kršenje
  pravila 2 „ruta ne završava povratkom u depo“. Simulacija takve rute ne slaže, ali provjera ne
  smije davati lažna kršenja jednog pravila za ono što je (najviše) problem drugog.
- **Prijedlog:** Tražiti da poslije **zadnje dostave** postoji `Povratak`:
  `zadnja = max(i for i, k in enumerate(koraci) if isinstance(k, Dostava))` i
  `any(isinstance(k, Povratak) for k in koraci[zadnja:])`. Utovar na kraju dana bez ture po želji
  prijaviti kao pravilo 8.
- **Status:** potvrđeno primjerom.

## 9. Kapacitet se uspoređuje u pomičnom zarezu, pa „točno puno“ vozilo ovisi o redoslijedu

- **Ozbiljnost:** nisko
- **Mjesto:** `dostava_sim/simulacija.py:152-155` (zbrajanje korak po korak u `teret_kg` i
  `teret_m3`), `dostava_sim/provjera.py:125-131` (`sum(...)`)
- **Obrazloženje:** 16 narudžbi čiji volumeni u decimalnom zapisu daju točno 10,00 m³ (nosivost
  kombija): `[0.4, 0.71, 0.79, 0.21, 0.56, 0.92, 0.98, 0.62, 0.13, 0.88, 0.65, 0.99, 0.31, 0.71,
  0.99, 0.15]`.
  - Ovim redom `stane` ih prihvati sve.
  - Obrnutim redom `stane` odbije zadnju, jer zbroj korak po korak ispadne `10.000000000000002`.
  - `provjera` za oba redoslijeda kaže da je sve u redu. Od Pythona 3.12 `sum()` zbraja floatove
    s kompenzacijom, pa daje točno 10,0. Stariji Python dao bi drugačiji rezultat.

  Dispečer i provjera tako koriste različitu aritmetiku za isto pravilo 1. Ishod na granici ovisi o
  redoslijedu narudžbi i o verziji Pythona. Za sada je to samo prestrogo, ne krivo.
- **Prijedlog:** Masu i volumen voditi u cijelim jedinicama, npr. 0,1 kg i litre: generator ionako
  zaokružuje na 1 i 2 decimale. Druga mogućnost: jedna zajednička funkcija `stane_u_kapacitet` s
  istim načinom zbrajanja za `simulacija` i `provjera`.
- **Status:** potvrđeno primjerom.

## 10. Brojevi iz pravila i granice upisani u tekst izvan `pravila.py` i generatora

- **Ozbiljnost:** nisko
- **Mjesto:** `dostava_sim/izvjestaj.py:227` (`"od 9 h"`), `dostava_sim/cli.py:30`
  (`"30–150"`), `cli.py:33` (`"3–8"`), `cli.py:37` (`"vozila − 2"`)
- **Obrazloženje:** CLAUDE.md: brojeve iz pravila ne pisati nigdje osim u `pravila.py`. Izvještaj
  računa postotak iz `RADNI_DAN_MIN`, ali uz njega piše „od 9 h“ kao tekst. Kad se
  `izvjestaj.RADNI_DAN_MIN` postavi na 600, ispis je „radno vrijeme 30,9 % od 9 h“, a postotak je
  zapravo od 10 h. Isto vrijedi za pomoć u CLI-ju: granice su ondje prepisane umjesto da se uzmu iz
  `generator.MIN_NARUDZBI`, `MAX_NARUDZBI`, `MIN_VOZILA` i `MAX_VOZILA`.
- **Prijedlog:** `f"od {RADNI_DAN_MIN // 60} h"` u izvještaju. U `cli.py` tekst pomoći složiti iz
  konstanti generatora.
- **Status:** potvrđeno primjerom.

---

## Što je dobro napravljeno

- **Ponovljivost:** sva slučajnost ide kroz jedan `random.Random(seed)`. Nigdje se ne iterira po
  skupu ili rječniku bez stalnog poretka. Pametni dispečer ima id narudžbe u ključu, pa izbor uvijek
  ispadne isti. Referentni test pokreće pravi CLI kao zaseban proces i uspoređuje izlaz bajt po bajt.
  To hvata i razlike koje nastaju zbog slučajnog hash-seeda.
- **Arhitektura se poštuje:** km i minute računaju se samo u `udaljenost.py`, a vremena rute samo u
  `simulacija.py`. Dispečeri samo biraju redoslijed. `provjera.py` (pravilo 0) ponovno računa
  dolaske iz udaljenosti, a `tests/pomocnici.slozi_rutu` je doista neovisan o simulaciji.
- **Testovi granica su dobri:** pravila 1, 3 i 7 imaju par „točno na granici prolazi, jedna jedinica
  preko pada“. Test za pravilo 7 provjerava i to da se 4,5 h vožnje broji preko više tura i da se
  utovar ne broji.
- **Ispravnost i brzina na stvarnim ulazima:** u 2.430 generiranih rasporeda nema nijednog kršenja.
  150 narudžbi pametni dispečer rasporedi i provjeri za najviše oko 0,2 s, a granica je 5 s.
