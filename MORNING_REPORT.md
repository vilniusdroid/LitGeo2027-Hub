# ☀️ LitGeo 2027 Hub — Ryto ataskaita (`MORNING_REPORT.md`)

**Būsena:** ✅ Visas naktinis statymas baigtas ir patikrintas be klaidų (`0` JSON klaidų, `0` trūkstamų failų, `0` JS/konsolės klaidų naršyklėje).  
**Saugumo taisyklė įvykdyta:** visi žali šaltiniai liko nepaliesti aplanke `/sources/`, į `/app/` nebuvo nukopijuotas nė vienas `.pptx` ar `.pdf` failas, o `/sources/` įtrauktas į `.gitignore`.

---

## 1. Ištraukti šaltiniai ir sugeneruoti paketai

### 🎞️ `PASAULIO VAIZDAI IR VIETOVĖS.pptx` (604,1 MB → 12,73 MB WebP)
- Ištraukta tiesiogiai iš PPTX (neduplikuota iš `objektai is zaboro skaidriu.pdf`): **242 skaidrės** (praleista titulinė skaidrė `#1` ir tuščia pabaigos skaidrė `#242`, po dublikatų pašalinimo liko **238 unikalūs įrašai** faile `app/data/objects/zaboro.json`).
- **Įvardytos skaidrės:** **180** (su lietuvišku pavadinimu, šalimi, žemynu, užuomina, faktais ir automatiškai parsiųstomis koordinatėmis).
- **Be teksto PPTX faile:** **58 skaidrės** (pažymėtos žyme `be_teksto`, visos turi suspaustas WebP nuotraukas ir greitą **✏️ Redaguoti** mygtuką programėlėje).

### 🏆 `Vaizdinė užduotis_2026.pdf` (XXXVIII LitGeo šalies finalas Tauragėje)
- Išanalizuotas visas 9 psl. 2026 m. Šalies vaizdinės užduoties sąsiuvinis (kalibravimui taip pat panaudoti `Teorinės užduotys_2026 salies.pdf`, `Aplinkos tyrimai_2026.pdf`, `Geo tyrimai internete_2026.pdf` ir 3 Savivaldybių etapo PDF).
- Sukurtas pilnas **20 užduočių** etaloninis paketas `app/data/objects/salies_vaizdine_2026.json` (**100 %** su nuotraukomis ir koordinatėmis) + ištraukta **13** referencinių WebP paveikslėlių iš 2026 m. šalies PDF į `app/images/salies2026/`.

### 🌍 Visi 10 modulinių objektų paketų (`app/data/objects/manifest.json`)

| Paketas (`id`) | Pavadinimas | Objektai | Tikros WebP nuotr. | Placeholder | Koordinatės (`lat/lng`) |
|---|---|---:|---:|---:|---:|
| `salies_vaizdine_2026` | 🏆 2026 m. Šalies vaizdinė užduotis | **20** | 20 (100 %) | 0 | 20 (100 %) |
| `zaboro` | 🎞️ Zaboro skaidrės (PPTX) | **238** | 238 (100 %) | 0 | 132 (55,5 %)* |
| `gamtos_stebuklai` | 🌊 Gamtos stebuklai, upės ir kalnai | **112** | 112 (100 %) | 0 | 112 (100 %) |
| `ugnikalniai_salos` | 🌋 Ugnikalniai ir salos / archipelagai | **83** | 83 (100 %) | 0 | 83 (100 %) |
| `geomorfologija_klimatas` | 🪨 Geomorfologija, debesys, dirvožemiai, palydovai | **71** | 70 (98,6 %) | 1 | 71 (100 %) |
| `architektura_unesco` | 🏛️ Architektūra, UNESCO ir šventvietės | **82** | 81 (98,8 %) | 1 | 82 (100 %) |
| `ekonomika_inzinerija` | 🏗️ Ekonomika, energetika ir inžinerija | **67** | 66 (98,5 %) | 1 | 67 (100 %) |
| `miestai_regionai` | 🏙️ Miestai ir geografiniai regionai | **61** | 61 (100 %) | 0 | 61 (100 %) |
| `aktualijos_2025_2026` | 📰 2024–2026 m. aktualijos ir židiniai | **48** | 48 (100 %) | 0 | 48 (100 %) |
| `lietuva_pilna` | 🇱🇹 Lietuvos gamtos, paveldo ir ūkio objektai | **56** | 55 (98,2 %) | 1 | 56 (100 %) |
| **IŠ VISO (10 paketų)** | **580 NAUJŲ + 238 Zaboro + 20 Šalies 2026** | **838** | **834 (99,5 %)** | **4** | **732 (87,4 % visų / 93,8 % įvardytų)** |

*\*Pastaba dėl Zaboro koordinačių: 58 skaidrės neturi teksto, o dar ~48 yra abstrakčios teorijos skaidrės (pvz., „Okliuzijos frontas“, „Water footprint“, „Burgess modelis“, „Fototarša“), kurios neturi vieno geografinio taško. Visi 580 naujų paketų objektų ir visi 20 Šalies 2026 objektų turi **100 % tikslias koordinates**.*

**4 objektai su tvarkingu SVG `placeholder.svg` (nebuvo pagrindinės nuotraukos per MediaWiki API):**
1. `architektura_unesco`: *Hegra (Al-Ula / Mada'in Salih)*
2. `ekonomika_inzinerija`: *Deltos darbai (Maeslantkering, Nyderlandai)*
3. `geomorfologija_klimatas`: *Palvažemis (Luvisol) ir Vertisolis*
4. `lietuva_pilna`: *Šeškinės ir Kulionių ozai*

**Svarbūs faktiniai pataisymai ir išvalymai:**
- ✅ **Kunluno kalnai:** pakeista klaidinga „Aksai Činas“ viršūnė į **Liushi Shan (7167 m)** tiek objektų bazėje, tiek TOPO kalnų rinkinyje, tiek 6 Pop-up konspekte.
- ✅ **Lietuvos objektai (`lietuva_pilna.json`):** išvalyti visi pramoginiai parkai (*Triušiukų slėnis, Druskininkų vandens parkas, Energetinių labirintų parkas, Marijampolės poezijos parkas*) — palikti ir papildyti tik olimpiadiniai gamtos, geologijos, UNESCO, rekordų (Aukštojas 293,84 m, Kruopynė 293,57 m, Drūkšiai, Tauragnas, Asveja, Barstyčių akmuo) ir energetikos (Kruonis, SGD „Independence“, 2025-02-09 BRELL) objektai.
- ✅ **Sostinės (`app/data/capitals.json`):** sudėtos visos **203** pasaulio sostinės ir teritorijos (6 žemynai + **28** spąstų ir 2026 m. pokyčių kortelės: *Pusiaujo Gvinėja → Ciudad de la Paz*, *Egiptas → The New Capital*, *Burundis → Gitega*, *Tanzanija → Dodoma*, *Kazachstanas → Astana*, *Mianmaras → Nepjido*, daugiacentrės valstybės).

---

## 2. Sukurti 5 skirtukai ir patikros rezultatai

1. **📅 1. Planas ir teorija (`data/plan.json`):** perkelti visi **16** pilnų 5 dalių *pop-up* konspektų iš v5 HTML (su visais knygų puslapiais, IB *Case Studies* ir spąstais), kalendorius atnaujintas į **2026 gruod. 14 d. – 2027 geg.** (įskaitant 3 d. startą gruod. 14–16, 18 d. Ispanijos kišeninį režimą gruod. 17 – saus. 3, 6 savaičių bazę, I etapo šturmą ir II etapo oficialius svorius ×1,63 / ×1,26 / ×0,66 / ×0,47).
2. **🌍 2. Objektai, SRS ir Žemėlapis (`data/objects/*.json` + `world_countries.geojson`):**
   - Tikras **SM-2** kartojimo algoritmas (`localStorage` raktas `litgeo_2027_hub_v1`, 4 mygtukai, reguliuojamas dienos naujų kortelių limitas).
   - 4 režimai: **Multimedija** (su 30 s laikmačiu ir „Mano kabliuku“), **Užuominos** (20 tšk. formatas), **Tuščias pasaulio žemėlapis** (177 šalių poligonai, 168,8 KB GeoJSON, 100 % offline, priartinimas/slinkimas, tikslus atstumas km per Haversine formulę), **Enciklopedija** (paieška + ⭐ prioritetas į SRS + ✏️ redagavimas).
3. **🗺️ 3. Sostinės ir TOPO (`data/capitals.json`, `data/topo.json`):** 25 rinkiniai (kortelės + testas su 20/30/45/60 s laikmačiu ir ≥ 90 % rekordu).
4. **📝 4. Egzaminai ir Schemos (`data/exams.json`):** **10** anotuotų schemų dirbtuvė su atsitiktinės schemos 10 min. laikmačiu, 4 realūs 2026 m. Savivaldybių ir Šalies (Tauragės) kontroliniai sąrašai bei paruoštas **Vasario 2027 m. seminaro (30 tšk.)** klausimų modulis.
5. **📚 5. Žinynas ir Lietuva (`data/reference.json`):** globali paieška be diakritikų po visus 16 konspektų, 838 objektus, 203 sostines ir TOPO rinkinius + Lietuvos geologijos, rekordų ir Knygų matricos lentelės.

### 📊 `/app` aplanko dydis ir techninė patikra
- **Viso `/app` dydis:** **56,05 MB** (iš jų `images/objects/`: 41,53 MB, `images/zaboro/`: 12,73 MB, `images/salies2026/`: 0,64 MB, `data/`: 1,04 MB, `world_countries.geojson`: 168,8 KB).
- **JSON validacija:** 18/18 JSON ir GeoJSON failų validūs (`0` klaidų).
- **Naršyklės „smoke“ testas (`http://127.0.0.1:8765`):** patikrinti visi 5 skirtukai, pop-up modalas, SRS nuotraukos, tuščias pasaulio žemėlapis su taško dėjimu ir atstumo skaičiavimu, bei globali paieška (`"Liushi"` → 3 rezultatai) — **0 JS klaidų, 0 tinklo 4xx/5xx klaidų**.

---

## 3. Kaip peržiūrėti lokaliai (Windows)

PowerShell lange projekto šakniniame aplanke (`c:\Users\pavel\Desktop\LitGeo2027-Hub`) paleisk:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m http.server 8080 --directory app
```

Tada atsidaryk naršyklėje: **http://localhost:8080**  
*(Prieš skrydį į Ispaniją paspausk viršutinėje juostoje mygtuką **✈️ Offline talpykla** — visi duomenys, žemėlapis ir nuotraukos bus išsaugoti telefone / iPad'e darbui be interneto!)*

---

## 4. Kaip publikuoti `/app` per 1 žingsnį (kad veiktų Galaxy S26, iPad ir Windows)

### A variantas — GitHub Pages (nemokama, rekomenduojama)
1. Sukurk **privatų arba viešą** GitHub repozitoriją ir įkelk šį projektą (`.gitignore` jau automatiškai blokuoja `/sources/`, todėl 604 MB PPTX NIEKADA nebus įkeltas!).
2. GitHub repozitorijoje → **Settings → Pages → Build and deployment** → pasirink GitHub Actions (arba įkelk `/app` turinį į `gh-pages` šaką) — visi keliai programėlėje yra santykiniai (`./`), todėl veikia iš karto bet kuriame subkelyje (`https://<tavo-vardas>.github.io/LitGeo2027-Hub/`).
3. Samsung Galaxy S26 (Chrome) → **Pridėti prie pradžios ekrano**; iPad (Safari) → **Share → Add to Home Screen**.

### B variantas — Firebase Hosting (1 komanda)
Jei turi `firebase-tools`:
```powershell
firebase init hosting   # public directory: app, SPA rewrite: No
firebase deploy --only hosting
```

---

## 5. Kaip vėliau pridėti neribotą kiekį naujų objektų paketų (be dublikatų)

Kai tik norėsi pridėti dar 100–200 naujų objektų (pvz., 2027 m. oficialios temos objektus), tiesiog parašyk man vieną sakinį arba paleisk šią **1 komandą**:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" scripts\add_pack.py kelias\iki\naujas_paketas.json --title "2027 m. Oficialios temos objektai"
```

Skriptas automatiškai:
1. Pridės naują paketą į `app/data/objects/`,
2. Pašalins visus dublikatus palygindamas su Zaboro ir visais esamais 10 paketų,
3. Atnaujins `app/data/objects/manifest.json` (programėlė naują paketą parodys automatiškai!),
4. Parsiųs suspaustas WebP nuotraukas (iki 800 px) ir `lat`/`lng` koordinates iš Wikimedia API.
