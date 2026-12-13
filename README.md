# RKMNotebook LLM (`PRJ-028`)

![License: MIT](https://shields.io)
![Version](https://shields.io)
![Organization](https://shields.io)

> **Your private, offline AI research partner built for RKM engineering & accounting workflows.**

## About & Purpose
**RKMNotebook LLM** is a local-first Retrieval-Augmented Generation (RAG) notebook workspace developed by **Richard Muhoro (RKM CONSULTANCE)**. It indexes local source code, Kshs financial ledgers, PDFs, and `.odp` presentation archives into a unified, citation-backed AI assistant.

## The Problem It Solves
- **Fragmented Context:** Eliminates manual searching across `~/Mjunior/Projects`, `~/my_research`, and `~/fhs_master_root`.
- **Data Privacy:** Keeps sensitive accounting spreadsheets and proprietary source code off third-party cloud servers.

## What Makes It Better

| Capability | RKMNotebook LLM | Generic Cloud Notebooks |
| :--- | :--- | :--- |
| **Offline Execution** | Runs locally via Ollama / Python | Requires constant cloud upload |
| **Marked Doc & `.odp` Support** | Extracts XML from `.odp` decks & FHS virtual drives | Basic text/PDF only |
| **Financial Precision** | Built-in Kshs budget & variance awareness | Generic currency handling |
| **Ownership & Cost** | 100% MIT licensed, Kshs 0 recurring fees | Closed-source, recurring tiers |

## Repository Structure
- `project.meta.json` — Machine-readable metadata for VaultStore & `projects_meta.json`
- `docs/blueprint.md` — Technical architecture & dataflow
- `docs/budget-ledger.csv` — Phase-by-phase Kshs allocation & variance tracker
- `docs/marked-audit/` — RKM Virtual Drive Marked Document Audit mappings
- `presentations/` — Stakeholder presentation deck outlines & `.odp` assets
- `public-awareness/` — Launch briefs and competitive positioning
- `src/` — FastAPI backend and Nord-themed frontend

## Budget & Delivery Phases (Kshs)

| Phase | Deliverable | Allocation (Kshs) | Status |
| :--- | :--- | ---: | :--- |
| **Phase 1** | Core RAG & SQLite Engine | 60,000 | In Progress |
| **Phase 2** | Nord UI & Marked Doc Parser | 50,000 | Pending |
| **Phase 3** | Testing & Public Release | 40,000 | Pending |
| **Total** | | **150,000** | **Active** |

## Author & License
- **Author:** Richard Muhoro (`rkmconsultancey-ai`)
- **Organization:** RKM CONSULTANCE — Nairobi, Kenya
- **License:** [MIT License](LICENSE)

## Changelog

### v1.2.0 (2026-12-13)
- Added `POST /api/notebooks/{notebook_id}/export` endpoint to serialize grounded Q&A research sessions to Markdown (`.md`) and CSV (`.csv`).
- Added Nord-styled **Export .MD** and **Export .CSV** header buttons that save offline reports directly into `~/my_research/`.

### v1.1.0 (2026-12-13)
- Added built-in 100% offline `local/extractive` synthesis engine with zero extra RAM or disk footprint.
- Added automatic fallback from cloud/Ollama models to offline extractive synthesis.
- Registered `PRJ-028` across `projects_meta.json` and VaultStore (`collection-store`).

### v1.0.0 (2026-12-13)
- Initialized `RKMNotebook LLM` (`PRJ-028`) with FastAPI backend, SQLite chunk store, and Nord UI.
- Added native `.odp` XML archive extraction alongside `.pdf`, `.csv`, `.json`, and `.md` ingestion.
- Added Kshs budget ledger (`Kshs 150,000` across 3 delivery phases), technical blueprint, and marked document audit specifications.
