#!/usr/bin/env python3
"""
Media2MD Studio - Core Conversion Engine (Cross-Platform: macOS, Windows, Linux Web Server)
Chuyển đổi Link Online (YouTube, Shorts, Playlist, TikTok, Facebook Reels), Video, Audio
và Tài liệu (PDF, DOCX, XLSX, PPTX, RTF, HTML, CSV, SRT, VTT, TXT, JSON) sang .md / .txt.
"""

from __future__ import annotations

import csv
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Iterable

os.environ["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", "")

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".flv"}
AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg", ".opus", ".wma"}
DOC_EXTS = {
    ".pdf", ".docx", ".xlsx", ".pptx", ".rtf", ".doc",
    ".html", ".htm", ".csv", ".tsv", ".srt", ".vtt", ".txt", ".md", ".json",
}
ALL_SUPPORTED_EXTS = VIDEO_EXTS | AUDIO_EXTS | DOC_EXTS

DEFAULT_WHISPER_MODEL = "large-v3-turbo"
DEFAULT_INITIAL_PROMPT = (
    "Nội dung tiếng Việt chuẩn chính tả, có dấu chấm phẩy rõ ràng. "
    "Thuật ngữ phổ biến: AI, Content, Viral, Marketing, TikTok, Facebook, YouTube, "
    "CapCut, Insight, Concept, Hook, Script, KPI, PDF, Markdown."
)

HALLUCINATION_PATTERNS = (
    re.compile(r"^các bạn hãy đăng ký kênh.*$", re.IGNORECASE),
    re.compile(r"^hãy đăng ký kênh để ủng hộ.*$", re.IGNORECASE),
    re.compile(r"^hãy subscribe cho kênh.*$", re.IGNORECASE),
    re.compile(r"^đăng ký kênh để không bỏ lỡ.*$", re.IGNORECASE),
    re.compile(r"^ghiền mì gõ.*$", re.IGNORECASE),
    re.compile(r"^la la school.*$", re.IGNORECASE),
)


@dataclass
class ConvertOptions:
    output_format: str = "md"
    language: str = "vi"
    whisper_model: str = DEFAULT_WHISPER_MODEL
    include_timestamps: bool = True
    include_frontmatter: bool = True
    prefer_captions: bool = True
    initial_prompt: str = DEFAULT_INITIAL_PROMPT
    overwrite: bool = False


@dataclass
class ConvertResult:
    source: Path | str
    category: str
    outputs: list[Path] = field(default_factory=list)
    skipped: bool = False
    elapsed_sec: float = 0.0
    error: str | None = None
    preview: str = ""

    @property
    def display_name(self) -> str:
        return self.source.name if isinstance(self.source, Path) else str(self.source)


def is_url(value: str | Path) -> bool:
    s = str(value).strip().lower()
    return s.startswith("http://") or s.startswith("https://")


def sanitize_filename(name: str, max_len: int = 90) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .-")
    return (cleaned or "video_online")[:max_len].strip(" .-")


def extract_youtube_id(url: str) -> str | None:
    patterns = (
        r"(?:youtube\.com/watch\?.*?v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/live/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
    )
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return None


def classify_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in DOC_EXTS:
        return "document"
    return "unsupported"


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    return f"{hours:02d}:{mins:02d}:{secs:02d}" if hours > 0 else f"{mins:02d}:{secs:02d}"


def markdown_to_plain_text(md_text: str) -> str:
    text = re.sub(r"^---\n.*?\n---\n+", "", md_text, flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.M)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^\|[\s:\-|]+\|\s*$", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def _wrap_frontmatter(title: str, source_name: str, category: str, extra: dict[str, str] | None = None) -> str:
    lines = [
        "---",
        f'title: "{title.replace(chr(34), chr(39))}"',
        f'source_file: "{source_name.replace(chr(34), chr(39))}"',
        f'category: "{category}"',
    ]
    if extra:
        for k, v in extra.items():
            lines.append(f'{k}: "{str(v).replace(chr(34), chr(39))}"')
    lines.append("---\n")
    return "\n".join(lines) + "\n"


def _extract_docx(path: Path) -> str:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    blocks: list[str] = []
    with zipfile.ZipFile(path, "r") as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find("w:body", ns)
    if body is None:
        return ""
    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            style_el = child.find("./w:pPr/w:pStyle", ns)
            style = style_el.attrib.get(f"{{{ns['w']}}}val", "") if style_el is not None else ""
            line = "".join(t.text or "" for t in child.findall(".//w:t", ns)).strip()
            if not line:
                continue
            m = re.match(r"Heading(\d)", style, re.IGNORECASE)
            blocks.append(f"{'#' * min(6, int(m.group(1)) + 1)} {line}" if m else line)
        elif tag == "tbl":
            rows = []
            for tr in child.findall(".//w:tr", ns):
                cells = [
                    " ".join("".join(t.text or "" for t in p.findall(".//w:t", ns)).strip() for p in tc.findall(".//w:p", ns))
                    .strip()
                    .replace("|", "\\|")
                    for tc in tr.findall("./w:tc", ns)
                ]
                if any(cells):
                    rows.append(cells)
            if rows:
                w = max(len(r) for r in rows)
                norm = [r + [""] * (w - len(r)) for r in rows]
                tbl = ["| " + " | ".join(norm[0]) + " |", "| " + " | ".join(["---"] * w) + " |"]
                tbl.extend("| " + " | ".join(r) + " |" for r in norm[1:])
                blocks.append("\n".join(tbl))
    return "\n\n".join(blocks).strip()


def _extract_xlsx(path: Path) -> str:
    ns = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    sections: list[str] = []
    with zipfile.ZipFile(path, "r") as z:
        strings: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            sroot = ET.fromstring(z.read("xl/sharedStrings.xml"))
            strings = ["".join(t.text or "" for t in si.findall(".//main:t", ns)) for si in sroot.findall("main:si", ns)]
        wb_root = ET.fromstring(z.read("xl/workbook.xml"))
        rels_root = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rid_map = {r.attrib["Id"]: r.attrib["Target"] for r in rels_root}
        for s in wb_root.findall(".//main:sheet", ns):
            name = s.attrib.get("name", "Sheet")
            rid = s.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            target = "xl/" + rid_map[rid].lstrip("/")
            if target not in z.namelist():
                target = rid_map[rid].lstrip("/")
            sheet_root = ET.fromstring(z.read(target))
            rows_data: list[list[str]] = []
            for row in sheet_root.findall(".//main:sheetData/main:row", ns):
                vals: list[str] = []
                for c in row.findall("main:c", ns):
                    t = c.attrib.get("t")
                    v = c.find("main:v", ns)
                    is_el = c.find("main:is", ns)
                    val = ""
                    if t == "s" and v is not None:
                        val = strings[int(v.text)]
                    elif t == "inlineStr" and is_el is not None:
                        val = "".join(x.text or "" for x in is_el.findall(".//main:t", ns))
                    elif v is not None:
                        val = v.text or ""
                    vals.append(val.strip().replace("\n", " / ").replace("|", "\\|"))
                while vals and vals[-1] == "":
                    vals.pop()
                if any(vals):
                    rows_data.append(vals)
            if not rows_data:
                continue
            w = max(len(r) for r in rows_data)
            norm = [r + [""] * (w - len(r)) for r in rows_data]
            lines = [f"## Sheet: {name}\n", "| " + " | ".join(norm[0]) + " |", "| " + " | ".join(["---"] * w) + " |"]
            lines.extend("| " + " | ".join(r) + " |" for r in norm[1:])
            sections.append("\n".join(lines))
    return "\n\n".join(sections).strip()


def _extract_pptx(path: Path) -> str:
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    sections: list[str] = []
    with zipfile.ZipFile(path, "r") as z:
        slides = sorted(
            [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)],
            key=lambda x: int(re.search(r"(\d+)", x).group(1)),
        )
        for idx, sname in enumerate(slides, 1):
            root = ET.fromstring(z.read(sname))
            paras = ["".join(t.text or "" for t in p.findall(".//a:t", ns)).strip() for p in root.findall(".//a:p", ns)]
            paras = [p for p in paras if p]
            if paras:
                sections.append(f"## Slide {idx}\n\n" + "\n\n".join(paras))
    return "\n\n".join(sections).strip()


def _extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = [f"## Trang {i}\n\n{(p.extract_text() or '').strip()}" for i, p in enumerate(reader.pages, 1) if (p.extract_text() or "").strip()]
        return "\n\n".join(pages).strip()
    except ImportError:
        pass
    res = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True)
    return res.stdout.strip()


class _SimpleHTMLToMarkdown(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip = True
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append(f"\n\n{'#' * int(t[1])} ")
        elif t in ("p", "div", "section", "article", "br"):
            self.parts.append("\n\n")
        elif t == "li":
            self.parts.append("\n- ")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip = False
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6", "p"):
            self.parts.append("\n\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(html.unescape(data))

    def get_text(self) -> str:
        raw = re.sub(r"[ \t]+\n", "\n", "".join(self.parts))
        return re.sub(r"\n{3,}", "\n\n", raw).strip()


def _extract_html(path: Path) -> str:
    p = _SimpleHTMLToMarkdown()
    p.feed(path.read_text(encoding="utf-8", errors="ignore"))
    return p.get_text()


def _extract_csv(path: Path) -> str:
    delim = "\t" if path.suffix.lower() == ".tsv" else ","
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8-sig", errors="ignore")), delimiter=delim))
    rows = [[c.strip().replace("\n", " / ").replace("|", "\\|") for c in r] for r in rows if any(c.strip() for c in r)]
    if not rows:
        return ""
    w = max(len(r) for r in rows)
    norm = [r + [""] * (w - len(r)) for r in rows]
    lines = ["| " + " | ".join(norm[0]) + " |", "| " + " | ".join(["---"] * w) + " |"]
    lines.extend("| " + " | ".join(r) + " |" for r in norm[1:])
    return "\n".join(lines)


def _extract_subtitle(path: Path) -> str:
    lines = []
    for ln in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        s = ln.strip()
        if not s or s.upper() == "WEBVTT" or s.isdigit() or "-->" in s:
            continue
        s = re.sub(r"<[^>]+>", "", s)
        if s:
            lines.append(s)
    return "\n\n".join(" ".join(lines[i : i + 5]) for i in range(0, len(lines), 5))


def _extract_document_body(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".docx":
        return _extract_docx(path)
    if ext == ".xlsx":
        return _extract_xlsx(path)
    if ext == ".pptx":
        return _extract_pptx(path)
    if ext == ".pdf":
        return _extract_pdf(path)
    if ext in (".html", ".htm"):
        return _extract_html(path)
    if ext in (".csv", ".tsv"):
        return _extract_csv(path)
    if ext in (".srt", ".vtt"):
        return _extract_subtitle(path)
    if ext == ".json":
        obj = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        return "```json\n" + json.dumps(obj, ensure_ascii=False, indent=2) + "\n```"
    return path.read_text(encoding="utf-8-sig", errors="ignore").strip()


def _resolve_ffmpeg_bin() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def _extract_audio_wav(media_path: Path, wav_path: Path) -> float:
    subprocess.run(
        [_resolve_ffmpeg_bin(), "-y", "-i", str(media_path), "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", "-loglevel", "error", str(wav_path)],
        check=True,
    )
    try:
        with wave.open(str(wav_path), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate() or 16000)
    except Exception:
        return 0.0


def _map_faster_whisper_model(model_name: str) -> str:
    m = model_name.lower()
    for key in ("large-v3-turbo", "large-v3", "medium", "small", "base"):
        if key in m:
            return key
    return "large-v3-turbo" if "turbo" in m else model_name


def _format_segments_markdown(segments: list[tuple[float, str]], include_timestamps: bool) -> str:
    paras, buf = [], []
    for _, txt in segments:
        clean = re.sub(r"\s+", " ", txt).strip()
        if not clean:
            continue
        buf.append(clean)
        if len(buf) >= 5:
            paras.append(" ".join(buf))
            buf = []
    if buf:
        paras.append(" ".join(buf))
    body = "## Nội dung chuyển đổi\n\n" + "\n\n".join(paras)
    if include_timestamps and segments:
        ts_lines = [f"- **[{format_timestamp(s)}]** {re.sub(r'\\s+', ' ', t).strip()}" for s, t in segments if t.strip()]
        body += "\n\n## Chi tiết theo mốc thời gian\n\n" + "\n".join(ts_lines)
    return body


_FASTER_WHISPER_CACHE: dict[str, object] = {}



def _missing_engine_message() -> str:
    if sys.platform == "darwin":
        how = "Nhấp đúp file 'cai_dat_macOS.command' trong thư mục chứa app (chỉ cần làm 1 lần), rồi mở lại app."
    elif sys.platform.startswith("win"):
        how = "Nhấp đúp file 'CaiDat_Windows.bat' trong thư mục chứa app (chỉ cần làm 1 lần), rồi mở lại app."
    else:
        how = "Chạy: pip install -r requirements_web.txt (hoặc build lại Docker image)."
    return (
        "Chưa cài bộ bóc băng giọng nói (mlx-whisper / faster-whisper) cho Python đang chạy app "
        f"({sys.executable}). {how}"
    )


def _ensure_whisper_engine() -> None:
    """Báo lỗi dễ hiểu ngay từ đầu nếu máy chưa cài bộ bóc băng, thay vì lỗi 'No module named ...'."""
    import importlib.util

    if importlib.util.find_spec("mlx_whisper") or importlib.util.find_spec("faster_whisper"):
        return
    raise RuntimeError(_missing_engine_message())


def _transcribe_media(
    path: Path,
    options: ConvertOptions,
    on_status: Callable[[str], None] | None = None,
) -> tuple[str, dict[str, str]]:
    _ensure_whisper_engine()
    with tempfile.TemporaryDirectory(prefix="media2md_") as tmp:
        wav_path = Path(tmp) / "audio.wav"
        if on_status:
            on_status("Đang tách luồng âm thanh 16kHz bằng FFmpeg...")
        duration = _extract_audio_wav(path, wav_path)
        raw_segments: list[tuple[float, str]] = []
        fallback_text = ""
        used_engine = options.whisper_model
        try:
            import mlx_whisper  # noqa: F401  (chỉ có trên Mac Apple Silicon)

            if on_status:
                on_status(f"Đang bóc băng bằng mlx-whisper ({options.whisper_model})...")
            kwargs = {"path_or_hf_repo": options.whisper_model, "condition_on_previous_text": False, "no_speech_threshold": 0.6, "verbose": False}
            if options.language and options.language != "auto":
                kwargs["language"] = options.language
            if options.initial_prompt:
                kwargs["initial_prompt"] = options.initial_prompt
            result = mlx_whisper.transcribe(str(wav_path), **kwargs)
            raw_segments = [(float(seg.get("start", 0.0)), (seg.get("text") or "").strip()) for seg in (result.get("segments") or [])]
            fallback_text = (result.get("text") or "").strip()
        except (ImportError, OSError, RuntimeError):
            from faster_whisper import WhisperModel

            fw_name = _map_faster_whisper_model(options.whisper_model)
            used_engine = f"faster-whisper ({fw_name})"
            model = _FASTER_WHISPER_CACHE.get(fw_name)
            if model is None:
                if on_status:
                    on_status(f"Đang tải & nạp model Whisper '{fw_name}' (chỉ mất lần đầu)...")
                model = WhisperModel(fw_name, device="auto", compute_type="int8")
                _FASTER_WHISPER_CACHE[fw_name] = model
            if on_status:
                on_status(f"Đang bóc băng giọng nói ({format_timestamp(duration)})...")
            fw_kwargs = {"condition_on_previous_text": False, "vad_filter": True}
            if options.language and options.language != "auto":
                fw_kwargs["language"] = options.language
            if options.initial_prompt:
                fw_kwargs["initial_prompt"] = options.initial_prompt
            segs, _ = model.transcribe(str(wav_path), **fw_kwargs)
            raw_segments = [(float(s.start), (s.text or "").strip()) for s in segs]

    clean_segments = [(s, t) for s, t in raw_segments if t and not any(p.match(t) for p in HALLUCINATION_PATTERNS)]
    body = _format_segments_markdown(clean_segments, options.include_timestamps) if clean_segments else f"## Nội dung chuyển đổi\n\n{fallback_text}"
    return body, {"duration": format_timestamp(duration) if duration > 0 else "N/A", "model": used_engine, "language": options.language}


def _fetch_youtube_captions(video_id: str, language: str) -> tuple[list[tuple[float, str]], str] | None:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        return None
    lang_order = ["vi", "en"] if language == "vi" else ([language, "en", "vi"] if language != "auto" else ["vi", "en"])
    try:
        fetched = YouTubeTranscriptApi().fetch(video_id, languages=lang_order)
        segs = [(float(getattr(i, "start", 0.0)), str(getattr(i, "text", "")).strip()) for i in fetched]
        segs = [(s, t) for s, t in segs if t]
        if segs:
            return segs, getattr(fetched, "language_code", lang_order[0])
    except Exception:
        pass
    return None


def _extract_url_metadata(url: str) -> dict[str, str]:
    import yt_dlp

    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True}) as ydl:
        info = ydl.extract_info(url, download=False)
    duration = float(info.get("duration") or 0.0)
    return {
        "title": str(info.get("title") or info.get("id") or "video_online"),
        "uploader": str(info.get("uploader") or info.get("channel") or info.get("creator") or "Unknown"),
        "platform": str(info.get("extractor_key") or info.get("extractor") or "Online"),
        "duration": format_timestamp(duration) if duration > 0 else "N/A",
        "webpage_url": str(info.get("webpage_url") or url),
    }


def _download_url_audio(url: str, tmp_dir: Path) -> Path:
    import yt_dlp

    ydl_opts = {"quiet": True, "no_warnings": True, "noplaylist": True, "format": "bestaudio/best", "outtmpl": str(tmp_dir / "media.%(ext)s")}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    files = sorted([p for p in tmp_dir.iterdir() if p.is_file()])
    if not files:
        raise RuntimeError("yt-dlp không tải được luồng âm thanh từ đường dẫn này.")
    return files[0]


def is_channel_or_playlist_url(url: str) -> bool:
    u = url.strip().lower()
    if "list=" in u or "/playlist" in u:
        return True
    if "youtube.com/" in u and (any(k in u for k in ("/@", "/channel/", "/c/", "/user/", "/videos", "/streams")) or u.rstrip("/").endswith("/shorts")):
        return True
    if "tiktok.com/@" in u and "/video/" not in u and "/photo/" not in u:
        return True
    if any(d in u for d in ("facebook.com/", "fb.watch/", "instagram.com/")) and any(u.rstrip("/").endswith(s) for s in ("/reels", "/videos", "/reel")):
        return True
    return False


def _collect_flat_entries(obj: object, out: list[str], seen: set[str], max_items: int) -> None:
    if not isinstance(obj, dict):
        return
    for entry in obj.get("entries") or []:
        if max_items > 0 and len(out) >= max_items:
            return
        if not entry or not isinstance(entry, dict):
            continue
        if entry.get("entries"):
            _collect_flat_entries(entry, out, seen, max_items)
            continue
        u = entry.get("webpage_url") or entry.get("url")
        if u:
            u_str = str(u)
            if not u_str.startswith("http") and entry.get("id"):
                u_str = f"https://www.youtube.com/watch?v={entry['id']}"
            if u_str.startswith("http") and u_str not in seen:
                seen.add(u_str)
                out.append(u_str)


def fetch_channel_links(url: str, max_items: int = 0) -> list[str]:
    import yt_dlp

    ydl_opts: dict[str, object] = {"extract_flat": "in_playlist", "quiet": True, "no_warnings": True, "ignoreerrors": True}
    if max_items > 0:
        ydl_opts["playlistend"] = max_items
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url.strip(), download=False)
    urls: list[str] = []
    _collect_flat_entries(info, urls, set(), max_items)
    return urls or [str(info.get("webpage_url") or url.strip()) if isinstance(info, dict) else url.strip()]


def expand_url_items(url: str, max_items: int = 0) -> list[str]:
    if not is_channel_or_playlist_url(url):
        return [url]
    try:
        return fetch_channel_links(url, max_items=max_items)
    except Exception:
        return [url]


def convert_file(
    source_path: Path,
    output_dir: Path,
    options: ConvertOptions | None = None,
    on_status: Callable[[str], None] | None = None,
) -> ConvertResult:
    opts = options or ConvertOptions()
    t0 = time.time()
    cat = classify_file(source_path)
    if cat == "unsupported":
        return ConvertResult(source=source_path, category=cat, error=f"Định dạng chưa hỗ trợ: {source_path.suffix}")
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = source_path.stem.strip()
    want_md, want_txt = opts.output_format in ("md", "both"), opts.output_format in ("txt", "both")
    md_path, txt_path = output_dir / f"{stem}.md", output_dir / f"{stem}.txt"
    expected = ([md_path] if want_md else []) + ([txt_path] if want_txt else [])
    if not opts.overwrite and all(p.exists() and p.stat().st_size > 0 for p in expected):
        return ConvertResult(source=source_path, category=cat, outputs=expected, skipped=True, elapsed_sec=time.time() - t0)
    try:
        if cat in ("video", "audio"):
            body, extra_meta = _transcribe_media(source_path, opts, on_status=on_status)
        else:
            if on_status:
                on_status(f"Đang trích xuất tài liệu {source_path.name}...")
            body, extra_meta = _extract_document_body(source_path), {}
        md_doc = (_wrap_frontmatter(stem, source_path.name, cat, extra_meta) if opts.include_frontmatter else "") + f"# {stem}\n\n{body}\n"
        written: list[Path] = []
        if want_md:
            md_path.write_text(md_doc, encoding="utf-8")
            written.append(md_path)
        if want_txt:
            txt_path.write_text(markdown_to_plain_text(md_doc), encoding="utf-8")
            written.append(txt_path)
        return ConvertResult(source=source_path, category=cat, outputs=written, elapsed_sec=time.time() - t0, preview=md_doc[:1200])
    except Exception as exc:
        return ConvertResult(source=source_path, category=cat, elapsed_sec=time.time() - t0, error=str(exc))


def convert_url(
    url: str,
    output_dir: Path,
    options: ConvertOptions | None = None,
    on_status: Callable[[str], None] | None = None,
) -> ConvertResult:
    opts = options or ConvertOptions()
    t0 = time.time()
    clean_url = url.strip()
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        if on_status:
            on_status("Đang lấy thông tin video từ link...")
        meta = _extract_url_metadata(clean_url)
        stem = sanitize_filename(f"[{meta['platform']}] {meta['title']}")
        want_md, want_txt = opts.output_format in ("md", "both"), opts.output_format in ("txt", "both")
        md_path, txt_path = output_dir / f"{stem}.md", output_dir / f"{stem}.txt"
        expected = ([md_path] if want_md else []) + ([txt_path] if want_txt else [])
        if not opts.overwrite and all(p.exists() and p.stat().st_size > 0 for p in expected):
            return ConvertResult(source=clean_url, category="url", outputs=expected, skipped=True, elapsed_sec=time.time() - t0)

        body, method = "", "faster-whisper"
        yt_id = extract_youtube_id(clean_url)
        if yt_id and opts.prefer_captions:
            if on_status:
                on_status("Đang kiểm tra phụ đề có sẵn trên YouTube...")
            cap_res = _fetch_youtube_captions(yt_id, opts.language)
            if cap_res:
                segs, cap_lang = cap_res
                body = _format_segments_markdown(segs, opts.include_timestamps)
                method = f"youtube-captions ({cap_lang})"
        if not body:
            with tempfile.TemporaryDirectory(prefix="media2md_url_") as tmp:
                if on_status:
                    on_status(f"Đang tải luồng âm thanh từ {meta['platform']}...")
                audio_file = _download_url_audio(clean_url, Path(tmp))
                body, wmeta = _transcribe_media(audio_file, opts, on_status=on_status)
                if meta["duration"] == "N/A" and wmeta.get("duration"):
                    meta["duration"] = wmeta["duration"]
                method = f"yt-dlp + {wmeta.get('model', opts.whisper_model)}"

        extra = {"source_url": meta["webpage_url"], "platform": meta["platform"], "uploader": meta["uploader"], "duration": meta["duration"], "method": method}
        md_doc = (_wrap_frontmatter(meta["title"], meta["webpage_url"], "url", extra) if opts.include_frontmatter else "")
        md_doc += f"# {meta['title']}\n\n> Nguồn: {meta['webpage_url']} ({meta['platform']} | Kênh: {meta['uploader']} | Thời lượng: {meta['duration']})\n\n{body}\n"

        written: list[Path] = []
        if want_md:
            md_path.write_text(md_doc, encoding="utf-8")
            written.append(md_path)
        if want_txt:
            txt_path.write_text(markdown_to_plain_text(md_doc), encoding="utf-8")
            written.append(txt_path)
        return ConvertResult(source=clean_url, category="url", outputs=written, elapsed_sec=time.time() - t0, preview=md_doc[:1200])
    except Exception as exc:
        return ConvertResult(source=clean_url, category="url", elapsed_sec=time.time() - t0, error=str(exc))


def convert_batch(
    paths: Iterable[Path | str],
    output_root: Path,
    options: ConvertOptions | None = None,
    on_progress: Callable[[int, int, ConvertResult], None] | None = None,
    max_items: int = 0,
    on_status: Callable[[str], None] | None = None,
) -> list[ConvertResult]:
    opts = options or ConvertOptions()
    jobs: list[tuple[str, Path | str, Path]] = []
    for item in paths:
        raw = str(item).strip()
        if not raw:
            continue
        if is_url(raw):
            for sub_url in expand_url_items(raw, max_items=max_items):
                jobs.append(("url", sub_url, output_root / "Online_Videos"))
            continue
        p = Path(raw).expanduser().resolve()
        if p.is_file() and classify_file(p) != "unsupported":
            jobs.append(("file", p, output_root))
        elif p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and not child.name.startswith(".") and classify_file(child) != "unsupported":
                    jobs.append(("file", child, output_root / p.name / child.parent.relative_to(p)))

    results: list[ConvertResult] = []
    total = len(jobs)
    for idx, (kind, src, out_dir) in enumerate(jobs, 1):
        if on_status:
            on_status(f"[{idx}/{total}] Bắt đầu xử lý: {src if kind == 'url' else Path(src).name}")
        res = (
            convert_url(str(src), out_dir, opts, on_status=on_status)
            if kind == "url"
            else convert_file(Path(src), out_dir, opts, on_status=on_status)
        )
        results.append(res)
        if on_progress:
            on_progress(idx, total, res)
    return results
