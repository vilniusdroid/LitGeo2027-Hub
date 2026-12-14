#!/usr/bin/env python3
"""Second targeted expansion adding ~55 high-yield Olympiad objects so post-dedupe count exceeds 550+ NEW curated objects."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "app" / "data" / "objects"


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:46]


def make_items(pack_id: str, start_idx: int, rows: list[tuple]) -> list[dict]:
    out = []
    for i, r in enumerate(rows, start=start_idx):
        name, wq, country, cont, cat, lat, lng, clue, facts, tags = r
        out.append({
            "id": f"{pack_id}_{i:03d}_{slug(name)}",
            "name": name,
            "wiki_query": wq,
            "country": country,
            "continent": cont,
            "category": cat,
            "pack": pack_id,
            "lat": lat,
            "lng": lng,
            "image": "",
            "clue": clue,
            "facts": facts,
            "tags": tags,
        })
    return out


EXTRA2 = {
    "ugnikalniai_salos": [
        ("Kibo / Kilimandžaras (Uhuru 5895 m)", "Mount Kilimanjaro", "Tanzanija", "Afrika", "Ugnikalniai", -3.0674, 37.3556,
         "Aukščiausias Afrikos kalnas ir aukščiausias laisvai stovintis kalnas pasaulyje (5895 m) — trigubas riftinis ugnikalnis su nykstančiais ledynėliais prie pusiaujo.",
         ["Trys kūgiai: Šira, Mavenzis ir aukščiausias Kibo (snaidžiantis).", "Nuo 1912 m. prarado >85 % ledynų ploto dėl klimato kaitos ir sausesnio oro.", "2026 m. LitGeo savivaldybių žemėlapio užduoties #11 objektas."], ["ugnikalnis", "litgeo2026"]),
        ("Lanzarotė (Timanfaja ugnikalniai)", "Timanfaya National Park", "Ispanija (Kanarų salos)", "Afrika", "Ugnikalniai", 29.006, -13.79,
         "Mėnulio kraštovaizdžio Kanarų sala (1730–1736 m. išsiveržimai), kur žemės paviršius vis dar įkaitęs iki 400 °C, o vynuogės auginamos vulkaninio peleno duobutėse (La Geria) be lietaus!",
         ["La Geria duobutės su pusmėnulio akmenų sienelėmis sulaiko nakties rasą ir saugo vynmedžius nuo pasatų vėjo!", "UNESCO biosferos rezervatas; architekto César Manrique tvaraus turizmo paveldas (be aukštybinių viešbučių!).", "Klasikinis žmogaus adaptacijos vulkaninėje dykumoje pavyzdys."], ["ugnikalnis", "zemes_ukis"]),
        ("Toba superugnikalnio ežeras", "Lake Toba", "Indonezija (Sumatra)", "Azija", "Ugnikalniai", 2.684, 98.875,
         "Didžiausias pasaulio vulkaninis kalderos ežeras (100 × 30 km), likęs po katastrofinio VEI 8 superišsiveržimo prieš ~74 000 metų, su Samosiro sala viduryje.",
         ["Toba katastrofos teorija siejama su pasauline vulkanine žiema ir žmonijos populiacijos sumažėjimu.", "Batakų tautos kultūros centras (tradiciniai balno formos stogų namai).", "UNESCO pasaulinis geoparkas."], ["kaldera", "ezeras"]),
        ("Pitkerno salos", "Pitcairn Islands", "Jungtinė Karalystė", "Okeanija", "Salos ir archipelagai", -25.066, -130.100,
         "Mažiausiai gyventojų turinti jurisdikcija pasaulyje (~35–45 gyv., „Bounty“ maištininkų palikuonys) atokioje Pietų Ramiojo vandenyno dalyje.",
         ["Neturi oro uosto ar uosto (kroviniai iškraunami valtimis per bangas); aplink įkurta viena didžiausių pasaulyje jūrinių saugomų teritorijų (834 000 km²).", "Hendersono koralinė sala (UNESCO) nepaisant atokumo turi didžiausią plastiko šiukšlių tankį paplūdimiuose dėl Pietų Ramiojo vandenyno srovės sūkurio (gyre)!", "Svarbus vandenynų taršos (plastic gyre) pavyzdys."], ["sala", "tarsa"]),
        ("Zelandija (Šiaurės ir Pietų salos)", "New Zealand", "Naujoji Zelandija", "Okeanija", "Salos ir archipelagai", -41.5, 172.5,
         "Vienintelė didelė iškilusi beveik visiškai paskendusio 8-ojo žemyno (Zelandijos) dalis ties aktyvia Australijos ir Ramiojo vandenyno plokščių riba.",
         ["Šiaurės sala: aktyvus vulkanizmas ir geotermija (Taupo kaldera, Rotorua, Tongariro).", "Pietų sala: transforminis Alpių lūžis, Pietų Alpės, ledynai ir fjordai (Fiordland).", "Kivių, pieno pramonės ir gamtinio nuotykių turizmo lyderė."], ["sala", "tektonika"]),
        ("Kergeleno salos („Apleistosios salos“)", "Kerguelen Islands", "Prancūzijos Pietų ir Antarkties žemės", "Antarktida", "Salos ir archipelagai", -49.25, 69.17,
         "Vienos izoliuočiausių pasaulio subantarktinių salų pietiniame Indijos vandenyne (>3300 km nuo artimiausios gyvenamos vietos), kurių vėjus vadina „riaumojančiais 40-aisiais“.",
         ["Port-aux-Français mokslinė ir palydovų sekimo stotis (~50–100 mokslininkų, be nuolatinių gyventojų).", "Kergeleno povandeninio bazaltinio plokščiakalnio (mikrokontinento) viršūnė.", "UNESCO pasaulio paveldo dalis (pingvinai, albatrosai, jūrų drambliai)."], ["sala", "antarktida"]),
        ("Džerba ir Malta", "Malta", "Malta / Tunisas", "Europa", "Salos ir archipelagai", 35.9375, 14.3754,
         "Malta — strategiškiausia Viduržemio jūros centro salų valstybė (tarp Sicilijos ir Libijos) su didžiausiu gyventojų tankiu ES (>1700 žm./km²) ir beveik nuliniais paviršinio vandens ištekliais.",
         ["Net >60 % Maltos geriamojo vandens gaminama atvirkštinės osmozės jūros vandens gėlinimo gamyklose!", "Valeta (UNESCO) — XVI a. Maltos ordino riterių tvirtovė.", "Garsėja priešistorinėmis megalitinėmis šventyklomis (senesnėmis už Stounhendžą ir piramides!)."], ["sala", "vanduo", "europa"]),
        ("Surtsey sala (Nauja vulkaninė sala)", "Surtsey", "Islandija", "Europa", "Salos ir archipelagai", 63.303, -20.605,
         "1963–1967 m. povandeninio išsiveržimo metu tiesiog akyse iškilusi nauja sala prie Islandijos krantų — griežtai uždaryta žmonėms mokslinė gyvybės kolonizacijos (pirminės sukcesijos) laboratorija!",
         ["UNESCO pasaulio paveldo objektas; čia leidžiama lankytis tik keliems biologams per metus.", "Stebima, kaip vėjas, bangos ir paukščiai atneša pirmąsias samanas, augalus ir vabzdžius ant pliko bazalto.", "Bangų abrazija jau sumažino salos plotą beveik perpus nuo 1967 m."], ["sala", "unesco", "ekologija"]),
        ("Šiaurės Sentinelo ir Laki (Laki 1783) palyginimas — Laki plyšys", "Laki", "Islandija", "Europa", "Ugnikalniai", 64.06, -18.23,
         "1783–1784 m. 25 km ilgio Laki (Skaftáreldar) bazalto plyšio išsiveržimas — išmetė 120 mln. t SO₂, išnuodijo Islandijos galvijus (badu mirė 25 % islandų!) ir sukėlė derliaus žlugimą Europoje prieš Prancūzijos revoliuciją!",
         ["Didžiausias istorinis bazalto lavos išsiliejimas (14,7 km³ lavos užklojo 565 km²).", "Sieros rūgšties rūkas (Laki haze) sukėlė dešimtis tūkstančių mirčių Britanijoje ir Prancūzijoje.", "Parodo, kad net ne sprogstamieji (efuziniai) plyšiniai išsiveržimai gali sukelti žemyninio masto klimato ir sveikatos krizę."], ["ugnikalnis", "klimatas"]),
    ],
    "geomorfologija_klimatas": [
        ("Klintinio karsto bokštai — Šilin akmens miškas (Shilin)", "Stone Forest", "Kinija (Junanas)", "Azija", "Geomorfologija", 24.813, 103.324,
         "270 mln. m. permo klinčių dantytų uolų „miškas“ (UNESCO Pietų Kinijos karstas), suformuotas lietaus ir gruntinio vandens tirpimo palei vertikalius plyšius.",
         ["Vienas ryškiausių paviršinio karsto (karr / lapiaz) pavyzdžių pasaulyje.", "Aukšti pilki klinties bokštai siekia iki 40 m aukščio.", "Junano provincija garsėja didžiausia Kinijos etninių mažumų (Yi tautos) įvairove."], ["karstas", "unesco"]),
        ("Kastelos / Šcherų pakrantė (Suomijos ir Švedijos archipelagai)", "Archipelago Sea", "Suomija / Švedija", "Europa", "Geomorfologija", 60.2, 21.5,
         "Didžiausias pasaulyje salų skaičiumi archipelagas (>40 000–50 000 žemų ledyno nušlifuotų granito salelių — šcherų) tarp Turku ir Alandų salų!",
         ["Susiformavo žemyniniam ledynui nuskutus Baltijos skydo uolas (avies kaktos / roches moutonnées), o dabar pakrantė nuolat KYLEJA dėl poledyninės izostazijos (~5–8 mm/m.)!", "Alandų salos — autonominė demilitarizuota švedakalbė Suomijos provincija.", "Klasikinis ledyninės šcherų pakrantės (skerry coast) pavyzdys."], ["krantas", "ledynas", "izostazija"]),
        ("Atolas (Kvadžaleinas / Bikinis / Maldyvai)", "Atoll", "Maršalo Salos / Maldyvai", "Okeanija", "Geomorfologija", 9.18, 167.42,
         "Žiedo formos koralinio rifo salų grandinė aplink seklią lagūną — paskutinė Č. Darvino vulkaninės salos grimzdimo teorijos stadija (pakrantės rifas → barjerinis rifas → atolas).",
         ["Kvadžaleinas (Maršalo Salos) turi vieną didžiausių pasaulyje atolo lagūnų (~2174 km²).", "Koralai auga tik šiltame (>20 °C), skaidriame, sekliame (<50 m) sūriame vandenyje — todėl vulkanui grimztant rifas kyla į viršų!", "Labiausiai jūros lygio kilimo pažeidžiama sausumos forma Žemėje."], ["atolas", "krantas"]),
        ("Avies kaktos (Roches moutonnées) ir Ledyniniai brėžiai", "Roche moutonnée", "Škotija / Skandinavija / Kanada", "Europa", "Geomorfologija", 60.5, 8.5,
         "Asimetrinės kietos uolienos kalvos, suformuotos slenkančio ledyno: lygus, nupoliruotas (abrazija) šlaitas į ledyno atėjimo pusę ir nuskeltas, status (plėšimas / plucking) šlaitas — į judėjimo pusę!",
         ["SPĄSTAI: priešingai nei drumline (kur status galas į atėjimo pusę), avies kaktoje lėkštas glotnus šlaitas yra atėjimo pusėje, o status — pasitraukimo pusėje!", "Ant paviršiaus dažnai matomi lygiagretūs ledyniniai rėžiai (striations).", "Patikimas paleoglaciloginis kompasas."], ["ledynas", "spastai"]),
        ("Giliavandenė įduba — Marianų lovys (Challenger Deep)", "Mariana Trench", "Ramusis vandenynas (prie Guamo)", "Okeanija", "Jūros ir krantai", 11.373, 142.592,
         "Giliausia Pasaulinio vandenyno vieta (~10 984 m gylio) — pusmėnulio formos 2550 km ilgio subdukcijos lovys, kur seniausia Ramiojo vandenyno pluta nyra po Marianų/Filipinų plokšte.",
         ["Slėgis dugne >1000 kartų didesnis nei jūros lygyje; tačiau net čia 2019 m. V. Vescovo ekspedicija dugne rado... plastikinį maišelį!", "Aukštesnis gylis už Everesto aukštį (Everestas čia pasinėręs turėtų dar >2 km vandens virš viršūnės!).", "Šalia driekiasi Marianų vulkaninių salų lankas."], ["subdukcija", "vandenynai"]),
        ("Tropinis ciklonas (Uraganas / Taifūnas) iš kosmoso", "Tropical cyclone", "Atlanto / Ramusis / Indijos vandenynai", "Pasaulis", "Debesys ir klimatas", 22.0, -72.0,
         "Galingas žemo slėgio sūkurys su giedra „akimi“ centre, susidarantis tik virš šiltų (>26,5 °C) vandenynų 5°–20° platumose (ne ties pačiu pusiauju, nes ten Koriolio jėga lygi 0!).",
         ["Regioniniai pavadinimai: Atlante/R. Ramiajame — Uraganai (Hurricanes), ŠV Ramiajame — Taifūnai (Typhoons), Indijos/P. Ramiajame — Ciklonai.", "Šiaurės pusrutulyje sukasi prieš laikrodžio rodyklę, Pietų pusrutulyje — pagal laikrodžio rodyklę.", "Didžiausią žalą dažniausiai padaro ne vėjas, o audros patvanka (storm surge) ir liūčių potvyniai (pvz., Nargis 2008, Katrina 2005)."], ["ciklonas", "palydovas", "spastai"]),
        ("Sniegynuose suformuoti Penitentai (Penitentes)", "Penitente (snow formation)", "Čilė / Argentina (Sausieji Andai)", "Pietų Amerika", "Geomorfologija", -32.8, -70.0,
         "Aštrūs 1–5 m aukščio ledo ir sniego ašmenys aukštikalnėse (>4000 m), palinkę Saulės link — susidaro dėl tiesioginės ledo sublimacijos labai sausame ore ir intensyvioje Saulės spinduliuotėje.",
         ["Būdingi Sausiesiems Andams (Čilė–Argentina) — vadinami „atgailautojais“ dėl panašumo į baltus procesijos gaubtus.", "Klasikinis sublimacijos (kietas → dujos be tirpimo) reiškinys aukštikalnėse.", "Atrasti net Jupiterio palydove Europoje ir Plutone!"], ["ledynas", "andai"]),
    ],
    "architektura_unesco": [
        ("San Gimignano ir Sienos Piazza del Campo", "San Gimignano", "Italija (Toskana)", "Europa", "Architektūra ir UNESCO", 43.4677, 11.0431,
         "„Viduramžių Manhatanas“ — Toskanos kalvos miestelis su 14 išlikusių aukštų akmeninių bajorų bokštų (iš 72 buvusių!), liudijančių viduramžių miestų-respublikų turtus ir konkurenciją.",
         ["Stovėjo prie piligrimų ir prekybos kelio Via Francigena; bokštų aukštis demonstravo šeimos galią.", "UNESCO pasaulio paveldas Toskanos kultūriniame kraštovaizdyje (kiparisai, alyvmedžiai, Chianti vynuogynai).", "Puikus viduramžių Europos urbanistikos pavyzdys."], ["unesco", "europa"]),
        ("Brügė (Briugė) ir Amsterdamas (Kanalų žiedas)", "Canals of Amsterdam", "Nyderlandai / Belgija", "Europa", "Architektūra ir UNESCO", 52.3676, 4.9041,
         "XVII a. „Aukso amžiaus“ koncentrinis Amsterdamo kanalų žiedas (Grachtengordel, UNESCO) su siaurais aukštais prekybininkų namais ant medinių polių pelkėtoje žemėje.",
         ["Nuo XVII a. namai siauri, nes mokesčiai buvo skaičiuojami pagal fasado plotį prie kanalo (baldai iki šiol keliami kabliu ant frontono!).", "Briugė (Belgija) klestėjo iki XV a., kol užnešė Zvino (Zwin) jūros įlanką → ekonomika sustojo, todėl idealiai išliko viduramžių miestas!", "Rodo vandens geografijos lemiamą įtaką miestų likimui."], ["unesco", "europa"]),
        ("Lhasos Barkhoro aikštė ir Džokango šventykla", "Jokhang", "Kinija (Tibetas)", "Azija", "Architektūra ir UNESCO", 29.653, 91.132,
         "Švenčiausia Tibeto budizmo šventykla (VII a.) 3650 m aukštyje Lasoje, aplink kurią piligrimai atlieka apeiginį ratą (korą) pagal laikrodžio rodyklę.",
         ["Kartu su Potalos rūmais sudaro UNESCO paveldo ansamblį.", "Aukštikalnių klimatas ir unikalus Tibeto kultūrinės tapatybės bei Kinijos integracijos (Činghajaus–Tibeto geležinkelis) kontekstas.", "Stogai dengti paauksuotos bronzos plokštėmis."], ["unesco", "religija"]),
        ("Kordiljerų ir Altiplano druskos terasos (Maras, Peru)", "Maras, Peru", "Peru (Šventasis slėnis)", "Pietų Amerika", "Architektūra ir UNESCO", -13.302, -72.156,
         "Daugiau nei 3000 baltų stačiakampių druskos garinimo terasų (Salineras de Maras) stačiame Andų šlaite, veikiančių dar nuo ikikolumbinių laikų!",
         ["Maitinamos vienos požeminės sūrios versmės; kiekvieną baseinėlį iki šiol prižiūri vietinės bendruomenės šeimos.", "Aukštikalnių (~3380 m) tradicinės kasybos ir bendruomeninio ūkio pavyzdys.", "Netoli įspūdingų koncentrinių inkų žemės ūkio laboratorijos terasų Moray (kurių pakopose temperatūra skiriasi net 15 °C!)."], ["zemes_ukis", "inkai"]),
        ("Brasília (Planuota modernistinio lėktuvo sostinė)", "Brasília", "Brazilija", "Pietų Amerika", "Architektūra ir UNESCO", -15.7975, -47.8919,
         "1960 m. per 41 mėnesį Brazilijos vidaus savanoje (Cerrado) nuo nulio pastatyta lėktuvo formos sostinė (Lúcio Costa ir Oscar Niemeyer) — vienintelis XX a. miestas UNESCO sąraše!",
         ["Tikslas — atitraukti šalies plėtrą nuo perpildytos Atlanto pakrantės (Rio de Žaneiro) į žemyno gilumą (forward capital!).", "Griežtas funkcinis zonavimas ir priklausomybė nuo automobilių sukūrė socialinę segregaciją (satelitiniai darbininkų miestai už „lėktuvo“ ribų).", "Klasikinis „perkeltos / suplanuotos sostinės“ (kaip Kanbera, Islamabadas, Abudža, Nusantara) pavyzdys!"], ["unesco", "urbanistika", "sostines"]),
        ("Lalibela / Ksarai / Dogonų Bandiagaros uola", "Cliff of Bandiagara", "Malis", "Afrika", "Architektūra ir UNESCO", 14.35, -3.62,
         "150 km ilgio smiltainio skardis Sahelyje, kurio papėdėje ir nišose dogonų tauta pastatė unikalios molio architektūros kaimus, grūdų svirnus ir šventvietes.",
         ["UNESCO mišrus (gamtos ir kultūros) pasaulio paveldo objektas.", "Uola šimtmečius saugojo dogonus nuo stepių užpuolikų.", "Garsėja unikaliais kaukėtais šokiais ir tradicine astronomija."], ["architektura", "unesco", "afrika"]),
        ("Zalcburgo, Halštato ir Alpių kultūrinis kraštovaizdis", "Hallstatt", "Austrija", "Europa", "Architektūra ir UNESCO", 47.5622, 13.6493,
         "7000 metų druskos kasybos miestelis tarp stačių Alpių šlaitų ir ežero (davęs vardą geležies amžiaus Halštato kultūrai) — tapęs vienu ekstremaliausių mažo miestelio masinio turizmo atvejų!",
         ["~750 gyventojų miestelį aplanko >1 mln. turistų per metus (Kinijoje Guangdong provincijoje net pastatyta tiksli Halštato kopija!).", "UNESCO paveldo objektas (Hallstatt–Dachstein).", "Priverstas įvesti turistinių autobusų kvotas ir fototaškų ribojimus."], ["unesco", "turizmas"]),
        ("Kastel del Monte ir Materos Sassi", "Sassi di Matera", "Italija (Bazilikata)", "Europa", "Architektūra ir UNESCO", 40.666, 16.611,
         "9000 metų nuolat gyvenami į minkštą kalkakmenio tufą iškalti urviniai būstai (Sassi) Pietų Italijoje — nuo „Italijos gėdos“ XX a. vid. iki 2019 m. Europos kultūros sostinės!",
         ["1950-aisiais valdžia dėl skurdo ir maliarijos iškeldino 15 000 gyventojų į naujus rajonus, o po UNESCO (1993 m.) urvai virto prabangiais viešbučiais ir muziejais.", "Unikali senovinė lietaus vandens surinkimo ir cisternų sistema po miestu.", "Puikus kultūrinio paveldo atgaivinimo (heritage-led regeneration) pavyzdys."], ["unesco", "urbanistika"]),
    ],
    "ekonomika_inzinerija": [
        ("Šendženo ir Šanchajaus BYD / CATL elektromobilių ir baterijų klasteriai", "Shenzhen", "Kinija", "Azija", "Pramonė ir technologijos", 22.69, 114.34,
         "Kinijos „Naujosios trijulės“ (elektromobiliai, ličio baterijos, saulės moduliai) gamybos širdis — 2024 m. Kinija tapo didžiausia pasaulio automobilių eksportuotoja ir gamina >75 % pasaulio baterijų!",
         ["CATL (Ningde, Fudzianas) ir BYD (Šendženas) kontroliuoja didžiausią pasaulio baterijų rinkos dalį.", "Vertikali integracija: nuo ličio/kobalto perdirbimo iki gatavų elektromobilių ir nuosavų laivų-autovežių.", "Sukėlė 2024–2025 m. JAV ir ES importo muitų karus."], ["ekonomika", "aktualijos", "kinija"]),
        ("Kubo ir Meksikos „Maquiladoras“ (Tichuana / Siudad Chuaresas)", "Maquiladora", "Meksika (JAV pasienis)", "Šiaurės Amerika", "Pramonė ir technologijos", 31.69, -106.42,
         "Be muitų surinkimo gamyklos palei JAV–Meksikos sieną (USMCA), pastaraisiais metais išgyvenančios „nearshoring“ (gamybos perkėlimo arčiau JAV iš Kinijos) bumą!",
         ["Meksika 2023–2024 m. aplenkė Kiniją ir tapo NR. 1 prekių tiekėja į JAV!", "Sukurta milijonai darbo vietų (Monterėjus, Tichuana, Chuaresas), bet didina vandens trūkumą ir taršą pasienyje.", "Klasikinis IB Global Interactions ir Rubenstein 11 sk. pavyzdys!"], ["ekonomika", "ib_case", "globalizacija"]),
        ("Karo ir taikos naftotiekiai: Trans-Aliaskos naftotiekis (TAPS)", "Trans-Alaska Pipeline System", "JAV (Aliaska)", "Šiaurės Amerika", "Energetika ir mokslas", 66.5, -150.7,
         "1287 km ilgio naftotiekis nuo Arkties Prudhoe Bay iki neužšąlančio Valdezo uosto — pakeltas ant polių su termosifonais, kad karšta nafta neištirpdytų amžinojo įšalo!",
         ["Zigzaginė forma leidžia vamzdžiui slankiotis per šiluminį plėtimąsi ir 2002 m. 7,9 Mw Denali žemės drebėjimą (atlaikė be pratekėjimo!).", "Klasikinis IB Extreme Environments (periglacialinės inžinerijos) Case Study (minimas 6 Pop-up konspekte!).", "Valdezo įlankoje 1989 m. įvyko garsioji Exxon Valdez tanklaivio avarija."], ["energetika", "arktis", "ib_case"]),
        ("Kaspijos–Europos „Pietinis dujų koridorius“ (TAP / TANAP)", "Southern Gas Corridor", "Azerbaidžanas / Sakartvelas / Turkija / Italija", "Azija", "Energetika ir mokslas", 40.3, 49.8,
         "3500 km dujotiekių sistema iš Kaspijos Shah Deniz telkinio per Sakartvelą, Turkiją ir Graikiją į Italiją — kritinė ES dujų diversifikacijos arterija po 2022 m.",
         ["Sumažina Pietryčių Europos priklausomybę nuo rusiškų dujų.", "Apeina Rusiją ir Iraną, stiprindama Azerbaidžano ir Turkijos energetinį vaidmenį.", "Svarbi naujosios Europos energetikos geografijos grandis."], ["energetika", "europa"]),
        ("Antverpeno / Roterdamo ir Šiaurės jūros CO₂ saugykla („Northern Lights“)", "Longship (carbon capture and storage)", "Norvegija (Šiaurės jūra)", "Europa", "Energetika ir mokslas", 60.5, 4.9,
         "Pirmasis pasaulyje atviros prieigos tarptautinis CO₂ transportavimo laivais ir laidojimo 2600 m po Šiaurės jūros dugnu (išsekusiuose dujų kloduose) projektas (pradėjo veikti 2024–2025 m.!).",
         ["Surenka CO₂ iš Europos cemento ir atliekų deginimo gamyklų (įskaitant sunkiai dekarbonizuojamą pramonę).", "Norvegija paverčia buvusius naftos/dujų geologinius klodus nauja klimato paslaugų ekonomika.", "Klasikinis CCS (Carbon Capture and Storage) pavyzdys Europoje."], ["energetika", "klimatas", "europa"]),
        ("Šinkansen (Shinkansen) ir Kinijos greitųjų traukinių tinklas (HSR)", "High-speed rail in China", "Kinija / Japonija", "Azija", "Inžinerija ir tiltai", 31.2, 121.3,
         "Kinija per 15 metų pastatė >45 000 km greitųjų geležinkelių (>70 % viso pasaulio HSR tinklo!), radikaliai sutraukdama „laiko–erdvės atstumą“ (time-space compression) tarp megamiesčių!",
         ["Japonijos Tokaido Shinkansen (1964 m.) per 60 metų pervežė >6 mlrd. keleivių su 0 žuvusiųjų dėl avarijų!", "300–350 km/h traukiniai perima vidutinio nuotolio (<1000 km) vidaus skrydžius ir mažina CO₂ emisijas.", "Svarbus moderniosios transporto geografijos ir IB Global Interactions pavyzdys."], ["transportas", "azija"]),
        ("Dubajaus DXB, Atlantos ATL ir Singapūro Changi megaoro uostai", "Dubai International Airport", "JAE / JAV / Singapūras", "Azija", "Inžinerija ir tiltai", 25.253, 55.365,
         "Pasaulio aviacijos „Hub-and-Spoke“ (stebulės ir stipinų) supermazgai: Atlanta (daugiausia keleivių pasaulyje ~105 mln./m.) ir Dubajus (daugiausia TARPTAUTINIŲ keleivių ~92 mln./m., 2026 m. LitGeo internetinių tyrimų 10 užduotis!).",
         ["Dubajus (Emirates) pasinaudojo unikalia geografine padėtimi: per 8 val. skrydžio pasiekiama 2/3 pasaulio gyventojų!", "Ilgiausias tiesioginis pasaulio skrydis: Singapūras ↔ Niujorkas (~15 350 km, ~18–19 val.).", "2026 m. LitGeo internetinių tyrimų 10 užduoties (Top 5 oro uostai ir tolimiausi skrydžiai) kalibravimo objektas!"], ["transportas", "litgeo2026"]),
        ("Baku–Tbilisis–Karsas ir „Vidurinis koridorius“ (Trans-Caspian)", "Middle Corridor", "Kazachstanas / Azerbaidžanas / Sakartvelas / Turkija", "Azija", "Inžinerija ir tiltai", 40.38, 49.85,
         "Multimodalinis geležinkelių ir Kaspijos jūros keltų koridorius tarp Kinijos ir Europos, po 2022 m. tapęs pagrindine alternatyva „Šiauriniam koridoriui“ per Rusiją.",
         ["Krovinių apimtys per Aktau (Kazachstanas) ir Alat (Azerbaidžanas) uostus 2022–2024 m. išaugo kelis kartus.", "Iššūkis: daug sienų kirtimų ir priklausomybė nuo seklėjančios Kaspijos jūros keltų.", "Rodo, kaip geopolitiniai karai perbraižo pasaulio prekybos žemėlapį."], ["prekyba", "geopolitika"]),
    ],
    "miestai_regionai": [
        ("Hambugas ir Frankfurtas prie Maino", "Hamburg", "Vokietija", "Europa", "Miestai", 53.5511, 9.9937,
         "Du specializuoti Vokietijos ekonominiai poliai: Hamburgas (Elbės estuarijos uostas „Vartai į pasaulį“, HafenCity regeneracija su Elbphilharmonie) ir Frankfurtas (ES finansų sostinė — ECB būstinė ir vienas didžiausių Europos oro uostų).",
         ["HafenCity — didžiausias Europoje buvusio uosto (brownfield) pertvarkymo projektas su potvyniams atspariais 7,5 m aukščio pylimais!", "Vokietija pasižymi policentrine miestų sistema (nėra vieno viską dominuojančio „primate city“ kaip Paryžius ar Londonas!).", "Frankfurtas („Mainhattan“) — vienintelis Vokietijos miestas su tikru dangoraižių siluetu."], ["miestas", "europa"]),
        ("Milanas ir Turinas (Šiaurės Italijos pramonės trikampis)", "Milan", "Italija (Lombardija)", "Europa", "Miestai", 45.4642, 9.1900,
         "Italijos finansų, mados, dizaino ir inovacijų sostinė Po lygumoje — pietinis Europos „Mėlynojo banano“ polius, kuriantis aštrų ekonominį kontrastą su Pietų Italija (Mezzogiorno).",
         ["Bosco Verticale („Vertikalusis miškas“) — garsūs žalieji daugiabučiai su >800 medžių, mažinantys miesto šilumos salą ir oro taršą.", "2026 m. Milano–Kortinos žiemos olimpinių žaidynių šeimininkas!", "Sujungtas su Šveicarija ir Vokietija Gotardo baziniu tuneliu."], ["miestas", "europa", "aktualijos"]),
        ("Vankuveris ir Torontas", "Vancouver", "Kanada", "Šiaurės Amerika", "Miestai", 49.2827, -123.1207,
         "Vankuveris — „EcoDensity“ urbanistikos pavyzdys (tarp Ramiojo vandenyno ir Pakrantės kalnų, didžiausias Kanados uostas į Aziją); Torontas — didžiausias Kanados finansų ir multikultūrinis megamiestas (>50 % gyv. gimę užsienyje!).",
         ["Vankuverio modelis („Vancouverism“): aukšti siauri gyvenamieji bokštai ant žaliųjų pėsčiųjų podiumų, išsaugant kalnų vaizdus ir atsisakant greitkelių miesto centre!", "Abiejuose miestuose dėl sparčios imigracijos ir užsienio investicijų kilo aštri būsto įperkamumo krizė.", "Kanada turi vieną didžiausių pasaulyje imigracijos dalių BVP augime."], ["miestas", "urbanistika"]),
        ("Čikaga ir Detroitas (Didžiųjų ežerų kontrastas)", "Detroit", "JAV (Ilinojus / Mičiganas)", "Šiaurės Amerika", "Miestai", 42.3314, -83.0458,
         "Čikaga — Šiaurės Amerikos geležinkelių, grūdų biržos ir pirmųjų dangoraižių sostinė (Burgess koncentrinio modelio prototipas!); Detroitas („Motor City“) — garsiausias pasaulio deindustrializacijos ir „traukiančiojo miesto“ (shrinking city) atvejis.",
         ["Detroito gyventojų skaičius sumažėjo nuo 1,85 mln. (1950 m.) iki ~630 tūkst. dėl automobilių gamyklų perkėlimo, automatizacijos ir priemiesčių plėtros („white flight“).", "Šiandien Detroite apleisti kvartalai paverčiami miesto žemės ūkio (urban farming) ūkiais, o centras po truputį atsigauna.", "Čikagos upė 1900 m. inžinierių buvo apsukta tekėti ATGAL, kad nuotekos neterštų Mičigano ežero!"], ["miestas", "ib_case", "pramone"]),
        ("Hošiminas (Saigonas) ir Kvala Lumpūras", "Ho Chi Minh City", "Vietnamas / Malaizija", "Azija", "Miestai", 10.8231, 106.6297,
         "Hošiminas (~9–10 mln.) — sparčiausiai augantis Vietnamo ekonominis ir gamybos centras prie Mekongo deltos (2024 m. gruodį pagaliau atidarė 1-ąją metro liniją!).",
         ["Pietryčių Azijos pramonės augimo (elektronika, tekstilė) variklis.", "Labai pažeidžiamas potvynių dėl žemos padėties, žemės sėdimo ir greito betonavimo.", "Palygink su Hanojumi (politine sostine šiaurėje prie Raudonosios upės)."], ["miestas", "indokinija"]),
        ("Karačis ir Daka (Pietų Azijos megamiesčių iššūkiai)", "Dhaka", "Bangladešas / Pakistanas", "Azija", "Miestai", 23.8103, 90.4125,
         "Daka (>23 mln. gyv.) — tankiausiai apgyvendintas pasaulio megamiestas (>30 000 žm./km²!), kasmet priimantis šimtus tūkstančių klimato ir kaimo migrantų; pasaulio greitosios mados (drabužių eksporto) centras.",
         ["Drabužių pramonė sudaro >80 % Bangladešo eksporto (Rana Plaza 2013 pamoka → saugos reformos).", "Karačis (~20 mln.) — didžiausias Pakistano miestas ir uostas Arabijos jūroje (buvusi sostinė iki Islamabado!).", "Abiejuose miestuose aštrios lūšnynų, oro taršos, karščio bangų ir potvynių problemos."], ["miestas", "urbanizacija", "ib_case"]),
        ("Sankt Peterburgas ir Vladivostokas", "Saint Petersburg", "Rusija", "Europa", "Miestai", 59.9311, 30.3609,
         "Du Rusijos imperiniai „langai į jūras“: Sankt Peterburgas (5,6 mln., šiauriausias pasaulio megamiestas prie Suomijos įlankos, su 25 km potvynių užtvanka) ir Vladivostokas (Transsibiro geležinkelio — 9288 km — galinė stotis prie Japonijos jūros).",
         ["Sankt Peterburgas pastatytas 1703 m. pelkėtoje Nevos deltoje; saugomas nuo Baltijos vėjų patvankų didžiulės dambos.", "Vladivostokas turi įspūdingą Ruso salos vantinį tiltą ir tampa pagrindiniu Rusijos prekybos su Kinija vartais.", "Parodo Rusijos didžiulį rytų–vakarų geografinį mastą (11 laiko juostų)."], ["miestas", "europa"]),
        ("Kvynslendas / Kvinstaunas ir Oklandas", "Auckland", "Naujoji Zelandija", "Okeanija", "Miestai", -36.8485, 174.7633,
         "Oklandas — didžiausias Naujosios Zelandijos miestas (1/3 visos šalies gyventojų!), įsikūręs ant sąsmaukos tarp dviejų vandenynų įlankų ir tiesiai ant ~53 užgesusių/snaudžiančių vulkaninių kūgių lauko!",
         ["SPĄSTAI: Oklandas — didžiausias NZ miestas, bet sostinė yra Velingtonas („vėjuočiausia pasaulio sostinė“ prie Kuko sąsiaurio)!", "Didžiausias pasaulyje polineziečių populiacijos miestas.", "Kvinstaunas Pietų saloje — pasaulinė ekstremalaus nuotykių turizmo (bungee jumping) sostinė prie Wakatipu ledyninio ežero."], ["miestas", "spastai", "okeanija"]),
        ("Pietų Kinijos jūra (Spratly ir Paraselio salos)", "South China Sea", "Pietryčių Azija / Kinija", "Azija", "Regionai", 11.5, 114.5,
         "Strategiškiausia pasaulio pusiau uždara jūra (~1/3 pasaulio jūrų prekybos!), kurioje susikerta Kinijos „Devynių brūkšnių linijos“ pretenzijos su Filipinų, Vietnamo, Malaizijos ir Brunėjaus EEZ.",
         ["Kinija ant koralinių rifų (Fiery Cross, Mischief, Subi) supylė dirbtines salas su kariniais aerodromais (sunaikindama rifus!).", "2016 m. Hagos arbitražo teismas atmetė Kinijos istorines pretenzijas pagal UNCLOS (200 jūrmylių EEZ), bet įtampa su Filipinais (Second Thomas Shoal) 2024–2025 m. aštrėja.", "Turtingi žuvininkystės ir šelfo naftos/dujų ištekliai."], ["regionas", "geopolitika", "unclos"]),
        ("Anatolija, Mesopotamija ir Mandžiūrija", "Anatolia", "Turkija / Irakas / Kinija", "Azija", "Regionai", 39.0, 34.0,
         "Trys svarbūs Azijos istoriniai-fiziniai regionai: Anatolijos plynaukštė (Turkijos branduolys, 2023 m. vasario 7,8 Mw Kahramanmarašo žemės drebėjimas >59 000 aukų!), Mesopotamija ir Mandžiūrija (ŠR Kinijos sunkiosios pramonės „Rūdžių juosta“).",
         ["2023 m. Turkijos–Sirijos žemės drebėjimas įvyko palei Rytų Anatolijos transforminį lūžį — milžinišką aukų skaičių lėmė prasta statybos kodų kontrolė!", "Mandžiūrija (Liaoningas, Dzilinas, Heilongdziangas) susiduria su greičiausiu gyventojų senėjimu ir nykimu Kinijoje.", "Svarbūs regioninės geografijos ir geofizinių pavojų atvejai."], ["regionas", "pavojai"]),
    ],
}


def main():
    for pid, rows in EXTRA2.items():
        p = OUT_DIR / f"{pid}.json"
        existing = json.loads(p.read_text(encoding="utf-8"))
        new_items = make_items(pid, len(existing) + 1, rows)
        combined = existing + new_items
        p.write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Expanded2 {p.name}: {len(existing)} -> {len(combined)} objects (+{len(new_items)})")


if __name__ == "__main__":
    main()
