from src.agents import MasterAgentSystem
from src.schemas import ChatRequest, ChatMessage
from src.search_tools import product_search_tool
import json
from src import logger
import requests

# logger.configure_logger()


def test_master_agent():
    master_agent = MasterAgentSystem()

    test_cases = [
        ChatRequest(
            chat_id="test_chat_1",
            messages=[
                ChatMessage(type="text", content="ping"),
            ],
        ),
        ChatRequest(
            chat_id="test_chat_2",
            messages=[
                ChatMessage(
                    type="text",
                    content="return base random key: 123e4567-e89b-12d3-a456-426614174000",
                ),
            ],
        ),
        ChatRequest(
            chat_id="test_chat_3",
            messages=[
                ChatMessage(
                    type="text", content="return member random key: abc-def-123"
                ),
            ],
        ),
    ]

    for request in test_cases:
        response = master_agent.process_request(request)
        print(response)


def test_search_function():

    queries = ["لطفاً دراور چهار کشو (کد D14) را برای من تهیه کنید."]

    for query in queries:
        results = product_search_tool(query, top_k=10)
        print(results)


def all():
    with open("scripts/output.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    master_agent = MasterAgentSystem()
    test_cases = []
    for req in data:
        test_cases.append(
            ChatRequest(
                chat_id=req["req"]["chat_id"],
                messages=[
                    ChatMessage(
                        type="text", content=req["req"]["messages"][0]["content"]
                    )
                ],
            )
        )

    test_cases = test_cases[:3]
    for request in test_cases:
        url = "http://torob:qwertyuiop@127.0.0.1:8000/chat"
        data = {
            "chat_id": request.chat_id,
            "messages": [{"type": "text", "content": request.messages[0].content}],
        }
        response = requests.post(url, json=data)


all()
