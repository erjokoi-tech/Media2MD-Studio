# Chính sách bảo mật / Security Policy

## Phiên bản được hỗ trợ

Chỉ nhánh `main` mới nhất được cập nhật bản vá bảo mật.

## Báo cáo lỗ hổng

Vui lòng **không** tạo Issue công khai cho lỗ hổng bảo mật. Hãy báo riêng qua tính năng
**Security → Report a vulnerability** (GitHub Private Vulnerability Reporting) của repo này.

Nội dung nên có: mô tả lỗ hổng, các bước tái hiện, mức ảnh hưởng và đề xuất khắc phục (nếu có).
Chúng tôi sẽ phản hồi trong vòng 7 ngày.

## Khuyến nghị khi tự host

- Server **không có xác thực** sẵn. Nếu mở ra Internet, hãy đặt sau lớp xác thực (Cloud Run IAM, Cloudflare Access, Nginx Basic Auth…).
- Giới hạn kích thước upload và số request ở reverse proxy để tránh bị lạm dụng tài nguyên.
- Thường xuyên cập nhật thư viện, đặc biệt `yt-dlp`: `pip install -U -r requirements_web.txt`.
- Không commit file `.env`, khoá API hay cookie đăng nhập lên repo.
