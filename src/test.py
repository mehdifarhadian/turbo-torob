from src.agents import MasterAgentSystem
from src.schemas import ChatRequest, ChatMessage
from src.search_tools import product_search_tool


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


test_search_function()
