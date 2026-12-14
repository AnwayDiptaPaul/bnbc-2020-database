# BNBC 2020 Database

The database includes 31,034 cited records from 19 registered sources. Use the SQLite reader for compact evidence packets or open the file-only topic map. The database files are under [lookup/](lookup/). [Download the complete ZIP and checksum receipt](https://github.com/AnwayDiptaPaul/bnbc-2020-database/releases/tag/candidate-284).

## Look up evidence

For direct GitHub lookup, open [lookup/MAP.md](lookup/MAP.md) and follow the linked evidence. AI clients can use the [BNBC retrieval skill](bnbc-scraper-skill/SKILL.md) to fetch individual Markdown and JSON files without downloading the archive. For SQLite, open a terminal at the repository root and use Python 3.12. Install Git LFS before cloning, or run `git lfs pull` in an existing clone, to fetch the two original DAP PDFs. The release ZIP already contains them.

```sh
cd lookup
python -B -E -S -X utf8 -m bnbc_pipeline.corpus_lookup status . --verify
python -B -E -S -X utf8 -m bnbc_pipeline.corpus_lookup find . "Which live-load row covers library stack rooms?"
python -B -E -S -X utf8 -m bnbc_pipeline.corpus_lookup find . "DAP Volume 1 Table 1.4" --exact
```

See [database evidence](docs/README.md) for the source inventory, record schema, and lookup measurements.

Across three scripted pilots, SQLite averaged 1,482 tokens and file-only lookup averaged 2,739 tokens through sufficient cited evidence. SQLite used 46% fewer tokens across those pilots.

This database is a discovery pre-release. Independent content review remains open. Use the cited originals to confirm evidence and applicability before making project decisions.
