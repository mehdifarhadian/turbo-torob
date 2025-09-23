from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from .schemas import ChatRequest, ChatResponse
from .agents import MasterAgentSystem
from fastapi.responses import FileResponse
from fastapi.responses import StreamingResponse
import io
import zipfile
import logfire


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
        result = master_agent_system.process_request(req)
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
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.write("data/request_logs.json", arcname="request_logs.json")
            zipf.write("data/product_search.json", arcname="product_search.json")
            zipf.write("data/responses.json", arcname="responses.json")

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
        # deleting request_logs.json, product_search.json, responses.json
        open("data/request_logs.json", "w").close()
        open("data/product_search.json", "w").close()
        open("data/responses.json", "w").close()
    except Exception as e:
        try:
            logfire.error(f"/truncate_logs endpoint error: {e}")
        except Exception:
            print(f"/truncate_logs endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
