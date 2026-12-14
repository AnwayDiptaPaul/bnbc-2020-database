# BNBC and related source evidence

Use MAP.md for file-only lookup. It links to shared evidence records and TOPICS.md.

Run from this directory with Python 3.12 and SQLite FTS5:

```text
python -B -X utf8 -m bnbc_pipeline.corpus_lookup find . "Which live-load row covers library stack rooms?"
```

For a printed identifier, use --exact plus --part and --kind when required. The optional --token-budget uses tiktoken with o200k_base. Source editions and hashes are in manifest.json. Corresponding originals are under content/source.

When use_full_source_page is set, open source_pdf at the cited file pages for figure evidence. Continued figures list full-page images under figure_source_pages.

For an exact Celsius row in Part VI Table 6.10.15 or 6.10.16, open `ids/06/table/{table}/{celsius}.json`, for example `ids/06/table/6.10.15/316.json`.

Review and numerical-use states are recorded per item. This staged revision is for source discovery.
