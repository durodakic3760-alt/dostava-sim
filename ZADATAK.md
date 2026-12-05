# Zadatak: Simulator dostave „Brzi Paket d.o.o.“ (izmišljena firma)

## Svrha
Simulirati jedan radni dan regionalne dostavne firme i usporediti strategije raspodjele
narudžbi po vozilima. Usporedba ide po kilometrima, kašnjenjima, iskorištenosti vozila
i broju neisporučenih narudžbi.

## Opseg prve verzije
- Jedan depo, 3–8 vozila, 30–150 narudžbi dnevno.
- Lokacije su izmišljene točke (koordinate u km) na području ~50 × 50 km oko depoa.
- Udaljenost = zračna linija × 1,3 (aproksimacija ceste). Prosječna brzina 50 km/h.
- Tri vrste vozila: kombi (1.200 kg, 10 m³), mali kamion (3.500 kg, 20 m³)
  i hladnjača (1.000 kg, 8 m³).
- Izlaz u terminalu i u datotekama. **Bez** karte, stvarnih adresa, prometa i web sučelja.

## Pravila (moraju vrijediti uvijek)
1. Vozilo nikad ne smije biti preopterećeno, ni po masi ni po volumenu.
2. Svako vozilo kreće iz depoa i vraća se u depo.
3. Radni dan vozača je najviše 9 sati, uključujući povratak u depo i ponovni utovar u depou.
   Pauza iz pravila 7 ne ulazi u tih 9 sati.
4. Zadržavanje na svakoj adresi je 5 minuta.
5. Svaka narudžba ima vremenski prozor (npr. 08:00–12:00). Dolazak nakon prozora je kašnjenje.
   Vozilo koje stigne prije prozora čeka do početka prozora. Dostava prije prozora nije dopuštena.
6. Narudžba koja se ne može rasporediti mora se prijaviti kao neisporučena, nikad tiho izgubiti.
   Neisporučena smije biti samo narudžba koju nijedno vozilo ne može uzeti: kršenje je ako bi
   stala kao nova tura na kraj rute nekog vozila bez kršenja pravila 1–9. Kašnjenje nije razlog.
7. Mali kamion mora imati 45 minuta pauze nakon 4,5 sata vožnje. Za kombi i hladnjaču ovo pravilo ne vrijedi.
   4,5 sata je čista vožnja: vrijeme na adresama i ponovni utovar se ne broje.
   Pauza traje točno 45 minuta. Samo mali kamion ima pauzu.
8. Vozilo smije voziti više tura dnevno. Svaka tura kreće iz depoa i završava u depou.
   Ponovni utovar u depou traje 20 minuta.
9. Narudžba koja traži hladnjaču smije se voziti samo hladnjačom.
   Hladnjača smije voziti i obične narudžbe.

## Izlaz
- Ruta po vozilu: redoslijed stanica, vrijeme dolaska, teret.
- Dnevni izvještaj: ukupni km, broj i prosjek kašnjenja, iskorištenost vozila,
  popis neisporučenih narudžbi.
- Iskorištenost vozila su dva broja:
  - radno vrijeme u % od 9 h (pauza kamiona se ne broji, kao u pravilu 3),
  - prosječna popunjenost tura po masi, u % od nosivosti vozila.
- Izvještaj u terminalu i kao CSV: jedan redak po dostavi (vozilo, tura, narudžba,
  dolazak, kašnjenje, teret) i zasebna CSV datoteka s izvještajem po vozilu.
  CSV je za hrvatski Excel: separator točka-zarez, decimalni zarez, UTF-8 s BOM-om.

## Kriteriji uspjeha
- Isti „seed“ (početni broj generatora) daje uvijek isti rezultat.
- Svako pravilo iz popisa ima automatski test.
- „Pametna“ strategija ima manje km po isporučenoj narudžbi od „naivne“, a broj kašnjenja
  i broj neisporučenih narudžbi pritom ne smije porasti. Ukupni km nisu mjerilo jer
  strategija koja manje isporuči i manje vozi.
- 150 narudžbi se izračuna za manje od 5 sekundi.

## Poznate slabosti
1. Pametni dispečer puni vozilo po vozilo, pa neka vozila ostanu neiskorištena
   dok druga kasne (seed 42: V3 bez dostava, V4 i V5 ukupno 6 kašnjenja).
2. Kombi i hladnjača nemaju stanku. Zakon o radu (čl. 73) traži najmanje 30 min
   stanke za radnika koji radi najmanje 6 h dnevno.
