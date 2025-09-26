import os
from dotenv import load_dotenv
import logfire
import psycopg2_pool

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Connect to Postgres with error handling
try:
    db_pool = psycopg2_pool.ConnectionPool(minconn=1, maxconn=10, dsn=DATABASE_URL)
except Exception as e:
    try:
        logfire.error(f"Database pool creation error: {e}")
    except Exception:
        print(f"Database pool creation error: {e}")
    raise


# DB connection management


def get_db_connection():
    try:
        return db_pool.getconn()
    except Exception as e:
        try:
            logfire.error(f"Error getting database connection: {e}")
        except Exception:
            print(f"Error getting database connection: {e}")
        raise


def return_db_connection(conn):
    try:
        db_pool.putconn(conn)
    except Exception as e:
        try:
            logfire.error(f"Error returning database connection: {e}")
        except Exception:
            print(f"Error returning database connection: {e}")
