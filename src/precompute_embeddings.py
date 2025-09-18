import os
import json
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
import faiss
from tqdm import tqdm
import torch

device = "cuda" if torch.cuda.is_available() else "cpu"

# === CONFIG ===
PARQUET_DIR = "data"
OUT_DIR = "data/index"
MODEL_NAME = "distiluse-base-multilingual-cased-v2"
BATCH_SIZE = 256
BASE_PRODUCTS = pd.read_parquet(os.path.join(PARQUET_DIR, "base_products.parquet"))
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------
# Helpers
# ---------------------------


def build_text(row, brands_map=None, categories_map=None, cities_map=None):
    """Build rich text for embedding"""
    parts = []
    if row.get("persian_name"):
        parts.append(str(row["persian_name"]))
    if row.get("english_name"):
        parts.append(str(row["english_name"]))
    if brands_map and row.get("brand_id") in brands_map:
        parts.append("برند " + str(brands_map[row["brand_id"]]))
    if categories_map and row.get("category_id") in categories_map:
        parts.append("دسته‌بندی " + str(categories_map[row["category_id"]]))
    if cities_map and row.get("city_id") in cities_map:
        parts.append("شهر " + str(cities_map[row["city_id"]]))
    return "، ".join(parts)


def load_lookup_map(df, id_col="id", name_col="title"):
    if df is None:
        return {}
    return {r[id_col]: r[name_col] for _, r in df.iterrows()}


# ---------------------------
# Precompute embeddings & FAISS index
# ---------------------------


def precompute_embeddings():
    # Load tables
    base_products = pd.read_parquet(os.path.join(PARQUET_DIR, "base_products.parquet"))
    brands = pd.read_parquet(os.path.join(PARQUET_DIR, "brands.parquet"))
    categories = pd.read_parquet(os.path.join(PARQUET_DIR, "categories.parquet"))
    cities = pd.read_parquet(os.path.join(PARQUET_DIR, "cities.parquet"))

    # Lookup maps
    brand_map = load_lookup_map(brands, id_col="id", name_col="title")
    category_map = load_lookup_map(categories, id_col="id", name_col="title")
    city_map = load_lookup_map(cities, id_col="id", name_col="name")

    # Build product texts
    texts = []
    ids = []
    for _, row in base_products.iterrows():
        text = build_text(row, brand_map, category_map, city_map)
        texts.append(text)
        ids.append(row["random_key"])  # unique identifier

    print(f"Loaded {len(texts)} product texts. Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME, device=device)

    # Encode embeddings in batches
    embeddings = model.encode(
        texts, batch_size=BATCH_SIZE, show_progress_bar=True, convert_to_numpy=True
    )

    # Normalize for cosine similarity
    faiss.normalize_L2(embeddings)
    dim = embeddings.shape[1]
    print("Embedding shape:", embeddings.shape, "dim:", dim)

    # Build FAISS index
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)  # type: ignore

    # Save everything
    faiss.write_index(index, os.path.join(OUT_DIR, "products.index"))
    np.save(os.path.join(OUT_DIR, "products_embeddings.npy"), embeddings)
    with open(os.path.join(OUT_DIR, "products_ids.json"), "w", encoding="utf-8") as f:
        json.dump(ids, f, ensure_ascii=False)

    print("Saved FAISS index, embeddings, and IDs.")
