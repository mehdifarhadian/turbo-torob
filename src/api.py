from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from .schemas import ChatRequest, ChatResponse
from .agents import MasterAgentSystem, MemberFindAgent
from fastapi.responses import StreamingResponse
import io
import zipfile
import logfire
import os
from src.logger import log_handler
from src.db_connector import get_db_connection, return_db_connection

LOGS_DIR = "data/logs"

router = APIRouter()
master_agent = MasterAgentSystem()
member_find_agent = MemberFindAgent()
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


def chat_check(chat_id: str):
    conn = None
    flag = False
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT count(*)
            FROM chats
            WHERE id = %s
            """,
            (chat_id,),
        )
        result = cur.fetchone()
        if result and result[0] > 0:
            log_handler("request_logs.json", {"chat_id": chat_id, "status": "exists"})
            flag = True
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
    return flag


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, credentials: HTTPBasicCredentials = Depends(basic_auth)):
    try:
        log_handler("request_logs.json", {"request": req.model_dump()})
        if chat_check(req.chat_id):
            log_handler(
                "request_logs.json", {"request": "chat_id exists. redirecting..."}
            )
            result = member_find_agent.process(req, is_in_db=True)
            log_handler("response_logs.json", {"response": result.model_dump()})
            return result
        else:
            result = master_agent.process_request(req)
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
            "image_search.json",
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
            "image_search.json",
        ]
        for file_name in files:
            file_path = os.path.join(LOGS_DIR, file_name)
            if os.path.exists(file_path):
                open(file_path, "w").close()

        con = None
        try:
            con = get_db_connection()
            cur = con.cursor()
            cur.execute("DELETE FROM chats")
            con.commit()
            cur.close()
        except Exception as e:
            try:
                logfire.error(f"Database truncate error: {e}")
            except Exception:
                print(f"Database truncate error: {e}")
        finally:
            if con:
                return_db_connection(con)

    except Exception as e:
        try:
            logfire.error(f"/truncate_logs endpoint error: {e}")
        except Exception:
            print(f"/truncate_logs endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
