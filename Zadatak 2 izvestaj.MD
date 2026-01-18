## 1. Operator promene stanja

Glavni deo logike implementirao sam kroz klasu `AtollGame`, gde sam definisao pravila kretanja i uslove pobede.

### 🔹 Promena stanja na osnovu poteza
Za realizaciju ove funkcionalnosti, napisao sam metodu **`make_move(q, r)`**.
Ova metoda prima koordinate heksagona i vrši sledeće radnje:
1.  Prvo validira potez pozivom moje pomoćne funkcije `is_valid_move`, koja proverava granice table i da li je polje slobodno.
2.  Ukoliko je potez validan, ažuriram strukturu `self.board` postavljanjem odgovarajućeg kamenčića (Green ili Red).
3.  Odmah nakon toga pozivam proveru pobede i, ako igra nije gotova, menjam aktivnog igrača.

### 🔹 Određivanje svih mogućih poteza
Kao pripremu za narednu fazu (AI algoritam), implementirao sam metodu **`get_available_moves()`**.
Ova funkcija prolazi kroz skup svih validnih pozicija na tabli i filtrira one koje su trenutno prazne (`Player.EMPTY`) i nisu ostrva. Ovo mi omogućava da u svakom trenutku imam listu validnih grana za stablo igre.

### 🔹 Provera puta između nesusednih ostrva
Ovo je bio algoritamski najzahtevniji deo zadatka. U metodi **`check_victory`** iskoristio sam **BFS (Breadth-First Search)** algoritam.
* Ideja je da krenem od svakog kamenčića trenutnog igrača i pronađem sve povezane komponente.
* Za svaku pronađenu komponentu proveravam koja ostrva ona dodiruje, koristeći mapu `island_map` koju sam kreirao pri inicijalizaciji table.

### 🔹 Provera uslova pobede (Najkraći obodni put)
Kada detektujem da je igrač povezao dva ostrva, primenjujem matematičku formulu iz specifikacije zadatka.
Implementirao sam metodu **`_check_path_score`** koja računa:
1.  Dužinu puta između ostrva u smeru kazaljke na satu.
2.  Dužinu puta u suprotnom smeru.
3.  Uzima minimum te dve vrednosti.

Ako je taj minimum veći ili jednak parametru $d$ (koji iznosi 7 za standardnu tablu), proglašavam pobedu.

---

## 2. Grafički interfejs (GUI)

Za vizuelizaciju igre odlučio sam se za biblioteku **Pygame**, jer mi omogućava precizno iscrtavanje heksagonalne mreže.

### 🔹 Igra "Čovek protiv Čoveka"
Kroz klasu `AtollGUI` i mod `GameMode.HUMAN_VS_HUMAN` omogućio sam naizmenično igranje. Implementirao sam detekciju klika miša koja piksele ekrana preslikava u $(q, r)$ koordinate table, omogućavajući igračima intuitivno postavljanje kamenčića.

### 🔹 Unos početnih parametara
Pre pokretanja grafičkog prozora, napravio sam konzolni meni (`setup_game`) kroz koji korisnik može da podesi:
* Veličinu table ($n$), pri čemu sam ograničio unos na neparne brojeve između 3 i 9.
* Izbor igrača koji prvi igra (X ili O).

### 🔹 Prikaz stanja
Metoda **`draw_board`** osvežava ekran nakon svakog poteza. Pored samih kamenčića, dodao sam i prikaz relevantnih informacija: ko je na potezu, status partije, kao i vizuelnu indikaciju pobednika kada se partija završi.

---

## 3. Zaključak
Uspešno sam realizovao sve zahteve predviđene za Zadatak II. Kod je stabilan, pravila igre (uključujući specifično računanje obodnog puta) su u potpunosti ispoštovana, i igra je spremna za nadogradnju Min-Max algoritmom.