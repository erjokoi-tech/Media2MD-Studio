# Media2MD Studio — Bản chạy trên MacBook (macOS Apple Silicon)

## Cài đặt lần đầu trên máy Mac mới
1. Giải nén thư mục `Media2MD-Studio-macOS`.
2. Nhấp đúp **`cai_dat_macOS.command`** (tự tạo môi trường ảo `.venv` và cài `mlx-whisper`, `yt-dlp`, `youtube-transcript-api`, `pypdf`, `pymupdf`).
   - Nếu máy chưa có `ffmpeg`, mở Terminal chạy: `brew install ffmpeg`.
3. Từ lần sau, chỉ cần nhấp đúp **`Media2MD Studio.app`** (hoặc kéo vào `/Applications`).

## Tính năng chính
- Chuyển đổi **Video** (`.mp4`, `.mov`, `.mkv`...), **Audio** (`.mp3`, `.m4a`, `.wav`...) và **Tài liệu** (`.pdf` thường & **`.pdf` scan bằng Apple Vision OCR Tiếng Việt**, ảnh chụp tài liệu `.png`/`.jpg`/`.heic`, `.docx`, `.xlsx`, `.pptx`, `.html`, `.csv`, `.srt`...) sang `.md` và `.txt`.
- Dán link **YouTube, Shorts, Playlist, TikTok, Facebook Reels, Instagram** (hỗ trợ phím tắt `Cmd+V` và nút **Dán**).
- **Quét cả kênh**: lấy hàng loạt link video từ 1 kênh YouTube / TikTok / Reels, chọn giới hạn và lưu danh sách link (`.txt`) hoặc chuyển đổi hàng loạt.
