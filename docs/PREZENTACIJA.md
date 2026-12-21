# Prezentācijas plāns (9 slaidi)

Faktu plāns no reālās realizācijas. Galīgo formātu (HTML/PDF/PPTX) un tekstu izvēlas autors.

1. **Problēma.** Grantu konkursi ir izkaisīti pa daudzām programmām; termiņi, TRL, konsorcija prasības un finansējuma bāzes atšķiras. Mazam uzņēmumam vajag vienu uzskaiti un ātru atbildi uz jautājumu „kas mums der un kad termiņš?”.
2. **Risinājums.** GrantFinder: viena datubāze, divas „sejas”: tīmekļa lapa cilvēkam un MCP serveris Claude. Abi lasa vienus un tos pašus datus.
3. **Uzbūve.** Shēma no TEHNISKAIS_APRAKSTS.md §2: pārlūks / Claude → Cloudflare Tunnel → viens FastAPI process (lapa, formas, REST API, `/mcp`) → kopīgs servisa slānis → SQLite Docker sējumā.
4. **Dati.** `programmes` 1 → N `opportunities`; ārējā atslēga ar RESTRICT; nezināms = NULL, ne 0; 5 programmas + 18 fiktīvi konkursi; servera validācija ar paziņojumiem (piem., TRL min ≤ max, fiksētam termiņam vajag datumu).
5. **MCP rīki.** 4 tikai lasīšanas rīki; apraksts „Use this when…”; `found:false` / „No stored opportunities match”; rīki izmanto tās pašas servisa funkcijas kā lapa.
6. **Plūsma: jautājums → atbilde.** Claude izvēlas rīku pēc apraksta → `tools/call` → serviss → SQLite → JSON → atbilde ar avota saitēm.
7. **Drošība.** Paroles nav kodā (Argon2id hash `.env`), CSRF, sesijas sīkdatne, bloķēšana pēc 5 kļūdām, CSP, ne-root konteiners, ports tikai 127.0.0.1, rīki tikai lasa, dati fiktīvi.
8. **Tiešraides demonstrācija.** T2 1. jautājums → maini termiņu lapā → tas pats jautājums (rezultāts mainās) → nederīga ievade formā (paziņojums) → „kosmosa tūrisms” (nav atrasts).
9. **Secinājumi un MI loma.** 9 posmi, ≥ 9 commit, 188 automātiski testi; MI kļūdas un kā tās pamanītas (uzvednes.md: piem., CSS saite aiz HTTPS, validācija „pa kārtām”); ierobežojumi un V2 idejas (automātiska datu vākšana ar cilvēka pārbaudi).
