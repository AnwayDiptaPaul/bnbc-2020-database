---
name: bnbc-scraper
description: Retrieve source-cited clauses, tables, figures, and procedures from the supplied Bangladesh National Building Code (BNBC 2020) and related planning, map, and schedule documents. Use this skill for BNBC identifiers or engineering and building questions about loads, structures, fire, permits, setbacks, and services. Select the source revision and retrieve evidence with its notes, exceptions, provenance, and review state.
---

# BNBC 2020 retrieval

## GitHub lookup without downloading the package

Use the [hosted topic map](https://github.com/AnwayDiptaPaul/bnbc-2020-database/blob/main/lookup/MAP.md) for building and structure questions. For tools that read raw text, use this base and keep every fetch on the same ref. Use a commit SHA in place of `main` for a reproducible session.

```text
https://raw.githubusercontent.com/AnwayDiptaPaul/bnbc-2020-database/main/lookup/
```

1. Start at `MAP.md` for a subject query. Follow the most relevant topic and then its record link. For a known identifier, go straight to its pointer. For example, BNBC Part VI Table 6.2.3 uses `ids/06/table/6.2.3.md`, and DAP Volume 1 Table 1.4 uses `ids/dap-v1/table/1.4.md`. `TOPICS.md` describes related-source routes.
2. Resolve Markdown links against the Markdown file's directory. Resolve canonical JSON fields such as `source_context[].file` and `mandatory_evidence[].file` against the lookup base. Read the smallest complete match. Follow linked notes, exceptions or definitions when they can change the answer. If the pointer lists different occurrences, give a short cited list and ask for the project detail that selects one.
3. Cite the printed provision or table and its PDF file page. Preserve units, notes, conditions, review status and the source edition. For `source_page_required` and other incomplete evidence, report the needed page or missing detail. Respect `numeric_use` and review restrictions. A draft plan, derived diagram or planning map needs its own evidence status.
4. Fetch a source image or PDF only when a value, diagram, map or missing passage requires it. Avoid opening the whole asset index or ZIP for ordinary questions. Stop fetching when the applicable provision and all answer-changing evidence are available.

The topic map links directly to the BNBC stack-room row and the Bengali DAP setback provision. The stack-room record contains the table notes and load application citation. The DAP record cites the Bengali provision on PDF 127.

## Local SQLite lookup

From an extracted package or the repository's `lookup/` directory, run `python -B -E -S -X utf8 -m bnbc_pipeline.corpus_lookup find . QUERY`. For a known identifier use `--exact` with the relevant Part, kind or supplied source. Select one revision for all calls. Follow its continuation for budget-limited evidence, and keep the source hash and record ID when handing evidence to another tool.

The [legacy local reference](references/legacy-local.md) documents the older workspace extraction and script.
