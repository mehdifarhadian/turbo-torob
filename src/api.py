from fastapi import APIRouter
from schemas import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    # Extract the latest message of type "text" to process
    return ChatResponse(message="pong", base_random_keys=[], member_random_keys=[])
