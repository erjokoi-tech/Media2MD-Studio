# Media2MD Studio — Bản Server & Firebase Studio / Google Cloud Run

Gói này đã được cấu hình sẵn **`.idx/dev.nix`**, **`Dockerfile` (cổng `${PORT:-8080}`)** và **`.gcloudignore`** để chạy ngay trên **Firebase Studio**, **Google Cloud Run**, **VPS Docker** hoặc **Render / Railway**.

## Cách 1: Đưa vào Firebase Studio -> Deploy lên Google Cloud Run (Khuyên dùng)
1. Fork hoặc dùng trực tiếp repo `https://github.com/erjokoi-tech/Media2MD-Studio`.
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
  --max-instances 1 \
  --allow-unauthenticated
```

**Ghi chú cấu hình Cloud Run:**
- Bản web dùng kiểu **stream** (`/api/convert-stream`): kết nối giữ mở suốt lúc xử lý nên Cloud Run cấp đủ CPU, không cần bật `--no-cpu-throttling`.
- `--max-instances 1`: file kết quả nằm trên ổ tạm của 1 máy chủ. Nếu Cloud Run mở thêm máy thứ 2, bấm tải có thể báo "Không tìm thấy tệp cần tải". Tham số này cũng giới hạn chi phí khi bị người lạ dùng.
- Nên đặt **Budget alert** trong Google Cloud Billing để được báo khi chi phí vượt mức.
- Giới hạn dung lượng mỗi file upload: biến môi trường `MAX_UPLOAD_MB` (mặc định 500), ví dụ thêm `--set-env-vars MAX_UPLOAD_MB=200`.

## Cách 3: Chạy bằng Docker trên VPS riêng
```bash
git clone https://github.com/erjokoi-tech/Media2MD-Studio.git
cd Media2MD-Studio
docker compose up -d --build
```
Mở trình duyệt tại `http://<IP-SERVER>:8000`.

## Cách 4: Tạo bản siêu nhẹ trên Google AI Studio (Build mode)
Nếu anh chỉ cần upload Video/Audio/PDF để Gemini API bóc băng và xuất `.md`/`.txt` mà không cần chạy Docker `yt-dlp`: mở file **`PROMPT_GOOGLE_AI_STUDIO.txt`** đi kèm trong gói này, chép toàn bộ nội dung dán vào **Google AI Studio -> Build** rồi bấm **Publish**.


> ⚠️ Lưu ý: tuỳ chọn `--allow-unauthenticated` cho phép bất kỳ ai có link sử dụng server (và tốn chi phí Cloud Run của bạn). Chỉ dùng cho nội dung bạn có quyền xử lý — xem mục *Sử dụng hợp pháp* trong [README.md](README.md).
