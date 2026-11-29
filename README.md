# Media2MD Studio

<p align="center">
  <strong>Chuyển đổi Video, Audio, Tài liệu (kể cả PDF Scan OCR Tiếng Việt &amp; Ảnh chụp) và Link / Kênh Online sang Markdown (<code>.md</code>) &amp; Plain Text (<code>.txt</code>)</strong>
</p>

<p align="center">
  <a href="https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest"><img src="https://img.shields.io/github/v/release/erjokoi-tech/Media2MD-Studio?label=Release&color=0ea5e9" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-eab308" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Nền%20tảng-macOS%20%7C%20Windows%20%7C%20Cloud%20Run-22c55e" alt="Platforms">
  <img src="https://img.shields.io/badge/Python-3.10%2B%20%7C%203.12-3b82f6" alt="Python">
  <img src="https://img.shields.io/badge/OCR-Tiếng%20Việt%20(Vision%20%2F%20Tesseract)-f59e0b" alt="Vietnamese OCR">
</p>

---

## 1. Giới thiệu tổng quan

**Media2MD Studio** là bộ công cụ chuyển đổi dữ liệu đa phương tiện sang văn bản chuẩn **Markdown (`.md` kèm YAML Frontmatter)** và **Plain Text (`.txt`)**, phục vụ xây dựng kho tri thức AI (RAG, NotebookLM, Claude Projects, GPTs), lưu trữ biên bản, hợp đồng và bóc băng bài giảng/video.

Dự án phát hành đồng bộ trên **3 nền tảng** trong cùng một kho mã nguồn:
1. **macOS Desktop (`SwiftUI` + `mlx-whisper` + `Apple Vision OCR`)**: Tối ưu riêng cho chip Apple Silicon (M1/M2/M3/M4).
2. **Windows Desktop (`Tkinter` + `faster-whisper` + `PyMuPDF` / `Tesseract` / `WinOCR`)**: Chạy mượt trên Windows 10/11 (hỗ trợ cả GPU NVIDIA CUDA lẫn CPU `int8`).
3. **Web Server (`FastAPI` + `Streaming NDJSON` + `Docker`)**: Thiết kế chuẩn bảo mật và tối ưu chi phí (tự ngủ về 0 đồng khi rảnh) trên **Google Cloud Run** hoặc VPS riêng.

---

## 2. Tải bộ cài đặt sẵn (Khuyên dùng cho người dùng cuối)

Truy cập mục **[GitHub Releases (Phiên bản mới nhất)](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest)** ở cột bên phải để tải gói cài đặt phù hợp:

| Nền tảng | Gói tải về tại Releases | Thành phần đóng gói |
| :--- | :--- | :--- |
| **macOS (Apple Silicon)** | [`Media2MD-Studio-macOS.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | Có sẵn `Media2MD Studio.app`, script cài đặt 1 chạm `cai_dat_macOS.command` & động cơ OCR Vision |
| **Windows 10 / 11** | [`Media2MD-Studio-Windows.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | Có sẵn `CaiDat_Windows.bat`, `Chay_Media2MD_Studio.bat`, giao diện Desktop & tự động tải gói OCR Tiếng Việt |
| **Web Server / Docker** | [`Media2MD-Studio-WebServer.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | Trọn bộ FastAPI, giao diện Web Dark Mode, `Dockerfile` và `docker-compose.yml` |

---

## 3. Tính năng cốt lõi

### Tài liệu văn phòng & Hồ sơ Scan (Hybrid PDF + OCR Tiếng Việt)
- **Tự động nhận diện trang PDF Scan:** Phân biệt thông minh từng trang trong cùng 1 file PDF:
  - Trang có sẵn lớp văn bản điện tử -> rút trích trực tiếp tức thì (`< 0.01s`).
  - Trang là ảnh quét (hợp đồng scan CamScanner, văn bản đóng dấu đỏ, hoá đơn) -> tự động render **300 DPI** và chạy **OCR Tiếng Việt** chính xác cao, tự động lọc bỏ watermark *Scanned with CamScanner*.
- **Đọc trực tiếp ảnh chụp tài liệu:** Hỗ trợ `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tif`, `.tiff`, `.heic`.
- **Tài liệu số đa định dạng:** Hỗ trợ `.pdf`, `.docx`, `.xlsx` (giữ nguyên cấu trúc bảng Markdown theo từng Sheet), `.pptx` (theo từng Slide), `.rtf`, `.doc`, `.html`, `.csv`, `.tsv`, `.srt`, `.vtt`, `.json`, `.txt`.

### Video & Audio (Bóc băng giọng nói AI Offline)
- Hỗ trợ `.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.mp3`, `.m4a`, `.wav`, `.aac`, `.flac`, `.ogg`, `.opus`.
- Tự động chuẩn hoá âm thanh `16kHz Mono WAV` qua FFmpeg, lọc bỏ câu ảo giác (*hallucination*) thường gặp của Whisper ở đoạn lặng tiếng và xuất chi tiết theo từng **mốc thời gian `[MM:SS]`**.

### Link Video & Quét cả kênh Online
- Hỗ trợ dán trực tiếp link **YouTube, YouTube Shorts, Playlist, TikTok, Facebook Reels, Instagram**.
- **Ưu tiên phụ đề YouTube:** Tự động lấy phụ đề gốc/tự động chỉ trong `1–2 giây`; nếu video không có phụ đề mới tải luồng âm thanh và bóc băng bằng Whisper.
- **Quét cả kênh (`Channel Scanner`):** Nhập link trang chủ kênh YouTube / TikTok / Reels để quét hàng loạt danh sách link video (tuỳ chọn giới hạn số lượng hoặc xuất danh sách `.txt`).

---

## 4. Cấu trúc chuẩn của Kho mã nguồn (Repository Structure)

Kho mã nguồn được bố trí theo chuẩn tương thích trực tiếp với **Google Cloud Build / Cloud Run** ở thư mục gốc, đồng thời tách biệt gọn gàng mã nguồn giao diện Desktop:

```text
Media2MD-Studio/
├── converter_core.py               # Động cơ lõi đa nền tảng (Whisper + yt-dlp + Hybrid PDF OCR)
├── web_app.py                      # Backend FastAPI (Streaming NDJSON, giới hạn upload, APP_PASSWORD)
├── static/
│   └── index.html                  # Giao diện Web một trang (Dark Mode, kéo thả tệp, tải ZIP)
├── desktop/
│   ├── macos/                      # Mã nguồn ứng dụng macOS (SwiftUI)
│   │   ├── Media2MDApp.swift
│   │   ├── cai_dat_macOS.command
│   │   ├── Media2MD Studio.command
│   │   ├── cap_nhat_logo.command
│   │   └── HUONG_DAN_MACOS.md
│   └── windows/                    # Mã nguồn ứng dụng Windows 10/11 (Tkinter)
│       ├── windows_gui.py
│       ├── CaiDat_Windows.bat
│       ├── Chay_Media2MD_Studio.bat
│       ├── requirements_windows.txt
│       └── HUONG_DAN_WINDOWS.md
├── Dockerfile                      # Python 3.12-slim + FFmpeg + Tesseract (vie+eng) + Whisper 'small'
├── docker-compose.yml              # Khởi chạy nhanh bằng Docker Compose trên VPS
├── requirements_web.txt            # Danh sách gói Python cho bản Web Server
├── start_web.sh                    # Script chạy trực tiếp bản Web trên Linux / macOS
├── .idx/dev.nix                    # Cấu hình mở nhanh trên Google Firebase Studio
├── .dockerignore                   # Loại trừ thư mục desktop/ để tối ưu dung lượng Docker image
├── .gcloudignore                   # Loại trừ tệp không cần thiết khi deploy Google Cloud Run
├── .gitignore                      # Loại trừ .venv/, __pycache__/, .DS_Store, dữ liệu tạm
└── HUONG_DAN_DEPLOY_WEB.md         # Hướng dẫn chi tiết triển khai Cloud Run & VPS
```

---

## 5. Hướng dẫn cài đặt & sử dụng theo nền tảng

### A. Trên macOS (Apple Silicon)
1. Tải `Media2MD-Studio-macOS.zip` tại mục **[Releases](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest)** và giải nén.
2. Nhấp đúp **`cai_dat_macOS.command`** ở lần đầu tiên để tự động tạo môi trường ảo `.venv` và cài `mlx-whisper`, `yt-dlp`, `youtube-transcript-api`, `pypdf`, `pymupdf`.
   - Nếu máy chưa có `ffmpeg`, cài qua Homebrew: `brew install ffmpeg`.
3. Mở **`Media2MD Studio.app`** (có thể kéo vào `/Applications` hoặc giữ trên Dock để dùng lâu dài).

### B. Trên Windows 10 / 11
1. Cài đặt **Python 3.10+** từ [python.org](https://www.python.org/downloads/) *(lưu ý tích chọn **"Add Python to PATH"** khi cài)*.
2. Tải `Media2MD-Studio-Windows.zip` tại mục **[Releases](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest)** và giải nén.
3. Nhấp đúp **`CaiDat_Windows.bat`** (chạy 1 lần đầu để tự cài `faster-whisper`, `yt-dlp`, `pymupdf`, `imageio-ffmpeg` và gói ngôn ngữ OCR Tiếng Việt).
4. Từ các lần sau, nhấp đúp **`Chay_Media2MD_Studio.bat`** để mở phần mềm.

### C. Triển khai Web Server (Google Cloud Run / Docker VPS)

#### Cách 1: Deploy trực tiếp lên Google Cloud Run (tự ngủ về 0đ khi không dùng)
```bash
gcloud run deploy media2md-studio \
  --source . \
  --region asia-southeast1 \
  --memory 4Gi \
  --cpu 2 \
  --timeout 600 \
  --set-env-vars "APP_PASSWORD=MAT_KHAU_CUA_BAN,MAX_UPLOAD_MB=200,MAX_URLS_PER_JOB=50" \
  --allow-unauthenticated
```

#### Cách 2: Chạy bằng Docker Compose trên máy chủ riêng (VPS)
```bash
docker compose up -d --build
```
Sau khi khởi chạy, truy cập giao diện Web tại `http://localhost:8080` (hoặc cổng cấu hình trong `docker-compose.yml`).

---

## 6. Biến môi trường cấu hình (Web Server)

| Biến môi trường | Mặc định | Ý nghĩa |
| :--- | :--- | :--- |
| `APP_PASSWORD` | *(Trống)* | Nếu đặt giá trị, giao diện Web sẽ yêu cầu nhập mật khẩu truy cập (so khớp an toàn bằng `hmac.compare_digest`). |
| `MAX_UPLOAD_MB` | `200` | Dung lượng tối đa cho mỗi tệp tải lên (ghi theo luồng streaming 1 MB/khối chống tràn RAM). |
| `MAX_URLS_PER_JOB` | `50` | Số lượng đường dẫn video tối đa trong một phiên xử lý. |
| `PORT` | `8080` | Cổng lắng nghe HTTP của máy chủ FastAPI / Uvicorn. |

---

## 7. Giấy phép & Đóng góp
Dự án được phát triển phục vụ cộng đồng sáng tạo nội dung, nghiên cứu và tự động hoá tài liệu AI. Mọi đóng góp báo lỗi (Issues) hoặc cải tiến (Pull Requests) đều được hoan nghênh!
