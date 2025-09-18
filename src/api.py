from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from .schemas import ChatRequest, ChatResponse
from .agents import MasterAgentSystem
from fastapi.responses import FileResponse
import json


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
    with open("src/request_logs.txt", "a", encoding="utf-8") as log_file:
        json.dump(req.dict(), log_file, ensure_ascii=False)
        log_file.write("\n")

    result = master_agent_system.process_request(req)
    return result


@router.get("/check")
def check():
    return {"status": "running"}


@router.get("/download")
def download():
    file_path = "src/request_logs.txt"
    return FileResponse(
        path=file_path, filename="request_logs.txt", media_type="text/plain"
    )


@router.get("/download2")
def download2():
    file_path = "src/product_search.txt"
    return FileResponse(
        path=file_path, filename="product_search.txt", media_type="text/plain"
    )
