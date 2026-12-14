"""Select supplied Dhaka Rule 51 plot bands without deriving an allowable FAR."""
from bisect import bisect_left
from decimal import Decimal
import re


RULE51_SURFACE = "related-dhaka-imarat-nirman-bidhimala-2008:rule:51:table:"
AREA_LIMITS = (134, 201, 268, 335, 402, 469, 536, 603, 670, 804, 938, 1072, 1206, 1340)
KATHA_LIMITS = (2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20)

NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
PLOT = r"(?:plot(?:\s+(?:area|size))?|প্লট(?:ের আ[য়য়]তন)?)"
AREA_UNIT = r"(?:m²|m2|sq\.?\s*m|square\s+met(?:er|re)s?|বর্গ\s*মিটার|katha|কাঠা)"
METRE = r"(?:m|met(?:er|re)s?|মিটার)"
ROAD = r"(?:road|street|রাস্তা)"
PLOT_PATTERNS = (
    re.compile(rf"(?<!\w){PLOT}\s*(?:of\s+|is\s*|:\s*)?(?P<value>{NUMBER})\s*(?P<unit>{AREA_UNIT})(?!\w)", re.I),
    re.compile(rf"(?<![\w.,–-])(?P<value>{NUMBER})\s*(?P<unit>{AREA_UNIT})\s+{PLOT}(?!\w)", re.I),
)
ROAD_PATTERNS = (
    re.compile(rf"(?<!\w){ROAD}(?:\s+width)?\s*(?:of\s+|is\s*|:\s*)?(?P<value>{NUMBER})\s*{METRE}(?!\w|²)", re.I),
    re.compile(rf"(?<![\w.,–-])(?P<value>{NUMBER})\s*-?\s*{METRE}(?!\w|²)(?:\s+wide)?\s+{ROAD}(?!\w)", re.I),
)


def far_schedule_selection(query, table_id):
    if not re.fullmatch(re.escape(RULE51_SURFACE) + r"3\([a-f]\)", table_id):
        return (), None
    areas = {
        (Decimal(m["value"].replace(",", "")), m["unit"].casefold() in {"katha", "কাঠা"})
        for pattern in PLOT_PATTERNS for m in pattern.finditer(query)
    }
    if len(areas) != 1:
        return (), None
    area, katha = areas.pop()
    if area <= 0:
        return (), None
    widths = {
        Decimal(m["value"].replace(",", ""))
        for pattern in ROAD_PATTERNS for m in pattern.finditer(query)
        if Decimal(m["value"].replace(",", "")) > 0
    }
    detail = None
    ordinals = [bisect_left(KATHA_LIMITS if katha else AREA_LIMITS, area) + 1]
    if len(widths) != 1:
        detail = "Confirm the adjoining road width to check any-area options, coverage and the FAR adjustments."
    elif (width := widths.pop()) == 18 or width >= 24:
        ordinals.append(17 if width >= 24 else 16)
        detail = "Compare the plot-area and any-plot options under Rule 51(14). Check the applicable road-width conditions."
    elif 18 < width < 24:
        detail = "Check the intermediate road-width conditions in Rule 51(11) and any applicable Rule 51(14) alternative."
    return tuple(f"{table_id}:source-row:{ordinal:03}" for ordinal in ordinals), detail
