# RTU noslēguma darba kontrolsaraksts: GrantFinder

Kurss: Mākslīgā intelekta pamati (MI programmatūras izstrādē).
Statusi: [done] izpildīts, [pending] gaida, [blocked] bloķēts.

## Tēmas apstiprinājums

| Punkts | Statuss | Piezīmes |
|---|---|---|
| T1 tēmas apstiprinājums (10. Sava tēma: finansējuma iespēju pārvaldība) | [done] | Lektors apstiprinājis (īpašnieka apstiprinājums 2026-12-21) |
| MCP serveris | [pending] | Rakstiskās prasības (V3, O4, O5) pieprasa MCP serveri, ko Claude pievieno kā pielāgotu savienotāju; tas ir galvenais plāns. REST alternatīva tikai ar lektora rakstisku piekrišanu |

## Nodevumi

| # | Nodevums | Pierādījums | Īpašnieka darbība | Statuss |
|---|---|---|---|---|
| V1 | Publiska HTTPS adrese | grantfinder.blackprint.uk (vēl nav konfigurēta) | Cloudflare Tunnel izvietošana | [pending] |
| V2 | GitHub repozitorijs, README, ≥ 8 jēgpilni commit | Lokālais Git: 3 commit | Izveidot repozitoriju, uzaicināt pasniedzēju | [pending] |
| V3 | MCP servera adrese un rīku saraksts (vai apstiprināta alternatīva) | - | - | [pending] |
| V4 | 5 MI/MCP pārbaudes ekrānuzņēmumi `docs/ekranuznemumi/` | - | Veikt reālu T2 demonstrāciju | [pending] |
| V5 | `docs/TEHNISKAIS_APRAKSTS.md` | - | Pārskatīt | [pending] |
| V6 | `docs/LIETOTAJA_PAMACIBA.md` | - | Pārskatīt | [pending] |
| V7 | `uzvednes.md`: uzvedņu žurnāls, ≥ 3 reālas MI kļūdas | Žurnāls uzsākts; 5 reālas kļūdas dokumentētas | Turpināt reģistrēt | [pending] |
| V8 | Prezentācija (6–12 slaidi) | - | Izvēlēties formātu | [pending] |
| V9 | `Kalnins_Karlis_noslegums.zip` | - | Izveidot tikai pēc gala pārbaudes | [pending] |
| V10 | T1, T2, T3 tabulas | - | Aizpildīt ar reāliem datiem | [pending] |

## Tehniskās prasības

Termiņš: iesniegšana un aizstāvēšana **21.12.2026**.

| Nr. | Prasība | Pierādījums / stāvoklis | Statuss |
|---|---|---|---|
| O1 | Tīmekļa lapa: ≥ 3 skati (saraksts ar meklēšanu, ieraksta skats, forma) | `/opportunities`, `/opportunities/{id}`, `/opportunities/new`, `/opportunities/{id}/edit`, `/`, `/programmes`; automātiski testi. Jāpārbauda vizuāli datorā un telefonā | [pending] |
| O2 | ≥ 2 saistītas tabulas, ≥ 15 ieraksti, dati saglabājas pēc pārstartēšanas | `programmes` 1→N `opportunities` (FK, RESTRICT); 5 + 18 fiktīvi ieraksti; lokāli pārbaudīts ar reāliem procesiem: ieraksts pievienots formā, serveris pārstartēts, ieraksts redzams (19 → 19). Jāpārbauda arī Docker sējumā uz Spark 2 | [pending] |
| O3 | Serveris noraida ≥ 2 nederīgas ievades ar saprotamu paziņojumu | >15 noteikumi ar paziņojumiem pie lauka (piem., „Relevance score must be between 1 and 10.”, „Maximum TRL must be greater than or equal to minimum TRL.”, „A fixed deadline needs a date.”); nekas netiek saglabāts; testi `test_validation.py`, `test_auth.py` | [done] lokāli |
| O4 | MCP: ≥ 3 tikai lasīšanas rīki, apraksts pasaka, kad lietot; „nav atrasts” | 4 rīki `/mcp` (readOnlyHint), apraksti sākas ar „Use this…”, `found:false`/`message`; testi `test_mcp.py`; lokāls E2E ar oficiālo MCP klientu OK. Jāpārbauda ar Claude pēc publicēšanas | [pending] |
| O5 | Lapa un MCP serveris pieejami internetā | Spark 2 + Cloudflare Tunnel (grantfinder.blackprint.uk) | [pending] |
| O6 | ≥ 8 saprotami commit pa posmiem | 8 commit | [pending] |
| O7 | Nav paroļu/atslēgu kodā un Git vēsturē; izdomāti dati | `.env` git-ignorēts, secret scan pirms katra commit; visi dati fiktīvi (example.com) | [pending] |
