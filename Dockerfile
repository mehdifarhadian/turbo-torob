FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UVICORN_WORKERS=2

WORKDIR /app

# Install system deps + gdown in one layer
RUN apt-get update && apt-get install -y \
    build-essential \
    python3-dev \
    libopenblas-dev \
    curl \
    wget \
    unzip \
    && pip install --no-cache-dir --upgrade pip gdown \
    && rm -rf /var/lib/apt/lists/*

# -------- Download parquet data --------
RUN mkdir -p /app/data && \
    gdown "https://drive.google.com/uc?id=1W4mSI33IbeKkWztK3XmE05F7m4tNYDYu" -O /app/data/products_data.tar.gz && \
    tar -xzf /app/data/products_data.tar.gz -C /app/data && \
    rm /app/data/products_data.tar.gz
# ---------------------------------------------------------------

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
