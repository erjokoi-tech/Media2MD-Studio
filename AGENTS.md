# Media2MD Studio — Handoff & Engineering Rules (for Google Antigravity)

## 1. Tổng quan dự án
- **Mục tiêu:** Ứng dụng chuyển đổi Video, Audio, Tài liệu (`PDF` thường & **`PDF Scan (OCR tiếng Việt)`**, Ảnh chụp tài liệu `PNG/JPG/WEBP/TIFF/HEIC`, `DOCX`, `XLSX`, `PPTX`, `HTML`, `CSV`, `SRT`, `VTT`, `JSON`, `TXT`) và Link Online (**YouTube, Shorts, Playlist, TikTok, Facebook Reels, Instagram**) — bao gồm tính năng **Quét cả kênh** — sang định dạng `.md` (có YAML frontmatter & mốc thời gian) và/hoặc `.txt`.
- **Repo GitHub:** `https://github.com/erjokoi-tech/Media2MD-Studio` (nhánh `main` nối tự động **Cloud Build -> Google Cloud Run** tại region `asia-southeast1`).
- **Phiên bản hiện tại:** `v1.2` (Web Server FastAPI + Streaming NDJSON + bảo mật `APP_PASSWORD`).

## 2. Cấu trúc mã nguồn
- `converter_core.py`: Động cơ chuyển đổi đa nền tảng (tự chọn `mlx-whisper` trên Mac Apple Silicon, fallback `faster-whisper` trên Linux/Cloud Run/Windows; `yt-dlp` + `youtube-transcript-api`; parser XML thuần Python cho Office; **Hybrid PDF + OCR tiếng Việt**: `pymupdf` + `Apple Vision (vi-VT)` trên macOS, `Tesseract OCR (vie+eng)` trên Linux/Cloud Run & Windows, fallback `Windows.Media.Ocr` trên Windows 10/11, tự lọc bỏ watermark CamScanner; cache `WhisperModel` trong RAM; chuẩn hoá thông báo lỗi tiếng Việt).
- `web_app.py`: Backend FastAPI (`v1.2`):
  - `GET /`: Phục vụ giao diện tại `static/index.html`.
  - `GET /api/health` & `GET /api/config`: Kiểm tra sức khoẻ & cấu hình công khai (không lộ mật khẩu).
  - `POST /api/scan-channel`: Quét danh sách link từ kênh YouTube/TikTok/Reels.
  - `POST /api/convert-stream`: Streaming NDJSON giữ kết nối HTTP mở để Cloud Run cấp 100% CPU, nhận file upload dạng streaming 1 MB/khối (giới hạn `MAX_UPLOAD_MB`).
  - `GET /api/jobs/{job_id}/download/{file_path}` & `/download-all`: Tải từng file hoặc gói `.zip`.
- `static/index.html`: Giao diện Web một trang (dark mode, kéo thả file, nhập `APP_PASSWORD` qua header `X-App-Password`, đọc stream NDJSON thời gian thực, tải file an toàn qua `Blob`).
- `Dockerfile`: Python 3.12-slim + `ffmpeg` + `tesseract-ocr` (`vie` + `eng`) + đóng gói sẵn model Whisper `small` vào image + lắng nghe `${PORT:-8080}`.

## 3. Quy tắc kỹ thuật & bảo mật BẮT BUỘC giữ nguyên
1. **Không bao giờ hardcode mật khẩu hoặc API key vào repo** (mọi bí mật đi qua biến môi trường Cloud Run như `APP_PASSWORD`, `MAX_UPLOAD_MB`, `MAX_URLS_PER_JOB`).
2. **Giữ nguyên Streaming (`/api/convert-stream`)** cho mọi tác vụ xử lý lâu trên Cloud Run để không bị bóp CPU mà vẫn tự ngủ về 0 đồng khi rảnh (không bật `--no-cpu-throttling`).
3. **Giữ nguyên ghi upload theo luồng 1 MB/khối** (`_save_upload_streaming`), không dùng `await uf.read()` nạp nguyên file lớn vào RAM.
4. **Mỗi khi sửa code xong**, luôn kiểm tra `python3 -m py_compile converter_core.py web_app.py` và test thực tế trước khi push lên `main` (vì push `main` sẽ tự kích hoạt Cloud Build deploy lên Cloud Run).

## 4. Gợi ý các tính năng phát triển tiếp theo (Roadmap)
- Thêm khung **Xem trước nội dung Markdown / Text trực tiếp trên web** kèm nút Copy nhanh trước khi tải về.
- Thêm tuỳ chọn nhập **YouTube cookies / proxy** (qua Secret Manager trên Cloud Run) cho các video YouTube bị chặn IP datacenter.
- Hỗ trợ chuyển đổi thêm file `.doc` / `.rtf` trên Linux (dùng `libreoffice` hoặc `antiword` / `striprtf`).
- Lưu lịch sử hoặc xuất trực tiếp sang **Google Drive / Notion** nếu cần dùng nhóm.
