# RKM Virtual Drive Marked Document Audit Mapping
- **Project ID:** PRJ-028 (`rkm-notebook-llm`)
- **FHS Master Root:** `~/fhs_master_root`
- **Virtual Mounts Indexed:**
  - `/mnt/chip_ledgers` -> Financial budgets & variance CSVs (Kshs)
  - `/mnt/usb_projects` -> Active source code & `project.meta.json`
  - `/mnt/floppy_boot` -> Quick-start guides & `.odp` presentation manifests
- **Archive Audit:** Extracts `content.xml` and `meta.xml` from `.odp` presentation packages for full-text citation.
