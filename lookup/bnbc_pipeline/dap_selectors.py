"""Use the same DAP row selectors for exact SQLite aliases and file pointers."""
import re
import unicodedata


DIRECTORIES = {
    "density block": "ids/dap-v1/density",
    "plot far": "ids/dap-v1/plot-far",
    "retention subregion": "ids/dap-v1/retention",
    "detention area": "ids/dap-v1/detention-area",
    "building use": "ids/dap-v1/building-use",
    "industry item": "ids/dap-v1/industry",
    "housing site": "ids/dap-v1/affordable-housing",
    "road schedule": "ids/dap-v1/road-schedule",
    "road id": "ids/dap-v1/road-id",
    "facility entry": "ids/dap-v1/facility-entry",
    "facility serial": "ids/dap-v1/facility-serial",
    "facility area": "ids/dap-v1/facility-area",
    "appendix entry": "ids/dap-appendix-entry",
    "subregion map": "ids/dap-v2/map-place",
}
MAP_REGIONS = (
    ("dhaka", "ঢাকা"), ("gazipur", "গাজীপুর"), ("rupganj-kaliganj", "rupganj", "kaliganj", "রূপগঞ্জ", "কালীগঞ্জ"),
    ("narayanganj", "নারায়ণগঞ্জ"), ("keraniganj", "কেরানীগঞ্জ"), ("savar", "সাভার"),
)
MAP_SUBREGION = re.compile(r"(?:\bsub[ -]?region|উপ[-‐‑–\s]*অঞ্চল)[-‐‑–\s]+(\d+)(?![\d.])", re.I)
MAP_ROLE_WORDS = {
    "existing": r"\b(?:existing|current)\b|বিদ্যমান",
    "proposed": r"\bproposed\b|প্রস্তাবিত",
    "integrated": r"\bintegrated\b|সমন্বিত",
}
MAP_OVERVIEW_WORDS = {
    "outer": r"\bouter\b|বহিঃস্থ\s+নগর",
    "growth": r"\b(?:growth|expanding)\b|বর্ধিষ্ণু",
    "central": r"\bcentral\b|কেন্দ্রীয়\s+নগর",
}
USE_CODE_LETTERS = dict(zip("কখগঘঙচছজঝঞটঠ", ("ka", "kha", "ga", "gha", "nga", "cha", "chha", "ja", "jha", "nya", "ta", "tha")))
USE_CODE = re.compile(r"(?<![\w\u0980-\u09ff])([কখগঘঙচছজঝঞটঠ])[\s-]*(\d{1,2})(?!\d)")
INDUSTRY_ITEM = re.compile(
    r"(?P<category>\b(?:green|orange[ -]*[ab]|red)\b|সবুজ|কমলা[ -]*[কখ]|লাল)"
    r"(?:\s+(?:category|class|শ্রেণী|item))*[\s:–-]+(?P<item>\d{1,2})(?![\d.])", re.I,
)
INDUSTRY_CATEGORIES = {"সবুজ": "green", "কমলাক": "orange-a", "কমলাখ": "orange-b", "লাল": "red"}
HOUSING_SITE = re.compile(r"(?:\b(?:site|row|item)|(?:স্থান|সারি|ক্রমিক))[\s:#–-]+(\d{1,2})(?![\d.])", re.I)
ROAD_SCHEDULE = re.compile(r"\b(7\.9\.2\.[123])\s+(?:row|item|serial|সারি|ক্রমিক)[\s:#–-]+(\d{1,3})(?![\d.])", re.I)
ROAD_ID = re.compile(r"(?:\bdap\s+)?\broad\s+id[\s:#–-]+([A-Z0-9]+(?:[\s-][A-Z0-9]+)*(?:\s+\([A-Z0-9-]+\))?)", re.I)
FACILITY_TABLE = re.compile(r"(?:\btable|সারণি)\s+(5\.26|6\.(?:7|10|11|12))(?![\d.])", re.I)
INFRASTRUCTURE_ITEM = re.compile(r"\b7\.9\.1\.1\s+(?:row|item|serial|সারি|ক্রমিক)\s+(\d{1,2})\b", re.I)
APPENDIX_ITEM = re.compile(r"(?:\bappendix|পরিশিষ্ট)\s+(3\.3|4\.2\.[12])\s+(?:row|item|serial|সারি|ক্রমিক)\s+(\d{1,3})\b", re.I)
SUBREGION_ITEM = re.compile(r"(?:\btable|সারণি)\s+1\.3\s+(?:entry|এন্ট্রি)\s+(\d{1,2})\b", re.I)

DENSITY_CODE = re.compile(
    r"\b(?P<authority>DNCC|DSCC|NCC|SP|GCC)[\s_-]+(?P<extended>EXT[\s_-]+)?WARD[\s_-]+"
    r"(?P<number>\d+)(?:[\s_-]*(?P<suffix>[PS]\d*))?\b",
    re.I,
)
RETENTION_CODE = re.compile(r"\b(?:(?:DCSR|ESR|NSR|SSR|SWSR|WSR)[\s_-]+\d{3}|DCSR[\s_-]+restricted[\s_-]+area)\b", re.I)
ZONES = {
    "central dhaka": ("central dhaka", "ঢাকা কেন্দ্রীয় এলাকা", "ঢাকা কেন্দ্রীয় এলাকা"),
    "outer city": ("outer city", "বহিঃ নগর এলাকা", "বহিঃনগর এলাকা"),
    "other urban areas": ("other urban areas", "অন্যান্য নগর এলাকা"),
}


def selector_slug(value):
    return "-".join(re.findall(r"[a-z0-9]+", value.casefold()))


def selector_key(kind, value):
    if kind == "housing site":
        return f"{int(value):02d}"
    if kind == "industry item" and (match := INDUSTRY_ITEM.fullmatch(value.strip())):
        category = re.sub(r"[ -]", "", match["category"]).casefold()
        category = INDUSTRY_CATEGORIES.get(category, category)
        if category.startswith("orange"):
            category = f"orange-{category[-1]}"
        return f"{category}-{int(match['item']):02}"
    if kind == "building use" and (match := USE_CODE.fullmatch(value.strip())):
        return f"{USE_CODE_LETTERS[match[1]]}-{int(match[2]):02d}"
    if kind == "density block" and (match := DENSITY_CODE.fullmatch(value.strip())):
        fields = [match["authority"].lower()]
        if match["extended"]:
            fields.append("ext")
        fields.extend(("ward", f"{int(match['number']):02d}"))
        if match["suffix"]:
            fields.append(match["suffix"].lower())
        return "-".join(fields)
    return selector_slug(value)


def selector_alias(kind, value):
    return f"DAP {kind} selector {selector_key(kind, value)}"


def selector_pointer(selector):
    kind, value = selector
    slug = selector_key(kind, value)
    if kind not in DIRECTORIES or not slug:
        raise ValueError(f"Invalid DAP lookup selector: {selector}")
    return f"{DIRECTORIES[kind]}/{slug}.md"


def subregion_map_roles(text):
    return [role for role, pattern in MAP_ROLE_WORDS.items() if re.search(pattern, text, re.I)]


def subregion_overview_roles(text):
    return [role for role, pattern in MAP_OVERVIEW_WORDS.items() if re.search(pattern, text, re.I)]


def subregion_map_selector(query):
    if not re.search(r"\b(?:maps?|figures?)\b|মানচিত্র|চিত্র", query, re.I):
        return None
    title = unicodedata.normalize("NFC", query.casefold())
    roles = subregion_map_roles(title)
    if re.search(r"\bkadamrasul\b|কদমরসুল", title):
        place = "kadamrasul"
    else:
        region = [group[0] for group in MAP_REGIONS if any(
            re.search(rf"\b{re.escape(alias)}\b", title) if alias.isascii() else
            unicodedata.normalize("NFC", alias) in title for alias in group
        )]
        if len(region) != 1:
            return None
        if number := MAP_SUBREGION.search(title):
            place = f"{region[0]}-{int(number[1]):02d}"
        else:
            if roles:
                return selector_alias("subregion map", f"{region[0]}-missing-subregion"), True
            place = f"{region[0]}-overview"
            roles = subregion_overview_roles(title)
    key = f"{place}-{roles[0]}" if len(roles) == 1 else place
    return selector_alias("subregion map", key), len(roles) == 1


def selector_from_query(query):
    if entry := APPENDIX_ITEM.search(query):
        return selector_alias("appendix entry", f"1 {entry[1]} {int(entry[2])}")
    if entry := SUBREGION_ITEM.search(query):
        return selector_alias("appendix entry", f"2 1.3 {int(entry[1])}")
    if project := INFRASTRUCTURE_ITEM.search(query):
        return selector_alias("facility serial", f"7.9.1.1 {int(project[1])}")
    if table := FACILITY_TABLE.search(query):
        number = table[1]
        detail = query[table.end():].strip()
        if entry := re.match(r"(?:entry|এন্ট্রি)\s+(\d{1,3})\b", detail, re.I):
            return selector_alias("facility entry", f"{number} {int(entry[1])}")
        if number == "5.26" and (serial := re.match(r"(?:row|item|serial|সারি|ক্রমিক)\s+(\d{1,2})\b", detail, re.I)):
            return selector_alias("facility serial", f"{number} {int(serial[1])}")
        if number == "6.12" and (park := re.match(
                r"(regional|water-based|ecological|other)\s+(?:park\s+)?(?:row|item|serial)\s+(\d{1,2})\b", detail, re.I)):
            return selector_alias("facility serial", f"{number} {park[1]} {int(park[2])}")
        if number == "6.11" and (area := re.match(r"(DCSR|ESR|NSR|SSR|SWSR|WSR)[\s_-]+(\d{1,3})\b", detail, re.I)):
            return selector_alias("facility area", f"{number} {area[1]} {int(area[2]):02d}")
    if len(roads := {selector_alias("road schedule", f"{section} {int(serial)}")
                     for section, serial in ROAD_SCHEDULE.findall(query)}) == 1:
        return roads.pop()
    if match := ROAD_ID.fullmatch(query.strip()):
        return selector_alias("road id", match[1])
    words = selector_slug(query).replace("-", " ")
    housing = ("affordable housing" in words or " table 6 28 " in f" {words} " or
               any(label in query for label in ("সাশ্রয়ী আবাসন", "সাশ্রয়ী আবাসন", "সারণি 6.28", "সারণি ৬.২৮")))
    if housing and "bnbc" not in words.split() and "বিএনবিসি" not in query:
        matches = {selector_alias("housing site", match[1]) for match in HOUSING_SITE.finditer(query)}
        if len(matches) == 1:
            return matches.pop()
    if "dap" in words or any(value in query for value in ("ড্যাপ", "পরিশিষ্ট")):
        matches = {selector_alias("industry item", match[0]) for match in INDUSTRY_ITEM.finditer(query)}
        if len(matches) == 1:
            return matches.pop()
    if ("use code" in words or "building use" in words or "ব্যবহার কোড" in query or "স্থাপনা শ্রেণী" in query
            or "appendix 3 1" in words or "পরিশিষ্ট 3.1" in query):
        matches = {selector_alias("building use", match[0]) for match in USE_CODE.finditer(query)}
        if len(matches) == 1:
            return matches.pop()
    retention_appendix = bool(re.search(r"(?:\bappendix\s+6[.\s]1|পরিশিষ্ট\s+(?:6[.\s]1|৬[.\s]১))(?![\d.])", query, re.I))
    if (re.search(r"(?:\btable\s+6[.\s]14|সারণি\s+(?:6[.\s]14|৬[.\s]১৪))(?![\d.])", query, re.I)
            or (not retention_appendix and "detention" in words and "area" in words)):
        matches = {selector_alias("detention area", code[0]) for code in RETENTION_CODE.finditer(query)}
        return matches.pop() if len(matches) == 1 else None
    if "retention" in words or "জলধারণ" in query or retention_appendix:
        matches = {selector_alias("retention subregion", code[0]) for code in RETENTION_CODE.finditer(query)}
        if len(matches) == 1:
            return matches.pop()
    far = " far " in f" {words} " or "floor area ratio" in words or "এফএআর" in query
    plot_based = "plot based" in words or "প্লটভিত্তিক" in query or "প্লট ভিত্তিক" in query
    area_based = ("area based" in words or "density block" in words
                  or "এলাকাভিত্তিক" in query or "এলাকা ভিত্তিক" in query or "জনঘনত্ব ব্লক" in query)
    if plot_based and area_based:
        return None
    if plot_based and far:
        zones = [zone for zone, labels in ZONES.items() if any(label in words or label in query for label in labels)]
        occupancies = set(re.findall(r"\ba[1-6]\b", words))
        if len(zones) <= 1 and len(occupancies) == 1:
            return selector_alias("plot far", " ".join([*zones, occupancies.pop()]))
    elif area_based or (far and "maximum" not in words and "base far" not in words and "সর্বোচ্চ" not in query):
        matches = {selector_alias("density block", code[0]) for code in DENSITY_CODE.finditer(query)}
        if len(matches) == 1:
            return matches.pop()
    return None
