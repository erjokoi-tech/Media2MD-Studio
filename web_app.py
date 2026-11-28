#!/usr/bin/env python3
"""Media2MD Studio - Web Server (FastAPI) tối ưu cho Google Cloud Run (Streaming NDJSON giữ 100% CPU)."""

from __future__ import annotations

import json
import os
import queue
import shutil
import tempfile
import threading
import time
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import converter_core as cc

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
JOBS_ROOT = Path(tempfile.gettempdir()) / "media2md_web_jobs"
JOBS_ROOT.mkdir(parents=True, exist_ok=True)

# Giới hạn dung lượng mỗi file upload (MB). Đổi bằng biến môi trường MAX_UPLOAD_MB, 0 = không giới hạn.
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "500"))
UPLOAD_CHUNK = 1024 * 1024

app = FastAPI(title="Media2MD Studio Web", version="1.1.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@dataclass
class WebJob:
    job_id: str
    work_dir: Path
    out_dir: Path
    status: str = "queued"
    total: int = 0
    completed: int = 0
    logs: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)


JOBS: dict[str, WebJob] = {}
JOBS_LOCK = threading.Lock()


def _cleanup_old_jobs(max_age_sec: int = 3600 * 6) -> None:
    now = time.time()
    with JOBS_LOCK:
        stale = [jid for jid, j in JOBS.items() if now - j.created_at > max_age_sec and j.status in ("done", "error")]
        for jid in stale:
            job = JOBS.pop(jid, None)
            if job:
                shutil.rmtree(job.work_dir, ignore_errors=True)


class ScanChannelRequest(BaseModel):
    url: str
    max_items: int = 50


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Không tìm thấy giao diện static/index.html")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "Media2MD Studio Web 1.1"}


@app.post("/api/scan-channel")
def scan_channel(req: ScanChannelRequest) -> dict[str, Any]:
    url = req.url.strip()
    if not cc.is_url(url):
        raise HTTPException(status_code=400, detail="Đường dẫn không hợp lệ (cần bắt đầu bằng http:// hoặc https://).")
    try:
        links = cc.fetch_channel_links(url, max_items=max(0, req.max_items))
        return {"count": len(links), "links": links}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Không quét được kênh: {exc}")


@app.post("/api/convert-stream")
async def convert_stream(
    files: list[UploadFile] = File(default=[]),
    urls: str = Form(default=""),
    output_format: str = Form(default="both"),
    language: str = Form(default="vi"),
    whisper_model: str = Form(default="small"),
    include_timestamps: bool = Form(default=True),
    include_frontmatter: bool = Form(default=True),
    prefer_captions: bool = Form(default=True),
    max_items: int = Form(default=50),
) -> StreamingResponse:
    """Giữ kết nối HTTP mở trong suốt quá trình xử lý để Google Cloud Run cấp 100% CPU và stream log thời gian thực."""
    _cleanup_old_jobs()
    job_id = uuid.uuid4().hex[:12]
    work_dir = JOBS_ROOT / job_id
    upload_dir, out_dir = work_dir / "uploads", work_dir / "outputs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    inputs: list[Path | str] = []
    limit_bytes = MAX_UPLOAD_MB * 1024 * 1024
    for uf in files:
        if not uf.filename:
            continue
        dest = upload_dir / Path(uf.filename).name
        written = 0
        # Ghi từng phần ra đĩa thay vì đọc cả file vào RAM (tránh server bị kill với video lớn)
        with dest.open("wb") as fh:
            while chunk := await uf.read(UPLOAD_CHUNK):
                written += len(chunk)
                if limit_bytes and written > limit_bytes:
                    fh.close()
                    shutil.rmtree(work_dir, ignore_errors=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"Tệp '{uf.filename}' vượt quá giới hạn {MAX_UPLOAD_MB} MB.",
                    )
                fh.write(chunk)
        inputs.append(dest)
    for line in urls.splitlines():
        token = line.strip()
        if token and cc.is_url(token):
            inputs.append(token)

    if not inputs:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="Hãy tải lên ít nhất 1 tệp hoặc dán ít nhất 1 đường dẫn hợp lệ.")

    job = WebJob(job_id=job_id, work_dir=work_dir, out_dir=out_dir, status="running")
    with JOBS_LOCK:
        JOBS[job_id] = job

    opts = cc.ConvertOptions(
        output_format=output_format if output_format in ("md", "txt", "both") else "both",
        language=language,
        whisper_model=whisper_model,
        include_timestamps=include_timestamps,
        include_frontmatter=include_frontmatter,
        prefer_captions=prefer_captions,
        overwrite=True,
    )

    ev_q: queue.Queue[dict[str, Any] | None] = queue.Queue()

    def _emit(payload: dict[str, Any]) -> None:
        ev_q.put(payload)

    def _worker() -> None:
        try:
            _emit({"type": "log", "message": f"Đã nhận {len(inputs)} nguồn đầu vào (Model: {whisper_model})."})

            def _on_status(msg: str) -> None:
                _emit({"type": "log", "message": msg})

            def _on_progress(idx: int, total: int, res: cc.ConvertResult) -> None:
                status = "BỎ QUA" if res.skipped else (f"LỖI: {res.error}" if res.error else f"XONG ({res.elapsed_sec:.1f}s)")
                _emit({
                    "type": "progress",
                    "completed": idx,
                    "total": total,
                    "message": f"[{idx}/{total}] [{res.category.upper()}] {res.display_name} -> {status}",
                })

            cc.convert_batch(
                inputs,
                out_dir,
                opts,
                on_progress=_on_progress,
                max_items=max(0, max_items),
                on_status=_on_status,
            )
            out_files = sorted([str(p.relative_to(out_dir)).replace("\\", "/") for p in out_dir.rglob("*") if p.is_file()])
            with JOBS_LOCK:
                job.files = out_files
                job.status = "done"
            _emit({"type": "done", "job_id": job_id, "files": out_files, "message": f"Hoàn tất! Đã tạo {len(out_files)} tệp kết quả."})
        except Exception as exc:
            with JOBS_LOCK:
                job.status = "error"
            _emit({"type": "error", "message": f"LỖI HỆ THỐNG: {exc}"})
        finally:
            ev_q.put(None)

    threading.Thread(target=_worker, daemon=True).start()

    def _event_generator():
        while True:
            try:
                item = ev_q.get(timeout=15)
                if item is None:
                    break
                yield (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8")
            except queue.Empty:
                # Gửi nhịp giữ kết nối để Cloud Run / trình duyệt không bị timeout
                yield (json.dumps({"type": "ping"}) + "\n").encode("utf-8")

    return StreamingResponse(
        _event_generator(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/jobs/{job_id}/download/{file_path:path}")
def download_file(job_id: str, file_path: str) -> FileResponse:
    out_dir = JOBS_ROOT / job_id / "outputs"
    target = (out_dir / file_path).resolve()
    if not str(target).startswith(str(out_dir.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy tệp cần tải.")
    return FileResponse(path=str(target), filename=target.name)


@app.get("/api/jobs/{job_id}/download-all")
def download_all_zip(job_id: str) -> FileResponse:
    work_dir = JOBS_ROOT / job_id
    out_dir = work_dir / "outputs"
    if not out_dir.is_dir():
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình.")
    zip_path = work_dir / f"Media2MD_{job_id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(out_dir.rglob("*")):
            if f.is_file():
                zf.write(f, arcname=str(f.relative_to(out_dir)))
    return FileResponse(path=str(zip_path), filename=f"Media2MD_{job_id}.zip", media_type="application/zip")
