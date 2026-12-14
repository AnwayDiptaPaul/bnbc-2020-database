"""Match source-bound lookup routes from shared query terms."""

from collections import defaultdict
import re
from decimal import Decimal


FILE_TOPICS = {
    "fire-and-egress": "Fire safety and exits",
    "accessibility": "Accessibility and wheelchair access",
    "parking-and-roads": "Parking and road access",
    "setbacks-and-overlays": "Setbacks, height and site overlays",
    "far-and-use": "FAR, ground coverage and building use",
    "structure": "Structural design and loads",
    "foundations": "Foundations, soil and seismic overlays",
    "room-dimensions": "Room, stair and ceiling dimensions",
    "building-services": "Building services, drainage and ventilation",
    "maps-and-planning": "Planning maps and sheet locations",
    "permits-and-approvals": "Occupancy, permits and approvals",
    "existing-buildings": "Existing buildings",
    "other": "Site safety, signs and other provisions",
}

STRUCTURE_FILE_TOPICS = {
    "loads": "Structural loads, occupancy and deflection",
    "wind": "Wind loads",
    "seismic": "Seismic design and drift",
    "seismic-appendices": "Alternative base shear and Appendix P seismic coefficients",
    "concrete": "Reinforced concrete design",
    "concrete-materials": "Concrete mixes, exposure and strength testing",
    "prestressed-concrete": "Prestressed concrete and tendon requirements",
    "concrete-shear": "Concrete shear and punching shear",
    "concrete-deflection": "Concrete deflection",
    "concrete-anchors": "Anchors in concrete",
    "strut-and-tie": "Concrete strut-and-tie design",
    "working-stress": "Reinforced concrete working-stress design",
    "stairs": "Structural design of stairs",
    "reinforcement": "Reinforcing-bar and wire sizes, areas, masses and tolerances",
    "steel": "Structural steel, bolts and welds",
    "fatigue": "Steel fatigue stress categories and connection details",
    "masonry": "Masonry and masonry anchors",
    "timber-nails": "Timber nail strength by species and nail size",
    "timber-sizes": "Preferred cut sizes for timber elements",
    "materials": "Material standards, concrete ingredients and finishes",
    "timber-design": "Timber design, connections and grading",
    "bamboo": "Bamboo properties and structural use",
    "formwork": "Formwork and supports",
}

STRUCTURE_GUIDE_GROUPS = {
    "seismic": (
        ("ground-motion", "Ground motion, hazard maps and response spectra", r"ground motion|spectr|zoning|zone coefficient|damping correction"),
        ("isolation", "Seismic isolation and isolation restraints", r"isolation"),
        ("components", "Building components, equipment and support displacement", r"nonstructural|component|equipment|cable tray|parapet|snubber|hvac|support displacement"),
        ("irregularities", "Structural irregularities and discontinuities", r"irregularit|soft storey|weak storey|out-of-plane|reentrant|diaphragm discontinuity|nonparallel"),
        ("drift-and-systems", "Storey drift, seismic systems, base shear and detailing", r""),
    ),
    "concrete": (
        ("slabs", "Slab thickness, deflection and moment coefficients", r"slab|deflection|column-strip"),
        ("cover", "Concrete cover, reinforcement and exposure", r"cover|exposure|reinforcement hook|placing"),
        ("shear", "Shear, torsion and strut-and-tie design", r"shear|torsion|strut|d-region|coupling-beam"),
        ("strength", "Strength reduction, concrete fire properties and testing", r"reduction factor|elevated temperature|ferrocement|precast"),
        ("members", "Columns, walls, frames and flexural detailing", r""),
    ),
    "loads": (
        ("coastal", "Flood, wave and coastal loads", r"wave|flood|coastal"),
        ("roof", "Roof live loads and reductions", r"roof"),
        ("vehicles", "Vehicle, garage, ramp and helicopter loads", r"vehicle|garage|car park|helicopter|ramp"),
        ("movement", "Deflection and non-earthquake drift", r"deflection|drift"),
        ("floor-and-dead-loads", "Floor and dead loads, occupancy, handrails and load factors", r""),
    ),
}

FIRE_FILE_TOPICS = {
    "protection": "Fire protection, smoke vents, fire resistance and hazards",
    "loads": "Occupant loads and assembly seating",
    "stairs": "Exit stairs and smokeproof enclosures",
    "exits": "Exit counts, width, signs and travel distance",
    "dhaka-rules": "Fire and exits under the 2008 Dhaka Rules",
}

SERVICE_FILE_TOPICS = {
    "power": "Electrical wiring, temporary power and generators",
    "lighting": "Lighting, illuminance and ceiling fans",
    "lightning": "Lightning protection and earthing",
    "ventilation": "Mechanical ventilation, HVAC and acoustics",
    "lifts": "Lifts, escalators and moving walks",
    "water": "Water supply, tanks and pumps",
    "plumbing": "Plumbing fixtures, vents and sanitary drainage",
    "runoff": "Site runoff and storm drainage",
    "dhaka-rules": "Utilities and building services under the 2008 Dhaka Rules",
}

PART_VIII_SERVICE_GROUPS = {
    "2": "ventilation", "3": "ventilation", "F": "ventilation",
    "4": "lifts", "5": "water", "O": "water", "6": "plumbing", "S": "plumbing",
}

FOUNDATION_FILE_TOPICS = {
    "site-hazards": "Seismic and flood hazards",
    "soil-investigation": "Boreholes, soil sampling and soil classification",
    "spt": "Standard penetration testing (SPT)",
    "cpt": "Cone penetration testing (CPT)",
    "geophysical": "Geophysical testing",
    "shallow": "Footings and rafts",
    "deep": "Pile and shaft design",
    "shaft-construction": "Drilled shaft construction",
    "pile-installation": "Pile driving, steel pile corrosion and protection",
    "machinery": "Machine foundations",
}


def foundation_file_sections(routes):
    grouped = defaultdict(list)
    for route in routes:
        record = route["targets"][0]
        if record.startswith("dap:") or ":table:6.2.13:" in record:
            section = "site-hazards"
        elif match := re.search(r":(equation|table|figure):6\.D\.(\d+)", record):
            kind, number = match[1], int(match[2])
            if number >= {"equation": 15, "figure": 18, "table": 10}[kind]:
                section = "geophysical"
            elif number >= {"equation": 9, "figure": 9, "table": 8}[kind] or (
                kind == "table" and number == 7 and ":pdf-1175-" in record
            ):
                section = "cpt"
            elif kind == "equation" or (kind == "table" and number >= 4):
                section = "spt"
            else:
                section = "soil-investigation"
        elif re.search(r":(?:appendix:D:|source-schedule:borehole-spacing:|table:6\.3\.[134]:)", record):
            section = "soil-investigation"
        elif re.search(r":(?:\w+:6\.F\.|clause:3\.6\.2:|table:6\.3\.6[ab]:)", record):
            section = "pile-installation"
        elif re.search(r":equation:6\.3\.5[1-9]:", record):
            section = "machinery"
        elif ":clause:3.10.6.23:" in record:
            section = "shaft-construction"
        elif re.search(r":(?:\w+:6\.G\.|table:6\.3\.1[0-7][ab]?:|equation:6\.3\.[345]\d:)", record) or (
            ":table:6.3.5:" in record and "pile" in route["label"].casefold()
        ):
            section = "deep"
        else:
            section = "shallow"
        grouped[section].append(route)
    for section, title in FOUNDATION_FILE_TOPICS.items():
        if section in grouped:
            yield section, title, grouped[section]


def structure_file_sections(routes):
    grouped = defaultdict(list)
    for route in routes:
        section = route.get("file_subtopic", "loads")
        target = route["targets"][0]
        if section == "concrete":
            if re.match(r"bnbc:2020:p06:(?:chapter:5:|\w+:6\.5\.)", target):
                section = "concrete-materials"
            elif re.match(r"bnbc:2020:p06:(?:chapter:9:|\w+:6\.[9L]\.)", target):
                section = "prestressed-concrete"
        elif section == "materials":
            if re.match(r"bnbc:2020:p06:(?:chapter:11:|\w+:6\.11\.)", target):
                section = "timber-design"
            elif re.match(r"bnbc:2020:(?:p06:(?:chapter:4:|\w+:6\.4\.)|p07:chapter:1:clause:1\.5\.4$)", target):
                section = "bamboo"
            elif target.startswith("bnbc:2020:p07:table:7.3.1:"):
                section = "formwork"
        if section not in STRUCTURE_FILE_TOPICS:
            raise ValueError(f"Unknown structural file topic: {section}")
        grouped[section].append(route)
    for section, title in STRUCTURE_FILE_TOPICS.items():
        if section in grouped:
            yield section, title, grouped[section]


def structure_guide_sections(section, routes):
    groups = STRUCTURE_GUIDE_GROUPS.get(section, ())
    if not groups:
        return
    categorized = defaultdict(list)
    for route in routes:
        key = next(key for key, _, pattern in groups if re.search(pattern, route["label"], re.I))
        categorized[key].append(route)
    for key, title, _ in groups:
        if key in categorized:
            yield key, title, categorized[key]


def fire_file_sections(routes):
    grouped = defaultdict(list)
    for route in routes:
        target = route["targets"][0]
        if target.startswith("related-dhaka-imarat-nirman-bidhimala-2008:"):
            section = "dhaka-rules"
        elif re.match(r"bnbc:2020:p04:(?:chapter:3:clause:3\.5\.|table:4\.3\.1:)", target):
            section = "loads"
        elif re.match(r"bnbc:2020:(?:p04:(?:chapter:3:clause:3\.1[0-3](?:[:.]|$)|table:4\.3\.[567]:)"
                      r"|p03:chapter:1:clause:1\.14\.5\.2$)", target):
            section = "stairs"
        elif re.match(r"bnbc:2020:(?:p04:(?:chapter:[12]:|table:4\.[12]\.)|p03:)", target):
            section = "protection"
        else:
            section = "exits"
        grouped[section].append(route)
    for section, title in FIRE_FILE_TOPICS.items():
        if section in grouped:
            yield section, title, grouped[section]


def service_file_sections(routes):
    grouped = defaultdict(list)
    for route in routes:
        target = route["targets"][0]
        if target.startswith("bnbc:2020:p03:"):
            section = "runoff"
        elif target.startswith("related-dhaka-imarat-nirman-bidhimala-2008:"):
            section = "dhaka-rules"
        elif re.match(r"bnbc:2020:p08:table:8\.1\.(?:[1-4]|10|20):", target):
            section = "lighting"
        elif re.match(r"bnbc:2020:p08:(?:chapter:1:clause:1\.3\.33\.|equation:8\.1\.1:|"
                      r"table:8\.1\.27\(|figure:8\.1\.[34](?:\(|:))", target):
            section = "lightning"
        elif match := re.match(r"bnbc:2020:p08:(?:chapter:(\d+):|\w+:8\.([\dA-Z]+)\.)", target):
            section = PART_VIII_SERVICE_GROUPS.get(match[1] or match[2], "power")
        else:
            raise ValueError(f"Unknown building-services file topic for {target}")
        grouped[section].append(route)
    for section, title in SERVICE_FILE_TOPICS.items():
        if section in grouped:
            yield section, title, grouped[section]


DAP_TOKENS = {"ড্যাপ", "ড্যাপে", "ড্যাপের", "ডিএপি", "ডিএপির", "ডিএপিতে"}


def matching_routes(query, routes, tokens):
    def phrase_tokens(value):
        return " " + " ".join("dap" if word in DAP_TOKENS else word for word in tokens(value)) + " "

    phrase = phrase_tokens(query)
    matches = [
        route for route in routes
        if all(any(phrase_tokens(term) in phrase for term in group)
               for group in route["terms"])
        and not any(phrase_tokens(term) in phrase for term in route.get("exclude_terms", ()))
        and (not route.get("occupancy_targets") or travel_scope_codes(query))
        and (not route.get("species_targets") or named_species_targets(query, route["species_targets"]))
    ]
    return sorted(matches, key=route_specificity, reverse=True)


def route_specificity(route):
    return (not route.get("fallback", False), bool(route.get("occupancy_targets") or route.get("species_targets")),
            len(route["terms"]))


TRAVEL_CODE = r"\b[A-Z][0-9]?\b"
TRAVEL_SCOPE = re.compile(
    rf"\b(?:occupanc(?:y|ies)(?:\s+(?:group|code|class)(?:s|es)?)?|groups?)\s+"
    rf"({TRAVEL_CODE}(?:\s*(?:,|/|\band\b|\bor\b)\s*(?!a\b){TRAVEL_CODE})*)"
    rf"|\b({TRAVEL_CODE})\s+occupanc(?:y|ies)\b", re.I,
)


def travel_scope_codes(query):
    return list(dict.fromkeys(code.upper() for match in TRAVEL_SCOPE.finditer(query)
                              for code in re.findall(TRAVEL_CODE, match[1] or match[2], re.I)))


def timber_name_key(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


def named_species_targets(query, aliases):
    phrase = " " + timber_name_key(query) + " "
    groups = [tuple(targets) for name, targets in aliases.items() if f" {name} " in phrase]
    specific = {targets[0] for targets in groups if len(targets) == 1}
    return list(dict.fromkeys(record for targets in groups
                              if len(targets) == 1 or specific.isdisjoint(targets) for record in targets))


LOAD_NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d{1,5})"
LOAD_RANGE = rf"({LOAD_NUMBER})(?:\s*(?:-|–|to|and|or)\s*({LOAD_NUMBER}))?"
OCCUPANT_COUNT = re.compile(
    rf"\boccupant load(?:\s+of)?\s+{LOAD_RANGE}(?![\w.,])|"
    rf"(?<![\w.,]){LOAD_RANGE}\s+(?:occupants?|people|persons?|students|pupils)\b", re.I,
)
SLOPE_PERCENT = re.compile(
    r"(?<![\w.])(?:(>=|<=|[<>≥≤]|\b(?:above|over|more than|at least|below|under|less than|at most)\b)\s*)?"
    r"([+-]?\d+(?:\.\d+)?)(?:\s*(?:[-–]|\bto\b)\s*(\d+(?:\.\d+)?))?\s*(?:%|percent\b)",
    re.I,
)
CELSIUS_NUMBER = r"(?<![\w.,+\-])([+-]?\d{1,5}(?:\.\d+)?)(?![\w.])"
CELSIUS_UNIT = r"\s*(?:°\s*C\b|℃|degrees?\s+Celsius\b|degrees?\s+C\b|Celsius\b)"
CELSIUS_POINT = re.compile(CELSIUS_NUMBER + CELSIUS_UNIT, re.I)
CELSIUS_INTERVAL = re.compile(
    CELSIUS_NUMBER + r"\s*(?:[-–]|\b(?:and|or|to|through)\b)\s*[+-]?\d+(?:\.\d+)?" + CELSIUS_UNIT
    + r"|(?:[<>≤≥]|\b(?:above|below|over|under|at least|at most|more than|less than)\b)\s*"
    + CELSIUS_NUMBER + CELSIUS_UNIT, re.I,
)


def slope_band_applies(lower, upper, slope, comparison):
    if comparison in {">", "above", "over", "more than"}:
        return upper is None or upper > slope
    if comparison in {">=", "≥", "at least"}:
        return upper is None or upper >= slope
    if comparison in {"<", "below", "under", "less than"}:
        return lower < slope
    if comparison in {"<=", "≤", "at most"}:
        return lower < slope or (lower == slope and upper is not None)
    return slope > lower if upper is None else lower <= slope <= upper


def select_route_targets(query, route):
    targets, detail = route["targets"], route.get("detail")
    if rows := route.get("temperature_targets"):
        temperatures = {Decimal(value) for value in CELSIUS_POINT.findall(query)}
        if len(temperatures) != 1 or CELSIUS_INTERVAL.search(query):
            return targets, detail
        temperature, = temperatures
        if temperature == temperature.to_integral_value() and (row := rows.get(str(int(temperature)))):
            return [row], None
        return targets, "This temperature has no exact printed row. Check the table and its interpolation provision."
    if route.get("slab_support_cases"):
        cases = re.findall(r"\bcase\s+(\d+)\b", query, re.I)
        if (len(set(cases)) == 1 and cases[0] in "123456789" and len(cases[0]) == 1
                and not re.search(r"\bcase\s+\d+\s*(?:,|[-–]|\b(?:and|or|to|through)\b)\s*\d", query, re.I)):
            return [f"{target}:case:{cases[0]}" for target in targets], detail if len(targets) > 1 else None
        return targets, detail
    if occupancy_targets := route.get("occupancy_targets"):
        codes = travel_scope_codes(query)
        if missing := [code for code in codes if code not in occupancy_targets]:
            return targets, (f"Table 4.3.8 has no row for {', '.join(missing)}. "
                             "Confirm the applicable printed occupancy class.")
        selected = list(dict.fromkeys(occupancy_targets[code] for code in codes))
        if len(selected) > 1:
            detail = "Which occupancy applies to the area served by this exit path?"
        return selected or targets, detail
    if species := route.get("species_targets"):
        selected = named_species_targets(query, species)
        if len(selected) > 1:
            detail = "Which printed botanical name identifies the timber being used?"
        elif not re.search(r"\bstress(?:es)?\b", query, re.I):
            detail = None
        return selected or targets, detail
    if bounds := route.get("slope_bounds"):
        readings = {(comparison.lower(), float(value), upper) for comparison, value, upper in SLOPE_PERCENT.findall(query)}
        if len(readings) != 1:
            return targets, detail
        (comparison, slope, range_end), = readings
        if range_end:
            return targets, detail
        selected = [target for target, (lower, upper) in zip(targets, bounds, strict=True)
                    if slope_band_applies(lower, upper, slope, comparison)]
        if not selected:
            return targets, "The table gives no coefficient for the stated slope of this surface."
        if len(selected) > 1:
            if comparison:
                return selected, "The stated slope range intersects multiple printed bands. Identify the design slope."
            return selected, "Two printed slope bands include this endpoint. The table gives no precedence."
        return selected, None
    if not (bounds := route.get("occupant_load_bounds")):
        return targets, detail
    counts = {int(number.replace(",", "")) for group in OCCUPANT_COUNT.findall(query) for number in group if number}
    if not counts:
        return targets, detail
    applicable = [target for target, (minimum, maximum) in zip(targets, bounds, strict=True)
                  if minimum <= min(counts) and max(counts) <= maximum]
    if applicable:
        return applicable, None
    if min(counts) < 1 or max(counts) > max(upper for _, upper in bounds):
        return targets, "The supplied educational rows cover occupant loads from 1 through 250. Check the general egress-width provisions for the stated load."
    return targets, detail


def routes_by_file_topic(routes):
    grouped = defaultdict(list)
    for route in sorted(routes, key=route_specificity, reverse=True):
        topic = route.get("file_topic", "other")
        if topic not in FILE_TOPICS:
            raise ValueError(f"Unknown governing file topic: {topic}")
        grouped[topic].append(route)
    for topic, title in FILE_TOPICS.items():
        if topic in grouped:
            yield topic, title, grouped[topic]
