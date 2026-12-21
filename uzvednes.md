# Uzvedņu žurnāls: GrantFinder

Hronoloģisks MI rīka (Claude Code, modelis Claude Opus 5.5) lietošanas žurnāls. Noslēpumi tiek rediģēti. Tiek reģistrētas tikai reālas MI kļūdas.

**Reālo MI kļūdu skaits:** 7 (nepieciešamas ≥ 3). Žurnāls tiek turpināts.

---

## 2026-12-21: 1. posms: vides pārbaude un projekta sagatave

**Uzvedne (saīsināta):**
> Izlasi visu galveno izstrādes uzvedni (GrantFinder_Claude_Code_Master_Prompt.md). Ievēro tās arhitektūru, prasības, izstrādes posmus, drošības ierobežojumus un pieņemšanas kritērijus. Sāc tikai ar vides pārbaudi un 1. posmu. Pēc 1. posma ziņo faktiskos rezultātus un apstājies manai pārskatīšanai.

**MI darbības:**
- Pārbaudīja vidi: Windows 11, PowerShell 5.1, Python 3.13.17 (3.12 nav instalēts), Git 2.56.1, Docker nav pieejams.
- Izveidoja projekta virtuālo vidi `.venv` (bez sistēmas mēroga instalācijām), FastAPI lietotni ar `/healthz` un 2 testus.
- Galveno uzvedni nokopēja projekta mapē, bet izslēdza no Git, jo tajā ir iekšējās infrastruktūras dati (IP adreses, lietotājvārdi).

**Rezultāts:** `pytest`: 2 passed; `GET /healthz` uz porta 8010 → `{"status":"ok"}`.

### MI kļūda #1: novecojusi testa atkarība
- **Kas bija nepareizi:** MI izvēlējās `httpx` kā FastAPI `TestClient` atkarību, lai gan izmantotajā Starlette versijā tā ir novecojusi (ieteikts `httpx2`).
- **Kā atklāta:** pirmajā `pytest` palaišanā parādījās `StarletteDeprecationWarning`.
- **Pierādījums:** brīdinājums: „Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.”
- **Labojums:** `httpx` aizstāts ar `httpx2==2.18.1` failā `requirements-dev.txt`.
- **Pārbaude:** atkārtots `pytest`: 2 passed, 0 brīdinājumi.

### MI kļūda #2: serveris palaists uz aizņemta porta
- **Kas bija nepareizi:** MI pārbaudīja, vai ports 8000 ir aizņemts (rezultāts: aizņemts), taču tajā pašā komandā tomēr palaida serveri uz šī porta, jo komanda nebija atkarīga no pārbaudes rezultāta.
- **Kā atklāta:** pieprasījums `/healthz` atgrieza svešas programmas 404 lapu („File not found”), un uvicorn process bija jau beidzies.
- **Pierādījums:** komandas izvade: `port 8000 in use: True`, kam seko 404 kļūda un `Cannot find a process with the process identifier`.
- **Labojums:** serveris palaists uz brīva porta 8010; svešais process netika aiztikts. Ports dokumentēts `CLAUDE.md` un README.
- **Pārbaude:** `GET http://127.0.0.1:8010/healthz` → `{"status":"ok"}`.

---

## 2026-12-21: Python 3.12 instalēšana un 2. posms: relāciju shēma un migrācijas

**Uzvedne:**
> Jā, instalē Python 3.12 un tad pārejam uz 2. posmu.

**MI darbības:**
- Instalēja Python 3.12.10 tikai lietotāja kontam (`winget --scope user`, oficiālā python.org versija, verificēts instalētāja hash). PATH un esošais `py` palaidējs netika mainīti. `.venv` tika izveidota no jauna ar Python 3.12.10, un testi izgāja: 2 passed.
- Izveidoja SQLAlchemy modeļus `Programme` (1) → (N) `Opportunity`, Alembic migrāciju `0001`, ārējo atslēgu ieslēgšanu katram SQLite savienojumam un CHECK ierobežojumus datu noteikumiem.
- Uzrakstīja 25 shēmas testus (kopā 27), katru ar savu pagaidu datubāzi.

**Rezultāts:** `pytest`: 27 passed (Python 3.12.10). `alembic upgrade head` → `0001 (head)`.

### MI kļūda #3: automātiski ģenerētā migrācija atsaucās uz neimportētu tipu
- **Kas bija nepareizi:** MI izveidoja pielāgotu kolonnas tipu `UTCDateTime`, bet nekonfigurēja, kā Alembic to attēlo migrācijās. Ģenerētajā migrācijas failā bija `app.database.UTCDateTime()` bez importa, tāpēc palaišana beigtos ar `NameError`.
- **Kā atklāta:** MI pārskatīja ģenerēto migrācijas failu pirms palaišanas (projekta noteikums: katru automātiski ģenerētu migrāciju pārskata).
- **Pierādījums:** migrācijas faila 30. un 55. rindā `sa.Column('created_at', app.database.UTCDateTime(), ...)`, kamēr failā importēti tikai `op` un `sa`.
- **Labojums:** migrācijā tips aizstāts ar `sa.DateTime()` (SQLite tas glabājas tāpat), un `migrations/env.py` pievienota `render_item` funkcija, lai nākamās migrācijas neimportē lietotnes kodu.
- **Pārbaude:** migrācija izpildās gan testos, gan ar `alembic upgrade head`. Tests `test_migrations_match_orm_models` apstiprina, ka shēma pēc migrācijas atbilst modeļiem (diff = []).

---

## 2026-12-21: Docker jautājums, T1 skaidrojums un 3. posms: demonstrācijas dati

**Uzvedne 1:**
> Vai vari instalēt arī Docker? Un kas ir T1 tēma?

**MI darbības:** MI pārbaudīja vidi, neko nemainot: WSL2 nav instalēts, sesija nav ar administratora tiesībām. Docker netika instalēts, jo tam vajag administratora tiesības, WSL2, datora pārstartēšanu un, iespējams, Docker Desktop licenci uz darba datora. MI ieteica konteineru testus veikt Spark 2 (ARM64) izvietošanas laikā. Par T1 MI atzina, ka nav redzējis kursa prasības, un lūdza dokumentu.

**Uzvedne 2:**
> [pievienots kursa dokuments Nosleguma_darba_prasibas.pdf] Ok, T1 apstiprināta. Izlaid Docker un pārejam uz 3. posmu.

**MI darbības:**
- No kursa dokumenta noskaidroja: termiņš un aizstāvēšana ir 21.12.2026; MCP serveris ir obligāts (V3, O4, O5); O2 pārbauda, pievienojot ierakstu un pārstartējot serveri. RTU kontrolsaraksts pārveidots pēc prasībām O1–O7.
- Izveidoja fiktīvu datu kopu (5 programmas, 18 iespējas). Termiņi ir relatīvi pret atsauces datumu, un dati ir pielāgoti T2 jautājumiem.
- Sēklošanas skripts raksta datus tikai tukšā datubāzē, tāpēc tas nekad nepārraksta cilvēka labojumus.

**Rezultāts:** `pytest`: 37 passed. Skripts: pirmā palaišana izveidoja 5 + 18 ierakstus, otrā neko nemainīja.

---

## 2026-12-21: 4.–6. posms: serviss, saskarne, autentifikācija

**Uzvedne:**
> Jā, izpildi 4. līdz 8. posmu pēc kārtas.

**MI darbības (saīsināti):**
- 4. posms: kopīgā servisa slānis (meklēšana, filtri, termiņi, kopsavilkums) un ievades pārbaude ar saprotamiem paziņojumiem. Ieraksti ar nezināmu TRL vai finansējumu netiek klusi izmesti: to skaits un paskaidrojums tiek atgriezts.
- 5. posms: Jinja2 skati (panelis, saraksts ar 10 filtriem, ieraksta skats, programmas), lokāls CSS bez CDN un JavaScript, mobilais izkārtojums.
- 6. posms: administratora pieteikšanās (Argon2id), CSRF, pieteikšanās bloķēšana pēc 5 neveiksmēm, drošības galvenes, pievienošanas un labošanas formas. Ražošanas režīmā lietotne atsakās startēt bez īstiem noslēpumiem.

**Rezultāts:** `pytest`: 155 passed.

### MI kļūda #4: formas veidnē atstātas nestrādājošas rindas
- **Kas bija nepareizi:** veidnē `opportunities/form.html` MI atstāja divas „melnraksta” rindas ar `if false` izteiksmēm, kas izmantoja neeksistējošus Jinja filtrus (`zip`, `attr_pair`). Jinja filtrus pārbauda kompilēšanas laikā, tāpēc formas lapa nestrādātu vispār.
- **Kā atklāta:** MI pārlasīja paša uzrakstīto veidni pirms testu palaišanas.
- **Pierādījums:** `grep -n "if false"` atrada 23. un 38. rindu.
- **Labojums:** rindas izdzēstas; `grep` apstiprina, ka `zip`/`attr_pair` veidnēs vairs nav.
- **Pārbaude:** testi, kas atver formu (`test_edit_form_prefills_current_values`, `test_create_opportunity_via_form`), izgāja.

### MI kļūda #5: savstarpējās lauku pārbaudes rādīja kļūdas „pa kārtām”
- **Kas bija nepareizi:** 4. posmā MI uzrakstīja pārbaudes, kas salīdzina divus laukus (TRL min ≤ max, fiksētam termiņam vajag datumu), tā, ka tās izpildījās tikai tad, ja visi pārējie lauki jau bija derīgi. Lietotājs ar nederīgu vērtējumu un apgrieztu TRL diapazonu vispirms redzētu tikai vienu kļūdu un pēc labošanas nākamo.
- **Kā atklāta:** 6. posma tīmekļa testā `test_invalid_form_shows_field_errors_and_keeps_values` tika iesniegtas vairākas kļūdas vienlaikus; TRL kļūdas paziņojums lapā neparādījās.
- **Pierādījums:** `AssertionError: 'Maximum TRL must be greater than or equal to minimum TRL.' in '<!DOCTYPE html>...'`.
- **Labojums:** savstarpējās pārbaudes tagad izpildās arī tad, ja citi lauki ir nederīgi. Tās tiek izlaistas tikai tad, ja nederīgs ir kāds no abiem salīdzināmajiem laukiem.
- **Pārbaude:** pievienoti regresijas testi `test_cross_field_errors_reported_with_other_errors` un `test_cross_field_check_skipped_when_compared_field_invalid`; kopā 155 passed.

Piezīme: tajā pašā testā bija arī testa kļūda. Vērtība `"not a url"` satur atstarpes, tāpēc lietotne pareizi atbildēja „cannot contain spaces”, nevis gaidīto paziņojumu par shēmu. Tests tika izlabots; lietotnes uzvedība bija pareiza.

---

## 2026-12-21: 7.–8. posms: REST API, MCP serveris, Docker

**MI darbības (saīsināti):**
- 7. posms: MI pārbaudīja instalētās `mcp` 2.4.0 bibliotēkas pirmkodu, jo 2.x versijā `FastMCP` ir pārdēvēts par `MCPServer`. MCP serveris ar 4 tikai lasīšanas rīkiem darbojas tajā pašā procesā `/mcp` (Streamable HTTP, bez stāvokļa, JSON atbildes) un izmanto tos pašus servisus un datubāzi kā lapa. Tests pierāda, ka lapa, API un MCP rīks pēc termiņa maiņas web formā rāda vienu un to pašu. Oficiālais MCP klients pret palaistu serveri: OK.
- 8. posms: Dockerfile (ne-root lietotājs, veselības pārbaude), Compose (tikai 127.0.0.1, nosaukts sējums), starta skripts (migrācijas → sēklošana tikai tukšā DB → uvicorn), rezerves kopiju skripts un izvietošanas instrukcija. O2 pārbaudīts ar reāliem procesiem: ieraksts pievienots formā, serveris pārstartēts, ieraksts saglabājies.

### MI kļūda #6: absolūta CSS saite būtu salauzusi stilu aiz HTTPS tuneļa
- **Kas bija nepareizi:** 5. posmā MI veidnē izmantoja `url_for('static', ...)`, kas izveido absolūtu adresi ar shēmu, ko redz lietotne. Aiz Cloudflare tuneļa lietotne saņem `http`, tāpēc HTTPS lapa pieprasītu `http://…/app.css`, un pārlūks to bloķētu kā jauktu saturu (lapa bez stila).
- **Kā atklāta:** MI, gatavojot 8. posma izvietošanu, pārbaudīja, kā lietotne uzvedīsies aiz TLS starpniekservera. Lokālie testi to nevarēja pamanīt, jo tie strādā ar `http`.
- **Pierādījums:** `app/templates/base.html` 7. rinda: `href="{{ url_for('static', path='css/app.css') }}"`; Starlette `url_for` atgriež pilnu URL no pieprasījuma shēmas.
- **Labojums:** saite aizstāta ar relatīvu `/static/css/app.css`; uvicorn uzticas `X-Forwarded-*` galvenēm no lokālā porta.
- **Pārbaude:** regresijas tests `test_stylesheet_link_is_relative`; galīgā pārbaude būs publicētajā HTTPS adresē (tālrunī).

---

## 2026-12-21: GitHub un 9. posms: dokumentācija

**Uzvedne:**
> [ekrānuzņēmums no tukša GitHub repozitorija] Šeit ir Git repozitorijs (šodien tam jābūt publiskam, pēc prezentācijas padarīsim privātu): https://github.com/Ziloniti/grantfinder. Un jā, sāc 9. posmu.

**MI darbības:**
- Pirms publicēšanas MI pārbaudīja visus failus un visu Git vēsturi (nav IP adrešu, iekšējo resursdatoru nosaukumu, e-pasta, atslēgu, `.env`, datubāzu). MI pamanīja, ka testos ir burtiskas testa paroles, kuras vērtētājs varētu uzskatīt par parolēm kodā (O7), un aizstāja tās ar nejaušām vērtībām katrā palaišanā. Vēsture netika pārrakstīta: agrākās virknes nekad nav aizsargājušas nevienu sistēmu.
- Pievienoja `origin` un nosūtīja `main` uz GitHub.
- Uzrakstīja latviešu dokumentāciju: tehnisko aprakstu, lietotāja pamācību, T1–T3 melnrakstu, prezentācijas plānu un ekrānuzņēmumu instrukciju. Ekrānuzņēmumi netika izdomāti: tos var uzņemt tikai pēc publicēšanas.
- Pārbaudot savus dokumentus, MI izlaboja vairākas neprecizitātes, pirms tās nonāca Git: T2 melnrakstā 3 ieraksti ar nezināmu TRL bija nosaukti par „atvērtiem” (viens ir pagājis, viens ar mainīgu termiņu); tehniskajā aprakstā bija norādīti 189 testi (ir 188); statusa failā bija nepareizs commit hash (izlabots uz `b280d87`).

---

## 2026-12-21: Uzvedne darbam ar Claude uz servera un aizsardzība pret noslēpumu publicēšanu

**Uzvedne:**
> Vai vari izveidot uzvednes MD failu Claude čata versijai? Vēlāk piekļūšu Spark 2 un varēšu strādāt ar Claude tieši uz servera, nevis kopēt šeit. Norādi arī, ka dokumenti un faili ar parolēm netiek augšupielādēti publiskajā Git repozitorijā. Tos neiekļaujam arī gala dokumentos.

**MI darbības:**
- Izveidoja `docs/CLAUDE_DEPLOYMENT_PROMPT.md`: uzvedni ielīmēšanai Claude čatā ar projekta stāvokli, stingriem drošības noteikumiem (noslēpumi tikai `.env` uz servera; neielīmēt tos čatā; piezīmes ar parolēm tikai mapē `private/`; nekad `down -v`; Cloudflare izmaiņas tikai ar īpašnieka apstiprinājumu), soļiem ar gaidāmajiem rezultātiem, T2 ekrānuzņēmumu procedūru un ZIP veidošanu ar `git archive`. Failā nav iekšējo adrešu vai lietotājvārdu.
- Izveidoja pārbaudes skriptu `scripts/check_no_secrets.py`, kas aptur publicēšanu, ja Git failos vai ZIP arhīvā ir `.env`, datubāzes, rezerves kopijas, atslēgas, paroļu jaucējvērtības vai citi noslēpumi; papildināja `.gitignore`; pievienoja 4 testus.
- Pirmajā versijā noteikums „paroles jaucējvērtība” kļūdaini atzīmēja testu, kas tikai pārbauda jaucējvērtības *prefiksu* (`$argon2id$`). Kļūda pamanīta pašas pārbaudes palaišanā, pirms commit. Noteikums tika sašaurināts, lai tas prasītu īstu jaucējvērtības struktūru. Tests tagad pārbauda, ka katrs aizliegtais fails tiek atzīmēts. Rezultāts: `Checked 83 files: OK`, 192 testi izpildīti.

---

## 2026-12-21: Izvietošana uz servera, Cloudflare Tunnel un Claude savienotājs

Darbs notika Claude čatā (Claude Opus 5.5): MI deva komandas pa soļiem, īpašnieks tās izpildīja uz servera un ielīmēja izvadi.

**Uzvednes (saīsinātas, tulkotas):**
> Palīdzi izvietot manu RTU darbu uz Spark 2 un pieslēgt caur Cloudflare. Izlasi visas VS Code Claude sagatavotās instrukcijas.

> Lai būtu vienkāršāk, liekam uz pirmā Spark un pēc aizstāvēšanas veicam migrāciju.

> Jā, pieslēdz un izveido tuneli uz Cloudflare.

**MI darbības un rezultāti:**
- Otrajā Spark nedarbojās DNS (`Could not resolve host: github.com`), tāpēc īpašnieks izvēlējās pirmo Spark.
- MI pielāgoja paroles un tuneļa žetona soļus tā, lai noslēpumi netiktu parādīti terminālī un nenonāktu čatā: tie tiek ierakstīti tieši failos ar `chmod 600`.
- Pirmā būve uz ARM64 izdevās; konteiners `healthy`; 5 + 18 ieraksti; `mcp_smoke` → OK lokāli un caur publisko adresi.
- O2 uz servera: 19 ieraksti pirms un pēc `restart`, kā arī pēc `down` + `up -d`.
- Tunelis darbojas atsevišķā konteinerā; servera esošais tunelis netika mainīts.
- T2: 5 no 5 Claude atbildēm sakrīt ar lapu (`docs/ekranuznemumi/`).
- Pirmajā 4. jautājuma mēģinājumā Claude atbildēja „5”, nevis gaidītie „6”. MI pārbaudīja ierakstu ar MCP rīku un konstatēja, ka lapā saglabāts 01.02.2027, nevis 02.01.2027: pārlūka datuma lauks izmantoja secību mēnesis/diena/gads. Claude atbilde saglabātajiem datiem bija pareiza. Pēc datuma labošanas atbilde bija „6”. Lietotāja pamācībai pievienota piezīme par datuma secību.

### MI kļūda #7: norādīts slēdzis, kura lietotnē vairs nav
- **Kas bija nepareizi:** pirms T2 ekrānuzņēmumiem MI lika sarunā izslēgt tīmekļa meklēšanu, lai gan lietotāja Claude versijā šāda slēdža nav.
- **Kā atklāta:** īpašnieks atvēra izvēlni, slēdzi neatrada un jautāja, kā to izslēgt.
- **Pierādījums:** izvēlnes ekrānuzņēmums bez „Web search”; Claude palīdzības lapa: apvienotajā Claude versijā tīmekļa meklēšanas slēdža nav.
- **Labojums:** MI atzina kļūdu un mainīja procedūru: ieslēgts tikai GrantFinder savienotājs, izslēgta atmiņa, un katrā ekrānuzņēmumā jābūt redzamam GrantFinder izsaukumam.
- **Pārbaude:** visos piecos ekrānuzņēmumos redzams GrantFinder izsaukums, un neviena atbilde nebalstās uz tīmekļa meklēšanu.
