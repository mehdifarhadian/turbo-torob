from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from .schemas import ChatRequest, ChatResponse
from .agents import MasterAgentSystem
from fastapi.responses import FileResponse
from fastapi.responses import StreamingResponse
import io
import zipfile
import logfire
import os
from src.logger import log_handler

LOGS_DIR = "data/logs"

router = APIRouter()
master_agent_system = MasterAgentSystem()
security = HTTPBasic()


def basic_auth(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = "torob"
    correct_password = "qwertyuiop"
    if not (
        credentials.username == correct_username
        and credentials.password == correct_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, credentials: HTTPBasicCredentials = Depends(basic_auth)):
    try:
        log_handler("request_logs.json", {"request": req.model_dump()})
        result = master_agent_system.process_request(req)
        log_handler("response_logs.json", {"response": result.model_dump()})
        return result
    except Exception as e:
        try:
            logfire.error(f"/chat endpoint error: {e}")
        except Exception:
            print(f"/chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


@router.get("/check")
def check():
    return {"status": "running"}


@router.get("/download")
def download():
    try:
        zip_buffer = io.BytesIO()
        files = [
            "request_logs.json",
            "product_search.json",
            "response_logs.json",
            "calc_avg.json",
            "calc_max.json",
            "calc_min.json",
            "calc_sum.json",
            "filter_by_warranty.json",
            "filter_by_city.json",
        ]
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_name in files:
                file_path = os.path.join(LOGS_DIR, file_name)
                if os.path.exists(file_path):
                    zipf.write(file_path, arcname=file_name)

        zip_buffer.seek(0)

        return StreamingResponse(
            zip_buffer,
            media_type="application/x-zip-compressed",
            headers={"Content-Disposition": "attachment; filename=archive.zip"},
        )

    except Exception as e:
        try:
            logfire.error(f"/download endpoint error: {e}")
        except Exception:
            print(f"/download endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


@router.get("/truncate_logs")
def truncate_logs():
    try:
        # deleting log files content
        files = [
            "request_logs.json",
            "product_search.json",
            "response_logs.json",
            "calc_avg.json",
            "calc_max.json",
            "calc_min.json",
            "calc_sum.json",
            "filter_by_warranty.json",
            "filter_by_city.json",
        ]
        for file_name in files:
            file_path = os.path.join(LOGS_DIR, file_name)
            if os.path.exists(file_path):
                open(file_path, "w").close()

    except Exception as e:
        try:
            logfire.error(f"/truncate_logs endpoint error: {e}")
        except Exception:
            print(f"/truncate_logs endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
