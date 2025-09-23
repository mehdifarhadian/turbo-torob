import os
import json
import numpy as np
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from openai import OpenAI
import logfire

load_dotenv()

# === CONFIG ===
PARQUET_DIR = "data"
OUT_DIR = "data/index"
MODEL_NAME = "text-embedding-3-small"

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


# ---------------------------
# Search function
# ---------------------------
def product_search_tool(product_name: str, top_k: int = 10):
    # Log query
    try:
        with open("data/product_search.json", "a", encoding="utf-8") as log_file:
            json.dump(
                {"product_name": product_name, "top_k": top_k},
                log_file,
                ensure_ascii=False,
            )
            log_file.write("\n")
    except Exception as e:
        try:
            logfire.error(f"Error logging product search: {e}")
        except Exception:
            print(f"Error logging product search: {e}")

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

    return results
