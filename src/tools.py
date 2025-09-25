import os
import json
import numpy as np
import pandas as pd
import pickle
from dotenv import load_dotenv
from openai import OpenAI
import logfire
import psycopg2_pool
from src.logger import log_handler
from copy import copy

load_dotenv()

# === CONFIG ===
PARQUET_DIR = "data"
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
    db_pool = psycopg2_pool.ConnectionPool(
        minconn=1, maxconn=10, dsn=DATABASE_URL  # Adjust based on your needs
    )
except Exception as e:
    try:
        logfire.error(f"Database pool creation error: {e}")
    except Exception:
        print(f"Database pool creation error: {e}")
    raise

# Prepare parquet data


def clean_value(v):
    if isinstance(v, np.generic):
        return v.item()
    elif isinstance(v, np.ndarray):
        return v.tolist()
    return v


def process_product_record(product_row):
    product_row_clean = {k: clean_value(v) for k, v in product_row.items()}
    if (
        "extra_features" in product_row_clean
        and product_row_clean["extra_features"] is not None
    ):
        try:
            extra_features = product_row_clean["extra_features"]
            if isinstance(extra_features, str):
                product_row_clean["extra_features"] = json.loads(extra_features)

        except (json.JSONDecodeError, AttributeError) as e:
            print(f"Error processing extra_features for product: {e}")

    return product_row_clean


def get_products_dict(parquet_path, cache_path):
    if os.path.exists(cache_path):
        print(f"Loading {cache_path} from cache...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    print(f"Processing {parquet_path}...")

    BASE_PRODUCTS = pd.read_parquet(parquet_path)
    products_dict = {}
    for _, row in BASE_PRODUCTS.iterrows():
        product_row = row.to_dict()
        product_key = product_row.pop("random_key")
        products_dict[product_key] = process_product_record(product_row)

    print(f"Saving {cache_path} to cache...")
    with open(cache_path, "wb") as f:
        pickle.dump(products_dict, f)

    return products_dict


def get_members_dict(parquet_path, cache_path):
    if os.path.exists(cache_path):
        print(f"Loading {cache_path} from cache...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    print(f"Processing {parquet_path}...")

    MEMBERS = pd.read_parquet(parquet_path)
    members_dict = {}
    for _, row in MEMBERS.iterrows():
        member_row = row.to_dict()
        member_key = member_row.pop("random_key")
        members_dict[member_key] = {k: clean_value(v) for k, v in member_row.items()}

    print(f"Saving {cache_path} to cache...")
    with open(cache_path, "wb") as f:
        pickle.dump(members_dict, f)

    return members_dict


def get_shops_dict(parquet_path, cache_path):
    if os.path.exists(cache_path):
        print(f"Loading {cache_path} from cache...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    print(f"Processing {parquet_path}...")

    SHOPS = pd.read_parquet(parquet_path)
    shops_dict = {}
    for _, row in SHOPS.iterrows():
        shop_row = row.to_dict()
        shop_id = shop_row.pop("id")
        shops_dict[shop_id] = {k: clean_value(v) for k, v in shop_row.items()}

    print(f"Saving {cache_path} to cache...")
    with open(cache_path, "wb") as f:
        pickle.dump(shops_dict, f)

    return shops_dict


def get_cities_dict(parquet_path, cache_path):
    if os.path.exists(cache_path):
        print(f"Loading {cache_path} from cache...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    print(f"Processing {parquet_path}...")

    CITIES = pd.read_parquet(parquet_path)
    cities_dict = {}
    for _, row in CITIES.iterrows():
        city_row = row.to_dict()
        city_id = city_row.pop("id")
        cities_dict[city_id] = {k: clean_value(v) for k, v in city_row.items()}

    print(f"Saving {cache_path} to cache...")
    with open(cache_path, "wb") as f:
        pickle.dump(cities_dict, f)

    return cities_dict


products = get_products_dict(
    os.path.join(PARQUET_DIR, "base_products.parquet"),
    os.path.join(PARQUET_DIR, "products_dict.pkl"),
)
members = get_members_dict(
    os.path.join(PARQUET_DIR, "members.parquet"),
    os.path.join(PARQUET_DIR, "members_dict.pkl"),
)
shops = get_shops_dict(
    os.path.join(PARQUET_DIR, "shops.parquet"),
    os.path.join(PARQUET_DIR, "shops_dict.pkl"),
)
cities = get_cities_dict(
    os.path.join(PARQUET_DIR, "cities.parquet"),
    os.path.join(PARQUET_DIR, "cities_dict.pkl"),
)


# DB connection management


def get_db_connection():
    """Get a connection from the pool"""
    try:
        return db_pool.getconn()
    except Exception as e:
        try:
            logfire.error(f"Error getting database connection: {e}")
        except Exception:
            print(f"Error getting database connection: {e}")
        raise


def return_db_connection(conn):
    """Return a connection to the pool"""
    try:
        db_pool.putconn(conn)
    except Exception as e:
        try:
            logfire.error(f"Error returning database connection: {e}")
        except Exception:
            print(f"Error returning database connection: {e}")


# ---------------------------
# Retrive functions
# ---------------------------


def product_search(product_name: str, top_k: int = 5) -> list[dict]:
    # Log query
    log_handler("product_search.json", {"product_name": product_name, "top_k": top_k})

    try:
        response = client.embeddings.create(model=MODEL_NAME, input=product_name)
        q_emb = response.data[0].embedding
    except Exception as e:
        try:
            logfire.error(f"Embedding API error: {e}")
        except Exception:
            print(f"Embedding API error: {e}")
        return []

    # Convert embedding to string for SQL
    q_emb_str = "[" + ",".join([str(x) for x in q_emb]) + "]"

    # Get a dedicated connection for this query
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Query PostgreSQL using pgvector's ivfflat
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

        cur.close()

    except Exception as e:
        try:
            logfire.error(f"Database query error: {e}")
        except Exception:
            print(f"Database query error: {e}")
        return []
    finally:
        if conn:
            return_db_connection(conn)

    # Retrieve full product info from parquet
    results = []
    for pid in product_ids:
        if pid in products:
            prod = copy(products[pid])
            prod["random_key"] = pid
            p_mem = []
            for m in prod["members"]:
                tmp = copy(members[m])
                tmp.pop("base_random_key")
                tmp["city"] = cities[shops[tmp["shop_id"]]["city_id"]]["name"]
                tmp["score"] = shops[tmp["shop_id"]]["score"]
                tmp["has_warranty"] = shops[tmp["shop_id"]]["has_warranty"]
                p_mem.append(tmp)
            prod["members"] = p_mem
            results.append(prod)

    log_handler("product_search.json", {"results": results})
    return results


def calc_avg(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler(
        "calc_avg.json", {"numbers": numbers, "result": sum(numbers) / len(numbers)}
    )
    return sum(numbers) / len(numbers)


def price_avg(
    product_random_key: str,
    city: str = "",
    has_warranty: bool = False,
    score: float = 0.0,
) -> float:
    if product_random_key not in products:
        return 0.0

    product = products[product_random_key]
    prices = []
    for member_key in product["members"]:
        member = members[member_key]
        flag = True
        if city != "":
            shop = shops[member["shop_id"]]
            city_name = cities[shop["city_id"]]["name"]
            if city_name != city:
                flag = False
        if has_warranty:
            shop = shops[member["shop_id"]]
            if not shop["has_warranty"]:
                flag = False
        if score > 0.0:
            shop = shops[member["shop_id"]]
            if shop["score"] < score:
                flag = False
        if flag and "price" in member and member["price"] is not None:
            prices.append(member["price"])

    if not prices:
        return 0.0
    log_handler(
        "price_avg.json",
        {"product_random_key": product_random_key, "result": sum(prices) / len(prices)},
    )
    return sum(prices) / len(prices)


def calc_max(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_max.json", {"numbers": numbers, "result": max(numbers)})
    return max(numbers)


def price_max(
    product_random_key: str,
    city: str = "",
    has_warranty: bool = False,
    score: float = 0.0,
) -> float:
    if product_random_key not in products:
        return 0.0

    product = products[product_random_key]
    prices = []
    for member_key in product["members"]:
        member = members[member_key]
        flag = True
        if city != "":
            shop = shops[member["shop_id"]]
            city_name = cities[shop["city_id"]]["name"]
            if city_name != city:
                flag = False
        if has_warranty:
            shop = shops[member["shop_id"]]
            if not shop["has_warranty"]:
                flag = False
        if score > 0.0:
            shop = shops[member["shop_id"]]
            if shop["score"] < score:
                flag = False
        if flag and "price" in member and member["price"] is not None:
            prices.append(member["price"])

    if not prices:
        return 0.0
    log_handler(
        "price_max.json",
        {"product_random_key": product_random_key, "result": max(prices)},
    )
    return max(prices)


def calc_min(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_min.json", {"numbers": numbers, "result": min(numbers)})
    return min(numbers)


def price_min(
    product_random_key: str,
    city: str = "",
    has_warranty: bool = False,
    score: float = 0.0,
) -> float:
    if product_random_key not in products:
        return 0.0

    product = products[product_random_key]
    prices = []
    for member_key in product["members"]:
        member = members[member_key]
        flag = True
        if city != "":
            shop = shops[member["shop_id"]]
            city_name = cities[shop["city_id"]]["name"]
            if city_name != city:
                flag = False
        if has_warranty:
            shop = shops[member["shop_id"]]
            if not shop["has_warranty"]:
                flag = False
        if score > 0.0:
            shop = shops[member["shop_id"]]
            if shop["score"] < score:
                flag = False
        if flag and "price" in member and member["price"] is not None:
            prices.append(member["price"])

    if not prices:
        return 0.0
    log_handler(
        "price_min.json",
        {"product_random_key": product_random_key, "result": min(prices)},
    )
    return min(prices)


def count_members(
    product_random_key: str,
    city: str = "",
    has_warranty: bool = False,
    score: float = 0.0,
) -> int:
    if product_random_key not in products:
        return 0

    product = products[product_random_key]
    count = 0
    for member_key in product["members"]:
        member = members[member_key]
        flag = True
        if city != "":
            shop = shops[member["shop_id"]]
            city_name = cities[shop["city_id"]]["name"]
            if city_name != city:
                flag = False
        if has_warranty:
            shop = shops[member["shop_id"]]
            if not shop["has_warranty"]:
                flag = False
        if score > 0.0:
            shop = shops[member["shop_id"]]
            if shop["score"] < score:
                flag = False
        if flag:
            count += 1

    log_handler(
        "count_members.json",
        {"product_random_key": product_random_key, "result": count},
    )
    return count


def calc_sum(numbers: list[float]) -> float:
    if not numbers:
        return 0.0
    log_handler("calc_sum.json", {"numbers": numbers, "result": sum(numbers)})
    return sum(numbers)


def filter_by_city(city_name: str, members: list[dict]) -> list[dict]:
    result = []
    for member in members:
        if "city" in member and member["city"] == city_name:
            result.append(member)
    log_handler("filter_by_city.json", {"city_name": city_name, "result": result})
    return result


def filter_by_warranty(has_warranty: bool, members: list[dict]) -> list[dict]:
    result = []
    for member in members:
        if "has_warranty" in member and member["has_warranty"] == has_warranty:
            result.append(member)

    log_handler(
        "filter_by_warranty.json", {"has_warranty": has_warranty, "result": result}
    )
    return result
