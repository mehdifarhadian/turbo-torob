import os
import pandas as pd
from tqdm import tqdm
from psycopg2.extras import execute_values
from openai import OpenAI, embeddings
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np
import psycopg2
from dotenv import load_dotenv
import io

OUT_DIR = "data/backup"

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


def store_to_db_copy_with_upsert():
    """COPY method with UPSERT functionality using temp table"""
    files_to_add = [f for f in os.listdir(OUT_DIR) if f.endswith(".parquet")]

    # Create temporary table
    cur.execute(
        """
                CREATE TEMP TABLE temp_embeddings (
                    id VARCHAR PRIMARY KEY,
                    embedding FLOAT[]
                );
            """
    )

    for counter in tqdm(range(len(files_to_add))):
        file = files_to_add[counter]

        try:
            cur.execute("BEGIN;")

            # Use COPY to load into temp table (fastest)
            buffer = io.StringIO()
            total_records = 0

            df = pd.read_parquet(os.path.join(OUT_DIR, file))

            if len(df) > 0 and isinstance(df["embedding"].iloc[0], np.ndarray):
                df["embedding"] = df["embedding"].apply(list)

            for _, row in df.iterrows():
                embedding_str = "{" + ",".join(map(str, row["embedding"])) + "}"
                buffer.write(f"{row['id']}\t{embedding_str}\n")
                total_records += 1

            buffer.seek(0)
            print(f"Starting COPY operation for {total_records} records...")

            cur.copy_expert(
                """
                COPY temp_embeddings (id, embedding) 
                FROM STDIN 
                WITH (FORMAT text, DELIMITER E'\t')
            """,
                buffer,
            )

            # Now do the UPSERT from temp table
            print("Performing UPSERT...")
            cur.execute(
                """
                INSERT INTO products_embeddings (id, embedding)
                SELECT id, embedding FROM temp_embeddings
                ON CONFLICT (id) DO UPDATE SET embedding = EXCLUDED.embedding;
            """
            )

            cur.execute(
                """
                DELETE FROM temp_embeddings;
            """
            )

            cur.execute("COMMIT;")
            print(f"✅ File {file} embeddings stored successfully with COPY + UPSERT.")

        except Exception as e:
            cur.execute("ROLLBACK;")
            print(f"❌ Error: {e}")
            raise
        finally:
            buffer.close()


def optimize_postgresql():
    """Run these before bulk insert for better performance"""
    # Runtime settings that can be changed in session
    runtime_optimizations = [
        "SET maintenance_work_mem = '1GB';",  # Increase memory for operations
        "SET work_mem = '256MB';",  # Memory for sorting/hashing
        "SET temp_buffers = '128MB';",  # Memory for temp tables
        "SET synchronous_commit = OFF;",  # Faster commits (less durable)
        "SET commit_delay = 100000;",  # Batch commits
        "SET commit_siblings = 10;",  # Min concurrent transactions for delay
        "SET wal_writer_delay = '1s';",  # Reduce WAL writing frequency
        "SET max_wal_size = '4GB';",  # Allow larger WAL before checkpoint
    ]

    print("Applying runtime optimizations...")
    for opt in runtime_optimizations:
        try:
            cur.execute(opt)
            print(f"✅ Applied: {opt}")
        except Exception as e:
            print(f"❌ Could not apply {opt}: {e}")


def restore_postgresql_settings():
    """Run after bulk insert to restore normal settings"""
    restore_settings = [
        "SET synchronous_commit = ON;",  # Restore durability
        "SET maintenance_work_mem = DEFAULT;",
        "SET work_mem = DEFAULT;",
        "SET temp_buffers = DEFAULT;",
    ]

    print("Restoring normal settings...")
    for setting in restore_settings:
        try:
            cur.execute(setting)
            print(f"✅ Restored: {setting}")
        except Exception as e:
            print(f"❌ Could not restore {setting}: {e}")


# if __name__ == "__main__":
# Uncomment the method you want to use:

# 1. Fastest for your use case - COPY with UPSERT support
# optimize_postgresql()
# store_to_db_copy_with_upsert()
# restore_postgresql_settings()

# 2. Alternative: Simple COPY (if you don't need UPSERT)
# optimize_postgresql()
# store_to_db_copy_simple()
# restore_postgresql_settings()

# 3. Alternative: Streaming COPY (memory efficient)
# optimize_postgresql()
# store_to_db_copy_streaming()
# restore_postgresql_settings()

# 4. Alternative: Fixed parallel version with INSERT
# optimize_postgresql()
# store_to_db_parallel_fixed()
# restore_postgresql_settings()
