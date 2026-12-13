import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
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
    model: str = "ollama/llama3.2"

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
    keywords = [w for w in req.question.lower().split() if len(w) > 3]
    c.execute("SELECT source_name, content FROM chunks WHERE notebook_id = ?", (req.notebook_id,))
    rows = c.fetchall()
    conn.close()

    scored = []
    for source_name, content in rows:
        score = sum(content.lower().count(k) for k in keywords)
        if score > 0:
            scored.append((score, source_name, content))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_chunks = scored[:5]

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
        answer = f"Model error ({req.model}): {e}\n\nTop retrieved context:\n{context}"

    return {
        "answer": answer,
        "citations": list({src for _, src, _ in top_chunks}),
    }
