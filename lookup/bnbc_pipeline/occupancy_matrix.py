"""Select one printed occupancy pair from a source-bound fire separation matrix."""
from itertools import combinations_with_replacement
from pathlib import PurePosixPath
import re


OCCUPANCY_CODE = re.compile(r"\b[A-Z][0-9]?\b", re.IGNORECASE)


def validate_matrix(matrix):
    labels = matrix["labels"]
    rows = matrix["rows"]
    if (matrix["layout"] != "lower_triangular_same_occupancy_labels" or not labels
            or labels != sorted(set(labels)) or len(rows) != len(labels)
            or any(not OCCUPANCY_CODE.fullmatch(label) for label in labels)
            or any(len(row) != position for position, row in enumerate(rows, 1))):
        raise ValueError("Inconsistent occupancy matrix labels or triangular row lengths")


def mentioned_occupancies(query, matrix):
    labels = set(matrix["labels"])
    return [match.upper() for match in OCCUPANCY_CODE.findall(query) if match.upper() in labels]


def pair_path(record, pair):
    filename = "-".join(label.lower() for label in sorted(pair)) + ".json"
    return PurePosixPath("ids", f"{record['part']:02}", "table", record["printed_id"], "pairs", filename).as_posix()


def pair_evidence(record, pair):
    structure = record["table_structure"]
    matrix = structure["matrix"]
    left, right = sorted(matrix["labels"].index(label) for label in pair)
    labels = [matrix["labels"][index] for index in (left, right)]
    value = matrix["rows"][right][left]
    selection = {"occupancies": labels, "printed_value": value}
    if re.fullmatch(r"\d+(?:\.\d+)?", value):
        selection["units"] = matrix["unit"]
    elif value.startswith(("NA", "NP")):
        marker = "§" if value.startswith("NA") else "†"
        selection["notes"] = [note for note in structure["notes"] if note["note_id"] == marker]
    else:
        selection["source_observation"] = structure["source_observation"]
    if observation := structure.get("pair_observations", {}).get("/".join(labels)):
        selection["source_observation"] = observation
    fields = ("id", "kind", "part", "printed_id", "title", "source", "source_sha256", "pages",
              "citation", "review_status", "numeric_use", "availability", "source_issue", "source_issues",
              "source_observation", "source_anomalies", "mandatory_evidence")
    evidence = {key: record[key] for key in fields if key in record}
    if "units" not in selection:
        evidence["numeric_use"] = "prohibited"
    return {**evidence, "matrix_selection": selection, "file": pair_path(record, labels)}


def matrix_pair_records(record):
    matrix = record["table_structure"]["matrix"]
    validate_matrix(matrix)
    for pair in combinations_with_replacement(matrix["labels"], 2):
        yield pair_evidence(record, pair)
