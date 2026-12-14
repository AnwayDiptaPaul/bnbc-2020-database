"""Build the proposed release's common subject navigation and compact SQLite index."""
import argparse
from collections import defaultdict, deque
from contextlib import closing
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
from posixpath import relpath
import re
from shutil import copyfile, disk_usage
import sqlite3
import sys
import unicodedata

from .ingest import digest
from .governing_routes import (
    CELSIUS_POINT, fire_file_sections, foundation_file_sections, matching_routes, route_specificity, routes_by_file_topic,
    select_route_targets, service_file_sections, structure_file_sections, structure_guide_sections, timber_name_key,
)
from .dhaka_far_selector import RULE51_SURFACE, far_schedule_selection
from .dap_selectors import selector_from_query, selector_pointer, subregion_map_selector
from .occupancy_matrix import matrix_pair_records, mentioned_occupancies, pair_evidence
from .revision_pointer import validated, verify_payload

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
BUILDING_RULES_SOURCE = "related-dhaka-imarat-nirman-bidhimala-2008"
PWD_RATE_SOURCE = "related-PWDSoR2022-Revised-2.3.23-Website"
STRUCTURE_PLAN_SOURCE = "related-Dhaka Structure Plan"
GRID_INDEX_SOURCE = "related-Dhaka Green Index Map"
RS_SHEET_SOURCE = "related-Map(RS)"
TABLE_REFERENCE_GROUPS = {
    "3.2.5": (3, ("3.2.5(a)", "3.2.5(b)", "3.2.5(c)"),
              "Select physical hazards, health hazards, or the number and location of control areas."),
    "6.10.14": (6, ("6.10.14a", "6.10.14b"),
                "Select fatigue design parameters or the illustrated connection detail that applies."),
}
PARTS = {roman: number for number, roman in enumerate("I II III IV V VI VII VIII IX X".split(), 1)}
QUERY_STOP = frozenset(
    "a an and are as at be been by can could did do does for from has have how i in is it of on or should "
    "than that the their this to under was were what when where which who will with would you your "
    "বিষয়ে সম্পর্কে কোন কী হবে থেকে এবং ও এর".split()
)
CONTEXT_KINDS = {"unit", "source_page", "related_source_page", "planning_source_page", "table_reference", "planning_context_candidate",
                 "rate_schedule_page", "source_example_dataset", "table_grid_candidate", "table_panel",
                 "table_illustration_context", "notation"}
NOTATION_REQUEST = r"\b(?:notation|symbols?)\b"
BUILD_INPUT_PATHS = (
    "manifests/source-library-v1.json", "manifests/lookup-inputs-v1.json",
    "schemas/lookup-record.schema.json",
    "manifests/part-vi-example-crosswalk.json", "manifests/lookup-source-annotations-v1.json",
    "manifests/part-vi-example-governing-links.json",
    "manifests/dhaka-2008-rule-46-setbacks.json", "tools/dhaka_setback_rule.py",
    "manifests/dhaka-2008-technical-provisions.json", "tools/dhaka_technical_provisions.py",
    "manifests/dhaka-2008-far-schedules.json", "tools/dhaka_far_schedules.py",
    "bnbc_pipeline/dhaka_far_selector.py",
    "manifests/dap-v1-far-rules-and-incentives.json", "tools/dap_far_evidence.py",
    "manifests/dap-v1-retention-depths.json",
    "manifests/dap-v1-building-use-classes.json",
    "manifests/dap-v1-industry-classes.json",
    "manifests/dap-v1-affordable-housing-sites.json",
    "manifests/dap-v1-far-appendices.json", "tools/dap_far_appendices.py",
    "manifests/dap-v1-airport-height-and-tdr.json", "tools/dap_height_evidence.py",
    "manifests/dap-v1-site-hazards.json", "tools/dap_site_hazard_evidence.py",
    "manifests/appendix-a-layout-anomalies.json", "tools/lookup_unnumbered_schedules.py",
    "manifests/bnbc-recovered-equations.json", "tools/lookup_recovered_equations.py",
    "manifests/bnbc-recovered-figures.json",
    "manifests/borehole-schedule-v1.json", "manifests/development-matrix-v2.json",
    "manifests/inspection-schedule-v1.json", "manifests/planning-reference-schedule-v1.json",
    "tools/borehole_schedule.py", "tools/development_matrix.py", "tools/inspection_schedule.py",
    "tools/planning_reference_schedule.py", "bnbc_pipeline/table_rows.py", "bnbc_pipeline/table_contract.py",
    "manifests/lookup-governing-routes.json",
    "manifests/lookup-clause-exceptions.json",
    "bnbc_pipeline/dap_selectors.py", "tools/dhaka_structure_policy_records.py",
    "manifests/dhaka-green-index-labels.json", "tools/lookup_map_labels.py",
    "manifests/exit-door-source-review.json",
    "manifests/part-iv-assembly-seating-structures.json",
    "manifests/lookup-equation-transcriptions.json",
    "manifests/lookup-structural-equations.json",
    "manifests/lookup-seismic-analysis-equations.json",
    "manifests/lookup-seismic-detail-equations.json",
    "manifests/lookup-wind-analysis-equations.json",
    "manifests/lookup-foundation-equations.json",
    "manifests/lookup-pile-equations.json",
    "manifests/lookup-drilled-shaft-equations.json",
    "manifests/lookup-machine-foundation-equations.json",
    "manifests/lookup-concrete-detail-equations.json",
    "manifests/lookup-concrete-member-equations.json",
    "manifests/lookup-concrete-flexure-shear-equations.json",
    "manifests/lookup-concrete-shear-reinforcement-equations.json",
    "manifests/lookup-structural-steel-equations.json",
    "manifests/lookup-prestress-ferrocement-and-imhoff-equations.json",
    "manifests/lookup-coastal-hazard-and-helicopter-equations.json",
    "manifests/lookup-timber-design-equations.json",
    "manifests/lookup-steel-member-compression-and-flexure-equations.json",
    "manifests/lookup-steel-flexural-shapes-equations.json",
    "manifests/lookup-steel-shear-and-member-interaction-equations.json",
    "manifests/lookup-steel-combined-loading-and-torsion-equations.json",
    "manifests/lookup-steel-weld-bolt-and-bearing-equations.json",
    "manifests/lookup-steel-hss-concentrated-connection-equations.json",
    "manifests/lookup-steel-fatigue-equations.json",
    "manifests/lookup-steel-hss-truss-connection-equations.json",
    "manifests/lookup-steel-hss-weld-and-moment-equations.json",
    "manifests/lookup-steel-analysis-and-ponding-equations.json",
    "manifests/lookup-steel-fire-bracing-and-seismic-equations.json",
    "manifests/lookup-masonry-allowable-stress-and-anchor-equations.json",
    "manifests/lookup-masonry-member-and-wall-equations.json",
    "manifests/lookup-composite-steel-concrete-equations.json",
    "manifests/lookup-concrete-torsion-shear-slabs-walls-and-tests-equations.json",
    "manifests/part-x-sign-table-structures.json",
    "manifests/lookup-companion-tables.json",
    "manifests/part-iv-egress-fire-table-structures.json",
    "manifests/bnbc-part-ii-permit-tables.json",
    "manifests/bnbc-part-iv-egress-capacity.json",
    "manifests/bnbc-part-iv-fire-materials.json",
    "manifests/bnbc-part-vii-demolition-protection.json",
    "manifests/bnbc-part-viii-lighting-quality.json",
    "manifests/bnbc-masonry-anchor-bolt-tables.json",
    "manifests/bnbc-foundation-construction-and-sampling-tables.json",
    "manifests/bnbc-construction-material-weight.json",
    "manifests/bnbc-basic-material-and-bamboo-tables.json",
    "manifests/bnbc-timber-defects-and-prestressing-tendons.json",
    "manifests/bnbc-seismic-drift-table.json",
    "manifests/bnbc-steel-bolt-hole-tables.json",
    "manifests/bnbc-timber-moisture-and-duration-tables.json",
    "manifests/bnbc-general-deflection-table.json",
    "manifests/bnbc-concrete-exposure-tables.json",
    "manifests/bnbc-roof-live-load-table.json",
    "manifests/bnbc-seismic-occupancy-category-tables.json",
    "manifests/bnbc-structural-occupancy-table.json",
    "manifests/bnbc-seismic-site-class-table.json",
    "manifests/bnbc-wind-importance-table.json",
    "manifests/bnbc-shallow-foundation-bearing-and-settlement.json",
    "manifests/bnbc-sanitary-waste-outlet-table.json",
    "manifests/bnbc-pile-safety-and-construction-tables.json",
    "manifests/bnbc-formwork-member-sizes.json",
    "manifests/bnbc-ceiling-fan-and-enclosure-sizes.json",
    "manifests/bnbc-ceramic-tile-mortar.json",
    "manifests/bnbc-wind-and-exit-door-tables.json",
    "manifests/part-iii-building-space-table-structures.json",
    "manifests/part-iii-site-access-table-structures.json",
    "manifests/part-iii-iv-fire-protection-table-structures.json",
    "manifests/part-iii-occupancy-separation-matrix.json",
    "manifests/part-iii-access-and-parking-table-structures.json",
    "manifests/part-vi-seismic-site-table-structures.json",
    "manifests/part-vi-concrete-strength-table-structures.json",
    "manifests/part-vi-slab-thickness-table-structure.json",
    "manifests/part-vi-masonry-bend-table-structure.json",
    "manifests/part-vi-structural-material-and-load-tables.json",
    "manifests/part-viii-lift-table-structures.json",
    "manifests/site-and-plumbing-table-structures.json",
    "manifests/part-vi-steel-shear-lag-table.json",
    "manifests/part-iii-energy-and-water-tables.json",
    "manifests/part-viii-ventilation-and-acoustics-tables.json",
    "manifests/part-viii-building-lighting-tables.json",
    "manifests/part-viii-outdoor-and-storage-lighting-tables.json",
    "manifests/part-viii-industrial-lighting-table.json",
    "manifests/part-viii-conditioned-ventilation-table.json",
    "manifests/community-facilities-and-hvac-design-tables.json",
    "manifests/part-viii-lightning-protection-tables.json",
    "manifests/part-viii-water-supply-and-storm-sizing-tables.json",
    "manifests/part-vi-coastal-flood-and-impact-tables.json",
    "manifests/part-vi-timber-bearing-table.json",
    "manifests/part-viii-sanitary-sizing-tables.json",
    "manifests/part-viii-domestic-water-demand-tables.json",
    "manifests/part-viii-pipe-materials-and-sanitary-standards.json",
    "manifests/part-viii-hvac-and-plumbing-design-tables.json",
    "manifests/part-viii-occupancy-plumbing-fixtures-table.json",
    "manifests/part-vi-seismic-steel-compactness-table.json",
    "manifests/part-vi-steel-fatigue-design-table.json",
    "manifests/bnbc-prose-table-references.json",
    "manifests/part-viii-building-acoustics-tables.json",
    "manifests/part-viii-electrical-demand-conduit-and-wire-tables.json",
    "manifests/part-vi-soil-classification-and-free-standing-stair-tables.json",
    "manifests/part-vi-timber-species-stress-table.json",
    "manifests/part-vi-steel-section-classification-tables.json",
    "manifests/part-vi-prestress-and-ferrocement-tables.json",
    "manifests/occupancy-egress-and-electrical-tables.json",
    "manifests/part-viii-electrical-load-structures.json",
    "manifests/lighting-continuation-overlay.json",
    "manifests/part-viii-substation-siting-review.json",
    "manifests/part-viii-electrical-table-continuations.json",
    "reports/full-build/part-viii-cables-earthing-original-review.json",
    "manifests/dap-riverbank-source-review.json",
    "manifests/dap-building-provisions.json",
    "manifests/dap-parking-table-structure.json",
    "manifests/dap-table-caption-locators.json",
    "tools/stage_full_lookup.ps1", "tools/assemble_dap_records.py", "tools/assemble_related_records.py",
    "manifests/pwd-revised-rate-notice-reading.json",
    "tools/assemble_bnbc_supplements.py", "tools/export_part_x_evidence.py",
    "tools/dap_riverbank_records.py",
    "tools/dap_building_provisions.py",
    "tools/dap_original_inventory.py",
    "tools/dap_reviewed_context.py",
    "tools/corpus_page_navigation.py",
    "tools/equation_source_layout.py",
    "tools/part_vi_example_structures.py",
    "tools/part_vi_figure_readings.py",
    "tools/occupancy_az_index.py",
    "tools/lift_glossary.py",
    "tools/steel_glossary.py",
    "tools/building_glossary.py",
    "tools/concrete_notation.py",
    "tools/steel_notation.py", "tools/load_glossary.py", "tools/chapter_glossaries.py",
    "tools/strut_tie_records.py", "manifests/part-vi-strut-tie-figures.json",
    "tools/load_notation.py", "tools/prestressed_glossary.py",
    "manifests/lookup-mixed-prose-boundaries.json",
    "tools/electrical_inspection_provisions.py",
    "tools/bengali_rules_layout.py",
    "tools/structured_table_rows.py",
    "tools/structured_table_sections.py",
    "tools/printed_governing_references.py",
    "tools/compact_governing_evidence.py",
    "bnbc_pipeline/release_records.py", "bnbc_pipeline/corpus_lookup.py", "bnbc_pipeline/revision_pointer.py",
    "tools/isolation_provisions.py", "tools/pipe_standard_references.py", "tools/timber_grouping.py",
    "tools/geotechnical_provisions.py",
    "tools/dap_end_matter.py", "tools/dap_zone_provisions.py", "tools/foundation_standard_references.py",
    "tools/dap_evidence_regions.py", "tools/dap_approval_provisions.py",
    "tools/dap_long_sections.py", "tools/dap_road_schedules.py", "tools/dap_facility_schedules.py",
    "tools/dap_appendix_records.py", "tools/dap_subregion_maps.py",
    "tools/dhaka_definition_regions.py",
    "tools/dap_schedule_tables.py",
    "tools/dap_glossary_records.py",
    "tools/concrete_test_provisions.py",
    "tools/official_flowcharts.py",
    "tools/accessibility_figure_panels.py",
    "tools/load_figure_panels.py",
    "bnbc_pipeline/occupancy_matrix.py", "bnbc_pipeline/governing_routes.py",
    "reports/full-build/e13-mandatory-source-case.json", "reports/full-build/bengali-rules-source-case.json",
    "reports/full-build/part-x-independent-inventory.json", "reports/full-build/pwd-dotted-source-review.json",
    "reports/full-build/part-ix-independent-inventory.json", "reports/full-build/part-ii-independent-inventory.json",
    "reports/full-build/priority-sparse-original-table-review.json",
    "reports/full-build/dap-volume-2-independent-first-batch.json",
    "reports/full-build/dap-volume-1-setback-adjacent-inventory.json",
    "reports/full-build/dap-volume-1-p0133-0143-inventory.json",
    "reports/full-build/dap-volume-1-p0160-0175-inventory.json",
    "reports/full-build/dap-volume-1-p0144-0159-inventory.json",
    "reports/full-build/dap-volume-1-p0176-0191-inventory.json",
    "reports/full-build/part-iv-p0017-0032-original-inventory.json",
    "reports/full-build/oversized-two-clauses-source-boundaries.json",
    "reports/full-build/part-iv-p0001-0016-independent-inventory.json",
    "reports/full-build/part-v-p0001-0016-original-inventory.json",
    "reports/full-build/part-v-terminology-original-inventory.json",
    "reports/full-build/part-vii-p0001-0016-independent-inventory.json",
    "reports/full-build/part-vii-p0017-0032-independent-inventory.json",
    "reports/full-build/part-vii-p0033-0048-independent-inventory.json",
    "reports/full-build/part-vii-p0049-0064-independent-inventory.json",
    "reports/full-build/part-vii-p0065-0080-independent-inventory.json",
    "reports/full-build/part-vii-p0081-0096-independent-inventory.json",
    "reports/full-build/part-vii-p0097-0112-independent-inventory.json",
    "reports/full-build/part-vii-p0113-0119-original-inventory.json",
    "reports/full-build/part-viii-p0001-0016-independent-inventory.json",
    "reports/full-build/part-viii-p0017-0032-independent-inventory.json",
    "reports/full-build/part-viii-p0033-0048-independent-inventory.json",
    "reports/full-build/part-viii-p0065-0080-independent-inventory.json",
    "reports/full-build/part-viii-p0049-0064-independent-inventory.json",
    "reports/full-build/part-iii-fire-hazard-panels-original-inventory.json",
    "reports/full-build/part-vi-deflection-panels-original-inventory.json",
    "manifests/part-viii-services-table-regions.json",
)


def tokens(value):
    value = unicodedata.normalize("NFC", value).casefold()
    cleaned = "".join(character if unicodedata.category(character)[0] in "LNM" else " "
                      for character in value)
    return cleaned.split()


STRUCTURAL_TOPICS = {
    "2": "loads", "3": "foundations", "4": "bamboo-structures", "5": "concrete-materials",
    "6": "reinforced-concrete-design", "7": "masonry-design", "8": "concrete-reinforcement-detailing",
    "9": "prestressed-concrete", "10": "steel-design", "11": "timber-design",
    "12": "ferrocement", "13": "steel-concrete-composite-design",
}
SERVICES_TOPICS = {
    "1": "electrical", "2": "heating-cooling-and-ventilation", "3": "building-acoustics",
    "4": "lifts-and-escalators", "5": "water-and-drainage", "6": "sanitary-drainage",
    "7": "rainwater-management", "8": "fuel-gas-supply",
}


def chapter_subject(record, boundaries):
    part = record.get("part")
    if part not in boundaries or record["kind"] in CONTEXT_KINDS or not record.get("pages"):
        return None
    page = record["pages"][0]
    chapter = next((chapter for start, chapter in boundaries[part] if page >= start), None)
    if part == 8:
        return SERVICES_TOPICS.get(chapter)
    if chapter == "6":
        title = record["title"]
        clauses = [target.rsplit(":", 1)[-1] for target in record.get("source_context_records", ())]
        if record["kind"] == "clause":
            clauses.append(str(record.get("printed_id", "")))
        if (any(clause.startswith(("6.3.15.", "6.4.")) for clause in clauses)
                or re.search(r"\b(?:flexur\w*|shear|torsion|t-beams?|doubly reinforced)\b", title, re.I)):
            return "concrete-flexure-and-shear"
        if re.search(r"\b(?:slabs?|deflections?|sustained-load)\b", title, re.I):
            return "concrete-slabs-and-deflection"
        if re.search(r"\b(?:columns?|compression[- ]members?|slenderness)\b", title, re.I):
            return "concrete-columns"
    return STRUCTURAL_TOPICS.get(chapter)


def subject(record, chapter_boundaries=None):
    if topic := record.get("engineering_topic"):
        return topic
    title = record["title"].casefold()
    if record["kind"] in {"definition", "abbreviation"}:
        return "terms-and-abbreviations"
    if record["kind"] == "notation":
        return "concrete-notation"
    if record["kind"] == "planning_map":
        return "maps-and-planning"
    if record.get("part") == 10:
        return "signs-and-outdoor-displays"
    if record["kind"] in {"rate_schedule_item", "rate_schedule_page"}:
        return "rates"
    if record["kind"] == "table_group" and title == "libraries":
        return "loads"
    chapter_topic = chapter_subject(record, chapter_boundaries or {})
    if record.get("part") == 8:
        if re.match(r"bnbc:2020:p08:(?:table:8\.[EHK]\.|figure:8\.D\.)", record["id"]):
            return "building-acoustics"
        if re.match(r"bnbc:2020:p08:table:8\.[AB]\.", record["id"]):
            return "electrical"
        if re.search(r"\b(?:lightning|air terminals?|lightning arresters?)\b", title):
            return "lightning-protection"
        if re.search(r"\b(?:illuminance|illumination|light fittings?)\b", title):
            return "lighting-design"
        if chapter_topic == "heating-cooling-and-ventilation" and re.search(
            r"\b(?:ventilation|outdoor air|fresh air|airflow|exhaust)\b", title
        ):
            return "ventilation-and-exhaust"
        if chapter_topic:
            return chapter_topic
    for name, pattern in (
        ("occupancy-and-construction-classification",
         r"\b(?:occupancy classifications? and fire ind(?:ex|ices)|classification of buildings by construction type)\b"),
        ("building-energy-efficiency", r"\b(?:shgc|solar heat gain|lighting power density|lighting occupancy sensors)\b"),
        ("setbacks", r"setbacks?|সেটব্যাক|\b(?:rear and side open space|plot separation|separation distance for buildings of unlimited height)\b"),
        ("site-layout-and-height", r"\b(?:interior courtyard|height limitations? based on road width|front road width and front open space)\b"),
        ("parking", r"\bparking\b|পার্কিং"),
        ("accessibility", r"\b(?:accessib(?:le|ility)|curb ramps?|gradient for changes in levels)\b"),
        ("flood-and-riverbank", r"\b(?:river[ -]?bank|flood(?:ing|plain)?)\b|নদীর তীর"),
        ("seismic", r"seismic|earthquake|\belastic response spectrum\b"),
        ("wind", r"\b(?:wind speed|wind loads?|wind pressures?|wind forces?|wind tunnel|velocity pressure)\b"),
        ("fire-and-egress", r"fire|egress|exit|occupant"),
        ("foundations", r"\b(?:foundations?|footings?|piles?|pile[- ]groups?|drilled shafts?|drilled piers?|bearing capacity)\b|পাইলিং"),
        ("permits-and-occupancy", r"permit|occupancy certificate|নকশা অনুমোদন|অনুমোদনপত্র"),
        ("maps-and-planning", r"\bmap\b|planning|জোন"),
        ("rates", r"schedule of rates|pwdsor|rate_schedule|\bpwd item\b"),
        ("water-and-drainage", r"\b(?:water supply|sanitary drainage|building sewer|plumbing|sewage|stormwater)\b"),
        ("electrical", r"\b(?:electrical|earthing|earth leads?|earth electrodes?|cables?|circuit breakers?|switchgear|wiring)\b"),
        ("lifts-and-escalators", r"\b(?:lifts?|elevators?|escalators?|moving walks?)\b"),
        ("alterations-and-change-of-use", r"\b(?:existing buildings?|change of (?:use|occupancy)|alterations?|adaptive reuse)\b"),
        ("site-safety", r"\b(?:worksite|construction safety|first[- ]aid|demolition safety|scaffolding)\b"),
    ):
        if re.search(pattern, title):
            return name
    if chapter_topic:
        return chapter_topic
    if re.search(r"\b(?:live[- ]load|loads?|loadings?)\b|stack rooms", title):
        return "loads"
    if record.get("part"):
        return f"bnbc-part-{record['part']:02}"
    if record["kind"] in {"planning_context", "planning_table", "planning_figure"}:
        return "maps-and-planning"
    if record["kind"] == "bengali_rule_locator":
        return "dhaka-building-rules"
    return "related-documents"


def topic_priority(record):
    if (record.get("mandatory_evidence") or record.get("notes") or record.get("source_panels") or record.get("structured_source")
            or record.get("schedule_rows") or record.get("table_structure") or record.get("table")
            or record.get("figure_reading", {}).get("excerpt")
            or record.get("review_status", "").startswith(("original_", "source_checked"))):
        return 0
    if record["kind"] in CONTEXT_KINDS or record["kind"].endswith("_candidate"):
        return 2
    return 1


def compact(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


def compact_evidence_record(record):
    result = dict(record)
    branches = record.get("rule_branches", ())
    if branches and record.get("text") == "\n".join(branch["text"] for branch in branches):
        result.pop("text")
    elif record.get("text") == record.get("title") and (record.get("table_structure") or record.get("table")):
        result.pop("text", None)
    if record.get("structured_clause", {}).get("covers_operative_text"):
        result.pop("text", None)
        result["full_record_file"] = record_path(record["id"])
    context = record.get("source_context", ())
    if (isinstance(context, list) and context and all(isinstance(entry, dict) and "record_id" in entry for entry in context)
            and record.get("source_context_records") == [entry["record_id"] for entry in context]):
        result.pop("source_context_records")
    return result


def incomplete_evidence_locator(result):
    detail = {"missing_detail": result["missing_detail"]} if result.get("missing_detail") else {}
    if choices := result.get("choices"):
        fields = ("id", "title", "citation", "review_status", "availability", "applicability", "project_details",
                  "definition_scope", "definition_preview", "focus")
        shortlist = []
        for choice in choices:
            item = {key: choice[key] for key in fields if key in choice}
            if warnings := pending_source_issues(choice):
                item["source_issues_pending"] = warnings
            shortlist.append(item)
        locator = {"shortlist": shortlist, **detail}
        if warnings := pending_source_issues(result):
            locator["source_issues_pending"] = warnings
        return locator
    record = result.get("record") or result.get("map_evidence") or result
    fields = ("id", "citation", "source", "source_sha256", "pages", "review_status", "availability")
    locator = {key: record[key] for key in fields if key in record}
    if "citation" not in locator and "review_status" not in locator:
        return detail
    if warnings := pending_source_issues(record):
        locator["source_issues_pending"] = warnings
    if governing := record.get("mandatory_evidence"):
        locator["governing_evidence_pending"] = len(governing)
    return {"evidence_locator": locator, **detail}


def bounded_output(result, revision, query, budget, *, part=None, kind=None, source=None, exact=False,
                   require_verified=False):
    serialized = compact(result)
    if budget is None:
        return serialized
    if budget < 128:
        raise ValueError("Token budget must be at least 128")
    try:
        import tiktoken
    except ImportError as exc:
        raise ValueError("Budgeted output requires the project's o200k_base tokenizer environment") from exc
    codec = tiktoken.get_encoding("o200k_base")
    token_count = len(codec.encode_ordinary(serialized))
    if token_count <= budget:
        return serialized
    record = result.get("record", {})
    if record:
        evidence = compact_evidence_record(record)
        if evidence != record:
            shorter = compact({**result, "record": evidence, "record_form": "compact"})
            shorter_count = len(codec.encode_ordinary(shorter))
            if shorter_count <= budget:
                return shorter
            token_count = min(shorter_count, token_count)
    record_id = (record.get("id") if result["status"] == "found" and "matrix_selection" not in record
                 and not result.get("missing_detail") else None)
    resume = {"revision_sha256": digest(revision / "manifest.json"), "query": record_id or query}
    if record_id or exact:
        resume["exact"] = True
    if not record_id and part is not None:
        resume["part"] = part
    if not record_id and kind:
        resume["kind"] = kind
    if not record_id and source:
        resume["source"] = source
    if require_verified:
        resume["require_verified"] = True
    reduced = {
        "status": "incomplete", "reason": "token_budget", "tokenizer": codec.name, "minimum_tokens": token_count,
        "original_status": result["status"], "numeric_use": "prohibited",
        "continue": resume,
    }
    if locator := incomplete_evidence_locator(result):
        located = compact({**reduced, **locator})
        if len(codec.encode_ordinary(located)) <= budget:
            return located
    warnings = locator.get("source_issues_pending", ()) or locator.get("evidence_locator", {}).get("source_issues_pending", ())
    if warnings:
        detail = {"missing_detail": locator["missing_detail"]} if locator.get("missing_detail") else {}
        warned = compact({**reduced, **detail, "source_issues_pending": warnings})
        if len(codec.encode_ordinary(warned)) <= budget:
            return warned
    if locator.get("missing_detail"):
        with_detail = compact({**reduced, "missing_detail": locator["missing_detail"]})
        if len(codec.encode_ordinary(with_detail)) <= budget:
            return with_detail
    if len(codec.encode_ordinary(compact(reduced))) > budget:
        reduced.pop("continue")
        reduced["action"] = "repeat with a larger budget"
    return compact(reduced)


def review_guard(result, require_verified):
    record = result.get("record") or result.get("map_evidence")
    if require_verified and result.get("choices"):
        return {**result, "choices": [{key: value for key, value in choice.items() if key != "definition_preview"}
                                      for choice in result["choices"]]}
    if not require_verified or not record:
        return result
    fields = ("id", "review_status", "source", "source_sha256", "pages")
    return {"status": "refused", "reason": "review_required", "revision_sha256": result.get("revision_sha256"),
            **{field: record.get(field) for field in fields}, "numeric_use": "prohibited",
            **summary_evidence_fields(record)}


def citation_pdf_pages(record):
    pages = record["pages"]
    anchor = record.get("occurrence_pdf_page")
    if anchor is None:
        return "–".join(str(page) for page in dict.fromkeys(pages))
    if record["kind"] == "table" and len(pages) == 2 and pages[0] < pages[1]:
        structure = record.get("table_structure", {})
        evidence_pages = {anchor, *(panel.get("pdf_page") for panel in record.get("source_panels", ())),
                          *structure.get("row_pdf_pages", ())}
        for section in structure.get("sections", ()):
            evidence_pages.update(section.get("row_pdf_pages", ()))
        if all(page in evidence_pages for page in range(pages[0], pages[1] + 1)):
            return f"{pages[0]}–{pages[1]}"
    return str(anchor)


def summary_evidence_fields(record):
    fields = ("citation", "availability", "source_issue", "source_issues", "source_observation",
              "unresolved_reference_scope", "unresolved_governing_references", "governing_reference_gaps", "source_anomalies",
              "unresolved_note_markers", "definition_scope", "applicability_conflict", "missing_text_pages")
    summary = {field: record[field] for field in fields if record.get(field)}
    for field in ("matrix_selection", "table", "table_structure"):
        evidence = record.get(field)
        if isinstance(evidence, dict):
            for key in ("source_observation", "source_anomalies", "source_caption_header_mismatch",
                        "source_numbering_issues", "source_symbol_review", "unresolved_note_markers"):
                if evidence.get(key):
                    summary.setdefault(key, evidence[key])
    return summary


def pending_source_issues(record):
    return sorted(summary_evidence_fields(record).keys() - {"citation", "availability", "definition_scope"})


def write_text(path, content):
    path.write_text(content, encoding="utf-8", newline="\n")


def write_generated(staging, target, content, reuse):
    data = content.encode("utf-8")
    if not reuse_payload_file(staging, target, sha256(data).hexdigest(), reuse):
        with target.open("xb") as output:
            output.write(data)


def governing_route_lines(routes, far_row_navigation, slab_case_navigation):
    for route in routes:
        if route.get("occupancy_targets"):
            links = "[Choose occupancy code](exit-travel-occupancies.md)"
        elif route.get("species_targets"):
            links = "[Choose printed species name](timber-species.md)"
        elif pointer := route.get("temperature_pointer"):
            links = f"[Choose a printed temperature](../{pointer})"
        elif route.get("slab_support_cases"):
            labels = route.get("target_labels", ["Choose support case"] * len(route["targets"]))
            links = " · ".join(
                f"[{link_label(label)}]({slab_case_navigation[target]})"
                for label, target in zip(labels, route["targets"], strict=True)
            )
        else:
            labels = route.get("target_labels", ["Evidence"] * len(route["targets"]))
            paths = [record_path(target) for target in route["targets"]]
            links = " · ".join(
                f"[{link_label(label)}](../{far_row_navigation.get(path, (path,))[0]})"
                for label, path in zip(labels, paths, strict=True)
            )
        detail = route.get("scope_exclusion") or route.get("detail")
        details = f" · {detail}" if detail else ""
        yield f"- {link_label(route['label'])} · {links}{details}"


def build_bindings(workspace):
    bindings = {path: digest(workspace / path) for path in BUILD_INPUT_PATHS}
    procedures = workspace / "build/full-source/procedures"
    for artifact in sorted([*procedures.glob("*.mmd"), procedures / "records.jsonl"]):
        bindings[artifact.relative_to(workspace).as_posix()] = digest(artifact)
    return bindings


def record_path(identifier):
    key = sha256(identifier.encode()).hexdigest()
    return f"records/{key[:2]}/{key}.json"


def link_label(value):
    return " ".join(value.split()).translate(str.maketrans({"[": "［", "]": "］"}))


def room_use_selector(record):
    return "\n".join([
        f"# {link_label(record['title'])} · {record['citation']}",
        "", record["selection_hint"], "",
        *(f"- [{link_label(choice['title'])}]({choice['file']})" for choice in record["choices"]), "",
    ])


def printed_key(value):
    return tuple(int(piece) if i % 2 else piece.casefold()
                 for i, piece in enumerate(re.split(r"(\d+)", value)))


def clause_subsections(owner, targets, clauses):
    parent = clauses[owner]
    items = []
    for identifier in targets:
        child = clauses.get(identifier)
        namespace, _, suffix = identifier.rpartition(".")
        if (not child or namespace != owner or not re.fullmatch(r"[0-9]+", suffix)
                or not child.get("pages")
                or child["source"] != parent["source"]
                or child["source_sha256"] != parent["source_sha256"]
                or child["printed_id"] != f"{parent['printed_id']}.{suffix}"):
            raise ValueError(f"Invalid subsection {identifier} for {owner}")
        items.append({"printed_id": child["printed_id"], "title": child["title"],
                      "pages": child["pages"], "file": record_path(identifier)})
    return sorted(items, key=lambda item: printed_key(item["printed_id"]))


def printed_pointer(part, kind, label):
    if not re.fullmatch(r"[a-z0-9]+(?:\.[a-z0-9]+)*(?:\([a-z0-9]+\))*", label, re.I):
        return None
    return f"ids/{part:02}/{kind}/{label.casefold().replace('(', '-').replace(')', '')}.md"


def related_pointer(source, kind, label):
    if kind == "rate_schedule_item" and source.startswith("related-PWDSoR"):
        scope, category = "pwd", "item"
    elif source == BUILDING_RULES_SOURCE and kind in {"bengali_rule_locator", "planning_provision"}:
        scope, category = "dhaka-rules", "rule"
    elif source == BUILDING_RULES_SOURCE and kind == "planning_table":
        scope, category = "dhaka-rules", "table"
    elif source == BUILDING_RULES_SOURCE and kind == "definition":
        scope, category = "dhaka-rules", "definition"
    elif source == STRUCTURE_PLAN_SOURCE and kind == "draft_planning_policy":
        scope, category = "structure-plan", "policy"
    elif source == GRID_INDEX_SOURCE and kind == "map_grid_label":
        scope, category = "dhaka-green-grid", "cell"
    elif source in {"related-DAP part 1", "related-DAP part 2"} and kind in {
        "planning_provision", "planning_provision_candidate", "planning_table", "planning_table_candidate",
        "planning_map", "planning_figure", "planning_appendix",
    }:
        scope = f"dap-v{source[-1]}"
        category = kind.removeprefix("planning_").removesuffix("_candidate")
    else:
        return None
    label = label.translate(BANGLA_DIGITS)
    pointer = printed_pointer(0, category, label)
    return pointer.replace("ids/00/", f"ids/{scope}/", 1) if pointer else None


def ranked_lexical_matches(query, words, scored, query_topic):
    related_scope = re.search(r"\b(?:dap|pwd|map|structure plan|dhaka|rate schedule)\b|[\u0980-\u09ff]", query, re.I)
    requested_kinds = set()
    for pattern, kinds in (
        (r"\b(?:figure|diagram|illustration)\b", ("figure",)),
        (r"\b(?:table|tabular|tabulate\w*)\b", ("table", "table_row", "table_panel", "planning_table")),
        (r"\b(?:definition|definitions|defined)\b", ("definition",)),
        (NOTATION_REQUEST, ("notation",)),
        (r"\b(?:equations?|formulae?|formulas?)\b", ("equation",)),
        (r"\b(?:workflow|flowchart)\b", ("derived_procedure",)),
    ):
        if re.search(pattern, query, re.I):
            requested_kinds.update(kinds)
    results = []
    for identifier, path, kind, part, score, title, aliases, excerpt, evidence_priority, topic in scored:
        if part is None and not related_scope:
            score *= 0.45
        if kind in CONTEXT_KINDS and kind not in requested_kinds:
            score *= 0.65
        if kind in requested_kinds:
            score *= 1.35
        if query_topic and query_topic == topic:
            score *= 1.2
        headings = set(tokens(title + " " + aliases)) & words
        matches = headings | (set(tokens(excerpt)) & words)
        score *= (1 + len(matches) / len(words)) * (1 + len(headings) / len(words))
        if evidence_priority == 0:
            score *= 1.08
        elif kind in {"table", "planning_table"} and not requested_kinds:
            score *= 0.8
        results.append((identifier, path, score, len(matches)))
    return sorted(results, key=lambda row: (row[2], row[0]))[:5]


def row_uses_link(edge, pages):
    return pages is None or edge["relation"] != "table_continuation_and_footnotes" or edge["pdf_page"] in pages


def mandatory_bundle(identifier, edges, row_owner=(None, None)):
    parent, required_pages = row_owner
    expanded = {identifier}
    included = set()
    pending = deque(edges.get(identifier, ()))
    result = []
    while pending:
        edge = pending.popleft()
        target = edge["record_id"]
        locator = (target, edge["pdf_page"], edge.get("text"))
        if target != identifier and locator not in included:
            included.add(locator)
            result.append(edge)
        if (target not in expanded and edge.get("include_dependencies", True)
                and edge.get("relation") != "alternate_equation_branch"):
            expanded.add(target)
            pending.extend(link for link in edges.get(target, ())
                           if target != parent or row_uses_link(link, required_pages))
    return result


def resolve_revision(path):
    path = path.resolve(strict=True)
    if path.is_dir():
        return path
    pointer = json.loads(path.read_text(encoding="utf-8"))
    if pointer["scope"] != "local discovery candidate":
        raise ValueError("Unsupported revision pointer")
    return validated(path, pointer["active"])


def revision_status(path, *, verify=False):
    selected = resolve_revision(path)
    manifest = selected / "manifest.json"
    metadata = json.loads(manifest.read_text(encoding="utf-8"))
    dirty = None
    if verify:
        try:
            verify_payload(selected)
        except (OSError, ValueError) as exc:
            dirty = str(exc)
    return {"scope": metadata["scope"], "mode": "local_pinned", "offline": True,
            "selection": "explicit_pointer" if path.is_file() else "explicit_directory",
            "selected_path": str(selected), "manifest_sha256": digest(manifest),
            "payload_sha256": metadata["payload_sha256"], "records": metadata["records"],
            "schema_version": metadata["schema_version"],
            "sources": {key: entry["sha256"] for key, entry in metadata.get("sources", {}).items()},
            "known_latest": None, "last_freshness_check": None,
            "local_integrity": ("dirty" if dirty else "verified") if verify else "unchecked",
            "integrity_error": dirty,
            "package_verification_stage": ("payload_mismatch" if dirty else "payload_verified") if verify else "manifest_located",
            "record_review": "per_record",
            "lookup_routes": {"sqlite": metadata.get("index"), "files": metadata.get("map")},
            "build_profile": metadata.get("build_profile")}


def reuse_payload_file(staging, target, checksum, reuse):
    if not reuse:
        return False
    prior, inventory = reuse
    name = target.relative_to(staging).as_posix()
    if checksum is None or inventory.get(name) != checksum:
        return False
    old = (prior / name).resolve()
    if not old.is_relative_to(prior) or not old.is_file() or digest(old) != checksum:
        return False
    target.hardlink_to(old)
    return True


def embedded_artifacts(value):
    if isinstance(value, dict):
        path, checksum = value.get("path"), value.get("sha256")
        if isinstance(path, str) and isinstance(checksum, str) and re.fullmatch(r"[0-9a-f]{64}", checksum):
            yield value
        for child in value.values():
            yield from embedded_artifacts(child)
    elif isinstance(value, list):
        for child in value:
            yield from embedded_artifacts(child)


def embedded_artifact_source(relative, checksum, layers, preferred_layer):
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or "\\" in relative or ":" in relative:
        raise ValueError(f"Unsafe embedded artifact path: {relative}")
    workspace = layers["source"].resolve()
    candidates = []
    for layer in dict.fromkeys((preferred_layer, "graphics", "grids", "text", "assets", "appendix")):
        if layer is None or layer == "source" or layer not in layers:
            continue
        base = layers[layer].resolve()
        if base.is_relative_to(workspace) and path.is_relative_to(base.relative_to(workspace)):
            candidates.append((layer, path.relative_to(base.relative_to(workspace))))
        candidates.append((layer, path))
    if path.parts[:2] == ("reports", "graphics-equation-review-v1"):
        candidates.extend((layer, Path("source-pages") / path.name) for layer in ("graphics", "grids") if layer in layers)
    if path.parts[:2] == ("reports", "development-matrix-v1") and "grids" in layers:
        candidates.append(("grids", Path("source-pages") / f"p06-{path.name}"))
    if len(path.parts) >= 3 and path.parts[0] == "reports" and path.parts[1] in {
        "appendix-a-reference-review", "development-matrix-v1", "graphics-equation-review-v1", "shear-limit-context-v1",
    }:
        candidates.append(("source", path))
    for layer, filename in candidates:
        base = layers[layer].resolve()
        source = (base / filename).resolve()
        if source.is_relative_to(base) and source.is_file() and digest(source) == checksum:
            return layer, filename.as_posix()
    raise ValueError(f"No matching embedded artifact for {relative}")


def copy_artifact(staging, layer, folder, relative, expected=None, *, reuse=None, check_space=None):
    base = folder.resolve()
    source = (base / relative).resolve(strict=True)
    if not source.is_relative_to(base) or not source.is_file():
        raise ValueError(f"Artifact path escapes layer {layer}: {relative}")
    target = staging / "content" / layer / source.relative_to(base)
    name = target.relative_to(staging).as_posix()
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        if reuse and expected is None and name in reuse[1]:
            expected = digest(source)
        if not reuse_payload_file(staging, target, expected, reuse):
            if check_space:
                check_space(source.stat().st_size)
            copyfile(source, target)
    if expected and digest(target) != expected:
        if digest(source) != expected:
            raise ValueError(f"Artifact digest mismatch: {layer}/{relative}")
        if check_space:
            check_space(source.stat().st_size)
        retry = target.with_name(target.name + ".retry")
        copyfile(source, retry)
        if digest(retry) != expected:
            raise ValueError(f"Artifact copy digest mismatch on retry: {layer}/{relative}")
        retry.replace(target)
        print(f"Recovered a staging copy that differed from its verified input: {layer}/{relative}", file=sys.stderr)
    return name


def build(output, inputs, layers, binding_receipt=None, *, min_free_bytes=0, reuse_assets_from=None):
    if output.exists():
        raise ValueError(f"Lookup revision already exists: {output}")
    reuse = None
    if reuse_assets_from:
        prior = reuse_assets_from.resolve(strict=True)
        workspace = layers["source"].resolve()
        if not prior.is_relative_to(workspace / "build"):
            raise ValueError("Asset reuse requires a completed package inside the project's build directory")
        previous_manifest = json.loads((prior / "manifest.json").read_text(encoding="utf-8"))
        inventory = prior / "payload-hashes.json"
        if digest(inventory) != previous_manifest["payload_sha256"]:
            raise ValueError("Reuse package payload inventory has changed")
        reuse = (prior, json.loads(inventory.read_text(encoding="utf-8")))
    inputs_by_name = {path.name: digest(path) for path in inputs}
    if len(inputs_by_name) != len(inputs):
        raise ValueError("Input streams must have distinct filenames")
    runtime_files = {}
    sources = {}
    edges = {}
    linked_extractions = defaultdict(list)
    example_tables = {}
    example_figures = {}
    chapter_boundaries = defaultdict(list)
    printed_governors = {}
    unresolved_governors = {}
    evidence_snapshots = {}
    governing_routes = []
    clause_exceptions = {}
    figure_reference_aliases = {}
    subsection_navigation = {}
    wind_aliases = {}
    child_ranges = defaultdict(list)
    indexed_coverage = {}
    steel_notation = defaultdict(list)
    notation_topics = set()
    if "source" in layers:
        from tools.corpus_page_navigation import page_navigation_entry, write_page_navigation
        from tools.compact_governing_evidence import (
            attach_printed_clause_evidence, attach_printed_table_evidence, compact_governing_evidence,
            evidence_snapshot, governing_reference_gaps, printed_clause_snapshots, small_coefficient_table, source_clause_snapshot,
        )
        from tools.printed_governing_references import (
            printed_governors, resolve_printed_governors, source_subparagraphs, transcribed_source_text,
        )

        bindings = build_bindings(layers["source"])
        if binding_receipt and bindings != json.loads(binding_receipt.read_text(encoding="utf-8")):
            raise ValueError("Build inputs changed after source preparation started")
        code_root = Path(__file__).resolve().parent
        runtime_files = {name: (code_root / name).read_bytes()
                         for name in ("__init__.py", "corpus_lookup.py", "governing_routes.py", "dap_selectors.py",
                                      "dhaka_far_selector.py", "ingest.py",
                                      "occupancy_matrix.py", "revision_pointer.py")}
        governing_routes = json.loads(
            (layers["source"] / "manifests/lookup-governing-routes.json").read_text(encoding="utf-8")
        )
        clause_exceptions = json.loads(
            (layers["source"] / "manifests/lookup-clause-exceptions.json").read_text(encoding="utf-8")
        )
        annotation_path = layers["source"] / "manifests/lookup-source-annotations-v1.json"
        if annotation_path.is_file():
            figure_reference_aliases = json.loads(annotation_path.read_text(encoding="utf-8")).get(
                "figure_reference_aliases", {}
            )
        library = json.loads((layers["source"] / "manifests/source-library-v1.json").read_text(encoding="utf-8"))
        sources = {entry["source_id"]: entry for entry in library["sources"]}
        placements = {}
        row_owners = {}
        travel_targets = defaultdict(dict)
        temperature_targets = defaultdict(dict)
        timber_targets = defaultdict(lambda: defaultdict(dict))
        extraction_targets = {}
        canonical_tables = defaultdict(list)
        illustration_groups = {}
        governor_records = []
        for path in inputs:
            with path.open(encoding="utf-8") as rows:
                for line in rows:
                    record = json.loads(line)
                    if record.get("numeric_use") != "prohibited":
                        raise ValueError(f"Discovery record exceeds its permitted use: {record['id']}")
                    original = sources[record["source"]]
                    if original["sha256"] != record["source_sha256"]:
                        raise ValueError(f"Evidence has the wrong source binding: {record['id']}")
                    pages = record.get("pages")
                    count = original.get("pdf_page_count")
                    if pages and count and not 1 <= min(pages) <= max(pages) <= count:
                        raise ValueError(f"Evidence pages are out of source bounds: {record['id']}")
                    placements[record["id"]] = (record["source"], record["source_sha256"], pages)
                    if alias := figure_reference_aliases.get(record["id"]):
                        if (record["kind"] != "figure" or not pages or alias["source_sha256"] != original["sha256"]
                                or not pages[0] <= alias["caption_pdf_page"] <= pages[-1]
                                or not 1 <= alias["reference_pdf_page"] <= count
                                or not printed_pointer(record["part"], "figure", alias["label"])):
                            raise ValueError(f"Figure alias has a stale source binding: {record['id']}")
                    if (record["kind"] == "notation"
                            and record.get("parent_record") == "bnbc:2020:p06:chapter:10:clause:10.1.2.1"):
                        for reference in set(record.get("first_use_references", ())):
                            if re.fullmatch(r"10(?:\.\d+)+", reference):
                                steel_notation[reference].append((record["id"], record["title"], pages[0]))
                    if (parent := record.get("parent_record")) and pages:
                        child_ranges[parent].append(record["id"])
                    if record["kind"] == "table" and record.get("part") == 6 and record.get("printed_id") == "6.2.8":
                        wind_table = record.get("table_structure", {})
                        if "row_aliases" in wind_table:
                            wind_aliases = {row[0]: aliases for row, aliases in
                                            zip(wind_table["rows"], wind_table["row_aliases"], strict=True)}
                    if record["kind"] == "table" and record.get("reference"):
                        canonical_tables[record["reference"]].append(record["id"])
                    if record["kind"] == "table_illustration_context":
                        illustration_groups[record["id"]] = record["target_reference"]
                    if record.get("part") in {6, 8} and record["kind"] == "unit" and pages:
                        unit = record.get("unit", {})
                        if unit.get("kind") == "chapter":
                            chapter_boundaries[record["part"]].append((pages[0], str(unit["official_id"])))
                        elif unit.get("kind") == "appendix":
                            chapter_boundaries[record["part"]].append((pages[0], "appendix"))
                    if record["kind"] in {"clause", "table", "equation", "figure"} and record.get("printed_id"):
                        governor_record = {key: record[key] for key in (
                            "id", "source", "source_sha256", "kind", "title", "printed_id", "pages",
                            "printed_governing_references",
                        ) if key in record}
                        reading = clause_exceptions.get(record["id"], {}).get("source_transcription")
                        paragraph_record = ({**record, "text": transcribed_source_text(record, reading)}
                                            if reading else record)
                        if reading and reading.get("reparse_governing_references"):
                            governor_record["printed_governing_references"] = printed_governors(paragraph_record)
                        if excerpts := source_subparagraphs(paragraph_record):
                            governor_record["source_subparagraphs"] = excerpts
                        if clause_snapshot := source_clause_snapshot(record):
                            governor_record["clause_snapshot"] = clause_snapshot
                        governor_records.append(governor_record)
                    if record.get("mandatory_evidence"):
                        edges[record["id"]] = record["mandatory_evidence"]
                    if snapshot := evidence_snapshot(record):
                        evidence_snapshots[record["id"]] = snapshot
                    if record["kind"] == "table_row" and (parent := record.get("parent")):
                        row_owners[record["id"]] = (parent, record.get("source_dependency_pages"))
                        for code in record.get("travel_occupancies", ()):
                            if code in travel_targets[parent]:
                                raise ValueError(f"Duplicate travel-path occupancy {code} for {parent}")
                            travel_targets[parent][code] = record["id"]
                        for name in record.get("species_names", ()):
                            timber_targets[parent][timber_name_key(name)][record["id"]] = record["title"]
                        if (temperature := record.get("temperature_c")) is not None:
                            key = str(temperature)
                            if key in temperature_targets[parent]:
                                raise ValueError(f"Duplicate printed temperature {key} for {parent}")
                            temperature_targets[parent][key] = record["id"]
                    if record["kind"] in {"source_example_dataset", "table_grid_candidate"}:
                        extraction_targets[record["id"]] = (record["target_occurrence"], record["kind"])
                    if table := record.get("source_matched_table"):
                        target_id = record["target_occurrence"]
                        if target_id in example_tables:
                            raise ValueError(f"Competing example transcriptions for {target_id}")
                        example_tables[target_id] = (record["id"], table)
                    if figure := record.get("source_matched_figure"):
                        target_id = record["target_occurrence"]
                        if target_id in example_figures:
                            raise ValueError(f"Competing example figure readings for {target_id}")
                        example_figures[target_id] = (record["id"], figure)
        if missing := figure_reference_aliases.keys() - placements.keys():
            raise ValueError(f"Figure aliases have missing targets: {sorted(missing)}")
        figure_labels = {(record["source"], record["printed_id"].casefold())
                         for record in governor_records if record["kind"] == "figure"}
        for identifier, alias in figure_reference_aliases.items():
            key = (placements[identifier][0], alias["label"].casefold())
            if key in figure_labels:
                raise ValueError(f"Figure alias conflicts in its source: {identifier} -> {alias['label']}")
            figure_labels.add(key)
        for parent, children in child_ranges.items():
            if parent not in placements:
                raise ValueError(f"Evidence parent is missing: {parent}")
            original, checksum, pages = placements[parent]
            bounds = list(pages or ())
            for child in children:
                child_source, child_checksum, child_pages = placements[child]
                if (child_source, child_checksum) != (original, checksum):
                    raise ValueError(f"Evidence child uses a different original from its parent: {child}")
                bounds.extend(child_pages)
            extent = [min(bounds), max(bounds)]
            if extent != pages:
                indexed_coverage[parent] = {"pdf_pages": extent, "child_count": len(children)}
        for route in governing_routes:
            for target in route["targets"]:
                if target not in placements:
                    raise ValueError(f"Governing route points to missing evidence: {target}")
                if route.get("slab_support_cases") and any(f"{target}:case:{case}" not in placements for case in range(1, 10)):
                    raise ValueError(f"Slab governing route is missing support cases: {target}")
            if route.pop("index_travel_occupancies", False):
                targets = dict(sorted(travel_targets[route["targets"][0]].items()))
                if not targets:
                    raise ValueError("The exit-travel route is missing indexed occupancy rows")
                route["occupancy_targets"] = targets
            if pointer := route.get("temperature_pointer"):
                target, = route["targets"]
                label = target.partition(":table:")[2].split(":")[0]
                if pointer != printed_pointer(6, "table", label) or not temperature_targets[target]:
                    raise ValueError(f"Missing temperature rows or invalid file pointer: {target}")
                route["temperature_targets"] = temperature_targets[target]
            if route.pop("index_timber_species", False):
                targets = dict(sorted(timber_targets[route["targets"][0]].items()))
                if not targets:
                    raise ValueError("The timber species route is missing indexed names")
                route["species_targets"] = targets
        subsection_owners = {identifier: reading["subsections"] for identifier, reading in clause_exceptions.items()
                             if reading.get("subsections")}
        if subsection_owners:
            subsection_records = {record["id"]: record for record in governor_records if record["kind"] == "clause"}
            subsection_navigation = {
                identifier: clause_subsections(identifier, targets, subsection_records)
                for identifier, targets in subsection_owners.items()
            }
        for identifier, reading in clause_exceptions.items():
            source, _, _ = placements[identifier]
            include_dependencies = reading.get("include_evidence_dependencies", True)
            required = edges.setdefault(identifier, [])
            evidence_sources = reading.get("evidence_sources", {})
            for target, kind, label, page, relation, description, *source_lines in reading["evidence"]:
                target_source, target_sha, _ = placements[target]
                if target_source != evidence_sources.get(target, source):
                    raise ValueError(f"Clause {identifier} expects a different source for {target}")
                required.append({
                    "record_id": target, "kind": kind, "printed_id": label, "source": target_source,
                    "source_sha256": target_sha, "pdf_page": page,
                    **({"printed_page": page + 3048} if target_source == "bnbc:2020:p06" else {}),
                    "relation": relation, "text": description, "review_status": "original_region_checked",
                    **({"include_dependencies": False} if not include_dependencies else {}),
                    **({"source_lines": source_lines[0]} if source_lines else {}),
                })
        for boundaries in chapter_boundaries.values():
            boundaries.sort(reverse=True)
        printed_governors, unresolved_governors = resolve_printed_governors(governor_records, record_path)
        for row, (parent, required_pages) in row_owners.items():
            if parent in edges:
                if placements[row][:2] != placements[parent][:2]:
                    raise ValueError(f"Table row and parent use different originals: {row}")
                inherited = (edge for edge in edges[parent] if row_uses_link(edge, required_pages))
                edges[row] = [*edges.get(row, ()), *inherited]
        for target, (_, table) in example_tables.items():
            if table.get("mandatory_evidence"):
                edges.setdefault(target, []).extend(table["mandatory_evidence"])
            if target not in evidence_snapshots and (
                snapshot := small_coefficient_table(table["structure"], "prohibited", "independent_use_review_pending")
            ):
                evidence_snapshots[target] = snapshot
        for identifier, reference in illustration_groups.items():
            original, source_sha, pages = placements[identifier]
            owners = [
                target for target in canonical_tables[reference]
                if placements[target][:2] == (original, source_sha)
                and max(placements[target][2][0], pages[0]) <= min(placements[target][2][-1], pages[-1])
            ]
            if len(owners) != 1:
                raise ValueError(f"Illustration group needs one canonical table on the same source pages: {identifier}")
            extraction_targets[identifier] = (owners[0], "table_illustration_context")
        for identifier, (target_id, kind) in extraction_targets.items():
            location = placements[identifier]
            target = placements.get(target_id)
            if (target is None or target[:2] != location[:2] or not target[2] or not location[2]
                    or max(target[2][0], location[2][0]) > min(target[2][-1], location[2][-1])):
                raise ValueError(f"Supplemental extraction and target do not share a source page: {identifier}")
            linked_extractions[target_id].append({
                "record_id": identifier, "file": record_path(identifier), "kind": kind,
            })
        for origin, required in edges.items():
            for edge in required:
                edge.setdefault("review_status", "unreviewed")
                target = placements.get(edge["record_id"])
                if (target is None or target[:2] != (edge["source"], edge["source_sha256"])
                        or not target[2] or not min(target[2]) <= edge["pdf_page"] <= max(target[2])):
                    raise ValueError(
                        f"{origin} links to {edge['record_id']} on PDF page {edge['pdf_page']}, "
                        "but the target is absent or has a different source or page range"
                    )
        clause_snapshots = printed_clause_snapshots(
            governor_records, set(edges) | set(printed_governors) | set(unresolved_governors) | set(clause_exceptions),
        )
        for identifier, references in unresolved_governors.items():
            covered = {(edge["source"], edge.get("kind"), str(edge.get("printed_id", "")).casefold())
                       for edge in mandatory_bundle(identifier, edges, row_owners.get(identifier, (None, None)))}
            unresolved_governors[identifier] = [edge for edge in references
                                               if edge["status"] not in {"printed_target_unresolved", "printed_subparagraph_unresolved"}
                                               or (edge.get("target_source", placements[identifier][0]),
                                                   edge["kind"], edge["printed_id"].casefold()) not in covered]
    staging = output.with_name(output.name + ".building")
    staging.mkdir(parents=True, exist_ok=False)

    def check_free_space(next_bytes=0):
        if min_free_bytes and disk_usage(staging).free < min_free_bytes + next_bytes:
            raise OSError(f"Staging {output.name} would use the reserved free space on {staging.resolve().anchor}")

    check_free_space()

    def stage_artifact(layer, filename, expected=None):
        return copy_artifact(staging, layer, layers[layer], filename, expected,
                             reuse=reuse, check_space=check_free_space if min_free_bytes else None)

    def write_lookup_file(path, content):
        write_generated(staging, path, content, reuse)

    (staging / "index").mkdir()
    (staging / "topics").mkdir()
    (staging / "records").mkdir()
    subjects = defaultdict(list)
    original_pages = defaultdict(list)
    source_navigation = bool(sources and binding_receipt)
    part_identifiers = defaultdict(list)
    related_identifiers = defaultdict(list)
    far_row_navigation = {}
    wind_locations = {}
    entry_points = {}
    matrix_pointers = {}
    alias_targets = []
    artifact_bindings = {}
    embedded_artifact_paths = {}
    count = 0
    with closing(sqlite3.connect(staging / "index/search.sqlite")) as db, (staging / "index/records.jsonl").open("w", encoding="utf-8", newline="\n") as registry:
        db.executescript("""
            CREATE TABLE record (id TEXT PRIMARY KEY, ref TEXT, kind TEXT, part INTEGER, printed_id TEXT, path TEXT NOT NULL);
            CREATE INDEX by_reference ON record(ref, kind, part);
            CREATE INDEX by_printed_id ON record(printed_id, kind, part);
            CREATE TABLE identity_alias (alias TEXT, id TEXT, PRIMARY KEY(alias,id));
            CREATE TABLE record_digest (id TEXT PRIMARY KEY, sha256 TEXT NOT NULL);
            CREATE TABLE record_source (id TEXT PRIMARY KEY, source TEXT NOT NULL);
            CREATE TABLE record_priority (id TEXT PRIMARY KEY, priority INTEGER NOT NULL);
            CREATE VIRTUAL TABLE search USING fts5(id UNINDEXED, topic, title, body, aliases, tokenize="unicode61 categories 'L* N* M* Co'");
        """)
        with db:
            for path in inputs:
                with path.open(encoding="utf-8") as source:
                    for line in source:
                        record = json.loads(line)
                        layer = record.pop("artifact_layer", None)
                        aliases = record.pop("aliases", ())
                        identity_aliases = record.pop("identity_aliases", ())
                        search_title = record.pop("search_title", record["title"])
                        search_text = record.pop("search_text", record.get("text", ""))
                        artifact_hashes = record.pop("artifact_sha256", {})
                        if layer in layers:
                            record["artifacts"] = {
                                role: stage_artifact(layer, path, artifact_hashes.get(role))
                                for role, path in record.get("artifacts", {}).items()
                            }
                            for role, path in record["artifacts"].items():
                                if role in artifact_hashes:
                                    artifact_bindings[path] = artifact_hashes[role]
                        if "figures" in layers:
                            for visual in (*record.get("figures", ()), *record.get("source_panels", ())):
                                visual["webp"] = stage_artifact("figures", visual["webp"], visual["sha256"])
                                artifact_bindings[visual["webp"]] = visual["sha256"]
                        identifier = record["id"]
                        if alias := figure_reference_aliases.get(identifier):
                            identity_aliases = sorted(set(identity_aliases) | {alias["label"].casefold()})
                            record["figure_reference_alias"] = {
                                "label": alias["label"], "pdf_page": alias["reference_pdf_page"],
                            }
                        if record["kind"] == "figure" and sources:
                            record["source_pdf"] = f"content/source/{sources[record['source']]['path']}"
                            if not record["review_status"].startswith("original_"):
                                record["use_full_source_page"] = True
                        if (missing_pages := record.get("missing_text_pages")) and identifier.startswith("dap:"):
                            source_prefix = identifier.split(":pdf:", 1)[0].split(":appendix:", 1)[0]
                            fallback = []
                            for page in dict.fromkeys(missing_pages):
                                page_id = f"{source_prefix}:pdf:{page:04d}"
                                expected = (record["source"], record["source_sha256"], [page, page])
                                if placements.get(page_id) != expected:
                                    raise ValueError(f"{identifier} has no bound DAP source page for PDF {page}")
                                fallback.append({"pdf_page": page, "file": record_path(page_id)})
                            record["missing_text_source_pages"] = fallback
                        if coverage := indexed_coverage.get(identifier):
                            record["indexed_source_coverage"] = coverage.copy()
                            if reference_topic := record.get("reference_topic"):
                                record["indexed_source_coverage"]["topic_file"] = f"topics/{reference_topic}.md"
                        if not record.get("title"):
                            record["title"] = f"§{record['printed_id']}"
                        if clause_exception := clause_exceptions.get(identifier):
                            aliases = [*aliases, *clause_exception["aliases"]]
                            record["project_details"] = clause_exception["project_details"]
                            if observation := clause_exception.get("source_observation"):
                                record["source_observation"] = observation
                            if reading := clause_exception.get("source_transcription"):
                                search_text = record["text"] = transcribed_source_text(record, reading)
                                record["transcribed_lines"] = [
                                    {"pdf_page": region["pdf_page"], "line": number}
                                    for region in reading.get("regions", (reading,))
                                    for number, _, _ in region["lines"]
                                ]
                            if context := clause_exception.get("source_context_records"):
                                record["source_context_records"] = context
                            if structured := clause_exception.get("structured_clause"):
                                record["structured_clause"] = structured
                        if subsections := subsection_navigation.get(identifier):
                            record["subsections"] = subsections
                        if record.get("part") and not record.get("citation"):
                            label = record.get("printed_id") or record.get("table_id")
                            if label is None and record["kind"] == "table_row":
                                label = (record.get("parent") or "").partition(":table:")[2].split(":", 1)[0]
                            if label and record.get("pages"):
                                object_type = {"table": "Table ", "table_row": "Table ", "figure": "Figure ",
                                               "equation": "Equation ", "clause": "§"}.get(record["kind"], "")
                                pages = citation_pdf_pages(record)
                                gazette = f" (Gazette {record['printed_page']})" if record.get("printed_page") else ""
                                record["citation"] = f"BNBC 2020 Part {record['part']}, {object_type}{label}, PDF {pages}{gazette}"
                        record.pop("source_dependency_pages", None)
                        record.pop("printed_governing_references", None)
                        if identifier in example_tables:
                            aliases = [*aliases, *example_tables[identifier][1].get("aliases", ())]
                        if identifier in example_tables and record["kind"] == "table" and not (
                            record.get("table_structure") or record.get("reviewed_table")
                            or record.get("source_panels")
                        ):
                            example_id, table = example_tables[identifier]
                            record["table_structure"] = table["structure"]
                            record["structured_source"] = {
                                "record_id": example_id, "file": record_path(example_id), "pdf_pages": table["pages"],
                            }
                            record["availability"] = "source_matched_example_transcription"
                            record["pages"] = [min(*record["pages"], *table["pages"]),
                                               max(*record["pages"], *table["pages"])]
                            headings = table["structure"].get("columns", ())
                            if isinstance(headings, list):
                                search_text += " " + " ".join(value for value in headings if isinstance(value, str))
                        if identifier in example_figures:
                            if record["kind"] != "figure":
                                raise ValueError(f"Example figure reading targets another object type: {identifier}")
                            example_id, reading = example_figures[identifier]
                            record["figure_reading"] = {
                                **reading, "record_id": example_id, "file": record_path(example_id),
                            }
                            search_text += " " + " ".join(compact(value)
                                for key, value in reading["excerpt"].items()
                                if key in ("depicted", "details", "scope", "applicability"))
                        if identifier in edges:
                            record["mandatory_evidence"] = compact_governing_evidence(
                                mandatory_bundle(identifier, edges, row_owners.get(identifier, (None, None))),
                                edges[identifier], evidence_snapshots,
                                complete_equation_cases=clause_exceptions.get(identifier, {}).get(
                                    "complete_equation_cases", False),
                            )
                        if figures := record.pop("governing_figure_ids", None):
                            parent = record["parent_record"]
                            selected = [edge for edge in printed_governors.get(parent, ())
                                        if edge["kind"] == "figure" and edge["printed_id"] in figures]
                            if {edge["printed_id"] for edge in selected} != set(figures):
                                raise ValueError(f"Scoped figures differ from the governing clause: {identifier}")
                            record["printed_governing_links"] = selected
                        elif identifier in printed_governors:
                            linked = {edge["record_id"] for edge in record.get("mandatory_evidence", ())}
                            links = [edge for edge in printed_governors[identifier]
                                     if edge["record_id"] not in linked or edge.get("resolution") == "source_matched_numbering_variant"]
                            if links:
                                links = attach_printed_table_evidence(
                                    record, links, evidence_snapshots, placements,
                                    lambda target: [{**item, "file": record_path(item["record_id"])}
                                                    for item in mandatory_bundle(target, edges)],
                                )
                                record["printed_governing_links"] = attach_printed_clause_evidence(links, clause_snapshots)
                        if unresolved := unresolved_governors.get(identifier):
                            record["unresolved_governing_references"] = unresolved
                        dependencies = (*record.get("mandatory_evidence", ()), *record.get("printed_governing_links", ()))
                        if dependencies and (gaps := governing_reference_gaps(identifier, dependencies, unresolved_governors, record_path)):
                            record["governing_reference_gaps"] = gaps
                        if identifier in linked_extractions:
                            record["linked_extractions"] = linked_extractions[identifier]
                        if record["kind"] == "table_row" and (parent := record.get("parent_record", record.get("parent"))):
                            record["parent_file"] = record_path(parent)
                        for dependency in record.get("mandatory_evidence", ()):
                            dependency["file"] = record_path(dependency["record_id"])
                        if sources and record.get("source_context_records"):
                            record["source_context"] = [
                                {"record_id": target, "file": record_path(target)}
                                for target in record["source_context_records"]
                                if target in placements and placements[target][0] == record["source"]
                            ]
                        if record["kind"] == "equation" and record["source"] == "bnbc:2020:p06" and not record.get("equation", {}).get("variables"):
                            clauses = dict.fromkeys(target.rsplit(":", 1)[-1] for target in record.get("source_context_records", ())
                                                   if target.startswith("bnbc:2020:p06:chapter:10:clause:"))
                            links = [{"section": label, "count": len(steel_notation[label]),
                                      "file": f"notation/steel-{label}.md"} for label in clauses if label in steel_notation]
                            if links:
                                record["notation_first_use"] = links
                                notation_topics.update(link["section"] for link in links)
                        topic = subject(record, chapter_boundaries)
                        relative = record_path(identifier)
                        if source_navigation and (page_entry := page_navigation_entry(record, relative)):
                            original_pages[record["source"]].append(page_entry)
                        if structure := record.get("table_structure"):
                            row_labels = dict.fromkeys(
                                row[0] for row in (structure.get("rows") or ())
                                if isinstance(row, list) and row and isinstance(row[0], str)
                                and any(character.isalpha() for character in row[0])
                            )
                            search_text += " " + " ".join(row_labels)
                            if structure.get("matrix"):
                                pointer = printed_pointer(record["part"], "table", record["printed_id"])
                                if pointer is None:
                                    raise ValueError(f"Occupancy matrix has no printed-ID path: {identifier}")
                                matrix_pointers[pointer] = record["printed_id"]
                                for pair in matrix_pair_records(record):
                                    pair_file = staging / pair["file"]
                                    pair_file.parent.mkdir(parents=True, exist_ok=True)
                                    write_lookup_file(pair_file, compact(pair) + "\n")
                        alias_targets.extend((alias, relative, identifier) for alias in identity_aliases)
                        if record["kind"] == "table_group":
                            record["selection_hint"] = "Select the applicable room or occupancy use."
                            for choice in record["choices"]:
                                choice["file"] = record_path(choice["id"])
                            if record["title"] == "Libraries":
                                selector = "library-room-use.md"
                                write_lookup_file(staging / selector, room_use_selector(record))
                                entry_points["Library live loads by room use"] = selector
                        elif identifier == "dap:2022-2035:v1:3.6.2.1":
                            entry_points["ভবনের সেটব্যাক"] = relative
                        elif record["kind"] == "table_row" and record["title"] == "Libraries › Stack rooms":
                            entry_points["Library stack-room loads"] = relative
                            aliases = [*aliases, "Library stack-room loads"]
                        if record["kind"] == "table_row" and record.get("part") == 6 and record.get("table_id") == "6.2.8":
                            location = record["place"]
                            location_aliases = list(dict.fromkeys([*aliases, *wind_aliases.get(location, ())]))
                            aliases = location_aliases
                            identity_aliases = list(dict.fromkeys([
                                *identity_aliases, f"basic wind speed in {location}", *location_aliases,
                            ]))
                            for name in [location, *(alias.removeprefix("wind speed in ") for alias in location_aliases
                                                      if alias.startswith("wind speed in "))]:
                                key = "-".join(tokens(name.replace("’", "").replace("'", "")))
                                if key in wind_locations and wind_locations[key][1] != relative:
                                    raise ValueError(f"Wind location selector names more than one row: {name}")
                                wind_locations[key] = (location, relative)
                        target = staging / relative
                        target.parent.mkdir(exist_ok=True)
                        if sources:
                            for evidence in embedded_artifacts(record):
                                filename, sha = evidence["path"], evidence["sha256"]
                                if artifact_bindings.get(filename) == sha:
                                    continue
                                binding = (filename, sha, layer)
                                if binding not in embedded_artifact_paths:
                                    origin, name = embedded_artifact_source(filename, sha, layers, layer)
                                    packaged = stage_artifact(origin, name, sha)
                                    embedded_artifact_paths[binding] = packaged
                                    artifact_bindings[packaged] = sha
                                evidence["path"] = embedded_artifact_paths[binding]
                        contents = (compact(record) + "\n").encode("utf-8")
                        checksum = sha256(contents).hexdigest()
                        if not reuse_payload_file(staging, target, checksum, reuse):
                            target.write_bytes(contents)
                        registry.write(compact({"id": identifier, "topic": topic, "path": relative}) + "\n")
                        db.execute("INSERT INTO record VALUES (?, ?, ?, ?, ?, ?)",
                                   (identifier, record.get("reference"), record["kind"], record.get("part"),
                                    record.get("printed_id"), relative))
                        db.executemany("INSERT INTO identity_alias VALUES (?, ?)",
                                       [(alias, identifier) for alias in identity_aliases])
                        db.execute("INSERT INTO record_digest VALUES (?, ?)", (identifier, checksum))
                        db.execute("INSERT INTO record_source VALUES (?, ?)", (identifier, record["source"]))
                        priority = topic_priority(record)
                        db.execute("INSERT INTO record_priority VALUES (?, ?)", (identifier, priority))
                        db.execute("INSERT INTO search VALUES (?, ?, ?, ?, ?)",
                                   (identifier, topic, search_title, search_text,
                                    " | ".join(aliases)))
                        subjects[topic].append((priority, record["title"], identifier, relative))
                        if record.get("part") and record.get("printed_id") and record["kind"] in {
                            "clause", "table", "figure", "equation", "unit", "abbreviation",
                        }:
                            part_identifiers[(record["part"], record["kind"])].append(
                                (str(record["printed_id"]), record["title"], relative,
                                 record.get("occurrence_pdf_page", record["pages"][0])))
                            if alias := record.get("figure_reference_alias"):
                                part_identifiers[(record["part"], "figure")].append(
                                    (alias["label"], record["title"], relative, record["pages"][0]))
                        elif not record.get("part"):
                            pointers = [selector_pointer(selector) for selector in record.get("lookup_selectors", ())]
                            if record.get("printed_id"):
                                pointer = related_pointer(record["source"], record["kind"], str(record["printed_id"]))
                                pointers.append(pointer)
                                if pointer and identifier.startswith(RULE51_SURFACE) and record.get("row_files"):
                                    far_row_navigation[relative] = pointer, record["row_files"]
                            for pointer in filter(None, pointers):
                                related_identifiers[pointer].append((record["title"], relative, record["pages"][0]))
                        count += 1
                        if count % 128 == 0:
                            check_free_space()
        assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
    topic_map = []
    for topic, entries in sorted(subjects.items()):
        entries.sort(key=lambda item: (item[0], item[1].casefold(), item[2]))
        ranges = [f"# {topic}", ""]
        page_number = 0
        labels = ("Structured evidence and governing links", "Other provisions and objects", "Page locators and extraction candidates")
        for priority in sorted({entry[0] for entry in entries}):
            pending = [entry for entry in entries if entry[0] == priority]
            ranges.extend((f"## {labels[priority]}", ""))
            for offset in range(0, len(pending), 40):
                page_number += 1
                suffix = f"{topic}-{page_number:03}.md"
                page = pending[offset:offset + 40]
                links = [f"- [{link_label(title)}](../{path}) · `{identifier}`"
                         for _, title, identifier, path in page]
                write_lookup_file(staging / "topics" / suffix, "\n".join([f"# {topic}", "", *links]) + "\n")
                ranges.append(f"- [{link_label(page[0][1])[:64]} … {link_label(page[-1][1])[:64]}]({suffix})")
            ranges.append("")
        if page_number == 1:
            topic_map.append(f"- [{topic}](topics/{topic}-001.md)")
        else:
            write_lookup_file(staging / "topics" / f"{topic}.md", "\n".join(ranges) + "\n")
            topic_map.append(f"- [{topic}](topics/{topic}.md)")
    direct = [f"- [{label}]({target})" for label, target in sorted(entry_points.items())]
    if notation_topics:
        (staging / "notation").mkdir()
        for label in sorted(notation_topics):
            lines = [f"# Steel notation first used in §{label}", "",
                     "The steel notation table identifies the following entries by their printed first-use section. Check the equation's own definitions for the required symbols.", ""]
            lines.extend(f"- [{link_label(title)}](../{record_path(identifier)}) · PDF {page}"
                         for identifier, title, page in steel_notation[label])
            write_lookup_file(staging / "notation" / f"steel-{label}.md", "\n".join(lines) + "\n")
    if governing_routes:
        write_lookup_file(staging / "governing-routes.json", compact(governing_routes) + "\n")
        (staging / "governing").mkdir()
        slab_case_navigation = {}
        for route in governing_routes:
            if route.get("slab_support_cases"):
                for target in route["targets"]:
                    if target in slab_case_navigation:
                        continue
                    path = record_path(target)
                    table = json.loads((staging / path).read_text(encoding="utf-8"))
                    menu = f"slab-{table['printed_id']}.md"
                    slab_case_navigation[target] = menu
                    cases = table["table_structure"]["case_index"]
                    lines = [f"# {table['title']}", "",
                             "Choose the case by fixed or continuous edges, then select the short-to-long support span ratio.", ""]
                    for case in cases:
                        edges = ", ".join(case["fixed_or_continuous_edges"]) or "none"
                        lines.append(f"- [Case {case['case']}](../{case['file']}) · {edges}")
                    lines.extend(["", f"[Complete table](../{path})"])
                    write_lookup_file(staging / "governing" / menu, "\n".join(lines) + "\n")
            if occupancy_targets := route.get("occupancy_targets"):
                by_row = defaultdict(list)
                for code, identifier in occupancy_targets.items():
                    by_row[identifier].append(code)
                lines = ["# Maximum exit travel by occupancy · BNBC Table 4.3.8", "", route["detail"], ""]
                lines.extend(f"- [{', '.join(codes)}](../{record_path(identifier)})"
                             for identifier, codes in by_row.items())
                write_lookup_file(staging / "governing/exit-travel-occupancies.md", "\n".join(lines) + "\n")
            if species_targets := route.get("species_targets"):
                directory = staging / "ids/06/timber-species"
                directory.mkdir(parents=True, exist_ok=True)
                for name, rows in species_targets.items():
                    path = directory / (name.replace(" ", "-") + ".md")
                    lines = [f"# BNBC Table 6.11.1 · {name}", ""]
                    if len(rows) > 1:
                        lines += ["Identify the printed botanical name.", ""]
                    lines.extend(f"- [{link_label(title.partition(' › ')[2])}](../../../{record_path(identifier)})"
                                 for identifier, title in rows.items())
                    write_lookup_file(path, "\n".join(lines) + "\n")
                table = record_path(route["targets"][0])
                lines = ["# Timber species · BNBC Table 6.11.1", "",
                         "Open `ids/06/timber-species/<name>.md` with the printed trade or botanical name in lowercase. Replace spaces and punctuation with hyphens and omit a final hyphen.",
                         "For example, [Sal](../ids/06/timber-species/sal.md).", "",
                         f"[Browse all printed species and verify the applicable grade](../{table})"]
                write_lookup_file(staging / "governing/timber-species.md", "\n".join(lines) + "\n")
        topic_links = []
        for topic, title, routes in routes_by_file_topic(governing_routes):
            suffix = f"governing/{topic}.md"
            topic_links.append(f"- [{title}]({suffix})")
            lines = [f"# {title}", "", "Use the most specific applicable entry. Check the project details when several may apply.", ""]
            if topic == "structure" and wind_locations:
                lines.append("- [Basic wind speed by location](../ids/06/wind-speed/index.md). "
                             "For a known name use a path such as ids/06/wind-speed/dhaka.md.")
            if topic == "maps-and-planning" and "ids/dap-v2/map/2.6.21.md" in related_identifiers:
                lines.extend(["- [DAP Volume 2 subregion maps](../ids/dap-v2/map/index.md)", ""])
            sectioners = {
                "structure": structure_file_sections, "foundations": foundation_file_sections,
                "building-services": service_file_sections, "fire-and-egress": fire_file_sections,
            }
            if sections := sectioners.get(topic):
                for section, label, entries in sections(routes):
                    filename = f"{topic}-{section}.md"
                    lines.append(f"- [{label}]({filename})")
                    if topic == "foundations":
                        topic_links.append(f"  - [{label}](governing/{filename})")
                    subpage = [f"# {label}", ""]
                    subsections = list(structure_guide_sections(section, entries)) if topic == "structure" else []
                    if subsections:
                        for key, heading, group in subsections:
                            leaf = f"{topic}-{section}-topics-{key}.md"
                            subpage.append(f"- [{heading}]({leaf})")
                            group_lines = governing_route_lines(group, far_row_navigation, slab_case_navigation)
                            write_lookup_file(staging / "governing" / leaf, "\n".join([f"# {heading}", "", *group_lines]) + "\n")
                    else:
                        subpage.extend(governing_route_lines(entries, far_row_navigation, slab_case_navigation))
                    write_lookup_file(staging / "governing" / filename, "\n".join(subpage) + "\n")
            if topic not in {"structure", "building-services", "fire-and-egress"}:
                if topic == "foundations":
                    lines.append("")
                if topic == "permits-and-approvals":
                    occupancy = [route for route in routes if route.get("file_subtopic") == "classification"]
                    if occupancy:
                        lines.extend(["- [Occupancy classification by building use](occupancy-classification.md)", ""])
                        subpage = ["# Occupancy classification by building use", "",
                                   *governing_route_lines(occupancy, far_row_navigation, slab_case_navigation)]
                        write_lookup_file(staging / "governing/occupancy-classification.md", "\n".join(subpage) + "\n")
                    lines.extend(governing_route_lines(
                        (route for route in routes if route.get("file_subtopic") != "classification"),
                        far_row_navigation, slab_case_navigation,
                    ))
                elif topic == "existing-buildings":
                    evidence_root = staging.resolve()
                    subtopics = {
                        "occupancy": "Use and occupancy of existing buildings",
                        "conservation": "Heritage conservation and original building fabric",
                        "safety-and-upgrades": "Compartment walls and sustainability upgrades",
                    }
                    subpages = {}
                    for route in routes:
                        section = route.get("file_subtopic")
                        target = lines if section is None else subpages.setdefault(
                            section, [f"# {subtopics[section]}", ""]
                        )
                        target.extend(governing_route_lines([route], far_row_navigation, slab_case_navigation))
                        for identifier in route["targets"]:
                            record = read_record(evidence_root, record_path(identifier))
                            dependencies = [read_record(evidence_root, edge["file"])
                                            for edge in record.get("mandatory_evidence", ())]
                            for evidence in (record, *dependencies):
                                excerpt = " ".join(evidence["text"].split())
                                target.append(f"  - {evidence['citation']} · {excerpt} "
                                              f"(review: {evidence['review_status']}; numeric use: {evidence['numeric_use']})")
                        target.append("")
                    for section, page in subpages.items():
                        filename = f"{topic}-{section}.md"
                        lines.append(f"- [{subtopics[section]}]({filename})")
                        write_lookup_file(staging / "governing" / filename, "\n".join(page) + "\n")
                else:
                    lines.extend(governing_route_lines(routes, far_row_navigation, slab_case_navigation))
            write_lookup_file(staging / suffix, "\n".join(lines) + "\n")
        write_lookup_file(staging / "GOVERNING.md", "\n".join(["# Governing building provisions", "", *topic_links]) + "\n")
        direct = [*topic_links, "", *direct]
    if source_navigation:
        write_page_navigation(staging, sources, original_pages, write_lookup_file, link_label)
        topic_map.append("- [Original PDFs by page number](SOURCES.md)")
    write_text(staging / "TOPICS.md", "# All topics\n\n" + "\n".join(topic_map) + "\n")
    temperature_menus = {route["temperature_pointer"]: route["temperature_targets"]
                         for route in governing_routes if route.get("temperature_pointer")}
    if part_identifiers:
        directory = staging / "parts"
        directory.mkdir()
        part_map = ["# BNBC printed identifiers", ""]
        for roman, number in PARTS.items():
            part_dir = [f"# BNBC Part {roman}", ""]
            for (part, kind), entries in sorted(part_identifiers.items()):
                if part != number:
                    continue
                part_dir.append(f"## {kind.title()}")
                entries.sort(key=lambda item: (printed_key(item[0]), item[3], item[2]))
                pointers = defaultdict(list)
                for label, title, path, page in entries:
                    relative = printed_pointer(part, kind, label)
                    if relative:
                        pointers[relative].append(f"- [{link_label(title)[:80]}](../../../{path}) · PDF {page}")
                if kind == "table":
                    for label, (group_part, members, selection) in TABLE_REFERENCE_GROUPS.items():
                        if part != group_part or not set(members).issubset(item[0] for item in entries):
                            continue
                        relative = printed_pointer(part, kind, label)
                        if relative in pointers:
                            continue
                        pointers[relative] = [f"# Table {label}", "", selection, ""] + [
                            f"- [{member} · {link_label(title)[:80]}](../../../{path}) · PDF {page}"
                            for member, title, path, page in entries if member in members
                        ]
                        part_dir.append(f"- [Table {label} choices](../{relative})")
                for relative, links in pointers.items():
                    target = staging / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if label := matrix_pointers.get(relative):
                        pair_folder = relative.removesuffix(".md") + "/pairs"
                        links[:0] = [
                            f"For two known occupancy codes, open a pair record such as [{label} A3–C4]({label}/pairs/a3-c4.json). ",
                            f"Use {pair_folder}/a3-c4.json with both lowercase codes in alphabetical order.",
                            "",
                        ]
                    if temperatures := temperature_menus.get(relative):
                        row_folder = target.with_suffix("")
                        row_folder.mkdir(parents=True, exist_ok=True)
                        links.extend(["", "## Printed temperature rows", "",
                                      f"For a known printed temperature, open `{relative.removesuffix('.md')}/{{celsius}}.json`.",
                                      "For an unlisted temperature, check the complete table and the governing interpolation provision.", ""])
                        for value, identifier in sorted(temperatures.items(), key=lambda item: int(item[0])):
                            record = record_path(identifier)
                            copyfile(staging / record, row_folder / f"{value}.json")
                            links.append(f"- [{value} °C](../../../{record})")
                    write_lookup_file(target, "\n".join(links) + "\n")
                for offset in range(0, len(entries), 36):
                    leaf = f"{part:02}-{kind}-{offset // 36 + 1:03}.md"
                    chunk = entries[offset:offset + 36]
                    links = [f"- [{label} · {link_label(title)[:80]}](../{path}) · PDF {page}"
                             for label, title, path, page in chunk]
                    write_lookup_file(directory / leaf, "\n".join(links) + "\n")
                    part_dir.append(f"- [{chunk[0][0]} … {chunk[-1][0]}]({leaf})")
                part_dir.append("")
            if len(part_dir) > 2:
                write_lookup_file(directory / f"part-{number:02}.md", "\n".join(part_dir) + "\n")
                part_map.append(f"- [Part {roman}](parts/part-{number:02}.md)")
        write_lookup_file(staging / "PARTS.md", "\n".join(part_map) + "\n")
        direct.append("- [BNBC Parts and printed identifiers](PARTS.md)")
    for relative, entries in related_identifiers.items():
        target = staging / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        pointer_dir = Path(relative).parent.as_posix()
        links = [f"- [{link_label(title)[:80]}]({relpath(path, pointer_dir)}) · PDF {page}"
                 for title, path, page in sorted(entries, key=lambda entry: (entry[2], entry[1]))]
        for _, path, _ in entries:
            if path in far_row_navigation:
                links.extend(["", "## Plot-area rows", "",
                              "Select the plot-area band and check the road-width notes. Compare the any-plot row "
                              "if the road qualifies under Rule 51(14).", ""])
                links.extend(
                    f"- [{link_label(row['plot_band'])}]({relpath(row['file'], pointer_dir)})"
                    for row in far_row_navigation[path][1]
                )
        write_lookup_file(target, "\n".join(links) + "\n")
    if "ids/dap-v2/map/2.6.21.md" in related_identifiers:
        from tools.dap_subregion_maps import REGION_NAMES

        index_dir = staging / "ids/dap-v2/map"
        regions = defaultdict(list)
        for relative, entries in related_identifiers.items():
            match = re.fullmatch(r"ids/dap-v2/map/2\.([1-6])\.(\d+)\.md", relative)
            if match:
                region, number = map(int, match.groups())
                regions[region].append((number, entries))
        index_lines = ["# DAP Volume 2 subregion maps", "",
                       "For a known figure, open `ids/dap-v2/map/{figure number}.md`.", ""]
        for region, name in enumerate(REGION_NAMES, 1):
            filename = f"region-{region}.md"
            index_lines.append(f"- [{name}]({filename})")
            lines = [f"# {name} subregion maps", ""]
            for number, entries in sorted(regions[region]):
                lines.extend(f"- [Figure 2.{region}.{number} · {link_label(title)}](../../../{path}) · PDF {page}"
                             for title, path, page in sorted(entries, key=lambda entry: entry[2]))
            write_lookup_file(index_dir / filename, "\n".join(lines) + "\n")
        write_lookup_file(index_dir / "index.md", "\n".join(index_lines) + "\n")
    if wind_locations:
        directory = staging / "ids" / "06" / "wind-speed"
        directory.mkdir(parents=True)
        primary = {}
        for key, (location, path) in sorted(wind_locations.items()):
            write_lookup_file(directory / f"{key}.md", f"- [{link_label(location)}](../../../{path}) · PDF 133\n")
            primary.setdefault(location, path)
        entries = [f"- [{link_label(location)}](../../../{path}) · PDF 133"
                   for location, path in sorted(primary.items())]
        write_lookup_file(directory / "index.md", "\n".join(["# Basic wind speed by location", "", *entries]) + "\n")
    if alias_targets:
        alias_targets.sort()
        alias_map = ["# Reference aliases", ""]
        directory = staging / "aliases"
        directory.mkdir()
        for offset in range(0, len(alias_targets), 40):
            page = alias_targets[offset:offset + 40]
            file = f"{offset // 40 + 1:03}.md"
            links = [f"- [{link_label(alias)}](../{target}) · `{identifier}`"
                     for alias, target, identifier in page]
            write_lookup_file(directory / file, "# References\n\n" + "\n".join(links) + "\n")
            alias_map.append(f"- [{link_label(page[0][0])} … {link_label(page[-1][0])}](aliases/{file})")
        write_lookup_file(staging / "ALIASES.md", "\n".join(alias_map) + "\n")
        direct.append("- [Reference aliases](ALIASES.md)")
    write_lookup_file(staging / "MAP.md", "# BNBC and related documents\n\n"
               + "\n".join(direct + ["- [Browse all topics](TOPICS.md)"]) + "\n"
               + ("\nStructural topics: `governing/structure-*.md`.\n"
                  if any(route.get("file_topic") == "structure" for route in governing_routes) else "")
               + ("\nPrinted IDs: `ids/{two-digit Part}/{kind}/{printed ID}.md`. "
                  "Lowercase. Write `(b)` as `-b`.\n" if part_identifiers else ""))
    if related_identifiers:
        with (staging / "TOPICS.md").open("a", encoding="utf-8", newline="\n") as index:
            index.write("\nFor a known PWD item, open `ids/pwd/item/477.md` with its printed number. "
                        "DAP volume 1 or 2 uses `ids/dap-v1/provision/3.6.2.1.md`. "
                        "Use `table` or `map` in place of `provision` for those objects. "
                        "For the supplied 2008 Dhaka Building Rules, use `ids/dhaka-rules/rule/46.md`. "
                        "Write Bengali digits as ASCII digits in these paths.\n")
            if any(path.startswith("ids/dap-v1/density/") for path in related_identifiers):
                index.write("\nFor a known DAP density block, use its lowercase label with punctuation changed to hyphens, "
                            "for example `ids/dap-v1/density/dncc-ward-01-p.md`. "
                            "For plot FAR, use `ids/dap-v1/plot-far/central-dhaka-a3.md` with the area group and occupancy.\n")
            if any(path.startswith("ids/dap-v1/retention/") for path in related_identifiers):
                index.write("\nFor Appendix 6.1 retention percentages, use the mapped subregion code in a path such as "
                            "`ids/dap-v1/retention/nsr-009.md`. The row retains all five printed depths.\n")
            if any(path.startswith("ids/dap-v1/detention-area/") for path in related_identifiers):
                index.write("\nFor Table 6.14 detention and retention area estimates, use the mapped subregion code "
                            "in a path such as `ids/dap-v1/detention-area/nsr-009.md`.\n")
            if any(path.startswith("ids/dap-v1/road-schedule/") for path in related_identifiers):
                index.write("\nFor a DAP road schedule row, combine its section and printed serial, for example "
                            "`ids/dap-v1/road-schedule/7-9-2-3-318.md`. Use a hyphenated lowercase "
                            "road ID in `ids/dap-v1/road-id/` for indexed segment IDs.\n")
            if any(path.startswith("ids/dap-v1/facility-entry/") for path in related_identifiers):
                index.write("\nDAP facility tables use their printed number in `ids/dap-v1/table/`. "
                            "Choose a subregion such as `ids/dap-v1/facility-area/6-11-dcsr-01.md` for Table 6.11, "
                            "or a park type and serial such as `ids/dap-v1/facility-serial/6-12-other-10.md`.\n")
            if any(path.startswith("ids/dap-appendix-entry/") for path in related_identifiers):
                index.write("\nFor DAP appendix rows, use volume, printed appendix and item, such as "
                            "`ids/dap-appendix-entry/1-4-2-1-31.md`. Volume 2 Table 1.3 uses its "
                            "entry order, for example `ids/dap-appendix-entry/2-1-3-75.md`.\n")
            if any(path.startswith("ids/dap-v1/building-use/") for path in related_identifiers):
                index.write("\nDAP Appendix 3.1 use classes have code pointers such as "
                            "`ids/dap-v1/building-use/kha-06.md` for খ ৬. "
                            "Use Appendix 3.1 for the full list of codes and original examples.\n")
            if any(path.startswith("ids/dap-v1/industry/") for path in related_identifiers):
                index.write("\nDAP Appendix 3.2 industry lookups use category and item paths such as "
                            "`ids/dap-v1/industry/orange-b-34.md`.\n")
            if any(path.startswith("ids/dap-v1/affordable-housing/") for path in related_identifiers):
                index.write("\nDAP Table 6.28 proposed affordable housing sites use item paths such as "
                            "`ids/dap-v1/affordable-housing/42.md`.\n")
            if any(path.startswith("ids/structure-plan/policy/") for path in related_identifiers):
                index.write("\nFor a known draft Dhaka Structure Plan policy, open `ids/structure-plan/policy/hn.2.1.md`. "
                            "For a printed RS grid label from the Green Index, open `ids/dhaka-green-grid/cell/g25.md`.\n")
    manifest = {"schema_version": 2, "scope": "source-linked candidate lookup", "records": count,
                "review_policy": "Numeric use requires explicit record-level approval; unreviewed evidence is for discovery.",
                "inputs": inputs_by_name,
                "index": "index/search.sqlite", "map": "MAP.md"}
    if temperature_menus:
        manifest["temperature_row_pointers"] = sorted(temperature_menus)
    if "procedures" in layers:
        procedures = sorted(layers["procedures"].glob("*.mmd"))
        manifest["derived_procedures"] = [
            stage_artifact("procedures", path.name) for path in procedures
        ]
    if "source" in layers:
        workspace = layers["source"]
        if source_navigation:
            manifest["source_page_map"] = "SOURCES.md"
        build_profile = {"python": platform.python_version(), "platform": platform.system(),
                         "sqlite": sqlite3.sqlite_version, "record_inputs": inputs_by_name,
                         "packages": {name: version(name) for name in ("pdfplumber", "pdfminer.six", "pypdfium2", "Pillow")},
                         "build_bindings": bindings}
        write_text(staging / "build-profile.json", compact(build_profile) + "\n")
        manifest["build_profile"] = "build-profile.json"
        schema = "schemas/lookup-record.schema.json"
        manifest["record_schema"] = stage_artifact("source", schema, bindings[schema])
        manifest["sources"] = {}
        for source in sources.values():
            original = layers["source"] / source["path"]
            if digest(original) != source["sha256"]:
                raise ValueError(f"Changed supplied source: {original}")
            manifest["sources"][source["source_id"]] = {
                "path": stage_artifact("source", source["path"], source["sha256"]),
                **{key: source[key] for key in ("sha256", "role", "edition_claim", "language", "pdf_page_count")},
                "edition_evidence": source.get("edition_evidence"),
                "source_authenticity": source.get("source_authenticity") or "not_independently_confirmed",
                "redistribution_terms": source.get("redistribution_terms") or "not_confirmed",
            }
        runtime = staging / "bnbc_pipeline"
        runtime.mkdir()
        for name, data in runtime_files.items():
            (runtime / name).write_bytes(data)
        manifest["portable_reader"] = "python -B -X utf8 -m bnbc_pipeline.corpus_lookup find . QUERY"
        temperature_guide = (
            "For an exact Celsius row in Part VI Table 6.10.15 or 6.10.16, open "
            "`ids/06/table/{table}/{celsius}.json`, for example `ids/06/table/6.10.15/316.json`.\n\n"
        ) if temperature_menus else ""
        write_lookup_file(staging / "README.md", "# BNBC and related source evidence\n\n"
                   "Use MAP.md for file-only lookup. It links to shared evidence records and TOPICS.md.\n\n"
                   "Run from this directory with Python 3.12 and SQLite FTS5:\n\n"
                   "```text\npython -B -X utf8 -m bnbc_pipeline.corpus_lookup find . \"Which live-load row covers library stack rooms?\"\n```\n\n"
                   "For a printed identifier, use --exact plus --part and --kind when required. "
                   "The optional --token-budget uses tiktoken with o200k_base. "
                   "Source editions and hashes are in manifest.json. Corresponding originals are under content/source.\n\n"
                   "When use_full_source_page is set, open source_pdf at the cited file pages for figure evidence. "
                   "Continued figures list full-page images under figure_source_pages.\n\n"
                   f"{temperature_guide}"
                   "Review and numerical-use states are recorded per item. This staged revision is for source discovery.\n")
    check_free_space()
    payload = {path.relative_to(staging).as_posix(): digest(path)
               for path in sorted(staging.rglob("*")) if path.is_file()}
    for source in manifest.get("sources", {}).values():
        if payload[source["path"]] != source["sha256"]:
            raise ValueError(f"Packaged source does not match its declared digest: {source['path']}")
    for relative, expected in artifact_bindings.items():
        if payload[relative] != expected:
            raise ValueError(f"Bound evidence copy changed before final staging: {relative}")
    write_text(staging / "payload-hashes.json", compact(payload) + "\n")
    for path in inputs:
        if digest(path) != inputs_by_name[path.name]:
            raise ValueError(f"Lookup input stream changed during staging: {path}")
    if "source" in layers and bindings != build_bindings(workspace):
        raise ValueError("Build inputs changed while assembling the revision")
    manifest["payload_sha256"] = digest(staging / "payload-hashes.json")
    write_text(staging / "manifest.json", compact(manifest) + "\n")
    staging.replace(output)
    return manifest


def find(revision, query, *, part=None, kind=None, source=None, exact_only=False):
    root = resolve_revision(revision)
    manifest = root / "manifest.json"
    stamp = ({"revision_sha256": digest(manifest)}
             if json.loads(manifest.read_text(encoding="utf-8")).get("schema_version", 1) >= 2 else {})
    normalized = query.translate(BANGLA_DIGITS)
    edition = re.search(r"(?:\bBNBC|বিএনবিসি)\s+(\d{4})\b", normalized, re.I)
    if edition and edition[1] != "2020":
        return {"status": "outside_supplied_edition", "requested": edition[1], "available": "BNBC 2020"}
    external = re.search(r"\b(?:ASCE|ACI|NFPA|ASTM|ISO)\s+[A-Z]?\d+(?:[.\-]\d+)*\b", normalized, re.I)
    if external and source is None and part is None and (
        external[0].casefold() == normalized.strip().casefold()
        or (not re.search(r"\bBNBC\b|বিএনবিসি", normalized, re.I)
            and re.search(r"\b(?:according to|under|in|from|per)\s+$", normalized[:external.start()], re.I))
    ):
        return {"status": "outside_supplied_sources", **stamp, "requested": external[0]}
    parcel_lookup = (
        re.search(r"\b(?:locate|find|zone|zoning|designation|land use)\b", query, re.I)
        and re.search(r"\b(?:(?:my|this|a)\s+(?:parcel|plot)|(?:dag|plot)\s+\d+)\b", normalized, re.I)
        and not re.search(r"\b(?:seismic|earthquake)\b|ভূমিকম্প", normalized, re.I)
    )
    if not exact_only and parcel_lookup:
        sheet = re.search(r"\bM\d{2}-\d+\b", normalized, re.I)
        context = find(root, sheet[0].upper(), source=source, exact_only=True) if sheet else {}
        record = context.get("record")
        result = {"status": "needs_location", **stamp,
                  "missing_detail": "Provide the mauza, JL and dag, or a verified location on a supplied sheet."}
        if record and record.get("map_regions"):
            result.update(status="needs_map_verification", map_evidence=record,
                          missing_detail="The requested sheet is available. Verify the parcel position against its boundaries and legend.")
        return result
    database = (root / "index/search.sqlite").as_uri() + "?mode=ro"
    dap = re.search(r"(?:\bDAP\b|ড্যাপ(?:ের|ে)?|ডিএপি(?:তে|র)?)(?:\s*[,–-]?\s*(?:volume|vol\.?|part|খণ্ড)\s*([12])\b)?",
                    normalized, re.I)
    named_dap = bool(dap and source is None and part is None)
    if named_dap and dap[1]:
        source = f"related-DAP part {dap[1]}"
    qualifiers = set() if named_dap else {
        match.upper() for match in re.findall(r"\bpart\s+(\d{1,2}|[IVX]+)\b", normalized, re.I)
    }
    if part is None and len(qualifiers) == 1:
        value = qualifiers.pop()
        part = int(value) if value.isdigit() else PARTS.get(value)
    bnbc_named = re.search(r"\bBNBC\b|বিএনবিসি", normalized, re.I)
    rs_sheet = None
    if not exact_only and not bnbc_named and part is None and source in {None, RS_SHEET_SOURCE}:
        rs_sheet = re.search(r"(?:\bsheet|\bmap|শিট|মানচিত্র)\s+(?:no\.?\s*)?(M\d{2}-\d+)\b", normalized, re.I)
        if rs_sheet:
            source = RS_SHEET_SOURCE
    reference = re.search(
        r"(?:(?P<kind>\btable|\bfigure|\bfig\.|\bequation|\beq\.|\bclause|\bsection|\bsec\.|\bappendix|"
        r"\brule|বিধি|ধারা|অনুচ্ছেদ|সারণি|চিত্র|পরিশিষ্ট)\s+|§\s*)"
        r"(?P<label>(?:[A-Z]\.)?\d[\dA-Z]*(?:\.[\dA-Z]+)*(?:\([\dA-Z]+\))*|[A-Z]\b)",
        normalized, re.I,
    )
    if reference is None and named_dap:
        reference = re.fullmatch(
            r"\s*(?P<kind>)(?P<label>\d+(?:\.\d+){1,4})[?.]?\s*", normalized[dap.end():]
        )
    reference_kind = None
    incidental_reference = False
    if reference:
        name = (reference["kind"] or "clause").casefold().rstrip(".")
        reference_kind = {"fig": "figure", "eq": "equation", "sec": "clause", "section": "clause",
                          "ধারা": "clause", "অনুচ্ছেদ": "clause", "সারণি": "table", "চিত্র": "figure",
                          "বিধি": "rule"}.get(name, name)
        if name in {"appendix", "পরিশিষ্ট"}:
            reference_kind = "unit" if len(reference["label"]) == 1 else "clause"
        prefix = normalized[:reference.start()]
        incidental_reference = bool(re.search(r"\b(?:if|unless|although|even though)\b", prefix, re.I)
                                    and re.search(r"\b(?:but|still|else|also)\b", normalized[reference.end():], re.I))
        if not exact_only and reference_kind == "table":
            incidental_reference |= bool(re.search(r"\b(?:unlisted in|not (?:listed in|included in|in))\s+(?:the\s+)?$", prefix, re.I))
    rules_scope = reference_kind == "rule" and part is None and not named_dap and source in {None, BUILDING_RULES_SOURCE}
    named_building_rules = (source is None and part is None and not named_dap and "2008" in normalized
                            and re.search(r"\b(?:dhaka|building rules)\b|ঢাকা|নির্মাণ বিধিমালা", normalized, re.I))
    if rules_scope or named_building_rules:
        source = BUILDING_RULES_SOURCE
    if named_dap and source is None and re.search(
        r"\b(?:dap map dhaka|dhaka dap (?:overview )?map)\b|ঢাকা মহানগর অঞ্চল সমন্বিত মহাপরিকল্পনা",
        " ".join(tokens(normalized)), re.I,
    ):
        source = "related-DAP Map Dhaka"
        named_dap = False
    dap_scope = bool((source or "").startswith("related-DAP part ")
                     or (source is None and named_dap and not bnbc_named))
    pwd_scope = (source == PWD_RATE_SOURCE or (source is None and part is None and not dap_scope
                 and re.search(r"\b(?:PWD|PWDSOR)\b|গণপূর্ত", normalized, re.I)
                 and re.search(r"\b(?:rates?|schedule|item)\b|দরসূচি", normalized, re.I)))
    pwd_item = None
    if pwd_scope:
        source = PWD_RATE_SOURCE
        pwd_item = re.search(r"\b(?:item|rate)\s+(?:no\.?\s*)?(\d+(?:\.\d+)*)\b", normalized, re.I)
    draft_policy = None
    grid_label = None
    if part is None and source in {None, STRUCTURE_PLAN_SOURCE} and not dap_scope:
        draft_policy = re.search(r"\bpolicy\s*[-–]?\s*([A-Z]{2,8})\s*/?\s*(\d+(?:\.\d+)+[a-z]?)\b",
                                 normalized, re.I)
        if draft_policy or re.search(r"\b(?:dhaka|draft)\s+structure plan\b", normalized, re.I):
            source = STRUCTURE_PLAN_SOURCE
    if part is None and source in {None, GRID_INDEX_SOURCE} and not dap_scope:
        if source == GRID_INDEX_SOURCE or re.search(r"\b(?:green index map|rs mouza grid)\b", normalized, re.I):
            source = GRID_INDEX_SOURCE
            grid_label = re.search(r"\b[A-P](?:0[2-9]|1[0-9]|2[0-5])\b", normalized, re.I)
    if (
        not exact_only and source is None and part is None and not bnbc_named
        and reference_kind == "table" and reference["label"] == "3.30" and not incidental_reference
        and re.search(r"মিশ্র\s+ব্যবহার|\bmixed[- ]use\b", normalized, re.I)
        and re.search(r"পার্কিং|\bparking\b", normalized, re.I)
    ):
        source = "related-DAP part 1"
        dap_scope = True
    reference_kinds = (reference_kind,)
    if rules_scope:
        reference_kinds = ("bengali_rule_locator", "planning_provision")
    if source == BUILDING_RULES_SOURCE and reference_kind == "table":
        reference_kinds = ("planning_table",)
    dap_appendix = bool(dap_scope and reference and (reference["kind"] or "").casefold() in {"appendix", "পরিশিষ্ট"})
    if dap_scope:
        reference_kinds = {
            "clause": ("planning_provision", "planning_provision_candidate"),
            "table": ("planning_table", "planning_table_candidate"),
            "figure": ("planning_figure", "planning_figure_candidate", "planning_map"),
        }.get(reference_kind, reference_kinds)
        if dap_appendix:
            reference_kinds = ("planning_appendix", "planning_table")
    filters = "AND (? IS NULL OR r.part=?) AND (? IS NULL OR r.kind=?)"
    scope = (part, part, kind, kind)
    ranked = False
    route_detail = None
    scope_exclusions = {}
    checks = {}
    with closing(sqlite3.connect(database, uri=True)) as db:
        if source:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='record_source'").fetchone():
                raise ValueError("This revision does not include a source filter index")
            filters += " AND EXISTS(SELECT 1 FROM record_source s WHERE s.id=r.id AND s.source=?)"
            scope += (source,)
        elif dap_scope:
            filters += " AND EXISTS(SELECT 1 FROM record_source s WHERE s.id=r.id AND s.source IN (?,?))"
            scope += ("related-DAP part 1", "related-DAP part 2")
        exact = normalized.strip()
        if part is not None and source is None and (qualified_id := re.fullmatch(
            r"(?:BNBC(?:\s+2020)?\s+)?Part\s+(?:\d{1,2}|[IVX]+)[\s,:–-]+"
            r"((?:[A-Z]{1,3}\.)?\d+(?:\.[A-Z0-9]+)*(?:\([A-Z0-9]+\))*)[?]?",
            exact, re.I,
        )):
            exact = qualified_id[1]
        identifier_query = exact_only or bool(
            re.fullmatch(r"(?:[A-Z]{1,3}\.)?\d+(?:\.[A-Z0-9]+)*(?:\([A-Z0-9]+\))*", exact, re.I)
            or exact.startswith(("bnbc:", "dap:", "related-", "grids:", "graphics:"))
            or ((dap_scope or rules_scope) and reference and not incidental_reference)
            or bool(pwd_item)
            or bool(draft_policy or grid_label or rs_sheet)
        )
        candidates = db.execute(
            f"SELECT r.id, r.path FROM record r WHERE (r.id=? OR r.ref=? OR r.printed_id=? COLLATE NOCASE) {filters} ORDER BY r.id",
            (exact, exact, exact, *scope),
        ).fetchall()
        has_identity_aliases = not candidates and db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='identity_alias'"
        ).fetchone()
        if has_identity_aliases:
            alias_sql = (
                f"SELECT r.id, r.path FROM identity_alias a JOIN record r ON a.id=r.id "
                f"WHERE a.alias=? {filters}"
            )
            exact_alias_sql = alias_sql + " ORDER BY r.id"
            candidates = db.execute(exact_alias_sql, (exact, *scope)).fetchall()
            if not candidates and exact != exact.casefold():
                candidates = db.execute(exact_alias_sql, (exact.casefold(), *scope)).fetchall()
            if not candidates and not exact_only and dap_scope and reference:
                reference_selectors = (
                    {"6.1": "DAP retention subregion selector ", "3.1": "DAP building use selector ",
                     "3.2": "DAP industry item selector "} if dap_appendix else
                    {"6.28": "DAP housing site selector ", "6.14": "DAP detention area selector "}
                    if reference_kind == "table" else {}
                )
                if reference_kind == "clause" and reference["label"] in {"7.9.2.1", "7.9.2.2", "7.9.2.3"}:
                    reference_selectors = {reference["label"]: "DAP road schedule selector "}
                if reference_kind == "clause" and reference["label"] == "7.9.1.1":
                    reference_selectors = {"7.9.1.1": "DAP facility serial selector "}
                if reference_kind == "table" and reference["label"] in {"5.26", "6.7", "6.10", "6.11", "6.12"}:
                    reference_selectors = {reference["label"]: "DAP facility "}
                if (dap_appendix and reference["label"] in {"3.3", "4.2.1", "4.2.2"}
                        or reference_kind == "table" and reference["label"] == "1.3" and source == "related-DAP part 2"):
                    reference_selectors = {reference["label"]: "DAP appendix entry selector "}
                if ((prefix := reference_selectors.get(reference["label"]))
                        and (alias := selector_from_query(normalized)) and alias.startswith(prefix)):
                    candidates = db.execute(exact_alias_sql, (alias, *scope)).fetchall()
            if not candidates and not exact_only and kind in {None, "definition"}:
                definition = re.fullmatch(
                    r"(?:define|(?:what is the )?definition of)\s+(.+?)"
                    r"(?:\s+(?:in|under|per)\s+(?:BNBC(?:\s+2020)?\s+)?Part\s+(?:\d{1,2}|[IVX]+))?"
                    r"(?:\s+(?:(?:in|under)\s+)?Chapter\s+(\d{1,2}))?[?.]?",
                    normalized.strip(), re.I,
                )
                if definition:
                    definition_sql = alias_sql + " AND r.kind='definition'"
                    definition_scope = list(scope)
                    if definition[2]:
                        definition_sql += " AND r.id LIKE ?"
                        definition_scope.append(f"%:chapter:{int(definition[2])}:clause:%")
                    aliases = tuple(dict.fromkeys((definition[1], definition[1].casefold())))
                    candidates = sorted({row for alias in aliases for row in
                                         db.execute(definition_sql, (alias, *definition_scope))})
        if not candidates and pwd_item and kind in {None, "rate_schedule_item"}:
            candidates = db.execute(
                f"SELECT r.id, r.path FROM record r WHERE r.printed_id=? AND r.kind='rate_schedule_item' "
                f"{filters} ORDER BY r.id", (pwd_item[1], *scope),
            ).fetchall()
        typed_label = ((f"{draft_policy[1]}.{draft_policy[2]}", "draft_planning_policy") if draft_policy else
                       (grid_label[0], "map_grid_label") if grid_label else
                       (rs_sheet[1].upper(), "related_source_page") if rs_sheet else None)
        if not candidates and typed_label and kind in {None, typed_label[1]}:
            candidates = db.execute(
                f"SELECT r.id, r.path FROM record r WHERE r.printed_id=? COLLATE NOCASE AND r.kind=? "
                f"{filters} ORDER BY r.id", (*typed_label, *scope),
            ).fetchall()
        if not candidates and reference and not incidental_reference and (kind is None or kind in reference_kinds):
            identifier = reference["label"]
            slots = ",".join("?" for _ in reference_kinds)
            appendix_filter = "AND r.id LIKE 'dap:%:appendix:' || r.printed_id" if dap_appendix else ""
            candidates = db.execute(
                f"SELECT r.id, r.path FROM record r WHERE r.printed_id=? COLLATE NOCASE AND r.kind IN ({slots}) "
                f"{appendix_filter} {filters} ORDER BY r.id", (identifier, *reference_kinds, *scope),
            ).fetchall()
            if not candidates and has_identity_aliases and reference_kinds == ("figure",):
                candidates = db.execute(
                    f"SELECT r.id,r.path FROM identity_alias a JOIN record r ON a.id=r.id "
                    f"WHERE a.alias=? AND r.kind='figure' {filters} ORDER BY r.id",
                    (identifier.casefold(), *scope),
                ).fetchall()
            if not candidates and not exact_only and reference_kinds == ("clause",) and "(" in identifier:
                candidates = db.execute(
                    f"SELECT r.id, r.path FROM record r WHERE r.printed_id=? COLLATE NOCASE AND r.kind='clause' "
                    f"{filters} ORDER BY r.id", (identifier.split("(", 1)[0], *scope),
                ).fetchall()
        group_label = (reference["label"] if reference and not incidental_reference and reference_kinds == ("table",)
                       else exact if kind == "table" else None)
        if (not candidates and not dap_scope and kind in {None, "table"}
                and (group := TABLE_REFERENCE_GROUPS.get(group_label))
                and re.fullmatch(
                    r"(?:BNBC(?:\s+2020)?\s+)?(?:Part\s+(?:\d{1,2}|[IVX]+)[\s,:–-]+)?"
                    rf"(?:Table\s+|সারণি\s+)?{re.escape(group_label)}"
                    r"(?:\s+(?:(?:of|in)\s+)?Part\s+(?:\d{1,2}|[IVX]+))?[?.]?",
                    normalized.strip(), re.I,
                )):
            identifier_query = True
            group_part, members, detail = group
            slots = ",".join("?" for _ in members)
            matches = db.execute(
                f"SELECT r.id,r.path,r.printed_id FROM record r WHERE r.kind='table' AND r.part=? "
                f"AND r.printed_id IN ({slots}) {filters} ORDER BY r.id", (group_part, *members, *scope),
            ).fetchall()
            if {label for _, _, label in matches} == set(members):
                candidates = [(identifier, path) for identifier, path, _ in matches]
                route_detail = detail
        if not candidates and not identifier_query and part is None and source in {None, "related-DAP part 1"}:
            if (alias := selector_from_query(normalized)) and db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='identity_alias'"
            ).fetchone():
                candidates = db.execute(
                    f"SELECT r.id, r.path FROM identity_alias a JOIN record r ON a.id=r.id "
                    f"WHERE a.alias=? {filters} ORDER BY r.id", (alias, *scope),
                ).fetchall()
                if len(candidates) > 1 and alias.startswith("DAP plot far selector "):
                    route_detail = "Identify the applicable urban area group and adjoining road width."
        if (not candidates and not identifier_query and dap_scope and source in {None, "related-DAP part 2"}
                and kind in {None, "planning_map"} and (root / "ids/dap-v2/map-place").is_dir()
                and (map_selector := subregion_map_selector(normalized))):
            alias, specific = map_selector
            candidates = db.execute(
                f"SELECT r.id, r.path FROM identity_alias a JOIN record r ON a.id=r.id "
                f"WHERE a.alias=? AND r.kind='planning_map' {filters} ORDER BY r.id", (alias, *scope),
            ).fetchall()
            if not candidates:
                return {"status": "not_found", **stamp, "reason": "map_scope_not_found",
                        "missing_detail": "Provide the subregion number, map type or exact figure number."}
            identifier_query = True
            route_detail = ("More than one source map matches this area and type. Identify the applicable figure or PDF page."
                            if specific else "Identify the map type, planning area or exact figure number.")
        temperature_lookup = kind is None and reference_kind == "table" and CELSIUS_POINT.search(normalized)
        if (len(candidates) != 1 or temperature_lookup) and not identifier_query and (route_file := root / "governing-routes.json").is_file():
            exact_candidates = dict(candidates)
            routed = []
            declarations = json.loads(route_file.read_text(encoding="utf-8"))
            routes = ([route for route in declarations if route.get("temperature_targets")
                       and set(route["targets"]) == exact_candidates.keys()] if len(candidates) == 1
                      else matching_routes(normalized, declarations, tokens))
            for route in routes:
                if routed and route_specificity(route) < specificity:
                    break
                route_targets, detail = select_route_targets(normalized, route)
                if exact_candidates and not (set(route_targets).issubset(exact_candidates)
                                             or (route.get("temperature_targets") and set(route["targets"]) == exact_candidates.keys())):
                    continue
                applicable = [
                    row for identifier in route_targets
                    if (row := db.execute(f"SELECT r.id, r.path FROM record r WHERE r.id=? {filters}",
                                          (identifier, *scope)).fetchone())
                ]
                if applicable:
                    routed.extend(row for row in applicable if row not in routed)
                    specificity = route_specificity(route)
                    route_detail = route_detail or detail
                    if len(route_targets) == len(applicable) == 1 and route.get("scope_exclusion"):
                        scope_exclusions[applicable[0][0]] = route["scope_exclusion"]
            if routed:
                candidates = routed
            if len(candidates) > 1 and not route_detail:
                identifiers = {identifier for identifier, _ in candidates}
                route_detail = next((route["detail"] for route in routes
                                     if route.get("detail") and identifiers == set(route["targets"])), None)
        if not candidates and not identifier_query:
            words = list(dict.fromkeys(word for word in tokens(query) if word not in QUERY_STOP))
            if "library" in words and "libraries" not in words:
                words.append("libraries")
            if len(words) > 128:
                raise ValueError("Narrow the query to at most 128 distinct terms")
            if words:
                expression = " OR ".join(f'"{word}"' for word in words)
                phrase = " ".join(tokens(query))
                exact_titles = db.execute(
                    f"SELECT r.id, r.path, title, aliases FROM search JOIN record r ON r.id=search.id "
                    f"WHERE search MATCH ? {filters} ORDER BY r.id LIMIT 40",
                    (f'{{title aliases}} : "{phrase}"', *scope),
                ).fetchall()
                title_matches = db.execute(
                    f"SELECT r.id, r.path, title, aliases FROM search JOIN record r ON r.id=search.id "
                    f"WHERE search MATCH ? {filters} ORDER BY bm25(search,0,0,1,0,2),r.id LIMIT 40",
                    ("{title aliases} : (" + expression + ")", *scope),
                ).fetchall()
                answer = choose_title(query, list(dict.fromkeys(exact_titles + title_matches)))
                if answer:
                    candidates = [answer]
                else:
                    # Older portable revisions have no structured-evidence priority.
                    has_priority = db.execute(
                        "SELECT 1 FROM sqlite_master WHERE name='record_priority'",
                    ).fetchone()
                    priority = "p.priority" if has_priority else "NULL"
                    priority_join = "LEFT JOIN record_priority p ON p.id=r.id" if has_priority else ""
                    # Operative qualifiers often appear in the body of generic clause headings.
                    scoring_query = (
                        f"SELECT r.id, r.path, r.kind, r.part, bm25(search,0,1,4,4,6) AS relevance, "
                        f"title, aliases, snippet(search,3,'','',' ',64), {priority}, topic "
                        f"FROM search JOIN record r ON r.id=search.id {priority_join} WHERE search MATCH ? {filters}"
                    )
                    query_topic = subject({"title": query, "kind": "query"})
                    scored = db.execute(scoring_query + " ORDER BY relevance,r.id LIMIT 40", (expression, *scope)).fetchall()
                    if query_topic == "related-documents":
                        query_topic = None
                    if query_topic:
                        related = db.execute(scoring_query + " AND topic=? ORDER BY relevance,r.id LIMIT 20",
                                             (expression, *scope, query_topic)).fetchall()
                        scored = list({row[0]: row for row in scored + related}.values())
                    scored = ranked_lexical_matches(query, set(words), scored, query_topic)
                    candidates = [(identifier, path) for identifier, path, _, _ in scored]
                    # A rare isolated term is insufficient to establish a governing match.
                    if len(scored) > 1 and len(words) >= 3:
                        coverage = scored[0][3] / len(words)
                        best = abs(scored[0][2])
                        runner_up = abs(scored[1][2])
                        clear_match = ((coverage >= 0.5 and best >= 1.65 * runner_up)
                                       or (coverage >= 0.7 and best >= 1.28 * runner_up))
                        if clear_match:
                            candidates = candidates[:1]
                        ranked = not clear_match
                    else:
                        ranked = True
        if len(candidates) == 1 and not exact_only and kind is None and not ranked:
            far_rows, far_detail = far_schedule_selection(normalized, candidates[0][0])
            if far_rows:
                selected = [
                    row for identifier in far_rows
                    if (row := db.execute(f"SELECT r.id, r.path FROM record r WHERE r.id=? {filters}",
                                          (identifier, *scope)).fetchone())
                ]
                if len(selected) == len(far_rows):
                    candidates, route_detail = selected, far_detail
        if candidates and db.execute("SELECT 1 FROM sqlite_master WHERE name='record_digest'").fetchone():
            for identifier, relative in candidates:
                row = db.execute("SELECT sha256 FROM record_digest WHERE id=?", (identifier,)).fetchone()
                if row is None:
                    raise ValueError(f"Missing indexed evidence hash: {identifier}")
                checks[relative] = row[0]
    inferred_matrix = False
    if ranked and candidates and all(re.search(pattern, normalized, re.I) for pattern in (
        r"\bfire\b", r"\b(?:between|separation|separated)\b", r"\boccupanc(?:y|ies)\b",
    )):
        first = read_record(root, candidates[0][1], checks.get(candidates[0][1]))
        if first.get("table_structure", {}).get("matrix"):
            candidates = candidates[:1]
            inferred_matrix = True
    if len(candidates) > 1:
        road_matches = len(candidates) if all(
            identifier.startswith("dap:2022-2035:v1:") and ":road:" in identifier
            for identifier, _ in candidates
        ) else 0
        if road_matches:
            candidates = sorted(candidates, key=lambda item: (item[0].rsplit(":road:", 1)[0],
                                                               int(item[0].rsplit(":", 1)[1])))[:5]
        choices = []
        for identifier, path in candidates:
            record = read_record(root, path, checks.get(path))
            choice = {"id": identifier, "title": record["title"], "part": record.get("part"),
                      "kind": record["kind"], "printed_id": record.get("printed_id"),
                      "source": record["source"], "source_sha256": record["source_sha256"], "pages": record.get("pages"),
                      "review_status": record.get("review_status"), "numeric_use": record.get("numeric_use"),
                      **summary_evidence_fields(record)}
            choice["file"] = path
            if "focus" in record:
                choice["focus"] = record["focus"]
            table_context = record.get("table_structure") or record.get("reviewed_table") or record.get("table") or {}
            if details := record.get("project_details") or table_context.get("project_details"):
                choice["project_details"] = details
            if applicability := record.get("equation", {}).get("condition"):
                opening = applicability.split(". ", 1)[0]
                choice["applicability"] = opening if len(opening) <= 220 else opening[:217].rsplit(" ", 1)[0] + "…"
            if record["kind"] in {"definition", "notation"} and record.get("text"):
                choice["definition_preview"] = record["text"][:160 if record["kind"] == "notation" else 120]
            choices.append(choice)
        project_details = list(dict.fromkeys(
            detail for choice in choices for detail in choice.get("project_details", ())
        ))[:4] if ranked else choices[0].get("project_details")
        if all(choice.get("definition_preview") for choice in choices):
            scopes = {(choice["part"], choice.get("definition_scope")) for choice in choices}
            if len(scopes) > 1:
                detail = "Which Part or chapter governs the provision you are interpreting?"
            elif all(choice["kind"] == "notation" for choice in choices):
                detail = "Select the printed notation entry by its description and source location."
            else:
                detail = "Select the printed definition occurrence by description and source location."
        else:
            detail = ("Identify " + ", ".join(project_details) if project_details else
                      "qualify the Part, source, kind or exact occurrence")
        if road_matches:
            result = {"status": "ambiguous", **stamp, "choices": choices,
                      "missing_detail": "Provide the applicable road segment, or the schedule section and row number."}
            if not ranked:
                result["matching_segments"] = road_matches
            if (alias := selector_from_query(normalized)) and alias.startswith("DAP road id selector "):
                locator = selector_pointer(("road id", alias.removeprefix("DAP road id selector ")))
                if (root / locator).is_file():
                    result["all_segments_file"] = locator
            return result
        return {"status": "ambiguous", **stamp, "choices": choices, "missing_detail": route_detail or detail}
    if not candidates:
        return {"status": "not_found"}
    relative = candidates[0][1]
    record = read_record(root, relative, checks.get(relative))
    if exclusion := scope_exclusions.get(record["id"]):
        return {"status": "out_of_scope", **stamp, "scope_exclusion": exclusion, "record": record}
    if matrix := record.get("table_structure", {}).get("matrix"):
        occupancies = mentioned_occupancies(normalized, matrix)
        if len(occupancies) == 2:
            return {"status": "found", **stamp, "record": pair_evidence(record, occupancies)}
        if occupancies or inferred_matrix:
            return {"status": "needs_occupancy_pair", **stamp, "occupancies": occupancies,
                    "missing_detail": "Supply the two applicable BNBC occupancy codes.",
                    **summary_evidence_fields(record),
                    "id": record["id"], "source": record["source"], "source_sha256": record["source_sha256"],
                    "pages": record["pages"], "review_status": record["review_status"],
                    "numeric_use": record["numeric_use"],
                    "file": printed_pointer(record["part"], "table", record["printed_id"])}
    if record["kind"] == "table_group":
        return {"status": "ambiguous", **stamp, "choices": record["choices"], "missing_detail": "room or occupancy use",
                "source": record["source"], "source_sha256": record["source_sha256"], "pages": record["pages"],
                "review_status": record["review_status"], "numeric_use": record["numeric_use"],
                **summary_evidence_fields(record)}
    if record.get("subsections") and not route_detail:
        route_detail = "Select the subsection that applies to the project."
    return {"status": "candidate" if ranked else "found", **stamp, "record": record,
            **({"missing_detail": route_detail} if route_detail else {})}


def read_record(root, relative, expected=None):
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Lookup record path escapes its revision")
    contents = path.read_bytes()
    if expected and sha256(contents).hexdigest() != expected:
        raise ValueError(f"Lookup evidence has changed: {relative}")
    return json.loads(contents)


def choose_title(query, matches):
    query_words = tokens(query)
    query_terms = set(query_words) - QUERY_STOP
    query_phrase = " " + " ".join(query_words) + " "
    wants_notation = re.search(NOTATION_REQUEST, query, re.I)
    scores = defaultdict(list)
    for identifier, path, title, aliases in matches:
        if ":notation:" in identifier and not wants_notation:
            continue
        heading, _, label = title.rpartition("›")
        tail = tokens(label)
        phrases = [tail] + [tokens(alias) for alias in aliases.split("|") if alias.strip()]
        if ":notation:" in identifier:
            phrases.append(tokens(label.removeprefix("Notation for ")))
        length = max((len(phrase) for phrase in phrases if len(phrase) >= 2
                      and (" " + " ".join(phrase) + " ") in query_phrase), default=0)
        if ":source-row:" in identifier and not length and len(tail) == 1 and tail[0] in query_terms:
            heading_overlap = query_terms & (set(tokens(heading)) - QUERY_STOP)
            if len(heading_overlap) >= 2:
                length = len(heading_overlap) + 1
        if not length and len(query_words) == 1 and tail == query_words and ":definition:" in identifier:
            length = 1
        if length:
            # Prefer the named technical unit over headings that share isolated words.
            scores[length + 1].append((identifier, path))
        elif ":group:" in identifier and tail == ["libraries"] and "library" in query_words:
            scores[1].append((identifier, path))
    best = scores[max(scores)] if scores else []
    return best[0] if len(best) == 1 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("output", type=Path)
    builder.add_argument("input", type=Path, nargs="+")
    builder.add_argument("--layer", action="append", default=[], metavar="NAME=PATH")
    builder.add_argument("--build-inputs", type=Path)
    builder.add_argument("--min-free-mib", type=int, default=0)
    builder.add_argument("--reuse-assets-from", type=Path)
    capture = sub.add_parser("capture-build-inputs")
    capture.add_argument("workspace", type=Path)
    capture.add_argument("output", type=Path)
    lookup = sub.add_parser("find")
    lookup.add_argument("revision", type=Path)
    lookup.add_argument("query")
    lookup.add_argument("--part", type=int)
    lookup.add_argument("--kind")
    lookup.add_argument("--source")
    lookup.add_argument("--exact", action="store_true")
    lookup.add_argument("--token-budget", type=int)
    lookup.add_argument("--revision-sha256")
    lookup.add_argument("--require-verified", action="store_true")
    status = sub.add_parser("status")
    status.add_argument("revision", type=Path)
    status.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.operation == "build":
        layers = {}
        for spec in args.layer:
            name, separator, path = spec.partition("=")
            if not separator or not re.fullmatch(r"[a-z]+", name) or name in layers:
                parser.error(f"Invalid or duplicate layer: {name}")
            layers[name] = Path(path)
        if args.min_free_mib < 0:
            parser.error("--min-free-mib must be nonnegative")
        if args.reuse_assets_from and "source" not in layers:
            parser.error("--reuse-assets-from requires a source layer")
        result = build(args.output, args.input, layers, args.build_inputs,
                       min_free_bytes=args.min_free_mib * 1024**2, reuse_assets_from=args.reuse_assets_from)
    elif args.operation == "capture-build-inputs":
        write_text(args.output, compact(build_bindings(args.workspace)) + "\n")
        return
    elif args.operation == "status":
        try:
            result = revision_status(args.revision, verify=args.verify)
        except (OSError, KeyError, ValueError) as exc:
            parser.exit(1, f"Cannot read local revision status: {exc}\n")
    else:
        try:
            revision = resolve_revision(args.revision)
            if args.revision_sha256 and digest(revision / "manifest.json") != args.revision_sha256:
                parser.error("Continuation revision does not match")
            result = review_guard(find(revision, args.query, part=args.part, kind=args.kind, source=args.source,
                                       exact_only=args.exact), args.require_verified)
        except (OSError, KeyError, ValueError, sqlite3.Error) as exc:
            parser.exit(1, f"Cannot read local lookup evidence: {exc}\n"
                           "Run python -m bnbc_pipeline.corpus_lookup status REVISION --verify before retrying.\n")
        sys.stdout.write(bounded_output(result, revision, args.query, args.token_budget,
                                        part=args.part, kind=args.kind, source=args.source, exact=args.exact,
                                        require_verified=args.require_verified))
        if result["status"] == "refused":
            raise SystemExit(1)
        return
    print(compact(result))
    if args.operation == "status" and result["local_integrity"] == "dirty":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
