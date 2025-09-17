FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UVICORN_WORKERS=2

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    python3-dev \
    libopenblas-dev \
    curl \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# -------- Download parquet data --------
RUN mkdir -p /app/data && \
    curl -L "https://drive.google.com/uc?export=download&id=1W4mSI33IbeKkWztK3XmE05F7m4tNYDYu" \
    -o /app/data/products_data.zip && \
    unzip /app/data/products_data.zip -d /app/data && \
    rm /app/data/products_data.zip
# ---------------------------------------------------------------

COPY requirements.txt .

RUN pip install --upgrade pip && pip install -r requirements.txt

COPY src/ ./src

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
