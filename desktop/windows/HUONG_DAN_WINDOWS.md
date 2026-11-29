# Media2MD Studio — Bản chạy trên Windows 10 / 11

## Yêu cầu
- Máy Windows 10 hoặc 11 đã cài **Python 3.10+** (khi cài nhớ tích **"Add Python to PATH"**).
- Không cần tự cài FFmpeg thủ công (gói `imageio-ffmpeg` đã đi kèm sẵn).

## Cách cài đặt & sử dụng
1. Giải nén file **`Media2MD-Studio-Windows.zip`**.
2. Nhấp đúp **`CaiDat_Windows.bat`** (chỉ cần chạy 1 lần đầu để cài `faster-whisper`, `yt-dlp`, `youtube-transcript-api`, `pypdf`, `pymupdf`, `imageio-ffmpeg`, `pillow` và bộ nhận diện OCR tiếng Việt).
3. Từ lần sau, nhấp đúp **`Chay_Media2MD_Studio.bat`** để mở cửa sổ **Media2MD Studio** ngay lập tức.

## Tính năng
- Chuyển Video, Audio (bóc băng offline bằng `faster-whisper`, tự nhận GPU NVIDIA CUDA nếu máy có, hoặc chạy CPU `int8`), Tài liệu (`PDF` thường & **`PDF Scan (OCR Tiếng Việt)`**, ảnh chụp `.png`/`.jpg`, `DOCX`, `XLSX`, `PPTX`, `HTML`, `CSV`, `SRT`...) sang `.md` và `.txt`.
- Dán link **YouTube, Shorts, Playlist, TikTok, Facebook Reels, Instagram** (`Ctrl+V` hoặc bấm **Dán**).
- **Quét cả kênh** lấy toàn bộ link video và lưu danh sách link (`.txt`) hoặc chuyển đổi hàng loạt.
