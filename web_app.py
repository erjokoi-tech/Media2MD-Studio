#!/usr/bin/env python3
"""Media2MD Studio - Web Server (FastAPI) chuẩn Firebase Studio / Google Cloud Run."""

from __future__ import annotations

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
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import converter_core as cc

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
JOBS_ROOT = Path(tempfile.gettempdir()) / "media2md_web_jobs"
JOBS_ROOT.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Media2MD Studio Web", version="1.0.0")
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
        raise HTTPException(status_code=404, detail="Không tìm thấy giao diện index.html")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "Media2MD Studio Web"}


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


@app.post("/api/convert")
async def start_convert(
    files: list[UploadFile] = File(default=[]),
    urls: str = Form(default=""),
    output_format: str = Form(default="both"),
    language: str = Form(default="vi"),
    whisper_model: str = Form(default="large-v3-turbo"),
    include_timestamps: bool = Form(default=True),
    include_frontmatter: bool = Form(default=True),
    prefer_captions: bool = Form(default=True),
    max_items: int = Form(default=50),
) -> dict[str, str]:
    _cleanup_old_jobs()
    job_id = uuid.uuid4().hex[:12]
    work_dir = JOBS_ROOT / job_id
    upload_dir, out_dir = work_dir / "uploads", work_dir / "outputs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    inputs: list[Path | str] = []
    for uf in files:
        if not uf.filename:
            continue
        dest = upload_dir / Path(uf.filename).name
        dest.write_bytes(await uf.read())
        inputs.append(dest)
    for line in urls.splitlines():
        token = line.strip()
        if token and cc.is_url(token):
            inputs.append(token)

    if not inputs:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="Hãy tải lên ít nhất 1 tệp hoặc dán ít nhất 1 đường dẫn hợp lệ.")

    job = WebJob(job_id=job_id, work_dir=work_dir, out_dir=out_dir, status="running")
    job.logs.append(f"Đã nhận {len(inputs)} nguồn đầu vào. Đang xử lý...")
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

    def _run_job() -> None:
        try:
            def _on_progress(idx: int, total: int, res: cc.ConvertResult) -> None:
                with JOBS_LOCK:
                    job.total, job.completed = total, idx
                    status = "BỎ QUA" if res.skipped else (f"LỖI: {res.error}" if res.error else f"XONG ({res.elapsed_sec:.1f}s)")
                    job.logs.append(f"[{idx}/{total}] [{res.category.upper()}] {res.display_name} -> {status}")

            cc.convert_batch(inputs, out_dir, opts, on_progress=_on_progress, max_items=max(0, max_items))
            out_files = sorted([str(p.relative_to(out_dir)).replace("\\", "/") for p in out_dir.rglob("*") if p.is_file()])
            with JOBS_LOCK:
                job.files, job.status = out_files, "done"
                job.logs.append(f"Hoàn tất! Đã tạo {len(out_files)} tệp kết quả.")
        except Exception as exc:
            with JOBS_LOCK:
                job.status = "error"
                job.logs.append(f"LỖI HỆ THỐNG: {exc}")

    threading.Thread(target=_run_job, daemon=True).start()
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình.")
        return {"job_id": job.job_id, "status": job.status, "total": job.total, "completed": job.completed, "logs": job.logs, "files": job.files}


@app.get("/api/jobs/{job_id}/download/{file_path:path}")
def download_file(job_id: str, file_path: str) -> FileResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình.")
    target = (job.out_dir / file_path).resolve()
    if not str(target).startswith(str(job.out_dir.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy tệp cần tải.")
    return FileResponse(path=str(target), filename=target.name)


@app.get("/api/jobs/{job_id}/download-all")
def download_all_zip(job_id: str) -> FileResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình.")
    zip_path = job.work_dir / f"Media2MD_{job_id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(job.out_dir.rglob("*")):
            if f.is_file():
                zf.write(f, arcname=str(f.relative_to(job.out_dir)))
    return FileResponse(path=str(zip_path), filename=f"Media2MD_{job_id}.zip", media_type="application/zip")
