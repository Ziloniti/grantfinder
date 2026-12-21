# GrantFinder: tehniskais apraksts

Kurss: Mākslīgā intelekta pamati (MI programmatūras izstrādē). Autors: Kārlis Kalniņš.
Repozitorijs: <https://github.com/Ziloniti/grantfinder>. Publiskā adrese: <https://grantfinder.blackprint.uk>, MCP: `https://grantfinder.blackprint.uk/mcp`.

## 1. Mērķis

GrantFinder ir tīmekļa lietotne finansējuma iespēju (grantu konkursu) uzskaitei un pieteikšanās procesa sekošanai. Tie paši dati ir pieejami divos veidos:

- **cilvēkam** tīmekļa lapā (panelis, meklēšana un filtri, ieraksta skats, administratora formas);
- **MI asistentam (Claude)** caur MCP serveri ar tikai lasīšanas rīkiem.

Abi strādā ar **vienu un to pašu datubāzi un vienu servisa slāni**, tāpēc izmaiņa lapā uzreiz parādās Claude atbildē. Publiskajā demonstrācijā **visi dati ir izdomāti** (saites uz example.com).

## 2. Uzbūves shēma

```mermaid
flowchart TD
    U[Cilvēks pārlūkā] -->|HTTPS| CF[Cloudflare Tunnel]
    C[Claude: pielāgots savienotājs] -->|HTTPS, MCP Streamable HTTP| CF
    CF -->|127.0.0.1:8000| APP

    subgraph APP[Docker konteiners: viens uvicorn process]
        W["Tīmekļa skati /, /opportunities, /programmes (Jinja2)"]
        F["Admin formas + pieteikšanās (sesija, CSRF)"]
        R["REST API /api/v1/* (tikai lasīšana)"]
        M["MCP adapteris /mcp (4 tikai lasīšanas rīki)"]
        T["app/tools.py: rīku funkcijas"]
        S["app/services: meklēšana, termiņi, kopsavilkums, validācija"]
        O[SQLAlchemy ORM]
        W --> S
        F --> S
        R --> S
        M --> T --> S
        S --> O
    end
    O --> D[("SQLite datubāze, Docker sējums grantfinder-data")]
```

Moduļu monolīts (nevis mikroservisi): viens process, viena SQLite datubāze, vienkārša un droša rakstīšana.

| Slānis | Faili | Uzdevums |
|---|---|---|
| Konfigurācija | `app/config.py` | Iestatījumi no vides mainīgajiem (`GRANTFINDER_*`); ražošanā atteikums startēt bez īstiem noslēpumiem |
| Datubāze | `app/database.py`, `app/models/`, `migrations/` | SQLAlchemy 2 modeļi, Alembic migrācijas, ārējās atslēgas ieslēgtas katram savienojumam |
| Validācija | `app/schemas/` | Pydantic shēmas ar saprotamiem paziņojumiem pie katra lauka |
| Serviss | `app/services/` | Vienīgā biznesa loģika: meklēšana, filtri, termiņi, kopsavilkums, ierakstu saglabāšana |
| Tīmeklis | `app/routes/web.py`, `app/routes/admin.py`, `app/templates/`, `app/static/` | HTML skati un formas, bez JavaScript un CDN |
| REST API | `app/routes/api.py` | JSON, tikai GET |
| MI rīki | `app/tools.py`, `integrations/mcp_server.py` | Rīku funkcijas un plāns MCP adapteris |
| Darbināšana | `Dockerfile`, `docker-compose.yml`, `scripts/start.py` | Migrācijas → (demo dati tukšā DB) → uvicorn |

Tehnoloģijas: Python 3.12, FastAPI, Jinja2, SQLAlchemy 2.1, Alembic, SQLite, Pydantic 2, argon2-cffi, oficiālais `mcp` Python SDK 2.4 (`MCPServer`), pytest, Docker Compose.

## 3. Datubāze

Divas saistītas tabulas: **viena programma → daudzas iespējas** (1:N).

```mermaid
erDiagram
    programmes ||--o{ opportunities : "programme_id (FK, ON DELETE RESTRICT)"
    programmes {
        int id PK
        string name "unikāls, nav tukšs"
        string organisation "nav tukšs"
        string website_url "http(s) vai NULL"
        text description
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
    opportunities {
        int id PK
        int programme_id FK "obligāts, indekss"
        string title "nav tukšs"
        text description
        string source_url "http(s), obligāts"
        date deadline "NULL, ja nav fiksēts"
        string deadline_type "fixed / rolling / unknown"
        int funding_max_eur "NULL = nezināms, >= 0"
        string funding_basis "per_applicant / consortium / unknown"
        int funding_rate_pct "0-100 vai NULL"
        int trl_min "1-9 vai NULL"
        int trl_max "1-9 vai NULL, >= trl_min"
        string consortium_requirement "solo_allowed / consortium_required / unknown"
        string status "discovered ... not_pursuing"
        int relevance_score "1-10 vai NULL"
        text next_action
        date last_verified_at
        datetime created_at "UTC"
        datetime updated_at "UTC"
    }
```

- **Kas notiek, ja izdzēš programmu, uz kuru atsaucas iespējas?** Datubāze to neļauj (`ON DELETE RESTRICT`, SQLite `PRAGMA foreign_keys=ON` katram savienojumam), un ORM nemēģina dzēst vai „atsaistīt” iespējas (`passive_deletes="all"`). Lietotnē programmu dzēšanas nav vispār. Tests: `test_programme_with_opportunities_cannot_be_deleted`.
- **Nederīga atsauce** (neesoša `programme_id`) → `FOREIGN KEY constraint failed`; formā: „Choose an existing programme.”
- **Nezināmas vērtības** glabājas kā `NULL` vai `unknown`, nekad kā izdomāta nulle.
- **Divslāņu aizsardzība:** noteikumi ir gan Pydantic validācijā (saprotami paziņojumi), gan datubāzes `CHECK` ierobežojumos (pēdējā aizsardzības līnija).
- Indeksi: `programme_id`, `status`, `deadline`, `relevance_score`; `programmes.name` ir unikāls.
- Shēmu veido migrācija `0001` (Alembic), nevis `create_all`. Tests `test_migrations_match_orm_models` pārbauda, ka migrācija atbilst modeļiem.
- Demo dati (`scripts/seed_demo_data.py`): 5 programmas un 18 iespējas, termiņi relatīvi pret „šodienu”. Skripts raksta **tikai tukšā datubāzē**, tāpēc tas nekad nepārraksta labojumus.

### Datu noteikumi (servera pusē)

| Noteikums | Paziņojums lietotājam |
|---|---|
| Nosaukums nav tukšs | This field cannot be empty. |
| Saite sākas ar http:// vai https:// (nav `javascript:`, nav atstarpju) | Enter a full web address starting with http:// or https://. |
| Finansējums ≥ 0, vesels skaitlis | Funding cannot be negative. Leave it empty if unknown. / Enter a whole number. |
| Finansējuma intensitāte 0–100 | Funding rate (%) must be between 0 and 100. |
| Vērtējums 1–10 | Relevance score must be between 1 and 10. |
| TRL 1–9 un min ≤ max | TRL must be between 1 and 9. / Maximum TRL must be greater than or equal to minimum TRL. |
| Fiksētam termiņam vajag datumu; mainīgam/nezināmam datuma nav | A fixed deadline needs a date. / Leave the date empty for rolling or unknown deadlines, or choose 'fixed'. |
| Programmai jāeksistē | Choose an existing programme. |
| Programmas nosaukums unikāls | A programme with this name already exists. |

Visas kļūdas tiek parādītas vienlaikus, ievadītās vērtības saglabājas formā, un datubāzē netiek saglabāts nekas (HTTP 400).

### Termiņu un filtru loģika

- „Tuvākie termiņi N dienās” ir **fiksēti** termiņi no šodienas līdz šodiena + N (ieskaitot), pēc Rīgas laika. Mainīgie, nezināmie un pagājušie termiņi netiek iekļauti. „Šodiena” tiek padota no ārpuses, tāpēc testi ir deterministiski.
- TRL filtrs atrod ierakstu tikai tad, ja **abas** robežas ir zināmas un `trl_min ≤ TRL ≤ trl_max`. Ieraksti ar nezināmu TRL netiek klusi izmesti: to skaits ir laukā `excluded_unknown_trl`, un paskaidrojums ir `notes` laukā. Tas pats attiecas uz minimālo finansējumu.
- Kopsavilkumā ir tikai skaiti. Finansējuma summas netiek saskaitītas, jo tām ir dažādas bāzes (uz pieteicēju / uz konsorciju) un daļa vērtību ir nezināmas.

## 4. MCP serveris un rīki

- Adrese: `https://grantfinder.blackprint.uk/mcp` (lokāli `http://127.0.0.1:8000/mcp`).
- Transports: MCP **Streamable HTTP**, bez stāvokļa (stateless), JSON atbildes. Serveris darbojas **tajā pašā procesā** kā lapa (`MCPServer` no oficiālā `mcp` SDK 2.4) un lieto to pašu datubāzes sesiju fabriku un servisa funkcijas. To var izslēgt ar `GRANTFINDER_MCP_ENABLED=false`, un lapa darbojas arī bez tā.
- Aizsardzība pret DNS rebinding: atļautie `Host` (un `Origin`, ja tāds ir) tiek pārbaudīti (`GRANTFINDER_MCP_ALLOWED_HOSTS`).

| Rīks | Kad to lietot (no apraksta) | Ievade | Atgriež |
|---|---|---|---|
| `search_opportunities` | Atrast konkursus pēc kritērijiem: atslēgvārds, programma, statuss, termiņa stāvoklis, TRL, min. finansējums, finansējuma bāze, konsorcija prasība, vērtējums | `query`, `programme_id`, `status[]`, `deadline_state`, `trl` (1–9), `min_funding_eur`, `funding_basis`, `consortium_requirement`, `min_relevance`, `sort`, `page_size` (≤ 50) | `items` (id, nosaukums, programma, termiņš, `days_remaining`, finansējums + bāze, TRL, statuss, `source_url`), `total`, `excluded_unknown_trl/funding`, `notes`; ja nekas nav atrasts: `total: 0` un `message` |
| `get_opportunity_details` | Pilna informācija par **vienu** iespēju (pēc id) | `opportunity_id` | `found: true` + pilns ieraksts (apraksts, intensitāte, `funding_basis_explained`, pēdējā pārbaude, nākamā darbība), vai `found: false` + `message` |
| `get_upcoming_deadlines` | „Kas noslēdzas nākamo N dienu laikā?” | `days` (0–365, noklusēti 30) | Fiksētie termiņi hronoloģiski ar `days_remaining` un `source_url`; ja tādu nav: `count: 0` + `message` |
| `list_programmes` | Kādas programmas ir datubāzē (piem., pirms filtrēšanas pēc programmas) | nav | Programmas ar id un iespēju skaitu |

Visiem rīkiem ir anotācija `readOnlyHint: true, destructiveHint: false`. Katrā atbildē ir `reference_date` un `data_notice`: dati ir fiktīvi, un atbilstība datubāzē nenozīmē apstiprinātu atbilstību konkursa nosacījumiem. Servera instrukcijas liek Claude atbildēt tikai no rīku rezultātiem, minēt `source_url`, skaidri pateikt, ja vērtība nav zināma vai nekas nav atrasts, un neizdomāt nosacījumus.

### No jautājuma līdz atbildei

1. Lietotājs uzdod Claude jautājumu, piem., „Kuri konkursi noslēdzas nākamo 30 dienu laikā?”.
2. Claude ir pieejams rīku saraksts ar aprakstiem (`tools/list`). Pēc aprakstiem modelis izvēlas piemērotāko rīku, šeit `get_upcoming_deadlines`, un sagatavo argumentus (`days: 30`).
3. Claude nosūta `tools/call` uz `https://…/mcp` (HTTPS → Cloudflare Tunnel → konteiners).
4. MCP adapteris izsauc `app/tools.py` → `app/services` → SQLAlchemy → SQLite un atgriež JSON.
5. Claude no JSON formulē atbildi un min avotu saites. Modelis datus nemaina un SQL neredz.

### Kāpēc rīki tikai lasa?

Lapa un MCP serveris ir publiski, un tos var atvērt jebkurš. Ja rīki varētu rakstīt, jebkurš savienotājs vai uzvedne (arī ļaunprātīga vai kļūdaina, piem., prompt injection no dokumenta) varētu mainīt vai dzēst datus bez cilvēka pārbaudes un autentifikācijas. Rakstīšana notiek tikai caur administratora formām ar paroli, CSRF un servera validāciju. Rakstīšanas rīkiem nākotnē būtu vajadzīga atsevišķa autentifikācija, ieraksti „melnraksta” statusā cilvēka pārbaudei un audita žurnāls.

## 5. REST API (tikai lasīšana)

| Galapunkts | Apraksts |
|---|---|
| `GET /healthz` | `{"status":"ok"}` |
| `GET /api/v1/programmes` | Programmas |
| `GET /api/v1/opportunities` | Meklēšana ar tiem pašiem filtriem kā lapā; `page_size` ≤ 100; nezināmi parametri → 422 |
| `GET /api/v1/opportunities/{id}` | Viens ieraksts; 404, ja nav |
| `GET /api/v1/deadlines?days=30` | Tuvākie fiksētie termiņi (0–365 dienas) |
| `GET /api/v1/summary` | Paneļa skaiti |

POST/PUT/DELETE uz API → 405.

## 6. Drošība

- **Paroles un atslēgas nav kodā un Git vēsturē.** Administratora parole tiek glabāta tikai kā Argon2id jaucējvērtība vides mainīgajā. Sesijas atslēga ir vides mainīgajā, un abi atrodas izvietošanas `.env` failā (`chmod 600`, `.gitignore`, `.dockerignore`). Jaucējvērtību izveido `python -m scripts.hash_password` (getpass: parole netiek rādīta un nenonāk čaulas vēsturē). Testi ģenerē nejaušas paroles katrā palaišanā. Agrākajos commit bija testiem paredzētas fiktīvas virknes, kas nekad nav aizsargājušas nevienu sistēmu.
- Ražošanas režīmā lietotne **atsakās startēt**, ja nav Argon2 jaucējvērtības vai sesijas atslēga ir īsāka par 32 simboliem vai ir paraugs.
- Katrs rakstīšanas maršruts servera pusē pārbauda administratora sesiju un CSRF žetonu. Anonīms POST → 403, nekas netiek saglabāts.
- Sīkdatne: parakstīta, `HttpOnly`, `SameSite=Lax`, ražošanā `Secure`. Pēc pieteikšanās sesija tiek atjaunota.
- Pēc 5 neveiksmīgiem mēģinājumiem 15 minūšu laikā pieteikšanās tiek bloķēta.
- Galvenes: CSP bez skriptiem (`script-src 'none'`), `X-Frame-Options: DENY`, `nosniff`, HSTS ražošanā. Pieprasījumi virs 1 MB → 413.
- SQL injekcijas nav iespējamas: ORM parametri, bez neapstrādāta SQL no lietotāja. Jinja2 automātiskā aizsardzība pret HTML injekciju (tests ar `<script>` nosaukumā). Saites tiek attēlotas tikai `http(s)` adresēm.
- Konteiners: ne-root lietotājs, tikai lasāma saknes failu sistēma, `no-new-privileges`, bez Linux spējām. Ports piesaistīts tikai `127.0.0.1`, un no interneta tas ir sasniedzams tikai caur Cloudflare Tunnel.
- Dati ir izdomāti, jo lapu un MCP serveri var atvērt jebkurš.

## 7. Palaišana

### Lokāli (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_demo_data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Administratora pieteikšanās lokāli: izveido `.env` pēc `.env.example` ar `GRANTFINDER_ADMIN_PASSWORD_HASH` (no `python -m scripts.hash_password`) un `GRANTFINDER_SESSION_SECRET`.

### Linux (Bash)

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m scripts.seed_demo_data
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## 8. Izvietošana

Docker Compose uz Linux ARM64 servera (DGX Spark) un atsevišķs Cloudflare Tunnel uz `grantfinder.blackprint.uk`. Soli pa solim: [DEPLOYMENT.md](DEPLOYMENT.md).

- Konteinera startā: `alembic upgrade head` → demo dati (tikai tukšā DB, ja `GRANTFINDER_SEED_DEMO_DATA=true`) → viens uvicorn process.
- Dati ir nosauktā sējumā `grantfinder-data`, kas saglabājas pēc pārstartēšanas, `docker compose down` un pārbūves. **Nekad nelietot `docker compose down -v`.**
- Rezerves kopija: `docker compose exec grantfinder python -m scripts.backup_db`.

## 9. Testēšana

Automātiskie testi (`pytest`, katram testam sava pagaidu datubāze, izveidota ar īstajām migrācijām; fiksēts datums 2026-12-21): **192 testi**.

| Joma | Piemēri |
|---|---|
| Shēma | Migrācija = modeļi; FK ieslēgtas; nederīgas vērtības noraida DB (`CHECK`); programmu ar iespējām nevar dzēst; dati saglabājas pēc dzinēja restartēšanas |
| Demo dati | 5 + 18 ieraksti; idempotence; netiek pārrakstīti cilvēka labojumi; fiktīvas example.com saites |
| Serviss | Meklēšana, filtri, TRL ar nezināmām vērtībām, termiņu robežas (šodiena, +30, +31, pagātne, mainīgs, nezināms), kārtošana, lapošana, kopsavilkums |
| Validācija | Katram noteikumam paziņojums; vairākas kļūdas vienlaikus; nekas netiek saglabāts |
| Tīmeklis | Lapas, filtri, tukšs stāvoklis, 404, HTML aizsardzība |
| Autentifikācija | Anonīmi aizliegts rakstīt; nepareiza parole; CSRF; bloķēšana; atvērtās pāradresācijas aizsardzība; ražošanas konfigurācija |
| API un MCP | Atbildes, 404/422, rīku saraksts un `readOnlyHint`; „nav atrasts”; **lapa, API un MCP rīks sakrīt pirms un pēc termiņa maiņas web formā** |
| Izvietošana | Starta migrācija saglabā datus; rezerves kopija; Docker faili; relatīva CSS saite |

Manuāli pārbaudīts ar reāliem procesiem: oficiālais MCP klients pret palaistu serveri (`scripts/mcp_smoke.py`) → OK. Ražošanas režīmā ieraksts pievienots formā, serveris pārstartēts, un ieraksts saglabājies.

Pārbaudīts uz ARM64 servera 21.12.2026:

| Pārbaude | Rezultāts |
|---|---|
| `docker compose build` (`aarch64`) | Attēls uzbūvēts bez kļūdām |
| Pirmā palaišana | Migrācija `0001`, 5 programmas un 18 iespējas; konteiners `healthy` |
| Paroles jaucējvērtība no `.env` | Compose to nolasa burtiski (sākas ar `$argon2id$`) |
| Datu saglabāšanās (O2) | 19 ieraksti pirms un pēc `restart`, kā arī pēc `down` + `up -d` |
| Rezerves kopija | `scripts.backup_db` izveidoja kopiju (ar integritātes pārbaudi) |
| Publiskā HTTPS adrese | `/healthz` → ok, CSS → 200; lapa ar stilu datorā un tālrunī |
| MCP caur publisko adresi | `scripts.mcp_smoke` → OK |
| Claude savienotājs | Pievienots bez autentifikācijas; Host/Origin pārbaude to nenoraida |
| T2 jautājumi | Sk. `docs/DARBA_LAPA_T1_T3.md` un `docs/ekranuznemumi/` |

Nav pārbaudīts: datubāzes atjaunošana no rezerves kopijas (procedūra ir aprakstīta `DEPLOYMENT.md`).

## 10. Ierobežojumi

- Viens administrators, bez lietotāju lomām. Pieteikšanās bloķēšana glabājas atmiņā (pēc restartēšanas tiek atiestatīta); aiz tuneļa tā darbojas pēc klienta IP no `X-Forwarded-For`.
- SQLite un viens process: piemērots demonstrācijai un mazai komandai, nav paredzēts lielai vienlaicīgai rakstīšanai.
- Finansējums ir veselos eiro, un intensitāte veselos procentos (piem., 42,5 % nevar ievadīt).
- Programmas nevar dzēst (apzināti). Iespēju dzēšanas V1 versijā nav.
- Nav automātiskas datu vākšanas (crawling), PDF analīzes vai paziņojumu (V2 ideja).
- MCP serveris ir publisks un bez autentifikācijas, tāpēc tam ir tikai lasīšanas rīki un fiktīvi dati.
- Atbilstība filtriem nenozīmē apstiprinātu atbilstību konkursa noteikumiem.

## 11. Kā droši pievienot jaunu lauku (aizstāvēšanas izmaiņas piemērs)

Piemērs: pievienot iespējai lauku `max_duration_months` (maksimālais projekta ilgums mēnešos, 1–120, nav obligāts).

1. **Modelis** `app/models/opportunity.py`:
   ```python
   max_duration_months: Mapped[int | None] = mapped_column(Integer)
   ```
   (pēc izvēles DB ierobežojums `__table_args__`: `CheckConstraint("max_duration_months IS NULL OR max_duration_months BETWEEN 1 AND 120", name="duration_range")`).
2. **Migrācija:** `python -m alembic revision --autogenerate -m "add max_duration_months"`. **Pārskati ģenerēto failu** (jābūt `batch_op.add_column(... nullable=True)`), tad `python -m alembic upgrade head`. Esošie ieraksti saņem `NULL` (= nezināms), un dati netiek zaudēti.
3. **Validācija** `app/schemas/opportunity.py` (`OpportunityInput`):
   ```python
   max_duration_months: int | None = None

   @field_validator("max_duration_months")
   @classmethod
   def _duration(cls, v): return check_range(v, 1, 120, "Maximum duration (months)")
   ```
4. **Forma:** `app/routes/admin.py` pievieno lauku `OPPORTUNITY_FIELDS`. `app/templates/opportunities/form.html`:
   `{{ f.input("max_duration_months", "Max. duration (months)", values, errors, type="number", attrs='min="1" max="120"') }}`
5. **Attēlošana:** `opportunities/detail.html` (rinda `<dt>/<dd>`), pēc vajadzības arī saraksts.
6. **API un MCP:** `app/services/serializers.py` pievieno `"max_duration_months": o.max_duration_months` (`opportunity_detail_dict`), tad lauks automātiski parādās gan API, gan `get_opportunity_details` rīkā.
7. **Testi:** `tests/test_validation.py` (0 un 121 → paziņojums; tukšs → `None`) un `tests/test_api.py` (lauks atbildē). Palaid `python -m pytest`; `test_migrations_match_orm_models` pārbauda, ka migrācija atbilst modelim.
8. **Commit:** `feat: add maximum project duration field`.

Līdzīgi: **cita kārtošana** = jauna vērtība `SortKey` un `_order_by` (`app/services/opportunities.py`) un `SORT_OPTIONS` (`app/routes/web.py`). **Jauns validācijas noteikums** = `field_validator` vai `_cross_field_errors` ar testu. **Papildu lauks MCP atbildē** = `app/services/serializers.py`.
