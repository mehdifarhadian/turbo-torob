import os
import json
import pandas as pd
import psycopg2
import datetime
from psycopg2.extras import execute_values
from openai import OpenAI, embeddings
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()

# === CONFIG ===
PARQUET_DIR = "data"
OUT_DIR = "data/backup"
MODEL_NAME = "text-embedding-3-small"
BATCH_SIZE = 512
TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")
DATABASE_URL = os.getenv("DATABASE_URL")

client = OpenAI(
    api_key=TOROB_API_KEY,
    base_url=TOROB_API_URL,
)

# Connect to Postgres
conn = psycopg2.connect(DATABASE_URL)
conn.autocommit = True
cur = conn.cursor()

# Load parquet
base_products = pd.read_parquet(os.path.join(PARQUET_DIR, "base_products.parquet"))
categories = pd.read_parquet(os.path.join(PARQUET_DIR, "categories.parquet"))
brands = pd.read_parquet(os.path.join(PARQUET_DIR, "brands.parquet"))

categories = categories.set_index("id")[
    [
        "title",
        "parent_id",
    ]
].to_dict(orient="index")
brands = brands.set_index("id")["title"].to_dict()


os.makedirs(OUT_DIR, exist_ok=True)


def build_text(row, brands_map=None, categories_map=None):
    parts = []
    if row.get("persian_name"):
        parts.append(str(row["persian_name"]))
    if row.get("english_name"):
        parts.append(str(row["english_name"]))
    if brands_map and row.get("brand_id") in brands_map and row.get("brand_id") != -1:
        parts.append(str(brands_map[row["brand_id"]]))
    if (
        categories_map
        and row.get("category_id") in categories_map
        and row.get("category_id") != -1
    ):
        parts.append(str(categories_map[row["category_id"]]["title"]))

    return ", ".join(parts)


def embed_batch(texts):
    resp = client.embeddings.create(model=MODEL_NAME, input=texts)
    return [d.embedding for d in resp.data]


def precompute_embeddings():
    texts = []
    ids = []

    for _, row in base_products.iterrows():
        texts.append(build_text(row, brands_map=brands, categories_map=categories))
        ids.append(row["random_key"])

    backup_rows = []
    counter = 1
    for i in tqdm(range(0, len(texts), BATCH_SIZE)):
        batch_texts = texts[i : i + BATCH_SIZE]
        batch_ids = ids[i : i + BATCH_SIZE]
        embeddings = embed_batch(batch_texts)

        print(
            f"Batch {counter}: Processed {len(batch_texts)} items.",
            datetime.datetime.now(),
        )

        for pid, emb in zip(batch_ids, embeddings):
            backup_rows.append({"id": pid, "embedding": emb})

        if len(backup_rows) > 10000:
            df = pd.DataFrame(backup_rows)
            df.to_parquet(
                f"{OUT_DIR}/products_embeddings_{counter}.parquet", engine="pyarrow"
            )
            print(f"Batch {counter}: Backed up.", datetime.datetime.now())
            backup_rows.clear()
        counter += 1

    if backup_rows:
        df = pd.DataFrame(backup_rows)
        df.to_parquet(
            f"{OUT_DIR}/products_embeddings_{counter}.parquet", engine="pyarrow"
        )
        print(f"Batch {counter}: Backed up.", datetime.datetime.now())
        backup_rows.clear()
