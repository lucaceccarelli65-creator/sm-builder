import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from groq import RateLimitError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from models.schema import ChatRequest, ChatResponse
from services import bim_generator, claude_service, excel_analyzer, session_manager
from services.llm_config import LLM_CATALOG

app = FastAPI(title="SM Builder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/llms")
def list_llms():
    return LLM_CATALOG


@app.get("/api/sessions")
def list_sessions():
    return session_manager.list_sessions()


@app.post("/api/sessions")
def create_session(title: str = "", llm_id: str = ""):
    session_id = session_manager.create_session(title, llm_id)
    return {"session_id": session_id}


@app.patch("/api/sessions/{session_id}/llm")
def update_llm(session_id: str, llm_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session["llm_id"] = llm_id
    session_manager.save(session_id, session)
    return {"ok": True, "llm_id": llm_id}


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: str):
    session_manager.delete_session(session_id)
    return {"ok": True}


@app.get("/api/sessions/{session_id}")
def get_session(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.post("/api/sessions/{session_id}/files")
async def upload_file(session_id: str, file: UploadFile = File(...)):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    contents = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        analysis = excel_analyzer.analyze_excel(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    session_manager.add_file(session_id, file.filename or "file.xlsx", analysis)
    return {"filename": file.filename, "analysis": analysis}


@app.post("/api/sessions/{session_id}/chat", response_model=ChatResponse)
def chat(session_id: str, req: ChatRequest):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    history = session_manager.get_history(session_id)
    files = session["files"]
    current_model = session_manager.get_model(session_id)

    try:
        reply, model_update = claude_service.chat(
            history=history,
            files_analysis=files,
            new_message=req.message,
            current_model=current_model,
            llm_id=session.get("llm_id", ""),
        )
    except RateLimitError as e:
        msg = str(e)
        # Extract wait time if present in the error message
        import re
        match = re.search(r'in (\d+m\d+s|\d+h\d+m)', msg)
        wait = f" Riprova tra {match.group(1)}." if match else ""
        raise HTTPException(status_code=429, detail=f"Limite giornaliero Groq esaurito.{wait}")

    session_manager.add_message(session_id, "user", req.message)
    session_manager.add_message(session_id, "assistant", reply)

    if model_update:
        merged = _merge_model(current_model, model_update)
        session_manager.update_model(session_id, merged)
        return ChatResponse(reply=reply, model_state=merged)

    return ChatResponse(reply=reply, model_state=current_model)


@app.get("/api/sessions/{session_id}/model")
def get_model(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session_manager.get_model(session_id)


@app.get("/api/sessions/{session_id}/export")
def export_bim(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    model = session_manager.get_model(session_id)
    bim_content = bim_generator.generate_bim(model)
    return Response(
        content=bim_content,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=model.bim"},
    )


def _merge_model(current: dict, update: dict) -> dict:
    """Merges model_update into current model, replacing tables/relationships by name."""
    result = dict(current)

    if "tables" in update and update["tables"] is not None:
        existing = {t["name"]: t for t in result.get("tables", [])}
        for t in update["tables"]:
            existing[t["name"]] = t
        result["tables"] = list(existing.values())

    if "relationships" in update and update["relationships"] is not None:
        existing_rels = {
            (r.get("from_table", ""), r.get("from_column", ""), r.get("to_table", "")): r
            for r in result.get("relationships", [])
            if r.get("from_table") and r.get("to_table")
        }
        for r in update["relationships"]:
            if not r.get("from_table") or not r.get("to_table"):
                continue
            key = (r.get("from_table", ""), r.get("from_column", ""), r.get("to_table", ""))
            existing_rels[key] = r
        result["relationships"] = list(existing_rels.values())

    if "power_query_notes" in update and update["power_query_notes"]:
        existing_notes = set(result.get("power_query_notes", []))
        for note in update["power_query_notes"]:
            existing_notes.add(note)
        result["power_query_notes"] = list(existing_notes)

    return result
