#!/usr/bin/env python3
"""
bnbc.py - retrieval CLI for the BNBC 2020 knowledge base
(github.com/AnwayDiptaPaul/bnbc-2020-database)

Commands
  status                      where the data lives, how fresh it is
  sync [--update]             clone / refresh the local copy
  toc [--part N] [--chapter K] [--all]
  route "query" [--part N] [-n 8]       rank clauses by title/number (fast)
  search "query" [--part N] [-n 8]      full-text rank over clause bodies
  pack "query" [--part N] [-n 4]        route+search, then print clause bodies,
                                        table summaries, figure paths (unverified discovery excerpts)
  clause ID [--part N] [--children]     print one clause (+ related assets)
  table ID --part N                     print a table JSON (cleaned, with confidence)
  figure ID --part N                    export a figure to PNG and print its path
  verify ID --part N [--span 2]         locate a candidate clause page in a Part PDF and
                                        render its page(s) to PNG (then `view` them)
  pdf-find "text" --part N [--clause ID] search the Part PDF text layer -> PDF page numbers
  pdf-page N --part P [--span 1]        render PDF page(s) to PNG
  pilot-find --index PATH QUERY        query the isolated SQLite pilot as JSON
  corpus-find --revision PATH QUERY    query an explicit built corpus as JSON

Data location: explicit BNBC_DB, ./BNBC_2020_DB, ./bnbc-2020-database, cwd, then cache.
Read-only commands never clone automatically; use sync explicitly for network updates.
PDFs resolve locally from BNBC_PDF_DIR or the packaged Sources/ (Roman or Arabic names).
Poppler must be on PATH for source-text extraction and rendering. No review is implied by rendering.
Defaults bound stdout to 16000 characters including metadata; --full explicitly removes this cap.
--require-verified refuses the legacy corpus until hash-bound reviewed evidence exists.

"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request, io, hashlib, contextlib, ntpath
from pathlib import Path, PurePosixPath
from collections import OrderedDict

REPO = "AnwayDiptaPaul/bnbc-2020-database"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
BLOB = f"https://github.com/{REPO}/blob/main/"
CACHE = os.path.expanduser("~/.cache/bnbc-2020-database")
FIG_OUT = os.path.join(tempfile.gettempdir(), "bnbc_figs")
PDF_CACHE = os.path.expanduser("~/.cache/bnbc-pdfs")

PART_DIRS = {
    1: "Part_01_Scope_and_Definitions",
    2: "Part_02_Administration_and_Enforcement",
    3: "Part_03_General_Building_Requirements",
    4: "Part_04_Fire_Protection",
    5: "Part_05_Building_Materials",
    6: "Part_06_Structural_Design",
    7: "Part_07_Construction_Practices_and_Safety",
    8: "Part_08_Building_Services",
    9: "Part_09_Alteration_and_Addition",
    10: "Part_10_Signs_and_Outdoor_Display",
}
PART_ROMANS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")

# Soft domain priors (from MAP.md): a hit only nudges ranking, never filters.
DOMAIN = {
    1: "definition abbreviation scope unit terminology",
    2: "permit inspection authority penalty enforcement",
    3: "occupancy setback floor area energy parking open space height construction type",
    4: "fire egress exit sprinkler alarm evacuation smoke extinguisher stair",
    5: "cement aggregate brick quality testing material",
    6: ("seismic earthquake wind load dead live snow base shear drift foundation footing pile soil "
        "concrete reinforced steel masonry timber bamboo prestressed ferrocement composite beam "
        "column slab shear wall detailing reinforcement ductile bearing settlement retaining "
        "storey period zone"),
    7: "construction site safety scaffolding demolition excavation formwork",
    8: "electrical wiring plumbing drainage hvac ventilation air-conditioning lift elevator "
       "escalator gas sanitary pipe",
    9: "alteration addition conservation heritage retrofit existing",
    10: "sign billboard hoarding neon display",
}

SYN = {
    "earthquake": ["seismic"], "quake": ["seismic"], "seismic": ["earthquake"],
    "story": ["storey"], "stories": ["storeys"], "storey": ["story"],
    "rcc": ["reinforced", "concrete"], "rc": ["reinforced", "concrete"],
    "pga": ["seismic", "zone"], "sway": ["drift"], "drift": ["sway"],
    "rebar": ["reinforcement"], "stirrup": ["tie", "transverse"],
    "elevator": ["lift"], "lift": ["elevator"],
    "exit": ["egress"], "egress": ["exit"],
    "footing": ["foundation"], "foundation": ["footing"],
    "wind": ["cyclone"], "cyclone": ["wind"],
    "deflection": ["serviceability"], "cover": ["concrete cover"],
}
STOP = set("a an the of for and or to in on at by is are be what which how does do with from as per "
           "under over shall required requirement requirements bnbc code clause section sec "
           "bangladesh national building my me i we it this that".split())

GARBLE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ue000-\uf8ff]")


# ----------------------------------------------------------------------------- data source
def _has_db(p):
    return p and os.path.isfile(os.path.join(p, "MAP.md")) and os.path.isdir(os.path.join(p, "Part_06_Structural_Design"))


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def _safe_tar(tf, dest, *, root_prefix=None):
    """Validate the archive layout and resource bounds before extracting."""
    dest = Path(dest).resolve()
    reserved = re.compile(r"^(?:con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)", re.I)
    members = []
    roots = set()
    seen = {}
    total_size = 0
    for index, member in enumerate(tf, 1):
        total_size += member.size
        if index > 15000 or member.size < 0 or total_size > 512 * 1024 * 1024:
            raise ValueError("archive resource limit exceeded")
        name = member.name.replace("\\", "/")
        parts = PurePosixPath(name).parts
        if (not parts or name.startswith("/") or ntpath.splitdrive(name)[0]
                or ".." in parts or member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE)
                or member.issparse()
                or any(part.endswith((" ", ".")) or reserved.match(part)
                       or re.search(r'[<>:"|?*\x00-\x1f]', part) for part in parts)):
            raise ValueError("unsafe archive member: " + member.name)
        target = (dest / name).resolve()
        if target == dest or not target.is_relative_to(dest):
            raise ValueError("archive path escapes destination")
        key = str(target).casefold()
        if key in seen:
            raise ValueError("duplicate archive path")
        seen[key] = member.isdir()
        roots.add(parts[0])
        members.append((member, target))
    if root_prefix and (len(roots) != 1 or not next(iter(roots)).startswith(root_prefix)):
        raise ValueError("unexpected archive root")
    if any(seen.get(str(parent).casefold()) is False
           for _, target in members for parent in target.parents if parent != dest):
        raise ValueError("archive file conflicts with a directory")
    for member, target in members:
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with tf.extractfile(member) as inp, target.open("xb") as out:
                shutil.copyfileobj(inp, out)


def _previous_cache(cache):
    return cache.with_name(f".{cache.name}-previous")


def _checked_archive(expected_sha256):
    if not expected_sha256 or not re.fullmatch(r"[a-fA-F0-9]{64}", expected_sha256):
        raise ValueError("Archive fallback requires a trusted SHA-256 via --archive-sha256")
    limit = 128 * 1024 * 1024
    url = f"https://codeload.github.com/{REPO}/tar.gz/refs/heads/main"
    for attempt in range(2):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                if response.status != 200 or response.headers.get_content_type() not in {
                    "application/gzip", "application/x-gzip", "application/octet-stream",
                }:
                    raise ValueError("Expected an HTTP 200 gzip archive")
                data = response.read(limit + 1)
            break
        except OSError:
            if attempt == 1:
                raise
    if len(data) > limit or not data.startswith(b"\x1f\x8b"):
        raise ValueError("Archive exceeds the size limit or has an invalid gzip header")
    if hashlib.sha256(data).hexdigest() != expected_sha256.lower():
        raise ValueError("Archive SHA-256 differs from the trusted value")
    return data


def sync(update=False, quiet=False, *, archive_sha256=None):
    """Stage updates, validate their contents and retain the last working cache."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from bnbc_pipeline.revision_pointer import pointer_update_lock

    cache = Path(CACHE).absolute()
    cache.parent.mkdir(parents=True, exist_ok=True)
    log = (lambda *a: None) if quiet else (lambda *a: print(*a, file=sys.stderr))
    with pointer_update_lock(cache):
        return _sync_locked(cache, update, log, archive_sha256)


def _sync_locked(cache, update, log, archive_sha256):
    previous = _previous_cache(cache)
    if cache.is_symlink() or previous.is_symlink():
        raise ValueError("Cache and recovery paths must be local directories")
    if not cache.exists() and _has_db(previous):
        os.replace(previous, cache)
    if _has_db(cache) and not update:
        return str(cache)
    existing_git = _has_db(cache) and (cache / ".git").is_dir()
    remote = f"https://github.com/{REPO}.git"
    with tempfile.TemporaryDirectory(prefix="bnbc-sync-", dir=cache.parent) as td:
        stage = Path(td) / "clone"
        try:
            if existing_git:
                commands = [
                    ["git", "clone", "--no-local", "--", str(cache), str(stage)],
                    ["git", "-C", str(stage), "remote", "set-url", "origin", remote],
                    ["git", "-C", str(stage), "pull", "--ff-only"],
                ]
            else:
                commands = [["git", "clone", "--depth", "1", remote, str(stage)]]
            commands.append(["git", "-C", str(stage), "fsck", "--full", "--no-dangling"])
            for command in commands:
                result = _run(command, timeout=240)
                if result.returncode:
                    raise OSError((result.stderr or result.stdout).strip()[:300] or "Git stage failed")
            if not _has_db(stage):
                raise OSError("Staged Git checkout is missing the database")
            good = True
        except (OSError, subprocess.TimeoutExpired) as exc:
            if existing_git:
                raise RuntimeError(f"sync failed; previous cache remains available (not refreshed): {exc}") from exc
            good = False
        if not good:
            log("Clone unavailable. Checking the archive fallback.")
            data = _checked_archive(archive_sha256)
            unpack = Path(td) / "archive"
            unpack.mkdir()
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
                _safe_tar(tf, unpack, root_prefix="bnbc-2020-database-")
            roots = list(unpack.iterdir())
            if len(roots) != 1 or not roots[0].is_dir() or not roots[0].name.startswith("bnbc-2020-database-"):
                raise ValueError("unexpected archive root")
            stage = roots[0]
        if not _has_db(str(stage)):
            raise ValueError("downloaded database is incomplete")
        if _has_db(cache):
            if previous.exists():
                os.replace(previous, Path(td).with_name(Path(td).name + "-previous"))
            os.replace(cache, previous)
        elif cache.exists():
            os.replace(cache, Path(td).with_name(Path(td).name + "-incomplete"))
        try:
            os.replace(stage, cache)
        except Exception:
            if not cache.exists() and _has_db(previous):
                os.replace(previous, cache)
            raise
    return str(cache)


def find_root(allow_sync=True):
    configured = os.environ.get("BNBC_DB")
    if configured and not _has_db(configured):
        raise ValueError("BNBC_DB is not a database root: " + configured)
    for candidate in (configured, os.path.join(os.getcwd(), "BNBC_2020_DB"),
                      os.path.join(os.getcwd(), "bnbc-2020-database"), os.getcwd(), CACHE, _previous_cache(Path(CACHE))):
        if _has_db(candidate):
            return os.path.abspath(candidate)
    if not allow_sync or os.environ.get("BNBC_NO_CLONE"):
        return None
    return sync(quiet=False)


class Src:
    """Reads files from a local checkout, or from raw.githubusercontent.com as a fallback."""
    def __init__(self, root):
        self.root = root

    @property
    def remote(self):
        return self.root is None

    def _checked_rel(self, rel):
        rel = str(rel).replace("\\", "/")
        if rel.startswith("/") or ntpath.splitdrive(rel)[0] or ".." in PurePosixPath(rel).parts:
            raise ValueError("unsafe dataset-relative path")
        if self.root and not (Path(self.root) / rel).resolve().is_relative_to(Path(self.root).resolve()):
            raise ValueError("dataset path escapes root")
        if "/mmd/" in "/" + rel or rel.lower().endswith(".mmd"):
            raise ValueError("flowchart assets quarantined pending source-backed review")
        return rel

    def _raw(self, rel, binary=False):
        rel = self._checked_rel(rel)
        try:
            data = urllib.request.urlopen(RAW + urllib.request.quote(rel), timeout=60).read()
        except Exception:
            return None
        return data if binary else data.decode("utf-8", "replace")

    def text(self, rel):
        rel = self._checked_rel(rel)
        if self.root:
            p = os.path.join(self.root, rel)
            return Path(p).read_text(encoding="utf-8", errors="replace") if os.path.isfile(p) else None
        return self._raw(rel)

    def local_path(self, rel):
        """Absolute path to a file (downloads it first in remote mode)."""
        rel = self._checked_rel(rel)
        if self.root:
            p = os.path.join(self.root, rel)
            return p if os.path.isfile(p) else None
        data = self._raw(rel, binary=True)
        if data is None:
            return None
        folder = Path(FIG_OUT) / "raw" / hashlib.sha256(data).hexdigest()
        folder.mkdir(parents=True, exist_ok=True)
        out = folder / PurePosixPath(rel).name
        with tempfile.TemporaryDirectory(prefix="download-", dir=folder) as td:
            staged = Path(td) / "payload"
            staged.write_bytes(data)
            os.replace(staged, out)
        return str(out)

    def glob(self, pattern):
        if not self.root:
            return None
        return sorted(os.path.relpath(p, self.root).replace("\\", "/") for p in glob.glob(os.path.join(self.root, pattern)))


# ----------------------------------------------------------------------------- helpers
def clean(text):
    """Replace unreadable extraction glyphs with a visible marker; return (text, count)."""
    n = len(GARBLE.findall(text))
    text = GARBLE.sub("⟨?⟩", text)
    text = re.sub(r"(⟨\?⟩\s*){3,}", "⟨?⟩…", text)
    return text, n


def stem(w):
    for suf in ("ings", "ing", "es", "s", "ed"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def toks(s):
    return [stem(w) for w in re.findall(r"[a-z0-9][a-z0-9.\-]*", s.lower()) if w not in STOP]


def part_arg(v):
    if v is None:
        return None
    v = str(v).strip().lower().removeprefix("part ").strip()
    if v.isdigit():
        if int(v) not in PART_DIRS:
            raise ValueError("Part must be between 1 and 10")
        return int(v)
    if v.upper() in PART_ROMANS:
        return PART_ROMANS.index(v.upper()) + 1
    for n, d in PART_DIRS.items():
        if v in d.lower():
            return n
    sys.exit(f"unknown part: {v}")


def part_of(path):
    m = re.match(r"Part_(\d\d)_", path)
    return int(m.group(1)) if m else None


def parse_front(text):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm = {}
    for ln in text[3:end].strip().splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            v = v.strip()
            if v.startswith("["):
                try:
                    v = json.loads(v)
                except Exception:
                    v = re.findall(r'"([^"]+)"', v)
            else:
                v = v.strip('"')
            fm[k.strip()] = v
    return fm, text[end + 4:].lstrip("\n")


_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*`([^`]+)`\s*\|\s*$")


def load_index(src, parts=None):
    """Parse every CLAUSE_ROUTER.md clause index -> list of entry dicts."""
    entries = []
    for n in (parts or sorted(PART_DIRS)):
        txt = src.text(f"{PART_DIRS[n]}/CLAUSE_ROUTER.md")
        if not txt:
            continue
        chapter = ""
        for ln in txt.splitlines():
            m = re.match(r"\| \*\*Chapter: (.*?)\*\*", ln)
            if m:
                chapter = m.group(1)
                continue
            m = _ROW.match(ln)
            if m and m.group(3).startswith("clauses/"):
                entries.append(dict(part=n, clause=m.group(1).strip("* "), title=m.group(2),
                                    chapter=chapter, file=f"{PART_DIRS[n]}/{m.group(3)}"))
    return entries


def expand(query):
    base = toks(query)
    syn = []
    for w in re.findall(r"[a-z0-9]+", query.lower()):
        for s in SYN.get(w, []):
            syn += toks(s)
    return base, [s for s in syn if s not in base]


def domain_boost(qtoks):
    hint = {}
    for n, kw in DOMAIN.items():
        hit = len(set(qtoks) & set(toks(kw)))
        if hit:
            hint[n] = 1 + min(0.5, 0.2 * hit)
    return hint


def score_titles(entries, query):
    base, syn = expand(query)
    ids = set(re.findall(r"\d+(?:\.\d+)+|\b\d+\b", query))
    hints = domain_boost(base + syn)
    phrase = " ".join(base)
    out = []
    for e in entries:
        tt = toks(e["title"])
        ts = set(tt)
        s = sum(1.0 for q in base if q in ts) + sum(0.6 for q in syn if q in ts)
        s += 0.4 * sum(1 for q in base if q in set(toks(e["chapter"])))
        if phrase and len(base) > 1 and phrase in " ".join(tt):
            s += 2.0
        if e["clause"] in ids:
            s += 6.0
        elif any(e["clause"].startswith(i + ".") for i in ids):
            s += 0.8
        if s <= 0:
            continue
        s = s / (1 + 0.03 * len(tt)) * hints.get(e["part"], 1.0)
        out.append((s, e))
    out.sort(key=lambda x: (-x[0], len(x[1]["clause"])))
    return out


def fulltext(src, query, parts=None):
    if src.remote:
        return []
    base, syn = expand(query)
    if not base:
        return []
    phrase = " ".join(re.findall(r"[a-z0-9]+", query.lower()))
    res = []
    for n in parts or sorted(PART_DIRS):
        for rel in src.glob(f"{PART_DIRS[n]}/clauses/*.md") or []:
            txt = src.text(rel)
            low = txt.lower()
            words = [stem(w) for w in re.findall(r"[a-z0-9]+", low)]
            cnt = {}
            for w in words:
                cnt[w] = cnt.get(w, 0) + 1
            s = 0.0
            have = 0
            for q in base:
                c = cnt.get(q, 0)
                if c:
                    have += 1
                    s += min(c, 5)
            if not have:
                continue
            s *= (have / len(base)) ** 2
            s += 0.3 * sum(min(cnt.get(q, 0), 3) for q in syn)
            if len(base) > 1 and phrase in low:
                s += 6
            fm, _ = parse_front(txt)
            res.append((s, dict(part=n, clause=fm.get("clause", ""), title=fm.get("title", ""),
                                chapter=fm.get("chapter_title", ""), file=rel)))
    res.sort(key=lambda x: -x[0])
    return res


def hybrid(src, entries, query, parts=None, k=8):
    t = score_titles(entries, query)
    f = fulltext(src, query, parts)
    merged = OrderedDict()
    tm = t[0][0] if t else 1
    fm_ = f[0][0] if f else 1
    for s, e in t:
        path = PurePosixPath(e["file"].replace("\\", "/")).as_posix()
        merged.setdefault(path, [0.6 * s / tm, {**e, "file": path}, "title"])
    seen_text = set()
    for s, e in f[:60]:
        path = PurePosixPath(e["file"].replace("\\", "/")).as_posix()
        if path in seen_text:
            continue
        seen_text.add(path)
        if path in merged:
            merged[path][0] += 0.4 * s / fm_
            merged[path][2] = "title+text"
        else:
            merged[path] = [0.4 * s / fm_, {**e, "file": path}, "text"]
    ranked = sorted(merged.values(), key=lambda x: -x[0])
    return [(round(s, 3), e, how) for s, e, how in ranked[:k]]


def read_clause(src, rel):
    txt = src.text(rel)
    if txt is None:
        return None
    fm, body = parse_front(txt)
    return fm, body


def sib(rel, kind):
    """Resolve a '../json/x.json' reference from a clause path into a repo-relative path."""
    base = os.path.dirname(os.path.dirname(rel))
    return os.path.normpath(os.path.join(os.path.dirname(rel), kind)).replace("\\", "/") if kind.startswith("..") else f"{base}/{kind}"


def summarize_table(src, rel):
    txt = src.text(rel)
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except Exception:
        return None
    rows = d.get("rows") or []
    return dict(file=rel, ref=d.get("bnbc_reference", ""), title=d.get("title", ""),
                conf=d.get("_confidence", "?"), nrows=len(rows), ncols=len(d.get("columns") or []))


def md_table(cols, rows):
    if not cols or any(not isinstance(r, list) or len(r) != len(cols) for r in rows):
        return "IRREGULAR UNVERIFIED TABLE (all cells retained):\n" + json.dumps(
            {"columns": cols, "rows": rows}, ensure_ascii=False, indent=2)
    def cell(value):
        return clean(str(value))[0].replace("\n", " ").replace("|", "\\|")
    return "\n".join(["| " + " | ".join(map(cell, cols)) + " |", "|" + "---|" * len(cols)]
                     + ["| " + " | ".join(map(cell, r)) + " |" for r in rows])


GARBLE_NOTE = ("NOTE: {n} unreadable glyph(s) marked ⟨?⟩ (symbol-font extraction loss: Greek letters, "
               "subscripts, ≤/≥ and similar). Do not guess them - confirm numeric limits against the figure/"
               "table image or the official BNBC before using them in design.")



def window(body, qtoks, max_chars):
    """Keep the heading, then the stretch of the clause where query terms are densest."""
    if not max_chars or len(body) <= max_chars:
        return body, 0
    head = body[: max(200, max_chars // 4)]
    head = head.rsplit("\n", 1)[0] if "\n" in head else head
    rest = body[len(head):]
    budget = max_chars - len(head)
    if not qtoks:
        return head + rest[:budget], len(body) - max_chars
    lines = rest.split("\n")
    hits = [sum(1 for w in re.findall(r"[a-z0-9]+", ln.lower()) if stem(w) in qtoks) for ln in lines]
    best, best_i = -1, 0
    for i in range(len(lines)):
        tot, size, j = 0, 0, i
        while j < len(lines) and size + len(lines[j]) + 1 <= budget:
            tot += hits[j]; size += len(lines[j]) + 1; j += 1
        if tot > best:
            best, best_i, best_j = tot, i, j
    seg = "\n".join(lines[best_i:best_j])
    skipped = len("\n".join(lines[:best_i]))
    mid = f"\n… [{skipped} chars skipped] …\n" if skipped else "\n"
    return head + mid + seg, len(body) - len(head) - len(seg)

def emit_clause(src, e, max_chars=4000, assets=True, qtoks=None):
    got = read_clause(src, e["file"])
    if not got:
        raise ValueError("missing clause file: " + e["file"])
    fm, original = got
    # Diagnostics describe the complete record, regardless of excerpt selection.
    own = fm.get("clause", e["clause"])
    other = sorted({i for i in re.findall(r"\nChapter \d+\n(\d+(?:\.\d+)+)\n", "\n" + original) if i != own})
    body, n = clean(original)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    body, cut = window(body, qtoks, max_chars)
    print(f"### BNBC 2020 - Part {e['part']} - Sec {own} - {fm.get('title', e['title'])}")
    print("REVIEW_STATUS: unreviewed; numeric_use: prohibited without exact source review.")
    if fm.get('source_pdf_sha256') and fm.get('pdf_page_start'):
        print(f"SOURCE: SHA256 {fm['source_pdf_sha256']} - PDF pages {fm['pdf_page_start']}-{fm.get('pdf_page_end',fm['pdf_page_start'])}; source transcription remains unreviewed.")
        print("Record locator: " + str(fm.get('record_id','not supplied')))
    else:
        print("Source page/hash binding: unavailable in legacy clause metadata.")
    if n:
        print(GARBLE_NOTE.format(n=n))
    if other:
        print("WARNING: full file contains other section headings: " + ", ".join(other[:12]))
    flows = fm.get("related_flowcharts") or []
    if flows:
        print(f"QUARANTINED: {len(flows)} flowchart reference(s); no procedure evidence supplied.")
    if cut:
        print(f"INCOMPLETE EXCERPT: {cut} characters omitted; conditions/exceptions may be missing.")
    print(body)
    if assets:
        print("Related assets are UNVERIFIED discovery locators, not design inputs.")
        for t in fm.get("related_tables") or []:
            rel = sib(e["file"], t)
            info = summarize_table(src, rel)
            if info:
                print(f"- {info['ref']}: unreviewed, {info['nrows']} extracted rows; {rel}")
        for f in fm.get("related_diagrams") or []:
            print("- unreviewed figure: " + sib(e["file"], f))
    return n


# ----------------------------------------------------------------------------- commands
def cmd_status(a, src):
    print("mode:", "REMOTE (raw.githubusercontent.com, no full-text search)" if src.remote else f"local · {src.root}")
    if src.root and os.path.isdir(os.path.join(src.root, ".git")):
        r = _run(["git", "-C", src.root, "log", "-1", "--format=%h %ci %s"])
        print("commit:", r.stdout.strip())
    if src.root:
        for n, d in PART_DIRS.items():
            c = len(glob.glob(os.path.join(src.root, d, "clauses", "*.md")))
            print(f"  Part {n:>2}: {c:>5} clauses  {d}")


def cmd_sync(a, src):
    p = sync(update=a.update, archive_sha256=a.archive_sha256)
    if not p:
        raise RuntimeError("sync failed; no refreshed database available")
    print("ready:", p)


def cmd_toc(a, src):
    entries = load_index(src, [part_arg(a.part)] if a.part else None)
    chapters = OrderedDict()
    for e in entries:
        chapters.setdefault((e["part"], e["chapter"]), []).append(e)
    for (p, ch), es in chapters.items():
        if a.chapter and a.chapter.lower() not in ch.lower() and a.chapter != es[0]["clause"].split(".")[0]:
            continue
        print(f"## Part {p} · {ch}  ({len(es)} clauses)")
        if a.part and (a.chapter or a.all):
            for e in es:
                if a.all or e["clause"].count(".") <= 2:
                    print(f"  {e['clause']:<12} {e['title']}")


def cmd_route(a, src):
    p = part_arg(a.part)
    entries = load_index(src, [p] if p else None)
    res = score_titles(entries, a.query)[: a.n]
    if a.json:
        sys.stdout.write(json.dumps([dict(score=round(s, 2), **e) for s, e in res], indent=1) + "\n")
        return
    if not res:
        print("no title matches - try `search` (full text) or rephrase with code terminology"); return
    for s, e in res:
        print(f"{s:5.2f}  Part {e['part']:>2}  {e['clause']:<12} {e['title']}\n        {e['file']}")


def cmd_search(a, src):
    if src.remote:
        sys.exit("full-text search needs a local copy: run `bnbc.py sync`")
    p = part_arg(a.part)
    res = fulltext(src, a.query, [p] if p else None)[: a.n]
    if a.json:
        sys.stdout.write(json.dumps([dict(score=round(s, 2), **e) for s, e in res], indent=1) + "\n")
        return
    for s, e in res:
        print(f"{s:6.1f}  Part {e['part']:>2}  {e['clause']:<12} {e['title']}\n        {e['file']}")
    if not res:
        print("no hits")


def cmd_pack(a, src):
    p = part_arg(a.part)
    parts = [p] if p else None
    entries = load_index(src, parts)
    res = hybrid(src, entries, a.query, parts, a.n)
    if a.json:
        keywords, expanded = expand(a.query)
        qtoks = set(keywords + expanded)
        results = []
        for score, entry, method in res:
            with io.StringIO() as excerpt, contextlib.redirect_stdout(excerpt):
                garbled = emit_clause(src, entry, a.max_chars, qtoks=qtoks)
                context = excerpt.getvalue()
            results.append({"part": entry["part"], "printed_id": entry["clause"], "title": entry["title"],
                            "file": entry["file"], "score": round(score, 2), "method": method,
                            "unreadable_glyphs": garbled, "context_markdown": context})
        sys.stdout.write(json.dumps({
            "status": "candidate" if results else "not_found", "scope": "legacy discovery",
            "review_status": "unreviewed", "numeric_use": "prohibited", "results": results,
        }, ensure_ascii=False, separators=(",", ":")) + "\n")
        return
    if not res:
        print("no matches; rephrase using code terminology (e.g. 'storey drift', 'design base shear')"); return
    b_, s_ = expand(a.query)
    qt = set(b_ + s_)
    print(f"# BNBC 2020 context pack — query: “{a.query}”\n")
    print("Ranked: " + " · ".join(f"{e['part']}:{e['clause']}" for _, e, _ in res) + "\n")
    garbled = 0
    for s, e, how in res:
        garbled += emit_clause(src, e, a.max_chars, qtoks=qt)
        print("\n---\n")
    if garbled:
        print(GARBLE_NOTE.format(n=garbled))
    print("\nINCOMPLETE discovery context: no critical answer is authorized until exact source conditions, assets and exceptions are reviewed.")


def _find_entries(src, cid, part):
    entries = load_index(src, [part] if part else None)
    exact = [e for e in entries if e["clause"] == cid]
    kids = [e for e in entries if e["clause"].startswith(cid + ".")]
    if not exact and src.root:  # router may omit a file that exists
        for n in ([part] if part else sorted(PART_DIRS)):
            for rel in src.glob(f"{PART_DIRS[n]}/clauses/clause_{cid}_*.md") or []:
                fm, _ = parse_front(src.text(rel))
                exact.append(dict(part=n, clause=cid, title=fm.get("title", ""), chapter=fm.get("chapter_title", ""), file=rel))
    return exact, kids


def cmd_clause(a, src):
    p = part_arg(a.part)
    cid = a.id.lower().replace("sec", "").strip(" .")
    exact, kids = _find_entries(src, cid, p)
    if len(exact) > 1:
        print(f"AMBIGUOUS REFERENCE: {cid} resolves to {len(exact)} source occurrences; no single provision selected.\n")
        for entry in exact:
            metadata, _ = read_clause(src, entry['file'])
            print(f"  Part {entry['part']} - {entry['title']} - PDF {metadata.get('pdf_page_start', '?')} - {metadata.get('record_id', entry['file'])}")
        print("Use the exact record locator for source-backed lookup; the following are discovery candidates only.\n")
    n = 0
    for e in exact:
        n += emit_clause(src, e, a.max_chars)
        print()
    if kids and (a.children or not exact):
        print(f"**Sub-clauses of {cid}** ({len(kids)})")
        for e in kids[:80]:
            print(f"  Part {e['part']} · {e['clause']:<12} {e['title']}")
        if a.children:
            print("\n---\n")
            for e in kids[:40]:
                n += emit_clause(src, e, a.max_chars, assets=False)
                print("\n---\n")
    elif not exact:
        print(f"clause {cid} not found - try `route \"{cid}\"` or `toc --part N --chapter K`")
    if n:
        print(GARBLE_NOTE.format(n=n))


def _table_rel(src, pn, tid):
    base = f"{PART_DIRS[pn]}/json/table_{pn:02d}_"
    cands = [f"{base}{tid}.json", f"{base}{tid}..json", f"{base}{tid.rstrip('.')}.json"]
    for c in cands:
        if src.text(c) is not None:
            return c
    if src.root:
        g = src.glob(f"{PART_DIRS[pn]}/json/table_{pn:02d}_{tid}*.json")
        return next((r for r in g if os.path.basename(r).removesuffix(".json").removeprefix(f"table_{pn:02d}_").rstrip(".") == tid.rstrip(".")), None)
    return None


def cmd_table(a, src):
    pn = part_arg(a.part)
    if not pn:
        raise ValueError("--part is required for tables")
    tid = a.id.replace("Table", "").strip()
    rel = _table_rel(src, pn, tid)
    if not rel:
        raise ValueError(f"table {tid} not found in Part {pn}")
    d = json.loads(src.text(rel))
    print(f"### {d.get('bnbc_reference')} - Part {pn}")
    print("REVIEW_STATUS: unreviewed; numeric_use: prohibited. Legacy confidence is not verification.")
    print("Caption and cells may be wrong. _context is NOT independent corroboration.")
    print(md_table(d.get("columns") or [], d.get("rows") or []))
    if d.get("_context"):
        print("\nUnverified extraction context:\n" + clean(d["_context"])[0][:1800])
    print("Required next step: locate exact source table/page and visually review cells, units and notes.")


def cmd_figure(a, src):
    pn = part_arg(a.part)
    if not pn:
        sys.exit("--part is required for figures")
    fid = a.id.replace("Figure", "").replace("Fig", "").strip()
    base = f"{PART_DIRS[pn]}/webp/fig_{pn:02d}_"
    rel = next((c for c in (f"{base}{fid}.webp", f"{base}{fid}..webp", f"{base}{fid.rstrip('.')}.webp")
                if (src.local_path(c))), None)
    if not rel and src.root:
        g = src.glob(f"{PART_DIRS[pn]}/webp/fig_{pn:02d}_{fid}*.webp")
        rel = next((r for r in g if os.path.basename(r).removesuffix(".webp").removeprefix(f"fig_{pn:02d}_").rstrip(".") == fid.rstrip(".")), None)
    if not rel:
        sys.exit(f"figure {fid} not found in Part {pn}")
    print("REVIEW_STATUS: unreviewed; figure content/caption not verified; numeric_use prohibited.", file=sys.stderr)
    path = src.local_path(rel)
    os.makedirs(FIG_OUT, exist_ok=True)
    out = os.path.join(FIG_OUT, os.path.basename(rel).replace(".webp", ".png"))
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        if im.width < 900:  # upscale small scans so symbols stay legible when viewed
            f = 900 / im.width
            im = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
        im.save(out)
    except Exception as ex:
        print(f"(PIL unavailable: {ex}); original webp:", file=sys.stderr)
        out = path
    print(out)
    print("(view the PNG and read its printed caption - the figure id is not guaranteed to match the table you want)",
          file=sys.stderr)


# ----------------------------------------------------------------------------- source PDFs (rendered pages still require review)
def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as inp:
        for block in iter(lambda: inp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def pdf_path(pn):
    if pn not in PART_DIRS:
        raise ValueError("Part must be 1-10")
    roman = PART_ROMANS[pn-1]
    names = [f"BNBC_2020_Part-{pn}.pdf", f"BNBC_2020_Part-{roman}.pdf"]
    configured = os.environ.get("BNBC_PDF_DIR")
    source_dir = Path(configured) if configured else Path(__file__).resolve().parents[2] / "Sources"
    for name in names:
        candidate = source_dir / name
        if candidate.is_file():
            if not candidate.resolve().is_relative_to(source_dir.resolve()):
                raise ValueError("PDF escapes source root")
            with candidate.open("rb") as inp:
                if inp.read(5) != b"%PDF-":
                    raise ValueError("invalid PDF header")
            return str(candidate.resolve())
    if configured:
        raise ValueError("requested PDF is absent from BNBC_PDF_DIR; refusing network substitution")
    raise ValueError("source PDF missing; configure BNBC_PDF_DIR with the matching source files")


def pdf_pages(pn):
    pdf = pdf_path(pn)
    tool = shutil.which("pdftotext")
    if not tool:
        raise RuntimeError("pdftotext not available; add Poppler to PATH")
    source_hash = file_hash(pdf)
    tool_hash = file_hash(tool)
    options = ["-layout", "-enc", "UTF-8"]
    binding = [source_hash, tool_hash, options]
    cache_key = hashlib.sha256(json.dumps(binding, separators=(",", ":")).encode("utf-8")).hexdigest()
    folder = Path(PDF_CACHE) / cache_key
    receipt = folder / "extraction.json"
    if receipt.is_file():
        try:
            cached = json.loads(receipt.read_text(encoding="utf-8"))
            text = cached["text"]
            if cached["binding"] == binding and hashlib.sha256(text.encode("utf-8")).hexdigest() == cached["sha256"]:
                return text.split("\f")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="text-", dir=folder) as td:
        candidate = Path(td) / "layout.txt"
        r = _run([tool, *options, pdf, str(candidate)], timeout=120)
        if r.returncode or not candidate.is_file():
            raise RuntimeError("pdftotext failed: " + (r.stderr or "")[:200])
        if file_hash(pdf) != source_hash or file_hash(tool) != tool_hash:
            raise RuntimeError("source PDF or text extractor changed during extraction")
        text = candidate.read_text(encoding="utf-8", errors="replace")
        cached = {"binding": binding, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "text": text}
        staged = Path(td) / receipt.name
        staged.write_text(json.dumps(cached, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(staged, receipt)
    return text.split("\f")


def find_heading(pages, cid, title=""):
    """PDF pages where clause `cid` starts a line followed by text (skips table-of-contents dot leaders)."""
    pat = re.compile(r"^[ \t]*" + re.escape(cid) + r"[ \t]+(?=\S)", re.M)
    words = [w for w in re.findall(r"[a-z]{4,}", title.lower())][:2]
    hits = []
    for i, p in enumerate(pages, 1):
        for m in pat.finditer(p):
            line = p[m.start(): p.find("\n", m.start())].strip()
            if re.search(r"\.{4,}|…", line):
                continue
            ok = all(w in line.lower() or w in p[m.end(): m.end() + 200].lower() for w in words) if words else True
            hits.append((0 if ok else 1, i, line[:110]))
    hits.sort()
    return [(i, l) for _, i, l in hits]


def render(pn, first, span=1, dpi=150, *, clause_id=None, expected_source_sha256=None):
    if first < 1 or not 1 <= span <= 20 or not 50 <= dpi <= 600:
        raise ValueError("page>=1, span=1..20 and DPI=50..600 required")
    pdf = pdf_path(pn)
    source_hash = file_hash(pdf)
    if expected_source_sha256 and source_hash != expected_source_sha256:
        raise ValueError("source PDF hash does not match this record; no evidence rendered")
    folder = Path(FIG_OUT) / source_hash
    folder.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=f"p{first}-s{span}-dpi{dpi}-", dir=folder))
    prefix = run / "page"
    try:
        r = _run(["pdftoppm", "-f", str(first), "-l", str(first+span-1), "-r", str(dpi),
                  "-png", pdf, str(prefix)], timeout=120)
        if r.returncode:
            raise RuntimeError("pdftoppm failed; no evidence returned: " + (r.stderr or "")[:200])
        found = {}
        for path in run.iterdir():
            m = re.fullmatch(r"page-(\d+)\.png", path.name)
            if not path.is_file() or not m or int(m[1]) in found:
                raise RuntimeError("unexpected/duplicate rendered page")
            found[int(m[1])] = path
        expected = list(range(first, first+span))
        if set(found) != set(expected):
            raise RuntimeError("incomplete/wrong rendered page set; no evidence returned")
        try:
            from PIL import Image
        except ImportError as exc:
            raise RuntimeError("Pillow is required to validate rendered evidence") from exc
        for path in found.values():
            with Image.open(path) as im:
                if im.format != "PNG":
                    raise RuntimeError("renderer produced a non-PNG image")
                if min(im.size) < 10:
                    raise RuntimeError("rendered image too small")
                im.verify()
        if file_hash(pdf) != source_hash:
            raise RuntimeError("source PDF changed during rendering; no evidence returned")
        selection = "explicit_file_page"
        if expected_source_sha256:
            selection = "hash_bound_clause_span"
        elif clause_id:
            selection = "text_layer_heading_candidate"
        evidence = {"verification_status":"rendered_unreviewed", "review_status":"unreviewed",
                    "numeric_use":"prohibited", "page_selection":selection, "source_part":pn,
                    "source_pdf":pdf, "source_pdf_sha256":source_hash, "dpi":dpi,
                    "pages":[{"pdf_page":n,"path":str(found[n]),"sha256":file_hash(found[n])} for n in expected]}
        if clause_id:
            evidence["requested_clause_id"] = clause_id
        (run / "render.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf-8")
        return [str(found[n]) for n in expected]
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("render failed; no evidence returned: " + str(exc)) from exc


def cmd_pdf_find(a, src):
    pn = part_arg(a.part)
    if not pn:
        sys.exit("--part is required")
    pages = pdf_pages(pn)
    if a.clause:
        hits = find_heading(pages, a.clause.strip(" ."), a.query if a.query != "-" else "")
        if not hits:
            print("no heading hit; try a plain-text query without --clause")
        for i, line in hits[: a.n]:
            print(f"PDF p.{i:<5} {line}")
        return
    q = a.query.lower()
    shown = 0
    for i, p in enumerate(pages, 1):
        low = p.lower()
        if q in low:
            j = low.index(q)
            line = p[max(0, p.rfind("\n", 0, j)): p.find("\n", j)].strip()
            print(f"PDF p.{i:<5} x{low.count(q):<3} {line[:110]}")
            shown += 1
            if shown >= a.n:
                break
    if not shown:
        print("no hit (the text layer garbles symbols/Bengali header; try fewer words)")


def cmd_pdf_page(a, src):
    pn = part_arg(a.part)
    if not pn:
        sys.exit("--part is required")
    for o in render(pn, int(a.page), a.span, a.dpi):
        print(o)


def cmd_verify(a, src):
    if not 1 <= a.span <= 20 or not 50 <= a.dpi <= 600:
        raise ValueError("span=1..20 and DPI=50..600 required")
    cid = a.id.lower().replace("sec", "").strip(" .")
    pn = part_arg(a.part)
    exact, _ = _find_entries(src, cid, pn)
    if not pn:
        parts = sorted({e["part"] for e in exact})
        if len(parts) != 1:
            sys.exit(f"clause {cid}: pass --part (found in Parts {parts or 'none'})")
        pn = parts[0]
    if len(exact) > 1:
        raise ValueError("ambiguous source numbering: select the exact source occurrence; no automatic verification")
    if exact:
        metadata, _ = read_clause(src, exact[0]['file'])
        if metadata.get('source_pdf_sha256') and metadata.get('pdf_page_start'):
            first = int(metadata['pdf_page_start'])
            last = int(metadata.get('pdf_page_end', first))
            if first < 1 or last < first:
                raise ValueError("invalid source page range")
            outputs = render(pn, first, min(a.span,last-first+1), a.dpi,
                             clause_id=cid, expected_source_sha256=metadata['source_pdf_sha256'])
            print("VERIFICATION_STATUS: source-hash matched. Rendered source span remains unreviewed.")
            for output in outputs:
                print(output)
            print("Visually confirm heading, conditions and values; no reviewed engineering status granted.",file=sys.stderr)
            return
    title = exact[0]["title"] if exact else ""
    hits = find_heading(pdf_pages(pn), cid, title)
    if not hits:
        sys.exit(f"heading for {cid} not found in the Part {pn} PDF text layer - use `pdf-find` with words from the clause")
    if len({i for i, _ in hits}) != 1:
        candidates = ", ".join(f"PDF {i}" for i in dict.fromkeys(i for i, _ in hits))
        raise ValueError(f"ambiguous candidate pages ({candidates}); inspect with pdf-page")
    page = hits[0][0]
    outputs = render(pn, page, a.span, a.dpi, clause_id=cid)
    print(f"VERIFICATION_STATUS: rendered heading candidate at Part {pn}, PDF {page}. Visual confirmation required.")
    for o in outputs:
        print(o)
    print("Open the rendered images to confirm the heading, printed page, conditions and values.", file=sys.stderr)


class OutputLimitReached(Exception):
    pass


class BoundedOutput:
    def __init__(self, target, limit):
        self.target, self.limit, self.used = target, limit, 0
    def write(self, value):
        if self.limit is not None and self.used + len(value) > self.limit:
            raise OutputLimitReached()
        self.target.write(value)
        self.used += len(value)
        return len(value)
    def flush(self):
        self.target.flush()


def positive_int(text):
    value = int(text)
    if not 1 <= value <= 1000000:
        raise argparse.ArgumentTypeError("must be between 1 and 1000000")
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    pilot = sp.add_parser("pilot-find", help="search an explicit two-case pilot SQLite index")
    pilot.add_argument("--index", type=Path, required=True)
    pilot.add_argument("query")
    corpus = sp.add_parser("corpus-find", help="search a built corpus revision")
    corpus.add_argument("--revision", type=Path, required=True)
    corpus.add_argument("--part", type=int, choices=range(1, 11))
    corpus.add_argument("--kind")
    corpus.add_argument("--source")
    corpus.add_argument("--exact", action="store_true")
    corpus.add_argument("--token-budget", type=int)
    corpus.add_argument("--revision-sha256")
    corpus.add_argument("--require-verified", action="store_true")
    corpus.add_argument("query")
    corpus_status = sp.add_parser("corpus-status", help="show the pinned local corpus revision")
    corpus_status.add_argument("--revision", type=Path, required=True)
    corpus_status.add_argument("--verify", action="store_true", help="verify every packaged payload hash")
    s = sp.add_parser("status"); s.set_defaults(f=cmd_status)
    s = sp.add_parser("sync"); s.add_argument("--update", action="store_true")
    s.add_argument("--archive-sha256", help="trusted SHA-256 for the archive fallback"); s.set_defaults(f=cmd_sync)
    s = sp.add_parser("toc"); s.add_argument("--part"); s.add_argument("--chapter"); s.add_argument("--all", action="store_true"); s.set_defaults(f=cmd_toc)
    for name, fn, dn in (("route", cmd_route, 8), ("search", cmd_search, 8), ("pack", cmd_pack, 4)):
        s = sp.add_parser(name); s.add_argument("query"); s.add_argument("--part"); s.add_argument("-n", type=positive_int, default=dn)
        s.add_argument("--json", action="store_true"); s.add_argument("--max-chars", type=positive_int, default=2500); s.set_defaults(f=fn)
    s = sp.add_parser("clause"); s.add_argument("id"); s.add_argument("--part"); s.add_argument("--children", action="store_true")
    s.add_argument("--max-chars", type=positive_int, default=4000); s.set_defaults(f=cmd_clause)
    s = sp.add_parser("table"); s.add_argument("id"); s.add_argument("--part"); s.set_defaults(f=cmd_table)
    s = sp.add_parser("figure"); s.add_argument("id"); s.add_argument("--part"); s.set_defaults(f=cmd_figure)
    s = sp.add_parser("verify"); s.add_argument("id"); s.add_argument("--part"); s.add_argument("--span", type=positive_int, default=2)
    s.add_argument("--dpi", type=positive_int, default=150); s.set_defaults(f=cmd_verify)
    s = sp.add_parser("pdf-find"); s.add_argument("query"); s.add_argument("--part"); s.add_argument("--clause")
    s.add_argument("-n", type=positive_int, default=8); s.set_defaults(f=cmd_pdf_find)
    s = sp.add_parser("pdf-page"); s.add_argument("page", type=positive_int); s.add_argument("--part"); s.add_argument("--span", type=positive_int, default=1)
    s.add_argument("--dpi", type=positive_int, default=150); s.set_defaults(f=cmd_pdf_page)
    for name, parser in sp.choices.items():
        if name in {"pilot-find", "corpus-find", "corpus-status"}:
            continue
        parser.add_argument("--max-output-chars", type=positive_int, default=16000)
        parser.add_argument("--full", action="store_true", help="explicitly allow unbounded output")
        parser.add_argument("--require-verified", action="store_true", help="refuse legacy unreviewed data")
    a = ap.parse_args()
    if a.cmd == "corpus-status":
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from bnbc_pipeline.corpus_lookup import compact, revision_status

        try:
            result = revision_status(a.revision, verify=a.verify)
            print(compact(result))
            return int(result["local_integrity"] == "dirty")
        except (OSError, KeyError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    if a.cmd == "corpus-find":
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from bnbc_pipeline.corpus_lookup import bounded_output, digest, find, resolve_revision, review_guard
        import sqlite3

        try:
            revision = resolve_revision(a.revision)
            if a.revision_sha256 and digest(revision / "manifest.json") != a.revision_sha256:
                raise ValueError("Continuation revision does not match")
            result = review_guard(find(revision, a.query, part=a.part, kind=a.kind, source=a.source,
                                       exact_only=a.exact), a.require_verified)
            sys.stdout.write(bounded_output(result, revision, a.query, a.token_budget,
                                            part=a.part, kind=a.kind, source=a.source, exact=a.exact,
                                            require_verified=a.require_verified))
            return int(result["status"] == "refused")
        except (OSError, ValueError, sqlite3.Error) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    if a.cmd == "pilot-find":
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from bnbc_pipeline.pilot import find
        import sqlite3

        try:
            print(find(a.index, a.query))
            return 0
        except (OSError, sqlite3.Error) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    try:
        if a.require_verified:
            raise ValueError("INCOMPLETE: legacy dataset has no hash-bound reviewed evidence; critical numeric use refused")
        if a.cmd in {"pack", "clause"} and a.max_chars < 256:
            raise ValueError("--max-chars must be at least 256")
        if a.full and hasattr(a, "max_chars"):
            a.max_chars = 0
        src = Src(None if a.cmd in {"sync", "pdf-find", "pdf-page"} else find_root(allow_sync=False))
        if a.cmd not in {"sync", "pdf-find", "pdf-page", "status"} and src.remote:
            raise ValueError("no local dataset; configure BNBC_DB or explicitly run sync")
        limit = None if a.full else a.max_output_chars
        if limit is not None and limit < 512:
            raise ValueError("--max-output-chars must be at least 512")
        writer = BoundedOutput(sys.stdout, None if limit is None else limit-300)
        try:
            with contextlib.redirect_stdout(writer):
                a.f(a, src)
        except OutputLimitReached:
            if getattr(a, "json", False):
                print(json.dumps({"status": "incomplete", "reason": "character_budget",
                                  "numeric_use": "prohibited", "action": "narrow the query or use --full"}))
            else:
                print("\nINCOMPLETE: total output budget reached. Required conditions/assets may be omitted. "
                      "Do not use this excerpt for critical answers; narrow the query or explicitly use --full.")
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
