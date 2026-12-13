import re
import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pypdf import PdfReader
import litellm

app = FastAPI(title="RKMNotebook LLM")

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "rkm_notebook.db"
SOURCES_DIR = BASE_DIR / "sources"
STATIC_DIR = Path(__file__).resolve().parent / "static"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)
SOURCES_DIR.mkdir(parents=True, exist_ok=True)

STOPWORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "the", "and", "for", "with", "that", "this", "from", "into", "about",
    "are", "was", "were", "been", "being", "have", "has", "had", "does",
    "did", "can", "could", "should", "would", "will", "shall", "may", "might",
    "tell", "show", "give", "list", "explain", "summarize", "find"
}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS notebooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notebook_id INTEGER,
            source_name TEXT,
            content TEXT,
            FOREIGN KEY(notebook_id) REFERENCES notebooks(id)
        )
    """)
    c.execute(
        "INSERT OR IGNORE INTO notebooks (id, title) VALUES (1, 'RKM Consultance Notebook')"
    )
    conn.commit()
    conn.close()

init_db()

class QueryRequest(BaseModel):
    notebook_id: int = 1
    question: str
    model: str = "local/extractive"

class RenameRequest(BaseModel):
    title: str

class IngestRequest(BaseModel):
    folder_path: str = str(SOURCES_DIR)

def extract_text(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if ext == ".odp":
        with zipfile.ZipFile(file_path, "r") as z:
            if "content.xml" in z.namelist():
                xml_data = z.read("content.xml")
                root = ET.fromstring(xml_data)
                return " ".join(t.strip() for t in root.itertext() if t.strip())
        return ""
    return file_path.read_text(encoding="utf-8", errors="ignore")

def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9_.-]{3,}", text.lower())
    return [w for w in words if w not in STOPWORDS]

def synthesize_extractive(question: str, top_chunks: list[tuple[int, str, str]]) -> str:
    if not top_chunks:
        return "No matching records found in your indexed local sources. Try indexing a broader folder (e.g., ~/Mjunior/Projects) or using different keywords."

    keywords = set(tokenize(question))
    wants_budget = any(k in question.lower() for k in ("budget", "kshs", "cost", "allocation", "variance", "price", "total"))

    scored_lines = []
    seen = set()

    for _, src, chunk in top_chunks:
        lines = [ln.strip() for ln in re.split(r"\n+|(?<=[.!?])\s+", chunk) if len(ln.strip()) > 12]
        for ln in lines:
            clean = re.sub(r"\s+", " ", ln)
            if clean in seen:
                continue
            seen.add(clean)
            line_tokens = set(tokenize(clean))
            overlap = len(keywords & line_tokens)
            bonus = 2 if (wants_budget and ("kshs" in clean.lower() or re.search(r"\b\d{4,}\b", clean))) else 0
            total_score = overlap + bonus
            if total_score > 0:
                scored_lines.append((total_score, src, clean))

    scored_lines.sort(key=lambda x: x[0], reverse=True)
    selected = scored_lines[:6]

    if not selected:
        fallback = "\n".join(f"• [{src}] {txt[:240].strip()}..." for _, src, txt in top_chunks[:3])
        return f"Offline Extractive Summary (Top Matching Sections):\n\n{fallback}"

    bullets = "\n".join(f"• {line} [Source: {src}]" for _, src, line in selected)
    return f"Offline Synthesis ({len(selected)} grounded findings):\n\n{bullets}"

@app.get("/")
def serve_ui():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/api/notebooks/{notebook_id}")
def get_notebook(notebook_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, title FROM notebooks WHERE id = ?", (notebook_id,))
    row = c.fetchone()
    c.execute("SELECT DISTINCT source_name FROM chunks WHERE notebook_id = ?", (notebook_id,))
    sources = [r[0] for r in c.fetchall()]
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Notebook not found")
    return {"id": row[0], "title": row[1], "sources": sources}

@app.patch("/api/notebooks/{notebook_id}")
def rename_notebook(notebook_id: int, req: RenameRequest):
    new_title = req.title.strip()
    if not new_title:
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE notebooks SET title = ? WHERE id = ?", (new_title, notebook_id))
    conn.commit()
    conn.close()
    return {"id": notebook_id, "title": new_title}

@app.post("/api/notebooks/{notebook_id}/ingest")
def ingest_directory(notebook_id: int, req: IngestRequest):
    target = Path(req.folder_path).expanduser()
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Directory not found: {target}")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM chunks WHERE notebook_id = ?", (notebook_id,))

    allowed = {".md", ".txt", ".json", ".csv", ".pdf", ".odp"}
    indexed_files = 0
    for file_path in target.rglob("*"):
        if "venv" in file_path.parts or ".git" in file_path.parts:
            continue
        if file_path.is_file() and file_path.suffix.lower() in allowed:
            try:
                text = extract_text(file_path)
                for i in range(0, len(text), 1200):
                    chunk = text[i : i + 1200].strip()
                    if chunk:
                        c.execute(
                            "INSERT INTO chunks (notebook_id, source_name, content) VALUES (?, ?, ?)",
                            (notebook_id, file_path.name, chunk),
                        )
                indexed_files += 1
            except Exception:
                continue

    conn.commit()
    conn.close()
    return {"status": "indexed", "files_processed": indexed_files}

@app.post("/api/chat")
def chat(req: QueryRequest):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    keywords = tokenize(req.question)
    c.execute("SELECT source_name, content FROM chunks WHERE notebook_id = ?", (req.notebook_id,))
    rows = c.fetchall()
    conn.close()

    scored = []
    for source_name, content in rows:
        content_lower = content.lower()
        score = sum(content_lower.count(k) for k in keywords)
        if any(k in source_name.lower() for k in keywords):
            score += 3
        if score > 0:
            scored.append((score, source_name, content))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_chunks = scored[:5]

    if req.model.strip().lower() in {"local/extractive", "local", "offline"}:
        answer = synthesize_extractive(req.question, top_chunks)
    else:
        context = "\n\n".join(
            f"[Source: {src}]\n{txt}" for _, src, txt in top_chunks
        ) or "No matching local sources found."

        system_prompt = (
            "You are RKMNotebook LLM, an analytical assistant for RKM Consultance. "
            "Answer strictly using the provided sources and cite [Source: filename]. "
            "Track all financial budgets in Kshs."
        )

        try:
            response = litellm.completion(
                model=req.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {req.question}"},
                ],
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = f"Cloud/Ollama model unavailable ({e}). Falling back to offline synthesis:\n\n{synthesize_extractive(req.question, top_chunks)}"

    return {
        "answer": answer,
        "citations": list({src for _, src, _ in top_chunks}),
    }


import csv
from datetime import datetime

RESEARCH_DIR = Path.home() / "my_research"
RESEARCH_DIR.mkdir(parents=True, exist_ok=True)

class ExportItem(BaseModel):
    question: str
    answer: str
    citations: list[str] = []

class ExportRequest(BaseModel):
    format: str = "md"
    entries: list[ExportItem]

@app.post("/api/notebooks/{notebook_id}/export")
def export_research(notebook_id: int, req: ExportRequest):
    if not req.entries:
        raise HTTPException(status_code=400, detail="No Q&A entries to export yet.")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT title FROM notebooks WHERE id = ?", (notebook_id,))
    row = c.fetchone()
    conn.close()

    nb_title = row[0] if row else "RKM_Notebook"
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", nb_title.strip()).strip("_").lower() or "rkm_notebook"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fmt = req.format.strip().lower()

    if fmt == "csv":
        out_path = RESEARCH_DIR / f"{slug}_report_{stamp}.csv"
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Notebook", "Question", "Answer", "Citations"])
            for item in req.entries:
                writer.writerow([
                    datetime.now().isoformat(timespec="seconds"),
                    nb_title,
                    item.question,
                    item.answer,
                    "; ".join(item.citations)
                ])
    else:
        out_path = RESEARCH_DIR / f"{slug}_report_{stamp}.md"
        lines = [
            f"# {nb_title} — Offline Research Report",
            f"- **Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"- **Entries:** {len(req.entries)}",
            "",
            "---",
            ""
        ]
        for idx, item in enumerate(req.entries, start=1):
            cites = ", ".join(f"`{c}`" for c in item.citations) if item.citations else "None"
            lines.extend([
                f"## {idx}. {item.question}",
                "",
                item.answer,
                "",
                f"**Sources:** {cites}",
                "",
                "---",
                ""
            ])
        out_path.write_text("\n".join(lines), encoding="utf-8")

    return {"status": "saved", "file_path": str(out_path)}
