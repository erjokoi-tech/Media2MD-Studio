# Media2MD Studio

> Chuyển link video, file video, audio và tài liệu thành văn bản **Markdown (.md)** và **Plain Text (.txt)** — chạy trên trình duyệt, tự host được bằng Docker hoặc Google Cloud Run.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

![Giao diện Media2MD Studio trên macOS](docs/1795857638005_image.png)

**English summary:** Media2MD Studio is a self-hosted FastAPI web app that converts online video links (YouTube, Shorts, playlists, channels, TikTok, Facebook Reels), local video/audio files and documents (PDF, DOCX, XLSX, PPTX, HTML, CSV, SRT/VTT, JSON, TXT) into clean Markdown and plain text. It uses YouTube captions when available and falls back to local speech-to-text with Whisper (faster-whisper). No API key required. Vietnamese UI.

---

## Mục lục

- [Tính năng](#tính-năng)
- [Định dạng hỗ trợ](#định-dạng-hỗ-trợ)
- [Cách hoạt động](#cách-hoạt-động)
- [Cài đặt & chạy](#cài-đặt--chạy)
- [Hướng dẫn sử dụng](#hướng-dẫn-sử-dụng)
- [Kết quả đầu ra](#kết-quả-đầu-ra)
- [API](#api)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Cấu hình & tài nguyên](#cấu-hình--tài-nguyên)
- [Xử lý sự cố](#xử-lý-sự-cố)
- [Sử dụng hợp pháp & bản quyền nội dung](#sử-dụng-hợp-pháp--bản-quyền-nội-dung)
- [Quyền riêng tư](#quyền-riêng-tư)
- [Giấy phép](#giấy-phép)

---

## Tính năng

- **Link online → văn bản:** YouTube (video, Shorts, playlist, cả kênh), TikTok, Facebook Reels và các nền tảng mà `yt-dlp` hỗ trợ.
- **Quét cả kênh / playlist:** lấy danh sách link tự động (giới hạn 20 / 50 / 100 / 200 hoặc tất cả).
- **Ưu tiên phụ đề có sẵn của YouTube** → nhanh, gần như tức thì; không có phụ đề mới tải audio và bóc băng bằng Whisper.
- **Bóc băng video/audio** bằng Whisper chạy tại máy chủ (faster-whisper; trên Mac Apple Silicon tự dùng `mlx-whisper` nếu đã cài). **Không cần API key, không gửi dữ liệu cho bên thứ ba.**
- **Trích xuất tài liệu:** PDF, Word, Excel, PowerPoint, HTML, CSV/TSV, phụ đề SRT/VTT, JSON, TXT/MD.
- **Tuỳ chọn:** mốc thời gian `[MM:SS]`, YAML frontmatter, chọn ngôn ngữ (vi / en / auto), chọn model Whisper.
- **Lọc câu "ảo giác" phổ biến** của Whisper (ví dụ câu kêu gọi đăng ký kênh bị chèn sai).
- **Xử lý hàng loạt**, theo dõi tiến độ trực tiếp, tải từng file hoặc **tải tất cả dạng .ZIP**.

## Định dạng hỗ trợ

| Nhóm | Định dạng |
|---|---|
| Link online | YouTube, YouTube Shorts, Playlist, Kênh, TikTok, Facebook Reels, các trang `yt-dlp` hỗ trợ |
| Video | `.mp4` `.mov` `.mkv` `.webm` `.avi` `.m4v` `.flv` |
| Audio | `.mp3` `.m4a` `.wav` `.aac` `.flac` `.ogg` `.opus` `.wma` |
| Tài liệu | `.pdf` `.docx` `.xlsx` `.pptx` `.html` `.htm` `.csv` `.tsv` `.srt` `.vtt` `.json` `.txt` `.md` |
| Hạn chế | `.doc` và `.rtf` chỉ được đọc như văn bản thô — nên lưu lại thành `.docx` để có kết quả tốt |

## Cách hoạt động

```
Link YouTube ──► Có phụ đề? ──Có──► Lấy phụ đề (youtube-transcript-api)
                     │
                     └─Không──► yt-dlp tải audio ──► ffmpeg ──► Whisper ──┐
Link TikTok/Facebook ──────────► yt-dlp tải audio ──► ffmpeg ──► Whisper ──┤
File video/audio ──────────────────────────────────► ffmpeg ──► Whisper ──┤
File tài liệu ─────────────────► Trích xuất nội dung (pypdf, XML, HTML) ───┤
                                                                           ▼
                                                  Markdown (.md) + Plain Text (.txt)
```

## Cài đặt & chạy

### Bản desktop cho macOS & Windows (không cần server)

Tải tại trang **[Releases](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest)**:

| Nền tảng | File | Cách dùng |
|---|---|---|
| macOS 13+ (Apple Silicon) | `Media2MD-Studio-macOS.zip` | Giải nén → `brew install ffmpeg` (nếu chưa có) → nhấp đúp `cai_dat_macOS.command` (lần đầu) → mở `Media2MD Studio.app` |
| Windows 10 / 11 | `Media2MD-Studio-Windows.zip` | Cài Python 3.10+ (tích *Add Python to PATH*) → giải nén → nhấp đúp `CaiDat_Windows.bat` (lần đầu) → `Chay_Media2MD_Studio.bat` |

> App macOS chưa được Apple notarize: lần đầu mở hãy **chuột phải → Open**, hoặc vào *System Settings → Privacy & Security → Open Anyway*. Trên Windows, nếu SmartScreen cảnh báo, chọn *More info → Run anyway*.

### Yêu cầu

- Python **3.12** (khuyến nghị) và **ffmpeg** — hoặc chỉ cần **Docker**.
- RAM: tối thiểu 2 GB cho tài liệu/phụ đề; **4 GB trở lên** nếu bóc băng bằng Whisper `large-v3-turbo`.
- Lần bóc băng đầu tiên sẽ tự tải model Whisper (vài trăm MB đến ~1.5 GB tuỳ model).

### Cách 1 — Docker Compose (nhanh nhất)

```bash
git clone https://github.com/erjokoi-tech/Media2MD-Studio.git
cd Media2MD-Studio
docker compose up -d --build
```

Mở trình duyệt: **http://localhost:8000**

### Cách 2 — Chạy trực tiếp bằng Python (macOS / Linux)

```bash
git clone https://github.com/erjokoi-tech/Media2MD-Studio.git
cd Media2MD-Studio
# Cài ffmpeg trước: macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg
chmod +x start_web.sh
./start_web.sh
```

Script tự tạo môi trường ảo `.venv`, cài thư viện và chạy server. Mở: **http://localhost:8080**

Trên Windows:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements_web.txt
.venv\Scripts\uvicorn web_app:app --host 0.0.0.0 --port 8080
```

### Cách 3 — Google Cloud Run / Firebase Studio / Render / Railway

Xem chi tiết trong [HUONG_DAN_DEPLOY_WEB.md](HUONG_DAN_DEPLOY_WEB.md). Lệnh deploy nhanh lên Cloud Run:

```bash
gcloud run deploy media2md-studio \
  --source . \
  --region asia-southeast1 \
  --memory 4Gi --cpu 2 --timeout 600 \
  --max-instances 1 \
  --allow-unauthenticated
```

> ⚠️ Nếu deploy công khai (`--allow-unauthenticated`), bất kỳ ai có link đều dùng được tài nguyên máy chủ của bạn. Nên đặt xác thực (Cloud Run IAM, Cloudflare Access, reverse proxy có mật khẩu…) nếu không muốn bị lạm dụng.

### Cách 4 — Bản siêu nhẹ trên Google AI Studio

Không cần server: chép nội dung [PROMPT_GOOGLE_AI_STUDIO.txt](PROMPT_GOOGLE_AI_STUDIO.txt) vào **Google AI Studio → Build** để tạo bản dùng Gemini API (cần tài khoản Google; dữ liệu sẽ được gửi tới Gemini API theo điều khoản của Google).

## Hướng dẫn sử dụng

1. **Nhập nguồn** (mục *1. Link Video / Quét cả kênh & Tải tệp lên*):
   - Dán một hoặc nhiều link, **mỗi link một dòng**.
   - Muốn lấy cả kênh/playlist: dán link kênh → chọn số lượng → bấm **Quét cả kênh** để điền danh sách link.
   - Hoặc kéo-thả / chọn file video, audio, tài liệu (chọn được nhiều file cùng lúc).
2. **Chọn tuỳ chọn** (mục *2. Tuỳ chọn chuyển đổi*):
   - **Định dạng:** Cả .md và .txt / Chỉ Markdown / Chỉ Plain Text.
   - **Ngôn ngữ:** Tiếng Việt, English hoặc Tự động.
   - **Model Whisper:** `small` (mặc định bản web, nhanh trên CPU) → `base` (siêu nhẹ) → `medium` (chính xác hơn) → `large-v3-turbo` (chính xác nhất, cần RAM ≥ 4 GB).
   - Bật/tắt mốc thời gian, YAML frontmatter, ưu tiên phụ đề YouTube.
3. Bấm **Bắt đầu chuyển đổi** và theo dõi nhật ký ở mục *3*.
4. Khi xong, tải từng file hoặc bấm **Tải tất cả (.ZIP)**.

**Mẹo:**
- Video YouTube có phụ đề sẽ xong trong vài giây. Video không phụ đề mất khoảng 0.3–1× thời lượng video tuỳ CPU và model.
- Máy yếu hoặc video dài: chọn model `small` hoặc `base`.
- Kết quả được giữ trên server khoảng **6 giờ** rồi tự xoá — hãy tải về ngay.

## Kết quả đầu ra

Ví dụ file `.md` từ một link video:

```markdown
---
title: "Tên video"
source_file: "https://www.youtube.com/watch?v=..."
category: "url"
source_url: "https://www.youtube.com/watch?v=..."
platform: "Youtube"
uploader: "Tên kênh"
duration: "12:34"
method: "youtube-captions (vi)"
---
# Tên video

> Nguồn: https://www.youtube.com/watch?v=... (Youtube | Kênh: Tên kênh | Thời lượng: 12:34)

[00:00] Xin chào các bạn...
[00:15] Hôm nay chúng ta sẽ...
```

File `.txt` là cùng nội dung nhưng đã bỏ ký hiệu Markdown và frontmatter — tiện dán vào ChatGPT, Claude, NotebookLM, Google Docs.

Kết quả từ link được đặt trong thư mục `Online_Videos/`, tên file dạng `[Nền tảng] Tiêu đề.md`.

## API

Server cung cấp REST API (tài liệu tương tác tự sinh tại `/docs`):

| Method | Endpoint | Mô tả |
|---|---|---|
| `GET` | `/api/health` | Kiểm tra server |
| `POST` | `/api/scan-channel` | Body JSON `{"url": "...", "max_items": 50}` → danh sách link trong kênh/playlist |
| `POST` | `/api/convert-stream` | `multipart/form-data`: `files`, `urls` (mỗi dòng 1 link), `output_format` (`md`/`txt`/`both`), `language`, `whisper_model`, `include_timestamps`, `include_frontmatter`, `prefer_captions`, `max_items`. Trả về luồng **NDJSON** (mỗi dòng 1 sự kiện `log` / `progress` / `done` / `error` / `ping`); sự kiện `done` chứa `job_id` và danh sách file |
| `GET` | `/api/jobs/{job_id}/download/{file_path}` | Tải một file kết quả |
| `GET` | `/api/jobs/{job_id}/download-all` | Tải tất cả dạng ZIP |

Ví dụ:

```bash
curl -N -X POST http://localhost:8000/api/convert-stream \
  -F "urls=https://www.youtube.com/watch?v=VIDEO_ID" \
  -F "output_format=both" -F "language=vi"
```

## Cấu trúc thư mục

```
Media2MD-Studio/
├── converter_core.py          # Lõi chuyển đổi: link, video/audio (Whisper), tài liệu
├── web_app.py                 # Web server FastAPI + API + quản lý job
├── static/index.html          # Giao diện web (tiếng Việt)
├── index.html                 # Bản sao giao diện (tham khảo)
├── requirements_web.txt       # Thư viện Python
├── Dockerfile                 # Image Python 3.12 + ffmpeg, cổng ${PORT:-8080}
├── docker-compose.yml         # Chạy nhanh: http://localhost:8000
├── start_web.sh               # Chạy trực tiếp bằng venv
├── HUONG_DAN_DEPLOY_WEB.md    # Hướng dẫn deploy chi tiết
├── PROMPT_GOOGLE_AI_STUDIO.txt# Prompt tạo bản Gemini trên AI Studio
├── LICENSE                    # Giấy phép MIT
├── THIRD_PARTY_NOTICES.md     # Giấy phép thư viện bên thứ ba
├── SECURITY.md                # Báo cáo lỗ hổng bảo mật
└── CONTRIBUTING.md            # Hướng dẫn đóng góp
```

## Cấu hình & tài nguyên

| Biến / tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `PORT` | `8080` | Cổng server bên trong container |
| Cổng Docker Compose | `8000:8080` | Truy cập từ máy host qua cổng 8000 |
| `MAX_UPLOAD_MB` | `500` | Dung lượng tối đa mỗi file upload (MB), `0` = không giới hạn |
| `PRELOAD_WHISPER_MODEL` (build arg) | trống | Đóng sẵn model Whisper vào Docker image, ví dụ `small` |
| Thời gian giữ kết quả | 6 giờ | Job đã xong/lỗi quá 6 giờ sẽ bị xoá ở lần chuyển đổi kế tiếp |
| Model Whisper mặc định | `small` (web) / `large-v3-turbo` (desktop) | Đổi được trên giao diện |

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `ffmpeg not found` | Cài ffmpeg (`brew install ffmpeg` / `sudo apt install ffmpeg`) hoặc chạy bằng Docker |
| Link TikTok/Facebook lỗi tải | Cập nhật `yt-dlp`: `pip install -U yt-dlp` rồi rebuild image; video riêng tư/cần đăng nhập sẽ không tải được |
| Hết RAM / container bị kill | Chọn model `small`/`base` hoặc tăng RAM lên 4 GB+ |
| Cloud Run timeout | Tăng `--timeout` (tối đa 3600s) hoặc chia nhỏ số link mỗi lần |
| Cloud Run báo "Không tìm thấy tệp cần tải" khi bấm tải | Deploy với `--max-instances 1` để mọi request vào cùng 1 máy chủ (xem HUONG_DAN_DEPLOY_WEB.md) |
| Link YouTube lỗi "Sign in to confirm you're not a bot" trên Cloud Run | YouTube chặn IP máy chủ đám mây; dùng bản desktop hoặc tải file về rồi upload |
| Upload báo vượt giới hạn MB | Tăng biến môi trường `MAX_UPLOAD_MB` |
| Bóc băng sai chính tả | Chọn đúng ngôn ngữ thay vì `auto`, dùng model lớn hơn |
| Lần đầu chạy rất lâu | Đang tải model Whisper — chỉ xảy ra một lần |
| `No module named 'faster_whisper'` / `mlx_whisper` (bản macOS/Windows) | Chưa cài thư viện bóc băng. Chạy `cai_dat_macOS.command` (Mac) hoặc `CaiDat_Windows.bat` (Windows) **trong đúng thư mục chứa app** rồi mở lại app |

## Sử dụng hợp pháp & bản quyền nội dung

Media2MD Studio là **công cụ xử lý văn bản**. Người dùng tự chịu trách nhiệm về nội dung mình đưa vào và cách sử dụng kết quả:

- Chỉ chuyển đổi nội dung **do bạn sở hữu**, **được chủ sở hữu cho phép**, hoặc thuộc phạm vi sử dụng hợp lý theo luật áp dụng (học tập, nghiên cứu, trích dẫn, hỗ trợ tiếp cận…).
- Tuân thủ **Điều khoản dịch vụ** của YouTube, TikTok, Facebook và các nền tảng khác. Một số nền tảng không cho phép tải nội dung khi chưa được phép.
- **Không** dùng công cụ để sao chép, đăng lại hoặc thương mại hoá nội dung của người khác khi chưa có quyền; **không** dùng để vượt qua DRM, paywall hay nội dung riêng tư.
- Bản chép lời tạo bởi AI có thể sai sót — hãy kiểm tra lại trước khi dùng cho mục đích quan trọng.

Dự án **không lưu trữ, phân phối hay cung cấp** bất kỳ nội dung có bản quyền nào; mọi xử lý diễn ra trên máy chủ do chính người dùng vận hành. Dự án không liên kết, không được tài trợ hay xác nhận bởi YouTube/Google, TikTok/ByteDance, Meta hay OpenAI. Các tên thương hiệu thuộc về chủ sở hữu tương ứng.

## Quyền riêng tư

- Mọi file tải lên và kết quả chỉ nằm trong thư mục tạm của máy chủ bạn tự host, tự xoá sau khoảng 6 giờ.
- Bóc băng bằng Whisper chạy **ngay trên máy chủ**, không gửi âm thanh cho dịch vụ bên ngoài.
- Khi xử lý link, máy chủ sẽ kết nối tới nền tảng gốc (YouTube, TikTok, Facebook…) để lấy phụ đề/audio, và tới Hugging Face để tải model Whisper ở lần đầu.
- Không có tracking, analytics hay cookie quảng cáo.
- Nếu bạn host công khai cho người khác dùng, bạn là bên chịu trách nhiệm về dữ liệu của họ — hãy có chính sách quyền riêng tư phù hợp.

## Đóng góp

Mọi góp ý, báo lỗi và pull request đều được hoan nghênh — xem [CONTRIBUTING.md](CONTRIBUTING.md). Lỗ hổng bảo mật vui lòng báo riêng theo [SECURITY.md](SECURITY.md).

## Giấy phép

Mã nguồn phát hành theo giấy phép **[MIT](LICENSE)**. Các thư viện bên thứ ba (ffmpeg, yt-dlp, faster-whisper, …) giữ giấy phép riêng — xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Giấy phép MIT áp dụng cho **mã nguồn**, không cấp cho bạn bất kỳ quyền nào đối với nội dung (video, âm thanh, tài liệu) mà bạn xử lý bằng công cụ.
