import os
import json
import numpy as np
import pandas as pd
import pickle
from dotenv import load_dotenv
from openai import OpenAI
import logfire
from src.logger import log_handler
from copy import copy
from src.db_connector import get_db_connection, return_db_connection
from PIL import Image
from sentence_transformers import SentenceTransformer

load_dotenv()

# === CONFIG ===
PARQUET_DIR = "data"
TEXT_MODEL_NAME = "text-embedding-3-small"
IMAGE_MODEL_NAME = "clip-ViT-L-14"

TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")
client = OpenAI(api_key=TOROB_API_KEY, base_url=TOROB_API_URL)
_model = SentenceTransformer(IMAGE_MODEL_NAME, device="cpu")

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


def get_brands_dict(parquet_path, cache_path):
    if os.path.exists(cache_path):
        print(f"Loading {cache_path} from cache...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    print(f"Processing {parquet_path}...")

    BRANDS = pd.read_parquet(parquet_path)
    brands_dict = {}
    for _, row in BRANDS.iterrows():
        brand_row = row.to_dict()
        brand_id = brand_row.pop("id")
        brands_dict[brand_id] = {k: clean_value(v) for k, v in brand_row.items()}

    print(f"Saving {cache_path} to cache...")
    with open(cache_path, "wb") as f:
        pickle.dump(brands_dict, f)

    return brands_dict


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
brands = get_brands_dict(
    os.path.join(PARQUET_DIR, "brands.parquet"),
    os.path.join(PARQUET_DIR, "brands_dict.pkl"),
)

# ---------------------------
# Retrive functions
# ---------------------------


def product_search(product_name: str, top_k: int = 5) -> list[dict]:
    log_handler("product_search.json", {"product_name": product_name, "top_k": top_k})

    try:
        response = client.embeddings.create(model=TEXT_MODEL_NAME, input=product_name)
        q_emb = response.data[0].embedding
    except Exception as e:
        try:
            logfire.error(f"Embedding API error: {e}")
        except Exception:
            print(f"Embedding API error: {e}")
        return []

    # Convert embedding to string for SQL
    q_emb_str = "[" + ",".join([str(x) for x in q_emb]) + "]"

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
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

    results = []
    for pid in product_ids:
        if pid in products:
            prod = copy(products[pid])
            prod["random_key"] = pid
            if prod["brand_id"] != -1 and prod["brand_id"] in brands:
                prod["brand"] = brands[prod["brand_id"]]["title"]
            prod.pop("brand_id")
            p_mem = []
            for m in prod["members"]:
                tmp = copy(members[m])
                tmp.pop("base_random_key")
                tmp["member_random_key"] = m
                tmp["city"] = cities[shops[tmp["shop_id"]]["city_id"]]["name"]
                tmp["score"] = shops[tmp["shop_id"]]["score"]
                tmp["has_warranty"] = shops[tmp["shop_id"]]["has_warranty"]
                tmp.pop("shop_id")
                p_mem.append(tmp)
            prod["members"] = p_mem
            results.append(prod)

    log_handler("product_search.json", {"results": results})
    return results


def filtered_products(
    product_name: str,
    city: str = "",
    has_warranty: bool = False,
    min_score: float = 0.0,
    min_price: int = 0,
    max_price: int = 1000000000000000,
) -> list[dict]:
    log_handler("filtered_search.json", {"product_name": product_name, "top_k": 20})

    try:
        response = client.embeddings.create(model=TEXT_MODEL_NAME, input=product_name)
        q_emb = response.data[0].embedding
    except Exception as e:
        try:
            logfire.error(f"Embedding API error: {e}")
        except Exception:
            print(f"Embedding API error: {e}")
        return []

    # Convert embedding to string for SQL
    q_emb_str = "[" + ",".join([str(x) for x in q_emb]) + "]"

    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Build the filtering conditions for members table
        conditions = []
        params = []  # Start empty, add embedding at the end

        if city:
            conditions.append("m.city = %s")
            params.append(city)

        if has_warranty:
            conditions.append("m.warranty = %s")
            params.append(has_warranty)

        if min_score > 0.0:
            conditions.append("m.score >= %s")
            params.append(min_score)

        conditions.append("m.price >= %s")
        params.append(min_price)

        conditions.append("m.price <= %s")
        params.append(max_price)

        # Add embedding parameter at the end for ORDER BY clause
        params.append(q_emb_str)

        # Build the WHERE clause for member filtering
        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # Single query using EXISTS subquery - much more efficient
        query = f"""
            SELECT pe.id
            FROM products_embeddings pe
            WHERE EXISTS (
                SELECT 1 
                FROM members m 
                WHERE m.product_id = pe.id 
                {where_clause.replace('WHERE ', 'AND ' if where_clause else '')}
            )
            ORDER BY pe.embedding <=> %s
            LIMIT 20
        """

        cur.execute(query, params)
        product_ids = [row[0] for row in cur.fetchall()]
        cur.close()
    except Exception as e:
        try:
            print(f"Database query error: {e}")
            logfire.error(f"Database query error: {e}")
        except Exception:
            print(f"Database query error: {e}")
        return []
    finally:
        if conn:
            return_db_connection(conn)

    results = []
    for pid in product_ids:
        if pid in products:
            prod = copy(products[pid])
            prod["random_key"] = pid
            if prod["brand_id"] != -1 and prod["brand_id"] in brands:
                prod["brand"] = brands[prod["brand_id"]]["title"]
            prod.pop("brand_id")
            p_mem = []
            for m in prod["members"]:
                tmp = copy(members[m])
                tmp.pop("base_random_key")
                tmp["member_random_key"] = m
                tmp["city"] = cities[shops[tmp["shop_id"]]["city_id"]]["name"]
                tmp["score"] = shops[tmp["shop_id"]]["score"]
                tmp["has_warranty"] = shops[tmp["shop_id"]]["has_warranty"]
                tmp.pop("shop_id")
                if city and tmp["city"] != city:
                    continue
                if has_warranty and not tmp["has_warranty"]:
                    continue
                if min_score > 0.0 and tmp["score"] < min_score:
                    continue
                if (
                    "price" in tmp
                    and tmp["price"] is not None
                    and (tmp["price"] < min_price or tmp["price"] > max_price)
                ):
                    continue

                p_mem.append(tmp)
            prod["members"] = p_mem
            results.append(prod)

    log_handler("filtered_search.json", {"results": results})
    return results


def image_search(filename: str) -> list[str]:
    conn = None
    image_ids = []
    try:
        log_handler("image_search.json", {"filename": filename})

        image_path = os.path.join("data", "images", filename)
        img = Image.open(image_path).convert("RGB")
        q_emb = _model.encode(img, convert_to_numpy=True)
        q_emb_str = "[" + ",".join([str(x) for x in q_emb]) + "]"

        # Connect to the database
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM images_embeddings
            ORDER BY embedding <-> %s
            LIMIT 1
            """,
            (q_emb_str,),
        )
        image_ids = [row[0].split(".")[0] for row in cur.fetchall()]
        cur.close()

        if os.path.exists(image_path):
            os.remove(image_path)

    except Exception as e:
        print(f"Image search error: {e}")
        return []

    finally:
        if conn:
            return_db_connection(conn)

    results = []
    for pid in image_ids:
        if pid in products:
            prod = copy(products[pid])
            prod["random_key"] = pid
            p_mem = []
            for m in prod["members"]:
                tmp = copy(members[m])
                tmp.pop("base_random_key")
                tmp["member_random_key"] = m
                tmp["city"] = cities[shops[tmp["shop_id"]]["city_id"]]["name"]
                tmp["score"] = shops[tmp["shop_id"]]["score"]
                tmp["has_warranty"] = shops[tmp["shop_id"]]["has_warranty"]
                tmp.pop("shop_id")
                p_mem.append(tmp)
            prod["members"] = p_mem
            results.append(prod)

    log_handler("image_search.json", {"results": results})
    return results


def get_member_by_filters(
    product_random_key: str,
    city: str = "",
    has_warranty: bool = False,
    score: float = 0.0,
    min_price: float = 0.0,
    max_price: float = 1000000000000.0,
) -> str:
    if product_random_key not in products:
        return ""

    product = products[product_random_key]
    filtered_members = []
    for member_key in product["members"]:
        member = members[member_key]
        member["member_random_key"] = member_key
        shop = shops[member["shop_id"]]
        city_name = cities[shop["city_id"]]["name"]

        if city and city_name != city:
            continue
        if has_warranty and not shop["has_warranty"]:
            continue
        if score > 0.0 and shop["score"] < score:
            continue
        if member["price"] < min_price or member["price"] > max_price:
            continue

        filtered_members.append(member)
    filtered_members.sort(
        key=lambda member: (
            member["price"],
            -shops[member["shop_id"]]["score"],
        )
    )
    log_handler(
        "filter_members.json",
        {"product_random_key": product_random_key, "result": filtered_members},
    )
    if not filtered_members:
        return ""
    return filtered_members[0]["member_random_key"]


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
