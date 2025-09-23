import os
import json
import numpy as np
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from openai import OpenAI
import logfire
from src.logger import log_handler

load_dotenv()

# === CONFIG ===
PARQUET_DIR = "data"
OUT_DIR = "data/index"
MODEL_NAME = "text-embedding-3-small"
LOGS_DIR = "data/logs"

TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")
client = OpenAI(
    api_key=TOROB_API_KEY,
    base_url=TOROB_API_URL,
)

DATABASE_URL = os.getenv("DATABASE_URL")

# Connect to Postgres with error handling
try:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    cur = conn.cursor()
except Exception as e:
    try:
        logfire.error(f"Database connection error: {e}")
    except Exception:
        print(f"Database connection error: {e}")
    raise

BASE_PRODUCTS = pd.read_parquet(os.path.join(PARQUET_DIR, "base_products.parquet"))
MEMBERS = pd.read_parquet(os.path.join(PARQUET_DIR, "members.parquet"))
SHOPS = pd.read_parquet(os.path.join(PARQUET_DIR, "shops.parquet"))


# ---------------------------
# Retrive functions
# ---------------------------
def product_search(product_name: str, top_k: int = 10) -> list[dict]:
    # Log query
    log_handler("product_search.json", {"product_name": product_name, "top_k": top_k})

    try:
        response = client.embeddings.create(model=MODEL_NAME, input=product_name)
        q_emb = response.data[0].embedding  # List[float]
    except Exception as e:
        try:
            logfire.error(f"Embedding API error: {e}")
        except Exception:
            print(f"Embedding API error: {e}")
        return []

    # Convert embedding to string for SQL
    q_emb_str = "[" + ",".join([str(x) for x in q_emb]) + "]"

    # Query PostgreSQL using pgvector's ivfflat
    try:
        cur.execute(
            """
            SELECT id
            FROM products_embeddings
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (q_emb_str, top_k),
        )
        product_ids = [row[0] for row in cur.fetchall()]
    except Exception as e:
        try:
            logfire.error(f"Database query error: {e}")
        except Exception:
            print(f"Database query error: {e}")
        return []

    # Retrieve full product info from parquet
    results = []
    for pid in product_ids:
        product_row = BASE_PRODUCTS.loc[BASE_PRODUCTS["random_key"] == pid].to_dict(
            orient="records"
        )
        if product_row:
            product_row = product_row[0]

            # Clean numpy / other non-JSON types
            def clean_value(v):
                if isinstance(v, np.generic):
                    return v.item()
                elif isinstance(v, np.ndarray):
                    return v.tolist()
                return v

            product_row_clean = {k: clean_value(v) for k, v in product_row.items()}
            results.append(product_row_clean)

    log_handler("product_search.json", {"results": results})
    return results


def get_members(member_random_keys: list[str]) -> list[dict]:
    log_handler("get_members.json", {"random_keys": member_random_keys})

    if not member_random_keys:
        return []
    results = []
    for pid in member_random_keys:
        member_row = MEMBERS.loc[MEMBERS["random_key"] == pid].to_dict(orient="records")
        if member_row:
            member_row = member_row[0]

            # Clean numpy / other non-JSON types
            def clean_value(v):
                if isinstance(v, np.generic):
                    return v.item()
                elif isinstance(v, np.ndarray):
                    return v.tolist()
                return v

            member_row_clean = {k: clean_value(v) for k, v in member_row.items()}
            results.append(member_row_clean)

    log_handler("get_members.json", {"results": results})

    return results


def get_shops(shop_ids: list[int]) -> list[dict]:
    log_handler("get_shops.json", {"shop_ids": shop_ids})

    if not shop_ids:
        return []

    results = []
    for pid in shop_ids:
        shop_row = SHOPS.loc[SHOPS["id"] == pid].to_dict(orient="records")
        if shop_row:
            shop_row = shop_row[0]

            # Clean numpy / other non-JSON types
            def clean_value(v):
                if isinstance(v, np.generic):
                    return v.item()
                elif isinstance(v, np.ndarray):
                    return v.tolist()
                return v

            shop_row_clean = {k: clean_value(v) for k, v in shop_row.items()}
            results.append(shop_row_clean)

    log_handler("get_shops.json", {"results": results})
    return results


def calc_avg(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler(
        "calc_avg.json", {"numbers": numbers, "result": sum(numbers) / len(numbers)}
    )
    return sum(numbers) / len(numbers)


def calc_max(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_max.json", {"numbers": numbers, "result": max(numbers)})
    return max(numbers)


def calc_min(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_min.json", {"numbers": numbers, "result": min(numbers)})
    return min(numbers)


def calc_sum(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_sum.json", {"numbers": numbers, "result": sum(numbers)})
    return sum(numbers)
