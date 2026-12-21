# GrantFinder: lietotāja pamācība

Adrese: <https://grantfinder.blackprint.uk>. Lapa ir angļu valodā. **Visi demonstrācijas dati ir izdomāti.**

## 1. Lapas atvēršana un panelis

1. Atver <https://grantfinder.blackprint.uk> datorā vai telefonā.
2. **Dashboard** (panelis) rāda:
   - **Open calls**: atvērtie konkursi (fiksēts termiņš šodien vai vēlāk, vai mainīgs termiņš);
   - **Deadlines in 30 days**: fiksētie termiņi nākamo 30 dienu laikā;
   - **Active in pipeline**: iespējas, ar kurām vēl strādā (discovered → preparing) un kuru termiņš nav pagājis;
   - **High-relevance candidates**: vērtējums ≥ 8.
   Uz kartītes var noklikšķināt, un atvērsies atbilstoši filtrēts saraksts.
3. **Upcoming deadlines**: tuvākie termiņi hronoloģiski, ar dienu skaitu līdz termiņam.
4. **Application pipeline**: cik iespēju ir katrā statusā. Noklikšķinot uz statusa, atveras saraksts.

## 2. Meklēšana un filtri

1. Atver **Opportunities**.
2. Laukā **Search** ieraksti vārdu (meklē nosaukumā, aprakstā un programmā).
3. Izvēlies filtrus: programma, statuss, termiņš (open/upcoming/expired/rolling/unknown), „closes within N days”, minimālais finansējums, finansējuma bāze, **TRL fits** (konkursa TRL diapazonā ir šis līmenis), pieteicēji (vienam pieteicējam / konsorcijs), minimālais vērtējums.
4. Izvēlies kārtošanu (**Sort by**) un nospied **Apply**.
5. **Reset filters** notīra visus filtrus.

Piezīmes:
- Ja ierakstam TRL vai finansējums nav zināms, filtrs to neuzskata par atbilstošu, bet zilā piezīme parāda, cik šādu ierakstu bija.
- Pagājušie termiņi ir pārsvītroti („closed N days ago”). Tie paliek vēsturei.
- Ja nekas neatbilst: „No opportunities match these filters.”

## 3. Ieraksta skats

Noklikšķini uz nosaukuma. Redzams termiņš un dienas līdz tam, maksimālais finansējums **ar bāzi** (uz pieteicēju vai uz konsorciju), intensitāte, TRL, pieteicēju prasība, avota saite, statuss, vērtējums, nākamā darbība un pēdējās pārbaudes datums. Nezināmās vērtības ir rakstītas kā „Unknown”, „Not verified”, „Not scored”.

## 4. Datu pievienošana un labošana (administrators)

1. Augšā labajā stūrī nospied **Admin sign in**. Ievadi lietotājvārdu un paroli (lektoram tos nosūta personīgi).
2. Jauns ieraksts: **Opportunities → Add opportunity**. Labošana: atver ierakstu → **Edit**.
3. Aizpildi laukus (* = obligāts). Ja vērtība nav zināma, atstāj lauku tukšu.
   Datuma lauka secību nosaka pārlūka valoda: ja redzams `mm/dd/yyyy`, 2027. gada 2. janvāris ir `01/02/2027`. Pēc saglabāšanas pārbaudi datumu ieraksta skatā (mēnesis tur ir ar burtiem).
4. Nospied **Create opportunity** / **Save changes**. Pēc saglabāšanas redzams „Opportunity created.” / „Changes saved.”
5. Programmas: **Programmes → Add programme / Edit**. Programmas dzēst nevar, lai iespējas nezaudētu savu programmu.
6. Beigās nospied **Sign out**.

### Ja dati nav derīgi

Nekas netiek saglabāts. Augšā parādās saraksts ar kļūdām, un pie katra lauka ir paskaidrojums, piem.:

| Ievade | Paziņojums |
|---|---|
| Tukšs nosaukums | This field cannot be empty. |
| Vērtējums 15 | Relevance score must be between 1 and 10. |
| TRL min 8, max 3 | Maximum TRL must be greater than or equal to minimum TRL. |
| Termiņa veids „Fixed date” bez datuma | A fixed deadline needs a date. |
| Saite `example.com` bez https:// | Enter a full web address starting with http:// or https://. |
| Finansējums −5 | Funding cannot be negative. Leave it empty if unknown. |

Izlabo laukus (ievadītās vērtības paliek) un saglabā vēlreiz.

## 5. MCP servera pievienošana Claude

1. Atver claude.ai pārlūkā → **Plugins** (vecākā izkārtojumā **Customize → Connectors**).
2. Nospied **Add → Add custom connector**.
3. Nosaukums: `GrantFinder`; URL: `https://grantfinder.blackprint.uk/mcp`. Autentifikācija nav vajadzīga, jo rīki tikai lasa.
4. Saglabā un nospied **Connect**. Sarakstā jāparādās 4 rīkiem: `search_opportunities`, `get_opportunity_details`, `get_upcoming_deadlines`, `list_programmes`.
5. Jaunā sarunā ieslēdz savienotāju (**+ → Plugins → Connectors**) un uzdod jautājumu, piem.:
   - „Kuri konkursi ar fiksētu termiņu noslēdzas nākamo 30 dienu laikā?”
   - „Kuras iespējas atbilst TRL 6 un ļauj pieteikties vienam pieteicējam?”
   - „Parādi detaļas par Machine Vision Pilot Lines 2027.”
   - „Vai ir kāds konkurss par kosmosa tūrismu?” (pareizā atbilde: nav atrasts)
6. Claude parāda, kurš rīks tika izsaukts. Salīdzini atbildi ar lapu.

Bezmaksas kontā var pievienot vienu pielāgotu savienotāju.

## 6. Ko darīt kļūdu gadījumā

| Problēma | Iespējamais cēlonis | Ko darīt |
|---|---|---|
| Lapa neatveras | Serveris vai tunelis nedarbojas | Pārbaudi `https://grantfinder.blackprint.uk/healthz` (jābūt `{"status":"ok"}`); administrators: `docker compose ps`, `docker compose logs grantfinder` |
| Lapa bez stila | Kešatmiņa / tīkls | Pārlādē lapu (Ctrl+F5) |
| „Incorrect username or password.” | Nepareizi dati | Pārbaudi lietotājvārdu un lielos/mazos burtus |
| „Too many failed attempts…” | 5 neveiksmes 15 minūtēs | Pagaidi norādīto laiku |
| „Your session expired…” (403) | Forma atvērta pārāk sen vai sīkdatnes bloķētas | Pārlādē formu un iesniedz vēlreiz |
| „Administrator login is not configured” | Serverim nav paroles jaucējvērtības | Administrators: `.env` → `GRANTFINDER_ADMIN_PASSWORD_HASH`, tad `docker compose up -d` |
| Claude: savienotājs nepievienojas | Nepareiza adrese vai serveris nedarbojas | Adresei jābeidzas ar `/mcp`; pārbaudi `/healthz`; administrators: `python -m scripts.mcp_smoke https://grantfinder.blackprint.uk/mcp` |
| Claude: kļūda „Invalid Host/Origin” (403/421) | Hosts nav atļauto sarakstā | `.env`: pievieno vērtību `GRANTFINDER_MCP_ALLOWED_HOSTS` / `GRANTFINDER_MCP_ALLOWED_ORIGINS`, `docker compose up -d` |
| Claude neizsauc rīku | Savienotājs nav ieslēgts sarunā | Ieslēdz GrantFinder rīku izvēlnē vai jautā: „izmanto GrantFinder rīkus” |
| Claude atbilde atšķiras no lapas | Lapa vēl nav pārlādēta, vai cits datums | Pārlādē lapu; abi lieto Rīgas laika „šodienu” |
