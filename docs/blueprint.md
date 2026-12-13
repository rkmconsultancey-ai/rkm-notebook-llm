# RKMNotebook LLM — Technical Blueprint & Audit Spec

## 1. Problem Statement
Managing engineering codebases, Kshs financial ledgers, and `.odp` presentation archives across distributed directories causes fragmented context and forces reliance on external cloud AI tools that risk data privacy.

## 2. Solution Architecture
- **Ingestion Engine (`src/app.py`):** Indexes `.md`, `.txt`, `.json`, `.csv`, `.pdf`, and `.odp` XML archive contents into SQLite (`db/rkm_notebook.db`).
- **FHS Virtual Mount Alignment:** Maps directly to `~/fhs_master_root` virtual drives (`/mnt/chip_ledgers`, `/mnt/usb_projects`, `/mnt/floppy_boot`) for RKM Virtual Drive Marked Document Audits.
- **Inference Layer:** Supports offline local models via Ollama (`ollama/llama3.2`) or API routing via LiteLLM.

## 3. Competitive Advantage

| Feature | RKMNotebook LLM | Cloud AI Notebooks |
| :--- | :--- | :--- |
| **Data Privacy** | 100% Local on Linux (`penguin`) | Uploaded to external servers |
| **Native Formats** | Parses `.odp` XML, `.csv` Kshs ledgers, & JSON | Limited custom ledger awareness |
| **Recurring Cost** | Kshs 0 (MIT Open Source) | Monthly SaaS subscriptions |
