# from src.agents import MasterAgentSystem
from src.schemas import ChatRequest, ChatMessage
import json
from src import logger
import requests

from src import tools

logger.configure_logger()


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

    queries = ["خرید ماگ-لیوان هندوانه فانتزی و کارتونی کد 1375"]

    for query in queries:
        results = product_search(query, top_k=10)
        print(results)


def all():
    with open("scripts/test_data.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    test_cases = []
    for req in data:
        tmp = ChatRequest(chat_id=req["request"]["chat_id"], messages=[])
        for m in req["request"]["messages"]:
            tmp.messages.append(ChatMessage(type=m["type"], content=m["content"]))
        test_cases.append(tmp)

    # test_cases = test_cases[1]
    for request in test_cases:
        url = "http://torob:qwertyuiop@127.0.0.1:8000/chat"
        data = request.model_dump()
        response = requests.post(url, json=data)


# all()


logger.log_handler("tmp.json", tools.products["aaaavw"])
