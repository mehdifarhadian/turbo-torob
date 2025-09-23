FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UVICORN_WORKERS=2

WORKDIR /app

# RUN pip install --no-cache-dir --upgrade pip gdown

# -------- Download parquet data --------
# RUN mkdir -p /app/data && \
#     gdown "https://drive.google.com/uc?id=1W4mSI33IbeKkWztK3XmE05F7m4tNYDYu" -O /app/data/products_data.tar.gz && \
#     tar -xzf /app/data/products_data.tar.gz -C /app/data && \
#     rm /app/data/products_data.tar.gz
# ---------------------------------------------------------------

# -------- Download index data --------
# RUN mkdir -p /app/data/index && \
#     gdown "https://drive.google.com/uc?id=1XSQl6tmVPz8S_EhAGtOo6Lloxn3XKgGu" -O /app/data/index/products.index

# RUN mkdir -p /app/data/index && \
#     gdown "https://drive.google.com/uc?id=16Jj0nszNmICZB2wTZ_1ZemISgy56fTUQ" -O /app/data/index/products_ids.json

# RUN mkdir -p /app/data/index && \
#     gdown "https://drive.google.com/uc?id=1U6dPc_H6xgePfFcFNxbpmm3Lct1l2IL-" -O /app/data/index/products_embeddings.npy

# ---------------------------------------------------------------

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip -r requirements.txt

COPY src/ ./src

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
