# Media2MD Studio — Bản Server & Firebase Studio / Google Cloud Run

Gói này đã được cấu hình sẵn **`.idx/dev.nix`**, **`Dockerfile` (cổng `${PORT:-8080}`, kèm `ffmpeg` + `tesseract-ocr` Tiếng Việt `vie+eng`)** và **`.gcloudignore`** để chạy ngay trên **Firebase Studio**, **Google Cloud Run**, **VPS Docker** hoặc **Render / Railway**. Hỗ trợ đầy đủ cả **PDF thường, PDF Scan (OCR tiếng Việt) và Ảnh chụp tài liệu**.

## Cách 1: Đưa vào Firebase Studio -> Deploy lên Google Cloud Run (Khuyên dùng)
1. Đẩy thư mục `Media2MD-Studio-WebServer` lên 1 kho GitHub (public hoặc private).
2. Mở **Firebase Studio** (`studio.firebase.google.com`) -> chọn **Import a repo** -> dán link GitHub vừa tạo.
3. Firebase Studio tự đọc file `.idx/dev.nix`, tự cài Python 3.12 + `ffmpeg` + thư viện và mở sẵn **Web Preview** để anh test trực tiếp.
4. Khi muốn xuất bản online có link HTTPS riêng:
   - Mở biểu tượng **Firebase Studio** ở thanh bên trái -> chọn **Deploy to Cloud Run**.
   - Chọn dự án Google Cloud đã bật Billing -> chọn RAM **4 GiB** (nếu bóc băng video không phụ đề bằng Whisper) -> bấm **Deploy**.

## Cách 2: Deploy 1 lệnh lên Google Cloud Run (từ Terminal / Cloud Shell)
```bash
gcloud run deploy media2md-studio \
  --source . \
  --region asia-southeast1 \
  --memory 4Gi \
  --cpu 2 \
  --timeout 600 \
  --allow-unauthenticated
```

## Cách 3: Chạy bằng Docker trên VPS riêng
```bash
unzip Media2MD-Studio-WebServer.zip
cd Media2MD-Studio-WebServer
docker compose up -d --build
```
Mở trình duyệt tại `http://<IP-SERVER>:8000`.

## Cách 4: Tạo bản siêu nhẹ trên Google AI Studio (Build mode)
Nếu anh chỉ cần upload Video/Audio/PDF để Gemini API bóc băng và xuất `.md`/`.txt` mà không cần chạy Docker `yt-dlp`: mở file **`PROMPT_GOOGLE_AI_STUDIO.txt`** đi kèm trong gói này, chép toàn bộ nội dung dán vào **Google AI Studio -> Build** rồi bấm **Publish**.
