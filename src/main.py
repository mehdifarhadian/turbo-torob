# import os
# from fastapi import FastAPI
# from .api import router
# import logfire
# from dotenv import load_dotenv
# from . import logger

# load_dotenv()

# logger.configure_logger()

# app = FastAPI(title="AI Shopping Assistant")

# logfire.instrument_fastapi(app)

# app.include_router(router)

# # Run with: uvicorn src.main:app --port 8000
