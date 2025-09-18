import os
import json
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
import faiss
import torch

device = "cuda" if torch.cuda.is_available() else "cpu"

# === CONFIG ===
PARQUET_DIR = "data"
OUT_DIR = "data/index"
MODEL_NAME = "distiluse-base-multilingual-cased-v2"

# ---------------------------
# Global singletons (load once)
# ---------------------------

print("Loading base products...")
BASE_PRODUCTS = pd.read_parquet(os.path.join(PARQUET_DIR, "base_products.parquet"))

print("Loading FAISS index and metadata...")
INDEX = faiss.read_index(os.path.join(OUT_DIR, "products.index"))
# EMBEDDINGS = np.load(os.path.join(OUT_DIR, "products_embeddings.npy"))
with open(os.path.join(OUT_DIR, "products_ids.json"), "r", encoding="utf-8") as f:
    IDS = json.load(f)

print("Loading embedding model...")
MODEL = SentenceTransformer(MODEL_NAME, device=device)

print("✅ Ready for search")


# ---------------------------
# Search function
# ---------------------------


def product_search_tool(product_name: str, top_k: int = 10):
    with open("src/product_search.txt", "a", encoding="utf-8") as log_file:
        json.dump(
            {"product_name": product_name, "top_k": top_k},
            log_file,
            ensure_ascii=False,
        )
        log_file.write("\n")

    q_emb = MODEL.encode([product_name], convert_to_numpy=True)
    faiss.normalize_L2(q_emb)

    D, I = INDEX.search(q_emb, top_k)

    results = []
    for idx, score in zip(I[0], D[0]):
        product_id = IDS[idx]
        product_row = BASE_PRODUCTS.loc[
            BASE_PRODUCTS["random_key"] == product_id
        ].to_dict(orient="records")[0]

        def clean_value(v):
            if isinstance(v, np.generic):
                return v.item()
            elif isinstance(v, np.ndarray):
                return v.tolist()
            return v

        product_row_clean = {k: clean_value(v) for k, v in product_row.items()}

        results.append(product_row_clean)

    return results
