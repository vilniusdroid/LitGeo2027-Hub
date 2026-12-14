#!/usr/bin/env python3
"""
1. Enrich extracted Zaboro PPTX slides (_zaboro_raw_slides.json) -> /app/data/objects/zaboro.json
2. Extract 2026 National Final Visual Round benchmark -> /app/data/objects/salies_vaizdine_2026.json
   and export cover/reference images into /app/images/salies2026/*.webp
"""
import io
import json
import re
from pathlib import Path
import fitz
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
RAW_ZABORO = ROOT / "scripts" / "_zaboro_raw_slides.json"
OUT_ZABORO = ROOT / "app" / "data" / "objects" / "zaboro.json"
OUT_SALIES = ROOT / "app" / "data" / "objects" / "salies_vaizdine_2026.json"
SALIES_IMG_DIR = ROOT / "app" / "images" / "salies2026"

# Explicit high-precision lookup for Zaboro slides (wiki_query, country, continent, category)
ZABORO_HINTS = {
    2: ("Lake Nicaragua", "Nikaragva", "Šiaurės Amerika", "Ežerai ir upės"),
    3: ("Tikal", "Gvatemala", "Šiaurės Amerika", "Architektūra ir UNESCO"),
    4: ("Cenote", "Meksika", "Šiaurės Amerika", "Geomorfologija"),
    5: ("Chicxulub crater", "Meksika", "Šiaurės Amerika", "Geomorfologija"),
    6: ("Chichen Itza", "Meksika", "Šiaurės Amerika", "Architektūra ir UNESCO"),
    7: ("Great Blue Hole", "Belizas", "Šiaurės Amerika", "Gamtos stebuklai"),
    8: ("Occluded front", "Pasaulis", "Pasaulis", "Klimatas ir atmosfera"),
    10: ("Baltic Sea", "Baltijos regionas", "Europa", "Jūros ir krantai"),
    11: ("Leopard gecko", "Pietvakarių Azija", "Azija", "Biomai ir gamta"),
    12: ("Darién Gap", "Panama / Kolumbija", "Pietų Amerika", "Regionai ir ribos"),
    13: ("Cape Agulhas", "Afrika", "Afrika", "Regionai ir ribos"),
    14: ("East African Rift", "Rytų Afrika", "Afrika", "Geomorfologija"),
    15: ("Sahara", "Šiaurės Afrika", "Afrika", "Dykumos"),
    16: ("Sahel", "Vakarų ir Vidurio Afrika", "Afrika", "Regionai ir ribos"),
    17: ("Congo Basin", "Kongo DR", "Afrika", "Biomai ir gamta"),
    18: ("Kalahari Desert", "Botsvana / Namibija", "Afrika", "Dykumos"),
    19: ("Namib", "Namibija", "Afrika", "Dykumos"),
    20: ("Victoria Falls", "Zambija / Zimbabvė", "Afrika", "Gamtos stebuklai"),
    21: ("Kilimanjaro", "Tanzanija", "Afrika", "Kalnai ir ugnikalniai"),
    22: ("Serengeti", "Tanzanija", "Afrika", "Biomai ir gamta"),
    23: ("Maasai people", "Kenija / Tanzanija", "Afrika", "Kultūra ir tautos"),
    24: ("African Pygmies", "Kongo baseinas", "Afrika", "Kultūra ir tautos"),
    25: ("Bantu peoples", "Subsacharos Afrika", "Afrika", "Kultūra ir tautos"),
    26: ("Tutsi", "Ruanda / Burundis", "Afrika", "Kultūra ir tautos"),
    27: ("Mount Kailash", "Kinija (Tibetas)", "Azija", "Kalnai ir ugnikalniai"),
    28: ("Hassan II Mosque", "Marokas", "Afrika", "Architektūra ir UNESCO"),
    29: ("Agadir", "Marokas / Tunisas", "Afrika", "Miestai ir turizmas"),
    30: ("Hurghada", "Egiptas / Tunisas", "Afrika", "Miestai ir turizmas"),
    31: ("Basilica of Our Lady of Peace", "Dramblio Kaulo Krantas", "Afrika", "Architektūra ir UNESCO"),
    32: ("Timbuktu", "Malis", "Afrika", "Architektūra ir UNESCO"),
    33: ("Gate of No Return", "Beninas", "Afrika", "Architektūra ir UNESCO"),
    34: ("Cape Coast Castle", "Gana", "Afrika", "Architektūra ir UNESCO"),
    35: ("Stone Town", "Tanzanija (Zanzibaras)", "Afrika", "Architektūra ir UNESCO"),
    36: ("Lalibela", "Etiopija", "Afrika", "Architektūra ir UNESCO"),
    37: ("Lake Assal", "Džibutis", "Afrika", "Ežerai ir upės"),
    38: ("Apartheid", "Pietų Afrikos Respublika", "Afrika", "Visuomeninė geografija"),
    39: ("Great Zimbabwe", "Zimbabvė", "Afrika", "Architektūra ir UNESCO"),
    40: ("Tsodilo", "Botsvana", "Afrika", "Architektūra ir UNESCO"),
    41: ("Tsingy de Bemaraha Strict Nature Reserve", "Madagaskaras", "Afrika", "Gamtos stebuklai"),
    42: ("Vallée de Mai", "Seišeliai", "Afrika", "Gamtos stebuklai"),
    43: ("Boa constrictor", "Pietų Amerika", "Pietų Amerika", "Biomai ir gamta"),
    44: ("Strait of Hormuz", "Iranas / Omanas", "Azija", "Jūros ir krantai"),
    45: ("Braided river", "Pasaulis", "Pasaulis", "Geomorfologija"),
    46: ("Thor's Well", "JAV (Oregonas)", "Šiaurės Amerika", "Gamtos stebuklai"),
    47: ("Naruto whirlpools", "Japonija", "Azija", "Jūros ir krantai"),
    48: ("Isle of Skye", "Jungtinė Karalystė (Škotija)", "Europa", "Gamtos stebuklai"),
    49: ("Blood Falls", "Antarktida", "Antarktida", "Gamtos stebuklai"),
    50: ("Ijen", "Indonezija (Java)", "Azija", "Kalnai ir ugnikalniai"),
    51: ("Paro Taktsang", "Butanas", "Azija", "Architektūra ir UNESCO"),
    52: ("Petra", "Jordanija", "Azija", "Architektūra ir UNESCO"),
    53: ("Hambach surface mine", "Vokietija", "Europa", "Ekonomika ir inžinerija"),
    54: ("Sukinda", "Indija (Odiša)", "Azija", "Ekonomika ir inžinerija"),
    55: ("The World (archipelago)", "JAE (Dubajus)", "Azija", "Ekonomika ir inžinerija"),
    57: ("Samarkand", "Uzbekistanas", "Azija", "Architektūra ir UNESCO"),
    58: ("Persepolis", "Iranas", "Azija", "Architektūra ir UNESCO"),
    59: ("Minaret of Jam", "Afganistanas", "Azija", "Architektūra ir UNESCO"),
    60: ("Moynaq", "Uzbekistanas", "Azija", "Aplinkos problemos"),
    61: ("Neutrality Monument", "Turkmėnistanas", "Azija", "Architektūra ir UNESCO"),
    62: ("Mausoleum of Khoja Ahmed Yasawi", "Kazachstanas", "Azija", "Architektūra ir UNESCO"),
    63: ("Tamgaly", "Kazachstanas", "Azija", "Architektūra ir UNESCO"),
    64: ("Issyk-Kul", "Kirgizija", "Azija", "Ežerai ir upės"),
    65: ("Astana", "Kazachstanas", "Azija", "Miestai ir turizmas"),
    66: ("Ashgabat", "Turkmėnistanas", "Azija", "Miestai ir turizmas"),
    67: ("Tashkent", "Uzbekistanas", "Azija", "Miestai ir turizmas"),
    68: ("Bishkek", "Kirgizija", "Azija", "Miestai ir turizmas"),
    69: ("Dushanbe", "Tadžikistanas", "Azija", "Miestai ir turizmas"),
    70: ("Water footprint", "Pasaulis", "Pasaulis", "Visuomeninė geografija"),
    71: ("Multiple nuclei model", "Pasaulis", "Pasaulis", "Miestai ir turizmas"),
    72: ("Concentric zone model", "Pasaulis", "Pasaulis", "Miestai ir turizmas"),
    73: ("Sector model", "Pasaulis", "Pasaulis", "Miestai ir turizmas"),
    75: ("Lumbini", "Nepalas", "Azija", "Architektūra ir UNESCO"),
    76: ("Sundarbans", "Bangladešas / Indija", "Azija", "Biomai ir gamta"),
    77: ("Agra Fort", "Indija", "Azija", "Architektūra ir UNESCO"),
    78: ("Taj Mahal", "Indija", "Azija", "Architektūra ir UNESCO"),
    79: ("Sigiriya", "Šri Lanka", "Azija", "Architektūra ir UNESCO"),
    80: ("Maldives", "Maldyvai", "Azija", "Salos ir archipelagai"),
    81: ("Ajanta Caves", "Indija", "Azija", "Architektūra ir UNESCO"),
    82: ("Jammu and Kashmir", "Indija / Pakistanas / Kinija", "Azija", "Regionai ir ribos"),
    83: ("Lahar", "Pasaulis", "Pasaulis", "Kalnai ir ugnikalniai"),
    84: ("Nevado del Ruiz", "Kolumbija", "Pietų Amerika", "Kalnai ir ugnikalniai"),
    85: ("Kata Tjuta", "Australija", "Okeanija", "Gamtos stebuklai"),
    117: ("Firebreak", "Pasaulis", "Pasaulis", "Aplinkos problemos"),
    118: ("Windbreak", "Pasaulis", "Pasaulis", "Aplinkos problemos"),
    122: ("Post-glacial rebound", "Skandinavija / Kanada", "Europa", "Geomorfologija"),
    124: ("Gustnado", "Pasaulis", "Pasaulis", "Klimatas ir atmosfera"),
    126: ("Hail", "Pasaulis", "Pasaulis", "Klimatas ir atmosfera"),
    127: ("Malaria", "Atogrąžų regionai", "Afrika", "Visuomeninė geografija"),
    129: ("ASEAN", "Pietryčių Azija", "Azija", "Visuomeninė geografija"),
    133: ("Light pollution", "Pasaulis", "Pasaulis", "Aplinkos problemos"),
    134: ("Urban heat island", "Pasaulis", "Pasaulis", "Miestai ir turizmas"),
    138: ("Haboob", "Sachara / JAV", "Afrika", "Klimatas ir atmosfera"),
    141: ("Belize Barrier Reef", "Belizas", "Šiaurės Amerika", "Gamtos stebuklai"),
    142: ("Nemunas", "Lietuva", "Europa", "Lietuva"),
    144: ("Minija", "Lietuva", "Europa", "Lietuva"),
    145: ("Nevėžis", "Lietuva", "Europa", "Lietuva"),
    146: ("Merkys", "Lietuva", "Europa", "Lietuva"),
    147: ("Point Nemo", "Ramusis vandenynas", "Okeanija", "Jūros ir krantai"),
    149: ("Kumtag Desert", "Kinija", "Azija", "Dykumos"),
    153: ("Mount Ararat", "Turkija", "Azija", "Kalnai ir ugnikalniai"),
    154: ("Pamukkale", "Turkija", "Azija", "Gamtos stebuklai"),
    158: ("Cupressus", "Viduržemio regionas", "Europa", "Biomai ir gamta"),
    159: ("Eucalyptus", "Australija", "Okeanija", "Biomai ir gamta"),
    161: ("Gallery forest", "Savana / Tropikai", "Afrika", "Biomai ir gamta"),
    163: ("Cape Town", "Pietų Afrikos Respublika", "Afrika", "Miestai ir turizmas"),
    164: ("Cape Town", "Pietų Afrikos Respublika", "Afrika", "Miestai ir turizmas"),
    165: ("Novokuznetsk", "Rusija (Kuzbasas)", "Azija", "Ekonomika ir inžinerija"),
    166: ("Rust Belt", "JAV", "Šiaurės Amerika", "Regionai ir ribos"),
    168: ("Terracotta Army", "Kinija (Sianas)", "Azija", "Architektūra ir UNESCO"),
    171: ("Great Wall of China", "Kinija", "Azija", "Architektūra ir UNESCO"),
    172: ("Potala Palace", "Kinija (Tibetas)", "Azija", "Architektūra ir UNESCO"),
    173: ("Huangshan", "Kinija", "Azija", "Gamtos stebuklai"),
    174: ("Leshan Giant Buddha", "Kinija", "Azija", "Architektūra ir UNESCO"),
    175: ("Qufu", "Kinija", "Azija", "Architektūra ir UNESCO"),
    176: ("Itsukushima Shrine", "Japonija", "Azija", "Architektūra ir UNESCO"),
    177: ("Himeji Castle", "Japonija", "Azija", "Architektūra ir UNESCO"),
    178: ("Kuril Islands", "Rusija / Japonija", "Azija", "Salos ir archipelagai"),
    180: ("Hiroshima Peace Memorial", "Japonija", "Azija", "Architektūra ir UNESCO"),
    181: ("River incision", "Pasaulis", "Pasaulis", "Geomorfologija"),
    183: ("Tokyo", "Japonija", "Azija", "Miestai ir turizmas"),
    187: ("Wadi al Hitan", "Egiptas", "Afrika", "Gamtos stebuklai"),
    188: ("Komodo National Park", "Indonezija", "Azija", "Gamtos stebuklai"),
    189: ("Angkor Wat", "Kambodža", "Azija", "Architektūra ir UNESCO"),
    190: ("Lost City Hydrothermal Field", "Atlanto vandenynas", "Pasaulis", "Jūros ir krantai"),
    191: ("Palau", "Palau", "Okeanija", "Salos ir archipelagai"),
    192: ("Borobudur", "Indonezija (Java)", "Azija", "Architektūra ir UNESCO"),
    193: ("Hạ Long Bay", "Vietnamas", "Azija", "Gamtos stebuklai"),
    195: ("Saint Kitts and Nevis", "Sent Kitsas ir Nevis", "Šiaurės Amerika", "Salos ir archipelagai"),
    197: ("Burj Khalifa", "JAE (Dubajus)", "Azija", "Miestai ir turizmas"),
    198: ("Tyre, Lebanon", "Libanas", "Azija", "Architektūra ir UNESCO"),
    199: ("Cappadocia", "Turkija", "Azija", "Gamtos stebuklai"),
    200: ("Nazca Lines", "Peru", "Pietų Amerika", "Architektūra ir UNESCO"),
    201: ("Copacabana, Rio de Janeiro", "Brazilija", "Pietų Amerika", "Miestai ir turizmas"),
    202: ("Easter Island", "Čilė", "Okeanija", "Salos ir archipelagai"),
    203: ("Chuquicamata", "Čilė", "Pietų Amerika", "Ekonomika ir inžinerija"),
    204: ("Potosí", "Bolivija", "Pietų Amerika", "Ekonomika ir inžinerija"),
    205: ("Nahanni National Park Reserve", "Kanada", "Šiaurės Amerika", "Gamtos stebuklai"),
    206: ("Banff National Park", "Kanada", "Šiaurės Amerika", "Gamtos stebuklai"),
    207: ("Gros Morne National Park", "Kanada", "Šiaurės Amerika", "Gamtos stebuklai"),
    209: ("Kenai Fjords National Park", "JAV (Aliaska)", "Šiaurės Amerika", "Gamtos stebuklai"),
    210: ("Sequoia National Park", "JAV (Kalifornija)", "Šiaurės Amerika", "Gamtos stebuklai"),
    212: ("El Vizcaíno Biosphere Reserve", "Meksika", "Šiaurės Amerika", "Gamtos stebuklai"),
    213: ("Copper Canyon", "Meksika", "Šiaurės Amerika", "Gamtos stebuklai"),
    214: ("Teotihuacan", "Meksika", "Šiaurės Amerika", "Architektūra ir UNESCO"),
    216: ("Tenochtitlan", "Meksika", "Šiaurės Amerika", "Architektūra ir UNESCO"),
    217: ("Cancún", "Meksika", "Šiaurės Amerika", "Miestai ir turizmas"),
    218: ("Curaçao", "Kiurasao (Nyderlandai)", "Šiaurės Amerika", "Salos ir archipelagai"),
    220: ("Bikini Atoll", "Maršalo Salos", "Okeanija", "Salos ir archipelagai"),
    221: ("Kakadu National Park", "Australija", "Okeanija", "Gamtos stebuklai"),
    222: ("Wave Rock", "Australija", "Okeanija", "Gamtos stebuklai"),
    223: ("New Caledonia Barrier Reef", "Naujoji Kaledonija", "Okeanija", "Gamtos stebuklai"),
    224: ("Tongariro National Park", "Naujoji Zelandija", "Okeanija", "Gamtos stebuklai"),
    226: ("Sognefjord", "Norvegija", "Europa", "Gamtos stebuklai"),
    227: ("Borgund Stave Church", "Norvegija", "Europa", "Architektūra ir UNESCO"),
    228: ("Neuschwanstein Castle", "Vokietija", "Europa", "Architektūra ir UNESCO"),
    229: ("Capri", "Italija", "Europa", "Salos ir archipelagai"),
    230: ("Santorini", "Graikija", "Europa", "Salos ir archipelagai"),
    231: ("Cabo da Roca", "Portugalija", "Europa", "Jūros ir krantai"),
    232: ("Mir Castle Complex", "Baltarusija", "Europa", "Architektūra ir UNESCO"),
    233: ("Białowieża Forest", "Lenkija / Baltarusija", "Europa", "Gamtos stebuklai"),
    234: ("Kizhi Pogost", "Rusija (Karelija)", "Europa", "Architektūra ir UNESCO"),
    235: ("Kalmykia", "Rusija (Kalmukija)", "Europa", "Regionai ir ribos"),
    236: ("Udachnaya pipe", "Rusija (Jakutija)", "Azija", "Ekonomika ir inžinerija"),
    237: ("Mir mine", "Rusija (Jakutija)", "Azija", "Ekonomika ir inžinerija"),
    238: ("Guilin", "Kinija", "Azija", "Gamtos stebuklai"),
    239: ("Phong Nha – Kẻ Bàng National Park", "Vietnamas", "Azija", "Gamtos stebuklai"),
    240: ("Purnululu National Park", "Australija", "Okeanija", "Gamtos stebuklai"),
    241: ("Belém Tower", "Portugalija (Lisabona)", "Europa", "Architektūra ir UNESCO"),
}


def clean_title(raw_first: str) -> tuple[str, str]:
    """Split 'Nikaragvos ežeras(Lake Nicaragua)' -> ('Nikaragvos ežeras', 'Lake Nicaragua')."""
    t = raw_first.strip()
    m = re.match(r"^([^\(]+?)\s*\(([^\)]+)\)\s*$", t)
    if m:
        lt = m.group(1).strip()
        en = m.group(2).strip().split(" or ")[0].strip()
        return lt, en
    # Handle merged CamelCase like 'Toro šulinysThor's Well'
    m2 = re.match(r"^([A-ZĄČĘĖĮŠŲŪŽa-ząčęėįšųūž\s‘’'„“-]+?[a-ząčęėįšųūž])([A-Z][A-Za-z\s'-]{3,})$", t)
    if m2 and len(m2.group(1).strip()) >= 4:
        return m2.group(1).strip(), m2.group(2).strip()
    return t, ""


def make_short_facts(texts: list[str], notes: list[str], title: str) -> list[str]:
    facts = []
    combined = texts[1:] + notes
    for item in combined:
        if item.startswith("http"):
            continue
        # Split long paragraphs into crisp sentences
        sents = re.split(r"(?<=[.!?])\s+", item)
        for s in sents:
            s = s.strip()
            if len(s) < 12 or s.lower() == title.lower():
                continue
            if len(s) > 210:
                s = s[:207].rstrip() + "..."
            facts.append(s)
            if len(facts) >= 4:
                return facts
    return facts


def build_zaboro():
    raw = json.loads(RAW_ZABORO.read_text(encoding="utf-8"))
    slides = raw["slides"]
    objects = []
    unnamed_count = 0

    for s in slides:
        num = s["slide_num"]
        texts = s.get("texts") or []
        notes = s.get("notes") or []
        img = s.get("image") or ""

        # Skip title slide #1 and blank end slide #242
        if num == 1 or (not img and not texts and not notes):
            continue

        if not texts and not notes:
            unnamed_count += 1
            objects.append({
                "id": f"zaboro_{num:03d}",
                "name": f"Zaboro skaidrė #{num} (be teksto)",
                "wiki_query": "",
                "country": "Nenurodyta",
                "continent": "Pasaulis",
                "category": "Neatpažinta skaidrė",
                "pack": "zaboro",
                "lat": None,
                "lng": None,
                "image": img,
                "clue": f"Zaboro skaidrė #{num} be teksto PPTX faile — atpažink iš nuotraukos ir spausk „Redaguoti“, kad įrašytum pavadinimą bei kabliuką.",
                "facts": ["Šioje PPTX skaidrėje nebuvo teksto dėžutės — naudok greitąjį redagavimą programėlėje."],
                "tags": ["zaboro", "be_teksto", f"skaidre_{num}"],
                "slide_num": num,
            })
            continue

        lt_title, guessed_en = clean_title(texts[0])
        if len(lt_title) > 75:
            lt_title = lt_title[:72].rstrip() + "..."

        hint = ZABORO_HINTS.get(num)
        if hint:
            wq, country, continent, category = hint
        else:
            wq = guessed_en or (lt_title if lt_title.isascii() else "")
            country, continent, category = "Pasaulis", "Pasaulis", "Zaboro skaidrės"

        facts = make_short_facts(texts, notes, lt_title)
        if not facts:
            facts = [f"Ištraukta iš Zaboro prezentacijos (skaidrė #{num})."]

        # Build concise 1-sentence Lithuanian Olympiad clue without giving away the exact title
        first_fact = facts[0]
        clue = f"{category} ({country}): {first_fact}"
        if lt_title.lower() in clue.lower() and len(lt_title) > 4:
            clue = re.sub(re.escape(lt_title), "Šis objektas", clue, flags=re.IGNORECASE)
        if len(clue) > 195:
            clue = clue[:192].rstrip() + "..."

        objects.append({
            "id": f"zaboro_{num:03d}",
            "name": lt_title,
            "wiki_query": wq,
            "country": country,
            "continent": continent,
            "category": category,
            "pack": "zaboro",
            "lat": None,
            "lng": None,
            "image": img,
            "clue": clue,
            "facts": facts[:4],
            "tags": ["zaboro", f"skaidre_{num}"],
            "slide_num": num,
        })

    OUT_ZABORO.parent.mkdir(parents=True, exist_ok=True)
    OUT_ZABORO.write_text(json.dumps(objects, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_ZABORO}: {len(objects)} slides ({len(objects)-unnamed_count} named, {unnamed_count} unnamed)")


def save_webp(img_bytes: bytes, dest: Path, max_w: int = 800, quality: int = 75) -> bool:
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            w, h = im.size
            if w > max_w:
                im = im.resize((max_w, max(1, int(h * (max_w / w)))), Image.Resampling.LANCZOS)
            dest.parent.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=quality, method=4)
            return True
    except Exception:
        return False


def build_salies_2026():
    """
    Extract cover & reference images from 2026 National Final PDFs into /app/images/salies2026/
    and build calibrated benchmark pack /app/data/objects/salies_vaizdine_2026.json (all 20 tasks).
    """
    SALIES_IMG_DIR.mkdir(parents=True, exist_ok=True)
    extracted_imgs = 0

    # Extract embedded photos from Vaizdinė užduotis_2026.pdf and Geo tyrimai internete_2026.pdf
    for pdf_name, prefix in [
        ("Vaizdinė užduotis_2026.pdf", "vaizdine_cover"),
        ("Geo tyrimai internete_2026.pdf", "geo_net"),
    ]:
        matches = list((SOURCES / "2026_salies").glob(f"*{pdf_name[:12]}*.pdf"))
        if not matches:
            continue
        doc = fitz.open(str(matches[0]))
        for pno, page in enumerate(doc, start=1):
            for im_idx, img_info in enumerate(page.get_images(full=True), start=1):
                xref = img_info[0]
                try:
                    base = doc.extract_image(xref)
                    if base and base.get("width", 0) >= 180 and base.get("height", 0) >= 120:
                        dest = SALIES_IMG_DIR / f"{prefix}_p{pno:02d}_{im_idx}.webp"
                        if save_webp(base["image"], dest):
                            extracted_imgs += 1
                except Exception:
                    pass
        doc.close()

    # All 20 calibrated benchmark tasks from XXXVIII LitGeo 2026 National Final (Tauragė, May 4–6, 2026)
    salies_2026 = [
        {
            "id": "salies26_01",
            "name": "Strateginiai pasaulio sąsiauriai (2026 Šalies #1)",
            "wiki_query": "Strait of Malacca",
            "country": "Pasaulis (Malaka, Hormuzas, Bab el Mandebas, Dreiko perėja)",
            "continent": "Pasaulis",
            "category": "Jūros ir prekybos keliai",
            "pack": "salies_vaizdine_2026",
            "lat": 2.5,
            "lng": 101.2,
            "image": "",
            "clue": "2026 Šalies #1: Žemėlapyje raidėmis pažymėti sąsiauriai — atpažink svarbiausius prekybos kelius (Hormuzas, Malaka, Bab el Mandebas) ir nepalankiausiomis gamtinėmis sąlygomis išsiskiriantį sąsiaurį (Dreiko perėja / Beringo).",
            "facts": [
                "Klausimai 2026 m.: 1) Sąsiaurių pavadinimai; 2) Kurie ypač svarbūs pasaulinei prekybai; 3) Kuris pasižymi atšiauriausiomis gamtinėmis sąlygomis.",
                "Hormuzo sąsiauriu gabenama ~20 % pasaulio naftos, Malakos — ~30 % pasaulio jūrų prekybos.",
                "Dreiko perėja tarp P. Amerikos ir Antarktidos garsėja audringiausiomis bangomis ir stipriausia Vakarų vėjų srove."
            ],
            "tags": ["salies_2026", "sasiauriai", "zemelapis"]
        },
        {
            "id": "salies26_02",
            "name": "Jordanija: Petra, Vadi Rumas ir Negyvoji jūra (2026 Šalies #2)",
            "wiki_query": "Wadi Rum",
            "country": "Jordanija",
            "continent": "Azija",
            "category": "Architektūra ir UNESCO",
            "pack": "salies_vaizdine_2026",
            "lat": 29.5765,
            "lng": 35.4194,
            "image": "",
            "clue": "2026 Šalies #2: Artimųjų Rytų valstybė, kurios uolose iškaltas miestas pateko į Naujuosius 7 pasaulio stebuklus, o raudono smiltainio dykumos slėnyje filmuota dešimtys Holivudo fantastinių filmų.",
            "facts": [
                "Atsakymai 2026 m.: 1) Jordanija; 2) Petra (nabatėjų miestas); 3) Vadi Rumas (Wadi Rum — „Marsietis“, „Kopa“); 4) Negyvoji jūra arba Akabos įlanka.",
                "Vadi Rumas — UNESCO mišrus gamtos ir kultūros paveldo objektas, smiltainio ir granito slėnis.",
                "Negyvoji jūra (≈ −430 m) — žemiausias sausumos paviršiaus taškas Žemėje."
            ],
            "tags": ["salies_2026", "unesco", "dykuma"]
        },
        {
            "id": "salies26_03",
            "name": "Europos seisminis / ugnikalnių žemėlapis (2026 Šalies #3)",
            "wiki_query": "Mount Etna",
            "country": "Italija / Graikija / Turkija",
            "continent": "Europa",
            "category": "Tektonika ir pavojai",
            "pack": "salies_vaizdine_2026",
            "lat": 37.751,
            "lng": 14.9934,
            "image": "",
            "clue": "2026 Šalies #3: Europos žemėlapis, kuriame daugiausia spalvotų taškų telkiasi Italijoje, Graikijoje ir Turkijoje, o Šiaurės bei Rytų Europoje jų beveik nėra.",
            "facts": [
                "Klausimai 2026 m.: Ką vaizduoja žemėlapis (žemės drebėjimai / ugnikalniai), kodėl daugiausia Pietų Europoje ir kodėl mažai Šiaurės/Rytų Europoje.",
                "Priežastis Pietuose: aktyvi Afrikos, Eurazijos ir Anatolijos/Egėjo tektoninių plokščių sandūra (subdukcija ir kolizija).",
                "Priežastis Šiaurėje/Rytuose: sena, stabili Rytų Europos platforma ir Baltijos (Fenoskandijos) skydas toli nuo plokščių ribų."
            ],
            "tags": ["salies_2026", "tektonika", "zemelapis"]
        },
        {
            "id": "salies26_04",
            "name": "COP30 klimato konferencija Belene (2026 Šalies #4)",
            "wiki_query": "Belém",
            "country": "Brazilija (Belenas, Amazonija)",
            "continent": "Pietų Amerika",
            "category": "Aktualijos ir klimatas",
            "pack": "salies_vaizdine_2026",
            "lat": -1.4558,
            "lng": -48.5039,
            "image": "",
            "clue": "2026 Šalies #4: Jubiliejinė 30-oji JT klimato kaitos konferencija (2025 m. lapkritis), surengta simboliniame uostamiestyje prie Amazonės žiočių.",
            "facts": [
                "Atsakymas: Belenas (Belém), Brazilija, 2025 m. lapkričio mėn.",
                "Simbolinė reikšmė: „vartai į Amazoniją“ — didžiausią pasaulio atogrąžų mišką ir anglies absorbentą, susiduriantį su kirtimais.",
                "Nusivylimo priežastys: nepakankami įsipareigojimai dėl iškastinio kuro atsisakymo ir lėtas klimato finansavimas besivystančioms šalims."
            ],
            "tags": ["salies_2026", "aktualijos", "klimatas"]
        },
        {
            "id": "salies26_05",
            "name": "Vėjo reiškinys: apvelingas / fenas / musonas (2026 Šalies #5)",
            "wiki_query": "Upwelling",
            "country": "Pasaulis (pakrantės ir kalnai)",
            "continent": "Pasaulis",
            "category": "Klimatas ir atmosfera",
            "pack": "salies_vaizdine_2026",
            "lat": -12.0464,
            "lng": -77.0428,
            "image": "",
            "clue": "2026 Šalies #5: Atmosferos ir vandenyno procesas, kurį sukelia tam tikros krypties vėjas, lemiantis biologinį produktyvumą arba vietos klimato sušvelninimą.",
            "facts": [
                "2026 m. klausimų struktūra: 1) Koks reiškinys? 2) Kaip vadinamas? 3) Kurios krypties vėjas sukelia? 4) Kuo jis naudingas?",
                "Apvelingas (upwelling): nuo kranto pučiantys pasatai nustumia paviršinį vandenį, į viršų kyla šaltas, maistinėmis medžiagomis turtingas vanduo → gausūs žuvininkystės plotai (Peru, Namibija).",
                "Panašus klausimų tipas taikomas ir kalnų fenui (tirpdo sniegą) arba vasaros musonui (drėkina žemės ūkį)."
            ],
            "tags": ["salies_2026", "klimatas", "vejas"]
        },
        {
            "id": "salies26_06",
            "name": "Buvė / Tristan da Cunha — atokiausia vulkaninė sala (2026 Šalies #6)",
            "wiki_query": "Bouvet Island",
            "country": "Norvegija (Pietų Atlantas)",
            "continent": "Antarktida",
            "category": "Salos ir archipelagai",
            "pack": "salies_vaizdine_2026",
            "lat": -54.4208,
            "lng": 3.3464,
            "image": "",
            "clue": "2026 Šalies #6: Viena atokiausių pasaulio vulkaninės kilmės salų subantarktinėje klimato juostoje, paskelbta griežtu gamtos rezervatu moksliniams tyrimams.",
            "facts": [
                "Buvė sala (Bouvet Island, Norvegija) — toliausiai nuo bet kokios sausumos esanti negyvenama sala (>1700 km nuo Antarktidos), 93 % dengia ledynas.",
                "Vulkaninės kilmės (Vidurio Atlanto kalnagūbrio karštasis taškas), gamtos rezervate tiriami ruoniai, pingvinai, subantarktinės ekosistemos ir klimato kaita.",
                "Palygink su Tristan da Cunha (atokiausia gyvenama sala, JK) ir Surtsey (Islandija — tiriama gyvybės kolonizacija ant naujos vulkaninės salos!)."
            ],
            "tags": ["salies_2026", "salos", "vulkanizmas"]
        },
        {
            "id": "salies26_07",
            "name": "Tailando demografinė raida ir piramidės (2026 Šalies #7)",
            "wiki_query": "Demographics of Thailand",
            "country": "Tailandas",
            "continent": "Azija",
            "category": "Demografija",
            "pack": "salies_vaizdine_2026",
            "lat": 15.87,
            "lng": 100.9925,
            "image": "",
            "clue": "2026 Šalies #7: Pietryčių Azijos šalies gyventojų perėjimas nuo 2-osios DTM pakopos (1960 m. plačiabazė piramidė) per 3-iąją (1990 m.) į 4–5 pakopą (2020 m. senėjanti urnos forma).",
            "facts": [
                "1960 m. — 2 DTM pakopa (progresyvioji / trikampio piramidė); 1990 m. — 3 pakopa; 2020 m. — 4/5 pakopa (regresyvioji / siaurėjanti bazė).",
                "Pagrindinės rizikos per 10–20 m.: darbo jėgos trūkumas, sparti visuomenės senėjimo našta pensijų ir sveikatos sistemoms.",
                "Tailando gimstamumo rodiklis (TFR) nukrito žemiau 1,2 — vienas žemiausių Pietryčių Azijoje."
            ],
            "tags": ["salies_2026", "demografija", "grafikas"]
        },
        {
            "id": "salies26_08",
            "name": "Halongo ir Phang Nga įlankų bokštinis karstas (2026 Šalies #8)",
            "wiki_query": "Phang Nga Bay",
            "country": "Vietnamas / Tailandas",
            "continent": "Azija",
            "category": "Geomorfologija",
            "pack": "salies_vaizdine_2026",
            "lat": 8.2764,
            "lng": 98.5015,
            "image": "",
            "clue": "2026 Šalies #8: Dvi įspūdingos Indokinijos įlankos su stačiais klintiniais uolų bokštais jūroje (įskaitant „Džeimso Bondo“ salelę Khao Phing Kan).",
            "facts": [
                "Halongo įlanka — Vietnamas (UNESCO); Phang Nga įlanka su „James Bond“ salele — Tailandas (Andamanų jūra).",
                "Geografinis procesas: karstas (karstinis dūlėjimas / cheminis tirpimas) + vėlesnis jūros lygio pakilimas po ledynmečio.",
                "2 būtinos gamtinės sąlygos: 1) tirpios karbonatinės uolienos (klintys/dolomitai); 2) šiltas, drėgnas klimatas su gausiais krituliais ir CO₂ praturtintu vandeniu."
            ],
            "tags": ["salies_2026", "karstas", "indokinija"]
        },
        {
            "id": "salies26_09",
            "name": "Maldyvai — atolų valstybė ir masinio turizmo grėsmės (2026 Šalies #9)",
            "wiki_query": "Maldives",
            "country": "Maldyvai",
            "continent": "Azija",
            "category": "Salos ir aplinkosauga",
            "pack": "salies_vaizdine_2026",
            "lat": 3.2028,
            "lng": 73.2207,
            "image": "",
            "clue": "2026 Šalies #9: Indijos vandenyno koralinių atolų valstybės žemėlapis — žemiausia pasaulio šalis, patirianti jūros lygio kilimą, koralų balimą ir atliekų spaudimą.",
            "facts": [
                "80 % salų iškilusios mažiau nei 1 m virš jūros lygio (aukščiausias natūralus taškas ~2,4 m).",
                "2 grėsmės valstybei ir turizmui: pasaulinio vandenyno lygio kilimas + koralinių rifų balimas dėl vandenynų šiltėjimo ir rūgštėjimo.",
                "Masinio turizmo problemos: atliekų kaupimasis (pvz., Thilafushi „šiukšlių sala“), gėlo vandens trūkumas, pakrančių erozija."
            ],
            "tags": ["salies_2026", "atolai", "turizmas"]
        },
        {
            "id": "salies26_10",
            "name": "Horizontalūs kriokliai (Horizontal Falls, Kimberlis) (2026 Šalies #10)",
            "wiki_query": "Horizontal Falls",
            "country": "Australija (Vakarų Australija)",
            "continent": "Okeanija",
            "category": "Jūros ir krantai",
            "pack": "salies_vaizdine_2026",
            "lat": -16.3822,
            "lng": 123.9592,
            "image": "",
            "clue": "2026 Šalies #10: Unikalus Talboto įlankos reiškinys Kimberlio regione, kur milžiniški 10 m potvyniai ir atoslūgiai spraudžiasi pro du siaurus uolų tarpeklius.",
            "facts": [
                "Valstija: Vakarų Australija (Western Australia), Kimberlio regionas, McLarty kalnagūbris.",
                "Priežastis: itin didelė potvynių–atoslūgių amplitudė (iki 10–11 m), kai vanduo nespėja vienodu greičiu pratekėti pro 7–20 m pločio tarpeklius.",
                "Kodėl vadinami horizontaliais: susidaro iki 4 m vandens lygio skirtumas tarp įlankų, todėl srautas šniokščia horizontaliai (ir kas 6 val. keičia kryptį!)."
            ],
            "tags": ["salies_2026", "potvyniai", "australija"]
        },
        {
            "id": "salies26_11",
            "name": "Perito Moreno ledynas (Patagonija) (2026 Šalies #11)",
            "wiki_query": "Perito Moreno Glacier",
            "country": "Argentina (Patagonija)",
            "continent": "Pietų Amerika",
            "category": "Ledynai",
            "pack": "salies_vaizdine_2026",
            "lat": -50.4957,
            "lng": -73.1376,
            "image": "",
            "clue": "2026 Šalies #11: Garsusis Pietų Patagonijos ledo lauko ledynas, dešimtmečius išlaikęs pusiausvyrą ir dažnai vadinamas „nesitraukiančiu ledynu“.",
            "facts": [
                "Vieta: Argentina, Santa Kruso provincija, Patagonija (Los Glaciares NP, Argentino ežeras).",
                "Kodėl vadinamas „nesitraukiančiu“: jo liežuvis nuolat pasistumia į priekį ir net užtvenkia Brazo Rico kanalą, kol ledo užtvanka įspūdingai griūva.",
                "Kodėl nesitraukia (lyginant su kaimynais): labai didelis sniego kaupimasis Andų vakariniame šlaite (orografiniai krituliai) + staigus slėnio profilis ir sekli ežero atrama."
            ],
            "tags": ["salies_2026", "ledynai", "patagonija"]
        },
        {
            "id": "salies26_12",
            "name": "Eresundo (Øresund) tiltas–tunelis ir Peberholmas (2026 Šalies #12)",
            "wiki_query": "Øresund Bridge",
            "country": "Danija / Švedija",
            "continent": "Europa",
            "category": "Ekonomika ir inžinerija",
            "pack": "salies_vaizdine_2026",
            "lat": 55.5706,
            "lng": 12.8286,
            "image": "",
            "clue": "2026 Šalies #12: 16 km ilgio kombinuota jungtis tarp Kopenhagos ir Malmės, pereinanti iš vantinio tilto į povandeninį tunelį dirbtinėje Peberholmo saloje.",
            "facts": [
                "Pavadinimas kilęs nuo Eresundo (Zundo) sąsiaurio tarp Danijos (Zelandijos) ir Švedijos (Skonės).",
                "Transportas: 4 juostų automobilių greitkelis (viršuje) + 2 bėgių geležinkelis (apačioje).",
                "Kam reikalinga dirbtinė Peberholmo sala: saugiam tilto perėjimui į povandeninį Drogdeno tunelį, kad aukšti pilonai netrukdytų šalia esančiam Kopenhagos oro uostui ir dideliems laivams."
            ],
            "tags": ["salies_2026", "inzinerija", "europa"]
        },
        {
            "id": "salies26_13",
            "name": "Geologinių sluoksnių atodanga (paleodirvožemiai / varvos) (2026 Šalies #13)",
            "wiki_query": "Varve",
            "country": "Pasaulis / Geologija",
            "continent": "Pasaulis",
            "category": "Geologija ir uolienos",
            "pack": "salies_vaizdine_2026",
            "lat": 55.367,
            "lng": 22.228,
            "image": "",
            "clue": "2026 Šalies #13: Nuosėdinių uolienų atodanga su aiškiai matomais tamsiais ir raudonais sluoksniais, leidžiančiais rekonstruoti senovės klimato kaitą.",
            "facts": [
                "Nuosėdinės uolienos (sluoksniuotos nuogulos) fiksuoja geologinę istoriją: apačioje seniausi sluoksniai, viršuje jauniausi.",
                "Tamsūs storesni sluoksniai dažnai rodo drėgnesnius/organikos turtingus laikotarpius arba intensyvų nešmenų srautą (vasaros sluoksniai / organinis molis).",
                "Raudoni sluoksniai rodo šiltus, sausus oksidacijos laikotarpius (geležies oksidų kaupimąsi — hematitą / paleodirvožemius)."
            ],
            "tags": ["salies_2026", "geologija", "uolienos"]
        },
        {
            "id": "salies26_14",
            "name": "Tonle Sapo upė — sezoninis tėkmės krypties apsivertimas (2026 Šalies #14)",
            "wiki_query": "Tonlé Sap",
            "country": "Kambodža",
            "continent": "Azija",
            "category": "Ežerai ir upės",
            "pack": "salies_vaizdine_2026",
            "lat": 12.8833,
            "lng": 104.0667,
            "image": "",
            "clue": "2026 Šalies #14: Unikali Pietryčių Azijos upė, kurios vanduo du kartus per metus pakeičia tekėjimo kryptį dėl musoninio Mekongo vandens lygio svyravimo.",
            "facts": [
                "Vasaros musono metu (gegužė–spalis): patvinęs Mekongas nustumia vandenį į šiaurės vakarus — į Tonle Sapo ežerą (plotas padidėja 4–5 kartus!).",
                "Žiemos sausuoju sezonu (lapkritis–balandis): Mekongo lygis nukrenta, todėl Tonle Sapo upė apsisuka ir teka į pietryčius atgal į Mekongą.",
                "Šis „gamtinis pulsas“ sukuria vienus produktyviausių gėlavandenių žuvininkystės plotų pasaulyje."
            ],
            "tags": ["salies_2026", "upes", "musonai"]
        },
        {
            "id": "salies26_15",
            "name": "Žiedinis drėkinimas JAV Didžiosiose lygumose (2026 Šalies #15)",
            "wiki_query": "Center-pivot irrigation",
            "country": "JAV (Kanzasas / Nebraska / Teksasas)",
            "continent": "Šiaurės Amerika",
            "category": "Žemės ūkis ir palydovai",
            "pack": "salies_vaizdine_2026",
            "lat": 37.9717,
            "lng": -100.8727,
            "image": "",
            "clue": "2026 Šalies #15: Iš palydovo matomi žali apskritimai sausose JAV stepėse ir pusdykumėse — mechanizuotas drėkinamasis žemės ūkis naudojant požeminį vandenį.",
            "facts": [
                "Ūkinė veikla: intensyvi drėkinamoji augalininkystė (kukurūzai, kviečiai, medvilnė) naudojant besisukančius purkštuvus (center-pivot irrigation).",
                "Geografinė zona: pusiau sausos stepės (prerijos) ir pusdykumės (pvz., Didžiosios lygumos virš Ogalalos vandeningojo sluoksnio).",
                "2 problemos: sparčiai senkantis požeminis vanduo (Ogalalos sluoksnis neatsinaujina pakankamai greitai) ir dirvožemio antrinis druskėjimas dėl didelio garavimo."
            ],
            "tags": ["salies_2026", "palydovas", "zemes_ukis"]
        },
        {
            "id": "salies26_16",
            "name": "Afrikos raidos ir klimato neteisybės karikatūra (2026 Šalies #16)",
            "wiki_query": "Sahel",
            "country": "Subsacharos Afrika",
            "continent": "Afrika",
            "category": "Visuomeninė geografija",
            "pack": "salies_vaizdine_2026",
            "lat": 14.5,
            "lng": 2.1,
            "image": "",
            "clue": "2026 Šalies #16: Geopolitinė / aplinkosauginė karikatūra, atskleidžianti Afrikos pažeidžiamumą (vandens stygius, klimato kaita, išteklių eksportas ar migracija).",
            "facts": [
                "Olimpiadinis karikatūrų skaitymo raktas: 1) įvardyk simbolius; 2) susiek su konkrečiu geografiniu reiškiniu (pvz., klimato neteisybė — Afrika išskiria <4 % CO₂, bet patiria didžiausias sausras).",
                "Kitos dažnos Afrikos temos: „išteklių prakeikimas“ (žaliavų eksportas be pridėtinės vertės), Sahelio dykumėjimas, greičiausias gyventojų augimas (2 DTM pakopa).",
                "Visada atsakyme nurodyk ir gamtines (sausras, menkas kritulių pasiskirstymas), ir socialines-ekonomines (menkas gebėjimas prisitaikyti, silpna infrastruktūra) priežastis."
            ],
            "tags": ["salies_2026", "karikatura", "afrika"]
        },
        {
            "id": "salies26_17",
            "name": "Galapagų salos (UNESCO 1978, Humbolto srovė) (2026 Šalies #17)",
            "wiki_query": "Galápagos Islands",
            "country": "Ekvadoras",
            "continent": "Pietų Amerika",
            "category": "Salos ir archipelagai",
            "pack": "salies_vaizdine_2026",
            "lat": -0.9538,
            "lng": -90.9656,
            "image": "",
            "clue": "2026 Šalies #17: Vulkaninis salynas prie pusiaujo, patekęs tarp pačių pirmųjų 12 UNESCO pasaulio paveldo objektų (1978 m.), garsėjantis Č. Darvino evoliucijos tyrimais.",
            "facts": [
                "Valstybė: Ekvadoras (Ramusis vandenynas, ~1000 km į vakarus nuo žemyno).",
                "Klimatą vėsina šalta Humbolto (Peru) srovė — todėl prie pat pusiaujo gyvena net pingvinai!",
                "Endeminės rūšys: Galapagų milžiniškasis vėžlys, jūrinė iguana, Darvino kikiliai, Galapagų pingvinas."
            ],
            "tags": ["salies_2026", "unesco", "salos"]
        },
        {
            "id": "salies26_18",
            "name": "Nyderlandų polderiai ir drenažo kanalai (2026 Šalies #18)",
            "wiki_query": "Polder",
            "country": "Nyderlandai",
            "continent": "Europa",
            "category": "Žemės ūkis ir inžinerija",
            "pack": "salies_vaizdine_2026",
            "lat": 52.527,
            "lng": 5.595,
            "image": "",
            "clue": "2026 Šalies #18: Geometrinis žmogaus pertvarkytas žemumos kraštovaizdis žemiau jūros lygio, išraižytas tiesiais drenažo kanalais ir pylimais.",
            "facts": [
                "Žmogaus pertvarkymo požymiai: griežtai stačiakampiai laukai, tiesūs kanalai, dambos (pylimai), vienodas reljefas buvusio jūros dugno vietoje.",
                "Kanalų funkcija: drenažas (perteklinio vandens nusiurbimas siurblinėmis/vėjo malūnais) ir vandens lygio reguliavimas.",
                "Pagrindinė ūkinė veikla: intensyvus žemės ūkis — pieninė gyvulininkystė, gėlininkystė (tulpės) ir šiltnamių daržininkystė."
            ],
            "tags": ["salies_2026", "polderiai", "nyderlandai"]
        },
        {
            "id": "salies26_19",
            "name": "Antropocenas — žmogaus poveikis sausumos ir vandens ekosistemoms (2026 Šalies #19)",
            "wiki_query": "Anthropocene",
            "country": "Pasaulis",
            "continent": "Pasaulis",
            "category": "Aplinkos problemos",
            "pack": "salies_vaizdine_2026",
            "lat": 0.0,
            "lng": 0.0,
            "image": "",
            "clue": "2026 Šalies #19: Neoficiali geologinė epocha, kurioje žmogaus veikla tapo pagrindine Žemės atmosferos, sausumos ir vandenynų kaitos jėga.",
            "facts": [
                "Epocha: Antropocenas (keičia Holoceną; žymimas plastiko, betono, CO₂ piko ir radioaktyviųjų izotopų žymėmis uolienose).",
                "Sausumos poveikis: miškų kirtimas, urbanizacija, kasyba, dirvožemio erozija, biologinės įvairovės nykimas.",
                "Vandens ekosistemų poveikis: vandenynų rūgštėjimas ir šiltėjimas, eutrofikacija nuo trąšų nuotėkio, mikroplastiko tarša, upių tėkmės reguliavimas užtvankomis."
            ],
            "tags": ["salies_2026", "antropocenas", "ekologija"]
        },
        {
            "id": "salies26_20",
            "name": "Kučiuliškės herpetologinis draustinis (Natura 2000) (2026 Šalies #20)",
            "wiki_query": "European pond turtle",
            "country": "Lietuva (Lazdijų rajonas)",
            "continent": "Europa",
            "category": "Lietuva",
            "pack": "salies_vaizdine_2026",
            "lat": 54.1508,
            "lng": 23.6214,
            "image": "",
            "clue": "2026 Šalies #20: Specializuotas Lietuvos gamtinis draustinis Dzūkijoje, įtrauktas į ES saugomų teritorijų tinklą, skirtas retų varliagyvių ir roplių apsaugai.",
            "facts": [
                "Herpetologinis draustinis = saugoma teritorija, skirta ropliams ir varliagyviams (herpetofaunai) išsaugoti.",
                "Pagrindinis saugomas objektas: balinis vėžlys (Emys orbicularis), taip pat raudonpilvė kūmutė ir skiauterėtasis tritonas.",
                "Savivaldybė: Lazdijų rajono savivaldybė (Kučiuliškės / Straigiškės / Juodabalės draustiniai); ES tinklas — Natura 2000."
            ],
            "tags": ["salies_2026", "lietuva", "natura2000"]
        }
    ]

    OUT_SALIES.write_text(json.dumps(salies_2026, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_SALIES}: {len(salies_2026)} benchmark tasks | Extracted {extracted_imgs} reference images to {SALIES_IMG_DIR}")


if __name__ == "__main__":
    build_zaboro()
    build_salies_2026()
