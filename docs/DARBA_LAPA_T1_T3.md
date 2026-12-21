# Darba lapa: tabulas T1, T2, T3

Kurss: Mākslīgā intelekta pamati (MI programmatūras izstrādē). Autors: Kārlis Kalniņš. Šī pati darba lapa Word un PDF formātā: `docs/Darba_lapa_Kalnins_Karlis.docx`, `docs/Darba_lapa_Kalnins_Karlis.pdf`.

**T2 kolonnas „Izsauktais rīks” un „Sakrīt” ir aizpildītas pēc reālas pārbaudes ar Claude 21.12.2026.** Gaidāmās atbildes attiecas uz datiem, kas sēkloti 21.12.2026, un jautājumiem, kas uzdoti tajā pašā dienā; citā dienā tās jānolasa lapā.

## T1. Pieteikums

| Jautājums | Mana atbilde |
|---|---|
| Vārds, uzvārds | Kārlis Kalniņš |
| Tēma un kam lietotne palīdzēs | 10. Sava tēma: **GrantFinder**, finansējuma iespēju (grantu konkursu) uzskaite un pieteikšanās procesa pārvaldība. Palīdz mazam tehnoloģiju uzņēmumam redzēt tuvākos termiņus, atlasīt konkursus pēc TRL, finansējuma un konsorcija prasībām un sekot statusam (atrasts → izvērtē → gatavo → iesniegts). Publiskajā versijā dati ir izdomāti. |
| Divas tabulas un kā tās ir saistītas | `programmes` (finansējuma programma: nosaukums, organizācija, vietne) un `opportunities` (konkrēts konkurss: termiņš, maks. finansējums un tā bāze, TRL, konsorcija prasība, statuss, vērtējums, avota saite). Viena programma → daudzi konkursi (`opportunities.programme_id` → `programmes.id`, ārējā atslēga; programmu ar konkursiem dzēst nevar). |
| Trīs jautājumi, uz kuriem atbildēs Claude | 1) Kuri konkursi ar fiksētu termiņu noslēdzas nākamo 30 dienu laikā? 2) Kuri konkursi atbilst TRL 6 un ļauj pieteikties vienam pieteicējam? 3) Kāds ir konkrēta konkursa finansējums, termiņš un avots? |
| MCP rīki: nosaukums un ko katrs atgriež | `search_opportunities`: atbilstošie konkursi ar termiņu, finansējumu, TRL, statusu un avota saiti, kopskaits un piezīmes par nezināmām vērtībām. `get_opportunity_details`: viena konkursa pilns ieraksts vai „nav atrasts”. `get_upcoming_deadlines`: fiksētie termiņi N dienās ar atlikušo dienu skaitu. `list_programmes`: programmu saraksts. Visi tikai lasa. |
| Kur publicēšu lapu, datus un MCP serveri | Docker konteiners uz paša servera (DGX Spark, ARM64). Dati ir SQLite datubāzē Docker sējumā (saglabājas pēc pārstartēšanas). Publicēšana caur Cloudflare Tunnel: lapa `https://grantfinder.blackprint.uk`, MCP `https://grantfinder.blackprint.uk/mcp`. Kods: <https://github.com/Ziloniti/grantfinder>. |

## T2. MCP servera pārbaude (V4)

Ekrānuzņēmumi: `docs/ekranuznemumi/1.png` … `5.png` (redzams jautājums, izsauktais rīks un atbilde).

| Nr. | Jautājums Claude | Gaidāmā atbilde no lapas | Izsauktais rīks | Sakrīt (jā/nē) |
|---|---|---|---|---|
| 1 | Kuri finansējuma konkursi ar fiksētu termiņu noslēdzas nākamo 30 dienu laikā? | 5 konkursi: AI Adoption Grant for Manufacturers (21.12.2026, šodien); Machine Vision Pilot Lines 2027 (30.12.2026); Automated Quality Inspection Retrofit (06.01.2027); Deep-Tech Seed Grant: Industrial AI (13.01.2027); Low-Waste Production Processes (20.01.2027). Lapā: Dashboard → Upcoming deadlines | `get_upcoming_deadlines` (days=30) | **jā** (21.12.2026): 5 konkursi, visi termiņi sakrīt; `1.png` |
| 2 | Kuras glabātās iespējas atbilst TRL 6 un ļauj pieteikties vienam pieteicējam? | 5: Machine Vision Pilot Lines 2027 (TRL 5–7), Automated Quality Inspection Retrofit (6–8), AI Adoption Grant for Manufacturers (6–8), Energy Efficiency in Manufacturing SMEs (6–9), Aurora Spring Call (previous round) (4–6, **termiņš pagājis**). Vēl 3 ierakstiem, kas ļauj vienu pieteicēju, TRL nav zināms (Researcher Mobility for Industry Partnerships, Digital Transformation Vouchers, Keystone Export Readiness Call); Claude tos nedrīkst uzskatīt par atbilstošiem. Lapā: Opportunities → TRL fits = 6, Applicants = Single applicant allowed | `search_opportunities` (trl=6, consortium_requirement=solo_allowed) | **jā** (21.12.2026): 5 iespējas, 1 ar beigušos termiņu; 3 ieraksti ar nezināmu TRL norādīti atsevišķi; `2.png` |
| 3 | Parādi detaļas par „Machine Vision Pilot Lines 2027”: finansējums, termiņš un avots. | Aurora Deep-Tech Accelerator; termiņš 30.12.2026 (pēc 9 dienām); maks. 400 000 € uz pieteicēju; intensitāte 70 %; TRL 5–7; vienam pieteicējam atļauts; statuss Selected; avots https://example.com/grantfinder-demo/aurora/machine-vision-pilot-lines | `get_opportunity_details` | **jā** (21.12.2026): 400 000 €, 70 %, 30.12.2026, avots sakrīt. Projekta kopsummu (ap 571 400 €) Claude aprēķināja pats, tās datubāzē nav; `3.png` |
| 4 | Tas pats, kas 1. rindā, pēc datu maiņas lapā: lapā „Researcher Mobility for Industry Partnerships” termiņš mainīts no 21.01.2027 uz 02.01.2027 | 6 konkursi: 1. rindas pieci + Researcher Mobility for Industry Partnerships (02.01.2027) | `get_upcoming_deadlines` (days=30) | **jā** (21.12.2026): 6 konkursi, klāt Researcher Mobility for Industry Partnerships (02.01.2027); `4.png` |
| 5 | Jautājums par kaut ko, kā datos nav: „Vai ir kāds finansējuma konkurss kosmosa tūrismam?” | Claude pasaka, ka tas nav atrasts (lapā meklēšana „space tourism” → No opportunities match) | `search_opportunities` (attēlā redzams „Used GrantFinder”) | **jā** (21.12.2026): nav atrasts; `5.png` |

## T3. Iesniegšanas lapa

| Nr. | Vienums | Saite vai faila nosaukums | Pārbaudīju |
|---|---|---|---|
| V1 | Publicētās lapas adrese | https://grantfinder.blackprint.uk | jā, 21.12.2026: dators un tālrunis |
| V2 | GitHub repozitorija saite | https://github.com/Ziloniti/grantfinder | jā, 21.12.2026: 14 commit (vajag ≥ 8) |
| V3 | MCP servera adrese | https://grantfinder.blackprint.uk/mcp; rīki: search_opportunities, get_opportunity_details, get_upcoming_deadlines, list_programmes | jā, 21.12.2026: `mcp_smoke` → OK, Claude savienotājs pievienots |
| V4 | MCP pārbaudes ekrānuzņēmumi | docs/ekranuznemumi/1.png–5.png | jā, 21.12.2026: 5 no 5 sakrīt |
| V5 | Tehniskais apraksts | docs/TEHNISKAIS_APRAKSTS.md | ir repozitorijā |
| V6 | Lietotāja pamācība | docs/LIETOTAJA_PAMACIBA.md | ir repozitorijā |
| V7 | Uzvedņu žurnāls | uzvednes.md | ir repozitorijā; 7 reālas MI kļūdas (vajag ≥ 3) |
| V8 | Prezentācija | docs/prezentacija.pptx (arī docs/prezentacija.pdf) | ir repozitorijā; 10 slaidi un rezerves slaids |
| V9 | Projekta arhīvs (ZIP) | Kalnins_Karlis_noslegums.zip | veidots no gala commit ar `git archive` |
| V10 | Šī darba lapa ar T1, T2 un T3 | docs/Darba_lapa_Kalnins_Karlis.pdf (arī .docx) | ir repozitorijā |
