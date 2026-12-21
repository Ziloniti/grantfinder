# Uzvedņu žurnāls: GrantFinder

Hronoloģisks MI rīka (Claude Code, modelis Claude Opus 5.5) lietošanas žurnāls. Noslēpumi tiek rediģēti. Tiek reģistrētas tikai reālas MI kļūdas.

**Reālo MI kļūdu skaits:** 2 (nepieciešamas ≥ 3). Abas ir nelielas, tehniskas kļūdas.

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
