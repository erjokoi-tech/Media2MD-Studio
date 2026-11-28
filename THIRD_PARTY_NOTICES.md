# Third-Party Notices / Giấy phép bên thứ ba

Media2MD Studio (MIT) sử dụng các phần mềm mã nguồn mở dưới đây. Chúng **không** được đóng gói sẵn trong repo này mà được cài khi build/cài đặt (`pip install`, `apt-get`). Mỗi thành phần giữ nguyên giấy phép của tác giả gốc.

| Thành phần | Mục đích | Giấy phép | Nguồn |
|---|---|---|---|
| FastAPI | Web framework | MIT | https://github.com/fastapi/fastapi |
| Uvicorn | ASGI server | BSD-3-Clause | https://github.com/encode/uvicorn |
| python-multipart | Xử lý upload file | Apache-2.0 | https://github.com/Kludex/python-multipart |
| faster-whisper | Nhận dạng giọng nói | MIT | https://github.com/SYSTRAN/faster-whisper |
| OpenAI Whisper models | Trọng số model nhận dạng giọng nói | MIT | https://github.com/openai/whisper |
| mlx-whisper (tuỳ chọn, macOS) | Nhận dạng giọng nói trên Apple Silicon | MIT | https://github.com/ml-explore/mlx-examples |
| yt-dlp | Lấy metadata/audio từ link online | Unlicense | https://github.com/yt-dlp/yt-dlp |
| youtube-transcript-api | Lấy phụ đề YouTube | MIT | https://github.com/jdepoix/youtube-transcript-api |
| pypdf | Đọc PDF | BSD-3-Clause | https://github.com/py-pdf/pypdf |
| imageio-ffmpeg | Cung cấp binary ffmpeg | BSD-2-Clause (wrapper); binary ffmpeg theo LGPL/GPL | https://github.com/imageio/imageio-ffmpeg |
| FFmpeg | Tách và chuyển đổi âm thanh | LGPL-2.1+ / GPL-2.0+ (tuỳ bản build) | https://ffmpeg.org/legal.html |
| Python 3.12 (Docker image) | Môi trường chạy | PSF License | https://www.python.org/ |

## Lưu ý khi phân phối lại

- Nếu bạn **phân phối Docker image đã build** (ví dụ đẩy lên Docker Hub), image sẽ chứa FFmpeg từ Debian. Hãy tuân thủ điều kiện LGPL/GPL của FFmpeg (giữ thông báo giấy phép, cung cấp hoặc dẫn nguồn mã nguồn tương ứng).
- Tên và logo YouTube, TikTok, Facebook, Google, OpenAI là thương hiệu của chủ sở hữu tương ứng. Dự án này không liên kết hay được họ xác nhận.
- Việc tải nội dung từ các nền tảng phải tuân theo điều khoản dịch vụ của nền tảng đó và luật bản quyền áp dụng.
