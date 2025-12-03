FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY . /app

RUN pip install --no-cache-dir --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple --default-timeout=100 \
    && pip install --no-cache-dir fastapi uvicorn[standard] opencv-python-headless python-multipart mysql-connector-python -i https://pypi.tuna.tsinghua.edu.cn/simple --default-timeout=100

EXPOSE 8000

CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
