# Legacy local BNBC retrieval

Historical guidance for the original local extraction. Use the current skill for the GitHub-hosted package.

## Legacy commands

The local `BNBC_2020_DB` extraction remains available through the legacy commands below. The historical reliability measurements in this document describe that extraction.

```bash
python scripts/bnbc.py pack "storey drift limit" --part 6      # unreviewed discovery excerpts
python scripts/bnbc.py clause 2.5.7.1 --part 6                 # one clause by id
python scripts/bnbc.py route "means of egress width"           # ranked clause titles, fast
python scripts/bnbc.py search "seismic zone coefficient"       # full-text over clause bodies
python scripts/bnbc.py table 6.2.14 --part 6                   # table JSON, cleaned + flagged
python scripts/bnbc.py figure 6.2.24 --part 6                  # exports PNG -> then `view` it
python scripts/bnbc.py toc --part 6 [--chapter Soils]          # browse structure
python scripts/bnbc.py verify 1.5.6.1 --part 6                 # candidate source pages; inspect before reviewing any value
python scripts/bnbc.py pdf-find "Figure 6.2.24" --part 6       # locate text in a Part PDF -> PDF page numbers
python scripts/bnbc.py pdf-page 147 --part 6 --span 2          # render specific PDF pages
```

The supplied local layout is detected as `BNBC_2020_DB/`. Set `BNBC_DB` to explicitly select another database root. Read-only commands do not clone automatically; `sync --update` is an explicit network operation and fails on unsuccessful updates. `status` reports the selected local root. Current source PDFs are read from the packaged `Sources/` folder or `BNBC_PDF_DIR`; Roman and Arabic filenames are supported. An explicit PDF override missing the requested file fails without network substitution. Add Poppler (`pdftotext`, `pdftoppm`) to PATH for PDF operations.

The legacy `sync` command checks a staged Git checkout before replacing its cache. If cloning fails, archive fallback requires a trusted digest passed as `--archive-sha256 SHA256`. The `pdf-page` and `verify` commands write a `render.json` receipt alongside the page images. It records the PDF hash, page selection method and unreviewed status.

The runtime is in **legacy discovery-only containment**. `BNBC_2020_DB/containment.json` inventories 328 quarantined generic flowcharts; they cannot be loaded through normal asset reads, and the builder no longer generates template procedures. All legacy clauses, tables, equations and figures remain unreviewed. Table confidence/row count is not numeric-use authorization. `--require-verified` returns failure for this corpus; no hash-bound engineering reviews exist yet.

Normal output has a total 16,000-character cap including headings, warnings and assets. `clause` defaults to a 4,000-character excerpt; pack uses 2,500 per passage. Truncated results explicitly say INCOMPLETE, since conditions/exceptions may be absent. Use narrower queries or explicit `--full` for deliberate complete discovery. Caps are characters, not measured model tokens. `pack --json` currently fails explicitly; use route/search JSON until the full typed pack contract is implemented.

## Legacy workflow

1. **Pick the Part.** Structural anything (loads, seismic, wind, RC, steel, foundations, masonry, timber) is Part 6. Fire/egress Part 4; MEP/lifts Part 8; occupancy/setbacks Part 3; materials Part 5; permits Part 2; definitions/abbreviations Part 1. Details in `references/part-index.md`. Passing `--part` sharpens ranking a lot; omit it only when unsure.
2. **Retrieve.** Start with `pack` (route + full-text; prints each clause's heading plus the passage where your terms are densest, and related assets; use explicit `clause --full` for deliberate complete discovery). Use `clause` when the user gave a section number, `toc` to browse, `search` when titles don't match the vocabulary.
3. **Follow the assets.** Each clause prints `Related assets`. Many BNBC values live in tables/figures, not the prose. Open them with `table` / `figure`.
4. **Verify against the PDF** before quoting any number, limit, coefficient or formula: `verify <id> --part N`, then `view` the PNG and read the value off the page image.
5. **Answer with citations** as `BNBC 2020, Part 6, Sec 2.5.4.2` (+ Table/Figure number). Quote values only after the verification step below. Say plainly which values you verified from an image and which you could not.

## Reliability protocol

The repo's own extraction is lossy. Measured on the current data:

- **306 of 400 JSON tables have empty `rows`** (all flagged `low` confidence). Even `high` tables can be junk: Table 6.2.14 has one row, `Seismic | Zone`; the real values (Z = 0.12/0.20/0.28/0.36) are only in `_context` and the clause text.
- **Symbols are lost, sometimes silently.** Control characters appear where Greek letters, subscripts and ≤/≥ were (the CLI prints `⟨?⟩`). Worse, some symbols turn into digits: Sec 2.5.4.2 reads "Z50.12", which is Z = 0.12. Formulas shatter into one-token lines (Sec 2.5.7.1's base-shear expression). Never read a numeral glued to a variable literally.
- **481 of 2,569 clause files contain unreadable control glyphs** (and more have silent substitutions). Re-measure all these figures with `python scripts/audit.py` after the repo updates.
- **~8% of clause files (204 of 2,569, a lower bound) are mis-segmented**: one file holds text from several sections under inline headings. In Part 4, file `3.10.11` also carries Sec 3.11 (ramps) and 3.14.x (exit widths/number of exits); file `3.9.7.5` (an exit-door sentence) carries the stairway-width rules of 3.10. `clause`/`pack` print a ⚠ line for these. **Cite the section number printed inline next to the text you use, not the file id.** The router can't help here because it lists file ids only.
- **All 328 `.mmd` flowcharts are the same placeholder** ("Analyze Condition → Condition Met?"). Ignore them; never present them as BNBC procedure.
- **Table and figure numbers are independent.** `fig_06_6.2.14` is Figure 6.2.14(a), not Table 6.2.14. Take figure ids from a clause's related assets and read the caption in the image.

So, for any number, limit, coefficient or formula that will drive a design decision:

1. Retrieve from the local legacy corpus to find *where* it is (clause id, related table/figure).
2. Run `verify <id> --part N` (default renders 2 pages, since clauses run over page breaks) and `view` the PNG. The renderer returns an unreviewed source image and a hash/page manifest; successful rendering does not verify the provision or any value. Confirm the actual caption/heading, units, conditions and notes before recording a source review. The **PDF text layer is not**: it carries the same corruption as `main` (it reads "Z50.12" where the page shows Z=0.12), so don't rely on `pdftotext` output for values. If `verify` can't find a heading, use `pdf-find` with words from the clause (also how to find a figure: `pdf-find "Figure 6.2.24"`), then `pdf-page`.
3. If the matching source PDF cannot be located/rendered or a required value, condition or caption cannot be confirmed, stop the critical answer and state which evidence is missing. Clause prose and `_context` may share the same corrupted extraction and cannot corroborate one another. Do not infer or supply an unverified design-critical value.
4. Report which values you confirmed from the page image and any residual doubt, e.g. "Sec 1.5.6.1 (PDF p.32): Δ ≤ 0.005h for T < 0.7 s, 0.004h for T ≥ 0.7 s, 0.0025h unreinforced masonry".
5. For compliance decisions, close with a one-line reminder that the PDFs carry a Bangladesh Gazette header dated 11 Feb 2021 and the official BNBC 2020 / any later amendment governs.

PDF page numbers are the file's 1-based index, not the printed page numbers (printed numbers are in Bengali numerals in the gazette header).

## Things that trip people up

- **Clause ids are chapter-relative inside a Part.** "Sec 2.5.7.1" in Part 6 means Chapter 2, 5.7.1. The same id can exist in several Parts; the CLI prints all unless `--part` is given.
- PDFs make mis-segmented clauses easy to resolve: `pdf-find "<phrase from the text>" --part N` lands on the page where the text really lives, and the heading on that page gives the true section number.
- A parent id (e.g. `2.5.7`) may have no file of its own; `clause` then lists sub-clauses, and `--children` prints them.
- Router "Scenario"/"Keywords" blocks are just title tokens, not semantic tags, so phrase queries in code vocabulary ("storey drift", "design base shear", "seismic zoning") and let the synonym handling cover "earthquake", "RCC", "lift" and similar.
- Part 4 and some Part 8 clause titles are truncated sentence fragments; trust the body, not the title.
- BNBC adopts ASCE 7 / ACI 318 style provisions in places, but the repo contains no ACI or ASCE text. If the user needs those, say so rather than inferring.

## Legacy automation

`route` and `search` accept `--json` for legacy automation. The current full-source package already keeps topic and printed-ID navigation, canonical records and source evidence together. The legacy retrieval code describes an MIT software license. Source-document redistribution terms and authenticity require separate provenance review.
