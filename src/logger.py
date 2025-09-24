import os
import logfire
import json
from filelock import FileLock


LOGS_DIR = "data/logs"


def configure_logger():
    logfire.configure(
        service_name="turbo torob",
        token=os.getenv("LOGFIRE_TOKEN"),
        environment=os.getenv("LOGFIRE_ENV", "local"),
    )


def log_handler(dir, data):
    log_path = os.path.join(LOGS_DIR, dir)
    lock_path = log_path + ".lock"
    lock = FileLock(lock_path)

    try:
        with lock:
            with open(os.path.join(LOGS_DIR, dir), "a", encoding="utf-8") as log_file:
                json.dump(
                    data,
                    log_file,
                    ensure_ascii=False,
                )
                log_file.write("\n")
    except Exception as e:
        try:
            logfire.error(f"Error logging {dir}: {e}")
        except Exception:
            print(f"Error logging {dir}: {e}")
