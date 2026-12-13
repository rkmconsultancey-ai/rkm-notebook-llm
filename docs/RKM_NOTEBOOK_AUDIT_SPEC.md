---
doc_id: RKM-MARKED-DOC-028
project_id: PRJ-028
project_slug: rkm-notebook-llm
version: 1.2.0
owner: Richard Muhoro
organization: RKM CONSULTANCE LTD
fhs_master_root: ~/fhs_master_root
research_output_dir: ~/my_research
audit_status: VERIFIED
---

# [MARKED DOCUMENT] RKMNotebook LLM & Virtual Drive Audit Specification

## 1. FHS Virtual Mount & Workspace Mapping
* **[MOUNT:PRIMARY_WORKSPACE]** `~/Mjunior/Projects/rkm-notebook-llm` — Core FastAPI application (`src/app.py`), Nord UI (`src/static/index.html`), and SQLite storage.
* **[MOUNT:FHS_VIRTUAL_ROOT]** `~/fhs_master_root` — Master Filesystem Hierarchy Standard root hosting `/bin` CLI helpers (`rkm-init-project`, `rkm-sync-vault`) and `/srv` mirrors.
* **[MOUNT:RESEARCH_EXPORT]** `~/my_research` — Destination directory for timestamped `.md` and `.csv` synthesis reports exported from active notebooks.

## 2. Marked `.odp` Archive Component Audit Checklist
When ingesting or auditing an OpenDocument Presentation (`.odp`) inside a Notebook or `~/fhs_master_root`, verify these five internal ZIP archive components:
1. **[ODP:01] `mimetype`** — Must be stored uncompressed (`ZIP_STORED`) as the first entry (`application/vnd.oasis.opendocument.presentation`).
2. **[ODP:02] `META-INF/manifest.xml`** — Declares media types and paths for all internal XML streams.
3. **[ODP:03] `content.xml`** — Holds slide text frames (`<draw:page>`, `<text:p>`) extracted by `RKMNotebook LLM` for RAG indexing.
4. **[ODP:04] `styles.xml`** — Defines master slide layouts and Nord/corporate formatting rules.
5. **[ODP:05] `meta.xml`** — Stores Dublin Core metadata (`dc:title`, `dc:creator`, `meta:creation-date`).

## 3. Financial & Ledger Control Markers (`PRJ-028`)
* **[LEDGER:CURRENCY]** `Kshs` (Kenyan Shillings)
* **[LEDGER:ALLOCATED]** `Kshs 150,000` (Phase 1: `60,000` | Phase 2: `50,000` | Phase 3: `40,000`)
* **[LEDGER:VAULT_SYNC]** Registered as `RKM-PRJ-028` inside VaultStore (`v1.3.0`, 28 total projects, `Kshs 2,765,000` portfolio total).
