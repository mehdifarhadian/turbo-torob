from agent import MasterAgentSystem
from schemas import ChatRequest, ChatMessage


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


test_master_agent()
