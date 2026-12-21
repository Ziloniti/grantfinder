# RTU noslēguma darba kontrolsaraksts: GrantFinder

Kurss: Mākslīgā intelekta pamati (MI programmatūras izstrādē).
Statusi: [done] izpildīts, [pending] gaida, [blocked] bloķēts.

## Tēmas apstiprinājums

| Punkts | Statuss | Piezīmes |
|---|---|---|
| T1 tēmas apstiprinājums (10. Sava tēma: finansējuma iespēju pārvaldība) | [done] | Lektors apstiprinājis (īpašnieka apstiprinājums 2026-12-21) |
| MCP serveris | [done] | Publisks `https://grantfinder.blackprint.uk/mcp`, pievienots Claude kā pielāgots savienotājs (21.12.2026). REST alternatīva nav vajadzīga |

## Nodevumi

| # | Nodevums | Pierādījums | Īpašnieka darbība | Statuss |
|---|---|---|---|---|
| V1 | Publiska HTTPS adrese | https://grantfinder.blackprint.uk (Cloudflare Tunnel); `/healthz` → ok, CSS → 200; pārbaudīts datorā un tālrunī 21.12.2026 | - | [done] |
| V2 | GitHub repozitorijs, README, ≥ 8 jēgpilni commit | https://github.com/Ziloniti/grantfinder (publisks), ≥ 10 commit | Pēc aizstāvēšanas padarīt privātu | [done] |
| V3 | MCP servera adrese un rīku saraksts | https://grantfinder.blackprint.uk/mcp; `search_opportunities`, `get_opportunity_details`, `get_upcoming_deadlines`, `list_programmes`; `mcp_smoke` pret publisko adresi → OK | - | [done] |
| V4 | 5 MI/MCP pārbaudes ekrānuzņēmumi `docs/ekranuznemumi/` | `1.png`–`5.png`, reālas Claude sarunas 21.12.2026; 5 no 5 atbildēm sakrīt ar lapu | - | [done] |
| V5 | `docs/TEHNISKAIS_APRAKSTS.md` | Uzrakstīts | Pārskatīt; papildināt ar izvietošanas faktiem | [done] melnraksts |
| V6 | `docs/LIETOTAJA_PAMACIBA.md` | Uzrakstīts | Pārskatīt pēc savienotāja pievienošanas | [done] melnraksts |
| V7 | `uzvednes.md`: uzvedņu žurnāls, ≥ 3 reālas MI kļūdas | 7 reālas kļūdas dokumentētas | Pārskatīt | [done] |
| V8 | Prezentācija (6–12 slaidi) | `docs/prezentacija.pptx` un `.pdf` (10 slaidi + rezerves slaids), reāli ekrānuzņēmumi; plāns `docs/PREZENTACIJA.md` | Pārskatīt pirms aizstāvēšanas | [done] |
| V9 | `Kalnins_Karlis_noslegums.zip` | - | Izveidot tikai pēc gala pārbaudes | [pending] |
| V10 | T1, T2, T3 tabulas | `docs/Darba_lapa_Kalnins_Karlis.pdf`, `.docx` un `docs/DARBA_LAPA_T1_T3.md` (T2 aizpildīta pēc reālas pārbaudes) | Pārskatīt un parakstīt | [done], paraksts [pending] |

## Tehniskās prasības

Termiņš: iesniegšana un aizstāvēšana **21.12.2026**.

| Nr. | Prasība | Pierādījums / stāvoklis | Statuss |
|---|---|---|---|
| O1 | Tīmekļa lapa: ≥ 3 skati (saraksts ar meklēšanu, ieraksta skats, forma) | `/opportunities`, `/opportunities/{id}`, `/opportunities/new`, `/opportunities/{id}/edit`, `/`, `/programmes`; automātiski testi; vizuāli pārbaudīts datorā un tālrunī 21.12.2026 | [done] |
| O2 | ≥ 2 saistītas tabulas, ≥ 15 ieraksti, dati saglabājas pēc pārstartēšanas | `programmes` 1→N `opportunities` (FK, RESTRICT); 5 + 18 fiktīvi ieraksti; uz servera: ieraksts pievienots formā (18 → 19), pēc `docker compose restart` un pēc `down` + `up -d` joprojām 19 | [done] |
| O3 | Serveris noraida ≥ 2 nederīgas ievades ar saprotamu paziņojumu | >15 noteikumi ar paziņojumiem pie lauka (piem., „Relevance score must be between 1 and 10.”, „Maximum TRL must be greater than or equal to minimum TRL.”, „A fixed deadline needs a date.”); nekas netiek saglabāts; testi `test_validation.py`, `test_auth.py` | [done] lokāli |
| O4 | MCP: ≥ 3 tikai lasīšanas rīki, apraksts pasaka, kad lietot; „nav atrasts” | 4 rīki `/mcp` (readOnlyHint), apraksti sākas ar „Use this…”, `found:false`/`message`; testi `test_mcp.py`; pārbaudīts ar Claude, arī „nav atrasts” (`5.png`) | [done] |
| O5 | Lapa un MCP serveris pieejami internetā | DGX Spark (ARM64) + atsevišķs Cloudflare Tunnel; pārbaudīts no ārēja tīkla 21.12.2026. Jāpaliek ieslēgtam līdz vērtējumam | [done] |
| O6 | ≥ 8 saprotami commit pa posmiem | ≥ 10 commit GitHub | [done] |
| O7 | Nav paroļu/atslēgu kodā un Git vēsturē; izdomāti dati | `.env` git-ignorēts, secret scan pirms katra commit; visi dati fiktīvi (example.com) | [pending] |
