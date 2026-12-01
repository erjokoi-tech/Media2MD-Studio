# Media2MD Studio

<p align="center">
  <strong>Chuyển đổi Video, Audio, Tài liệu (kể cả PDF Scan, Ảnh nhúng &amp; Công thức Toán/Hoá) và Link / Kênh Online sang Markdown (<code>.md</code>) &amp; Plain Text (<code>.txt</code>) — Hỗ trợ 64 ngôn ngữ &amp; Tự động dịch sang Tiếng Việt</strong>
</p>

<p align="center">
  <a href="https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest"><img src="https://img.shields.io/github/v/release/erjokoi-tech/Media2MD-Studio?label=Release&color=0ea5e9" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-eab308" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Nền%20tảng-macOS%20(M%20%26%20Intel)%20%7C%20Windows%20%7C%20Cloud%20Run-22c55e" alt="Platforms">
  <img src="https://img.shields.io/badge/Ngôn%20ngữ-64%20ngôn%20ngữ%20%2B%20Dịch%20Việt-3b82f6" alt="64 Languages">
  <img src="https://img.shields.io/badge/OCR-PDF%20Scan%20%26%20Công%20thức-f59e0b" alt="PDF OCR">
</p>

---

## 1. Giới thiệu tổng quan

**Media2MD Studio (`v1.5.0`)** là bộ công cụ chuyển đổi dữ liệu đa phương tiện sang văn bản chuẩn **Markdown (`.md` kèm YAML Frontmatter)** và **Plain Text (`.txt`)**, phục vụ xây dựng kho tri thức AI (RAG, NotebookLM, Claude Projects, GPTs), lưu trữ hợp đồng, sách/giáo trình và bóc băng video.

Dự án phát hành đồng bộ **4 phiên bản** trong cùng một kho mã nguồn:
1. **macOS Apple Silicon (`arm64` + `mlx-whisper` + `Apple Vision OCR`)**: Tối ưu riêng cho chip M1/M2/M3/M4.
2. **macOS Intel (`x86_64` + `faster-whisper` + `Apple Vision OCR`)**: Biên dịch riêng cho MacBook dùng chip Intel.
3. **Windows Desktop (`Tkinter` + `faster-whisper` + `PyMuPDF` / `Tesseract` / `WinOCR`)**: Chạy mượt trên Windows 10/11 (CUDA GPU hoặc CPU `int8`).
4. **Web Server (`FastAPI` + `Streaming NDJSON` + `Docker`)**: Chuẩn bảo mật & tự ngủ về 0 đồng khi rảnh trên **Google Cloud Run** hoặc VPS riêng.

---

## 2. Tải bộ cài đặt sẵn (`v1.5.0`)

Truy cập mục **[GitHub Releases (Phiên bản mới nhất)](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest)** ở cột bên phải để tải gói cài đặt phù hợp:

| Nền tảng | Gói tải về tại Releases | Thành phần đóng gói |
| :--- | :--- | :--- |
| **macOS Apple Silicon (M1–M4)** | [`Media2MD-Studio-v1.5-macOS-AppleSilicon.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | `Media2MD Studio.app` (`arm64`), `cai_dat_macOS.command` (`mlx-whisper`), Apple Vision OCR |
| **macOS Intel (`x86_64`)** | [`Media2MD-Studio-v1.5-macOS-Intel.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | `Media2MD Studio.app` (`x86_64`), `cai_dat_macOS_Intel.command` (`faster-whisper`), `imageio-ffmpeg` |
| **Windows 10 / 11** | [`Media2MD-Studio-v1.5-Windows.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | `CaiDat_Windows.bat`, `Chay_Media2MD_Studio.bat`, giao diện Desktop & OCR Tiếng Việt |
| **Web Server / Docker** | [`Media2MD-Studio-v1.5-WebServer.zip`](https://github.com/erjokoi-tech/Media2MD-Studio/releases/latest) | FastAPI, giao diện Web Dark Mode (64 ngôn ngữ), `Dockerfile` & `docker-compose.yml` |

---

## 3. Tính năng nổi bật (`v1.5.0`)

### Tài liệu văn phòng, PDF Scan, Hình ảnh nhúng & Công thức Toán/Hoá
- **Hybrid PDF + Embedded Image OCR:** Trang chữ điện tử trích xuất tức thì; trang scan chạy OCR 300 DPI; trang hỗn hợp (vừa có chữ vừa có ảnh biểu đồ/bảng chụp) tự động tách riêng từng hình ảnh nhúng để OCR bổ sung không bỏ sót chữ.
- **Khôi phục Công thức Toán/Hoá học:** Tự động giữ chỉ số trên/dưới (`E = mc^{2}`, `H_{2}O`) và phát hiện font toán học bị lỗi (`PUA` / `cid`) để OCR lại rõ nét.
- **Tối ưu sách dày (400–1,000+ trang):** Chia lô 10 trang kết hợp giải phóng bộ nhớ `autoreleasepool` và ẩn cảnh báo rác từ MuPDF.
- **Đa định dạng:** `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.heic`, `.docx`, `.xlsx`, `.pptx`, `.rtf`, `.doc`, `.html`, `.csv`, `.srt`, `.vtt`, `.json`, `.txt`.

### 64 Ngôn ngữ phổ biến + Tự động nhận diện & Dịch sang Tiếng Việt
- Hỗ trợ chế độ **`Tự động nhận diện (auto)`** cùng **64 ngôn ngữ phổ biến chuẩn ISO** (Việt, Anh, Trung, Nhật, Hàn, Pháp, Đức, Tây Ban Nha, Nga, Thái, Indonesia, Ả Rập, Hindi...).
- Tuỳ chọn **Tự động dịch sang Tiếng Việt (`--translate-vi`)**: tự bỏ qua nếu văn bản gốc đã là Tiếng Việt; nếu là ngoại ngữ sẽ tự dịch mượt sang Tiếng Việt mà không cần API key, vẫn giữ nguyên khối code và cấu trúc Markdown.

### Video, Audio & Quét cả kênh Online
- Hỗ trợ **YouTube, Shorts, Playlist, TikTok, Facebook Reels, Instagram** — ưu tiên phụ đề YouTube trong 1–2 giây trước khi bóc băng bằng Whisper, kèm mốc thời gian chi tiết và tính năng **Quét cả kênh**.

---

## 4. Hướng dẫn nhanh theo nền tảng

- **macOS Apple Silicon:** Giải nén -> chạy `cai_dat_macOS.command` (1 lần đầu) -> mở `Media2MD Studio.app`.
- **macOS Intel:** Giải nén -> chạy `cai_dat_macOS_Intel.command` (1 lần đầu) -> mở `Media2MD Studio.app`.
- **Windows 10 / 11:** Cài Python 3.10+ (tích *Add Python to PATH*) -> giải nén -> chạy `CaiDat_Windows.bat` -> mở `Chay_Media2MD_Studio.bat`.
- **Google Cloud Run / Docker VPS:** Xem chi tiết tại [HUONG_DAN_DEPLOY_WEB.md](HUONG_DAN_DEPLOY_WEB.md).
