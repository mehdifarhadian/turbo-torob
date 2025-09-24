from enum import Enum  # use this instead of sqlalchemy.Enum
from pydantic import BaseModel
from typing import List


class ChatMessage(BaseModel):
    type: str
    content: str


class ChatRequest(BaseModel):
    chat_id: str
    messages: List[ChatMessage]


class ChatResponse(BaseModel):
    message: str
    base_random_keys: List[str]
    member_random_keys: List[str]


class ScenarioType(str, Enum):
    CONNECTION_CHECK = "CONNECTION_CHECK"
    SPECIFIC_BASE_RANDOM_KEY = "SPECIFIC_BASE_RANDOM_KEY"
    PROPERTY_SEARCH = "PROPERTY_SEARCH"
    MEMBER_SHOP_SEARCH = "MEMBER_SHOP_SEARCH"
    MEMBER_FIND = "MEMBER_FIND"
    COMPARE_PRODUCT = "COMPARE_PRODUCT"
    IMAGE_DETECTION = "IMAGE_DETECTION"
    IMAGE_MAPPING = "IMAGE_MAPPING"
    UNDEFINED = "UNDEFINED"


class RoutingDecision(BaseModel):
    scenario: ScenarioType
