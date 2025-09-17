import os
from fastapi import FastAPI
from .api import router
import logfire
from dotenv import load_dotenv

load_dotenv()

logfire.configure(
    service_name="turbo torob",
    token=os.getenv("LOGFIRE_TOKEN"),
    environment=os.getenv("LOGFIRE_ENV", "local"),
)

app = FastAPI(title="AI Shopping Assistant")

logfire.instrument_fastapi(app)

app.include_router(router)

# Run with: uvicorn src.main:app --reload
