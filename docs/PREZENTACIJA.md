# GrantFinder: prezentācijas apraksts (V8)

**Prasība (V8):** 6–12 slaidi: problēma, uzbūve, dati, MCP rīki, drošība, secinājumi. Formāts: HTML, PDF vai PowerPoint.
**Šis apraksts:** 10 slaidi. Katram slaidam ir dots virsraksts, teksts uz slaida, vizuālais elements un runātāja piezīmes. Visi skaitļi ir no reālās realizācijas un testiem. Vietas, kur jāievieto pēc publicēšanas iegūts rezultāts, ir atzīmētas ar **[pēc izvietošanas]**.

**Laiks:** demonstrācijai paredzētas 15 minūtes katram. Ieteikums: slaidi 1–7 ap 5 minūtēm, tiešraides demonstrācija (8. slaids) ap 7 minūtēm, 9.–10. slaids ap 2 minūtēm. Rezerves slaids R1 ir jautājumiem.

**Noformējums:** mierīgs, vienots. Uz slaida ne vairāk kā 5 rindas teksta. Shēmas no `docs/TEHNISKAIS_APRAKSTS.md` (Mermaid) var eksportēt kā attēlus. Ekrānuzņēmumi ņemami tikai no `docs/ekranuznemumi/` (reāli, bez parolēm, sīkdatnēm vai `.env`).

---

## 1. slaids: titulslaids

**Uz slaida:**
- **GrantFinder**: finansējuma konkursu meklētājs ar MCP serveri
- Kārlis Kalniņš · Mākslīgā intelekta pamati · noslēguma darbs · 21.12.2026
- Lapa: `https://grantfinder.blackprint.uk` · MCP: `https://grantfinder.blackprint.uk/mcp` · GitHub: `github.com/Ziloniti/grantfinder`

**Vizuāli:** paneļa (Dashboard) ekrānuzņēmums fonā vai labajā pusē **[pēc izvietošanas]**.

**Runātāja piezīmes:** „Viena datubāze, divi lietotāji: cilvēks lapā un Claude caur MCP. Abi redz vienus un tos pašus datus.”

---

## 2. slaids: problēma

**Uz slaida:**
- Grantu konkursi ir izkaisīti pa daudzām programmām un vietnēm
- Katram ir savi noteikumi: termiņš (fiksēts / pastāvīgs / nezināms), TRL līmenis, vai drīkst pieteikties viens, finansējums uz pieteicēju vai konsorciju
- Mazam tehnoloģiju uzņēmumam vajag ātru atbildi: **„Kas mums der, un kad ir termiņš?”**
- Nepilnīgi dati ir bīstami: „nezināms” nedrīkst kļūt par „0” vai „der”

**Vizuāli:** 3–4 „izkaisītas” kartītes (programmas) → viena tabula.

**Runātāja piezīmes:** šī ir izdomāta, bet reālistiska situācija. Visi dati lietotnē ir fiktīvi (example.com saites), jo lapu un MCP serveri var atvērt jebkurš (O7).

---

## 3. slaids: risinājums

**Uz slaida:**
- **Tīmekļa lapa** cilvēkam: panelis, saraksts ar meklēšanu un filtriem, ieraksta skats, administratora formas
- **MCP serveris** Claude: 4 rīki, kas datus tikai lasa
- **REST API** (tikai GET) tam pašam
- Visi trīs izmanto **vienu servisa slāni un vienu SQLite datubāzi**

**Vizuāli:** divas „sejas” (cilvēks / Claude) → viens kopīgs bloks „GrantFinder dati”.

**Runātāja piezīmes:** galvenā ideja: atbilde lapā un atbilde no Claude nevar atšķirties, jo abas nāk no tās pašas funkcijas. To pierāda tests `test_site_api_and_tool_agree_before_and_after_web_edit`.

---

## 4. slaids: uzbūve

**Uz slaida:** shēma, maz teksta:
- Pārlūks / Claude → **HTTPS, Cloudflare Tunnel** → viens FastAPI process Docker konteinerā (lapa, formas, REST API, `/mcp`) → **servisa slānis** → SQLAlchemy → **SQLite Docker sējumā**
- Moduļu monolīts: viens process, viena datubāze
- Python 3.12 · FastAPI · Jinja2 · SQLAlchemy 2 + Alembic · Pydantic 2 · oficiālais `mcp` SDK · Docker Compose

**Vizuāli:** `TEHNISKAIS_APRAKSTS.md` §2 shēma (Mermaid flowchart).

**Runātāja piezīmes:**
- Dati saglabājas Docker sējumā `grantfinder-data`, nevis konteinerā, tāpēc tie pārdzīvo pārstartēšanu un jaunu konteineru (O2).
- Konteiners klausās tikai `127.0.0.1`; uz āru to izved tikai tunelis.
- Startējot automātiski izpildās migrācijas. Demo dati tiek ielikti tikai tukšā datubāzē.

---

## 5. slaids: dati

**Uz slaida:**
- 2 saistītas tabulas: `programmes` **1 → N** `opportunities` (ārējā atslēga `programme_id`, `ON DELETE RESTRICT`)
- 5 programmas + 18 fiktīvi konkursi (O2: ≥ 15 ieraksti)
- Nezināms = `NULL` / `unknown`, nekad 0
- Validācija divos slāņos: Pydantic (saprotami paziņojumi) + datubāzes `CHECK`
- Piemēri: TRL min ≤ max; fiksētam termiņam vajag datumu; saitei jābūt http(s); intensitāte 0–100 %

**Vizuāli:** ER diagramma (`TEHNISKAIS_APRAKSTS.md` §3) un ekrānuzņēmums ar formas kļūdas paziņojumu **[pēc izvietošanas]**.

**Runātāja piezīmes:**
- *Ja izdzēš programmu, uz kuru atsaucas konkursi?* Datubāze to neļauj (RESTRICT, `PRAGMA foreign_keys=ON`). Lietotnē programmu dzēšanas nav vispār.
- Shēmu veido Alembic migrācija. Tests pārbauda, ka migrācija atbilst modeļiem.
- O3: serveris noraida nederīgu ievadi (HTTP 400). Visas kļūdas parādās uzreiz pie attiecīgajiem laukiem, ne „pa vienai”.

---

## 6. slaids: MCP rīki

**Uz slaida:**

| Rīks | Kad Claude to lieto | Ko atgriež |
|---|---|---|
| `search_opportunities` | atrast konkursus pēc kritērijiem (TRL, summa, viens pieteicējs, atslēgvārds) | atbilstošie ieraksti, kopskaits, cik izslēgti nezināmu datu dēļ |
| `get_opportunity_details` | jautājums par vienu konkursu | pilns ieraksts vai `found: false` |
| `get_upcoming_deadlines` | „kas noslēdzas nākamajās N dienās?” | fiksētie termiņi, tuvākais pirmais |
| `list_programmes` | kādas programmas ir / programmas id | programmas ar konkursu skaitu |

- Visi rīki ir **tikai lasīšanai** (`readOnlyHint: true`), bez SQL no ārpuses
- Ja nekas nav atrasts, rīks to pasaka skaidri (O4)

**Vizuāli:** tabula + neliels ekrānuzņēmums ar Claude rīka izsaukumu **[pēc izvietošanas]**.

**Runātāja piezīmes:**
- *Kā Claude izvēlas rīku?* Pēc rīka nosaukuma un apraksta, kas sākas ar „Use this when…”, un pēc parametru aprakstiem.
- Rīki ir plāns adapteris virs tām pašām servisa funkcijām, ko lieto lapa.
- MCP: Streamable HTTP, bez stāvokļa, JSON atbildes. Host/Origin pārbaude aizsargā pret DNS rebinding.

---

## 7. slaids: plūsma no jautājuma līdz atbildei

**Uz slaida:** numurēti soļi:
1. Lietotājs jautā Claude: „Kuri konkursi noslēdzas nākamo 30 dienu laikā?”
2. Claude izvēlas `get_upcoming_deadlines` (days=30)
3. HTTPS `tools/call` → `/mcp` → rīka funkcija → serviss → SQLite
4. JSON: termiņi, atlikušās dienas, avota saites
5. Claude formulē atbildi un nosauc avotus

**Vizuāli:** secības diagramma (`TEHNISKAIS_APRAKSTS.md` §4).

**Runātāja piezīmes:**
- Šodienas datums tiek rēķināts Rīgas laikā, un intervāls ietver abus galus.
- *Kāpēc rīki tikai lasa?* Claude nevar nejauši vai ļaunprātīgas uzvednes dēļ mainīt vai dzēst datus. Ja rīki rakstītu, vajadzētu autentifikāciju, apstiprinājumus, audita žurnālu un aizsardzību pret uzvedņu injekcijām.
- Datus maina tikai administrators lapā.

---

## 8. slaids: tiešraides demonstrācija

**Uz slaida:** tikai plāns (pats rādījums notiek lapā un Claude):
1. Lapa: panelis → tuvākie termiņi
2. Claude: T2 1. jautājums → **5 konkursi** (ja dati sēkloti 21.12.2026)
3. Lapā mainu „Researcher Mobility for Industry Partnerships” termiņu uz **02.01.2027**
4. Claude: tas pats jautājums → **6 konkursi**
5. Nederīga ievade formā (piem., TRL min 8 > max 5) → saprotams paziņojums
6. Claude: „kosmosa tūrisms” → **nav atrasts**

**Runātāja piezīmes:**
- Gaidāmās atbildes ir `docs/DARBA_LAPA_T1_T3.md` T2 tabulā. **Pirms demonstrācijas tās pārbaudi lapā**, jo tās ir atkarīgas no sēklošanas datuma.
- Lapu un `/mcp` atver dažas minūtes iepriekš. Pieslēdzies administratora kontā pirms sākuma, bet paroli ekrānā nerādi.
- Rezerves plāns: ja nav interneta, rādi 4. slaida ekrānuzņēmumus no `docs/ekranuznemumi/`.

---

## 9. slaids: drošība

**Uz slaida:**
- Paroles **nav kodā**: administratoram tiek glabāts tikai Argon2id hash, un tas atrodas `.env` uz servera, nevis Git
- Pieteikšanās: sesijas sīkdatne (HttpOnly, Secure, SameSite), CSRF žetoni, bloķēšana pēc 5 kļūdainiem mēģinājumiem
- CSP bez JavaScript, HSTS. Ražošanā lietotne atsakās startēt bez īstiem noslēpumiem
- Konteiners: ne-root lietotājs, tikai lasāma failu sistēma, ports tikai `127.0.0.1`
- Pirms katras `git push` un ZIP: `scripts/check_no_secrets.py`. Dati ir fiktīvi

**Runātāja piezīmes:**
- *Kur glabājas paroles un kāpēc ne kodā?* Repozitorijs ir publisks un Git vēsture paliek uz visiem laikiem. Ja noslēpums nonāktu GitHub, tas būtu jāatsauc un jāizveido jauns.
- Testa pieteikšanās datus lektoram sūtu personīgi. Tie nav repozitorijā, aprakstos vai ZIP failā.
- Testi izmanto nejaušas paroles katrā palaišanā.

---

## 10. slaids: secinājumi un MI loma

**Uz slaida:**
- Darbs veikts 9 posmos ar commit katram posmam (GitHub vēsture; ≥ 8 commit, O6)
- **192 automātiskie testi**: shēma, validācija, servisi, lapa, pieteikšanās, API, MCP, izvietošana, noslēpumu pārbaude
- Kodu rakstīja MI aģents; es izvēlējos risinājumu, pārbaudīju rezultātus un apstiprināju katru posmu
- MI kļūdas, kas pamanītas un izlabotas (6 ierakstītas `uzvednes.md`), piem.:
  - absolūta CSS saite būtu salauzusi stilu aiz HTTPS tuneļa
  - lauku savstarpējās pārbaudes rādīja kļūdas „pa vienai”
  - automātiskā migrācija atsaucās uz neimportētu tipu
- Ierobežojumi un nākotne: dati jāievada ar roku. Iespējama automātiska datu vākšana ar cilvēka pārbaudi un paziņojumi par termiņiem

**Runātāja piezīmes:** kļūdas pamanīju ar testiem, pārskatot migrāciju un pārbaudot, kā lietotne uzvedīsies aiz HTTPS starpniekservera. Precīzs apraksts (kas bija nepareizi, pierādījums, labojums, pārbaude) ir `uzvednes.md`.

---

## R1. rezerves slaids: jautājumi

Izmanto, ja jautā. Atbildes balstās uz `TEHNISKAIS_APRAKSTS.md`.

| Iespējamais jautājums | Īsā atbilde |
|---|---|
| Kas notiek no jautājuma līdz atbildei? | 7. slaids |
| Kā Claude izvēlas rīku? | Pēc rīka nosaukuma, apraksta „Use this when…” un parametru aprakstiem |
| Kāpēc rīki tikai lasa? | 7. slaida piezīmes |
| Kā saistītas tabulas? Kas notiek dzēšot? | 1:N, RESTRICT: datubāze neļauj dzēst programmu ar konkursiem |
| Kur glabājas paroles? | `.env` uz servera (Argon2id hash); ne Git, ne ZIP |
| Kur MI kļūdījās? | 10. slaids, `uzvednes.md` |
| Kā droši pievienot jaunu lauku? | Modelis → Alembic migrācija (pārskatīt) → validācija → forma → serializētājs (API/MCP) → testi → commit (`TEHNISKAIS_APRAKSTS.md` §11) |

---

## Pirms iesniegšanas

- [ ] Ievietoti reāli ekrānuzņēmumi visās **[pēc izvietošanas]** vietās
- [ ] Skaitļi pārbaudīti pret gala versiju (testu skaits: `pytest -q`; commit skaits: `git log --oneline | wc -l`)
- [ ] Slaidos nav paroļu, jaucējvērtību, sīkdatņu, iekšējo IP adrešu vai `.env` satura
- [ ] Gala fails (HTML, PDF vai PPTX) ir saglabāts repozitorijā, piem., `docs/prezentacija.pdf`, un ierakstīts T3 V8 rindā
