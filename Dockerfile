FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CLIPSBOT_DATA_DIR=/data \
    CLIPSBOT_HEADLESS=1 \
    CLIPSBOT_FORCE_CPU=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fontconfig \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app

# Registrar las fuentes TTF comerciales en fontconfig para libass/FFmpeg
RUN mkdir -p /usr/local/share/fonts/clipsbot /data \
    && if [ -d /app/fonts ]; then cp -f /app/fonts/*.ttf /usr/local/share/fonts/clipsbot/ 2>/dev/null || true; fi \
    && fc-cache -f

EXPOSE 8765

CMD ["python", "app_gui.py", "--headless", "--host", "0.0.0.0", "--port", "8765"]
