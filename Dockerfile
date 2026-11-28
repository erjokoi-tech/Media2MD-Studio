FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements_web.txt .
RUN pip install --no-cache-dir -r requirements_web.txt

# Tuỳ chọn: đóng sẵn model Whisper vào image để khỏi tải lại mỗi lần server khởi động
# Ví dụ: docker build --build-arg PRELOAD_WHISPER_MODEL=small -t media2md .
ARG PRELOAD_WHISPER_MODEL=""
RUN if [ -n "$PRELOAD_WHISPER_MODEL" ]; then \
      python -c "from faster_whisper import WhisperModel; WhisperModel('$PRELOAD_WHISPER_MODEL', device='cpu', compute_type='int8')"; \
    fi

COPY converter_core.py web_app.py ./
COPY static ./static

ENV PORT=8080 \
    MAX_UPLOAD_MB=500
EXPOSE 8080
CMD ["sh", "-c", "uvicorn web_app:app --host 0.0.0.0 --port ${PORT:-8080}"]
