import os
import json
import numpy as np
import pandas as pd
import pickle
import psycopg2
from psycopg2.extras import execute_values
from tqdm import tqdm
from dotenv import load_dotenv
from src.db_connector import get_db_connection, return_db_connection

load_dotenv()

PARQUET_DIR = "data"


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


def insert_members_to_db(members_dict, batch_size=5000):
    conn = get_db_connection()
    cursor = conn.cursor()

    insert_query = """
        INSERT INTO members (id, product_id, price, city, score, warranty)
        VALUES %s
        ON CONFLICT (id) DO NOTHING
    """

    member_items = list(members_dict.items())
    total = len(member_items)

    for i in tqdm(range(4, total, batch_size), desc="Inserting members"):
        batch = member_items[i : i + batch_size]
        values = [
            (
                member_key,
                member_data.get("base_random_key"),
                member_data.get("price"),
                cities[shops[member_data.get("shop_id")]["city_id"]]["name"],
                shops[member_data.get("shop_id")]["score"],
                shops[member_data.get("shop_id")]["has_warranty"],
            )
            for member_key, member_data in batch
        ]
        execute_values(cursor, insert_query, values)
        conn.commit()

    cursor.close()
    return_db_connection(conn)
    print(f"Inserted {total} members into the database successfully.")


if __name__ == "__main__":
    # Assuming 'members' dict is already loaded from parquet/cache
    insert_members_to_db(members)
