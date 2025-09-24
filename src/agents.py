import os
import logfire
import json
from src import prompts
from pydantic_ai import Agent, UsageLimits, UsageLimitExceeded
from dotenv import load_dotenv
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai import Tool
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.messages import ImageUrl
from src.schemas import (
    ScenarioType,
    ChatRequest,
    ChatResponse,
    RoutingDecision,
)
from src.tools import (
    product_search,
    calc_max,
    calc_min,
    calc_sum,
    calc_avg,
    filter_by_city,
    filter_by_warranty,
)
from src.logger import log_handler


load_dotenv()

TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")

provider = OpenAIProvider(api_key=TOROB_API_KEY, base_url=TOROB_API_URL)

logfire.instrument_pydantic_ai()


class ConnectionCheckAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.CONNECTION_CHECK
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Connection_Check_Agent_Prompt,
            output_type=ChatResponse,
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class SpecificBaseRandomKeyAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.SPECIFIC_BASE_RANDOM_KEY
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Specific_Base_Random_Key_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                )
            ],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class PropertySearchAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.PROPERTY_SEARCH
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Property_Search_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                )
            ],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MemberShopSearchAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.MEMBER_SHOP_SEARCH
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Member_Shop_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                ),
                Tool(
                    name="calc_sum",
                    function=calc_sum,
                    description="Calculate the sum of a list of numbers.",
                ),
                Tool(
                    name="calc_avg",
                    function=calc_avg,
                    description="Calculate the average of a list of numbers.",
                ),
                Tool(
                    name="calc_min",
                    function=calc_min,
                    description="Calculate the minimum value from a list of numbers.",
                ),
                Tool(
                    name="calc_max",
                    function=calc_max,
                    description="Calculate the maximum value from a list of numbers.",
                ),
                Tool(
                    name="filter_by_city",
                    function=filter_by_city,
                    description="Filter members by city name.",
                ),
                Tool(
                    name="filter_by_warranty",
                    function=filter_by_warranty,
                    description="Filter members by warranty status.",
                ),
            ],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=6, tool_calls_limit=10),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MemberFindAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.MEMBER_FIND
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Member_Find_Agent_Prompt,
            output_type=ChatResponse,
            tools=[],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            return ChatResponse(message="", base_random_keys=[], member_random_keys=[])
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class CompareProductAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.COMPARE_PRODUCT
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Compare_Product_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                ),
                Tool(
                    name="calc_avg",
                    function=calc_avg,
                    description="Calculate the average of a list of numbers.",
                ),
                Tool(
                    name="calc_min",
                    function=calc_min,
                    description="Calculate the minimum value from a list of numbers.",
                ),
                Tool(
                    name="calc_max",
                    function=calc_max,
                    description="Calculate the maximum value from a list of numbers.",
                ),
            ],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=10),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class ImageDetectionAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.IMAGE_DETECTION
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Image_Detection_Agent_Prompt,
            output_type=ChatResponse,
            tools=[],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            text_message = ""
            image_message = ""
            if len(request.messages) > 1:
                if request.messages[0].type == "text":
                    text_message = request.messages[0].content
                    image_message = request.messages[1].content
                else:
                    text_message = request.messages[1].content
                    image_message = request.messages[0].content
            else:
                text_message = request.messages[0].content

            result = self.agent.run_sync(
                [text_message, ImageUrl(image_message)],
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class ImageMappingAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.IMAGE_MAPPING
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Image_Mapping_Agent_Prompt,
            output_type=ChatResponse,
            tools=[],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            return ChatResponse(message="", base_random_keys=[], member_random_keys=[])
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MasterAgentSystem:
    def __init__(self):
        self.master_agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Master_Agent_System_prompt,
            output_type=RoutingDecision,
        )

        self.specialized_agents = {
            ScenarioType.CONNECTION_CHECK: ConnectionCheckAgent(provider),
            ScenarioType.SPECIFIC_BASE_RANDOM_KEY: SpecificBaseRandomKeyAgent(provider),
            ScenarioType.PROPERTY_SEARCH: PropertySearchAgent(provider),
            ScenarioType.MEMBER_SHOP_SEARCH: MemberShopSearchAgent(provider),
            ScenarioType.MEMBER_FIND: MemberFindAgent(provider),
            ScenarioType.COMPARE_PRODUCT: CompareProductAgent(provider),
            ScenarioType.IMAGE_DETECTION: ImageDetectionAgent(provider),
            ScenarioType.IMAGE_MAPPING: ImageMappingAgent(provider),
        }

    def process_request(self, request: ChatRequest):
        try:
            text_message = ""
            if len(request.messages) > 1:
                if request.messages[0].type == "text":
                    text_message = request.messages[0].content
                else:
                    text_message = request.messages[1].content
            else:
                text_message = request.messages[0].content

            routing_result = self.master_agent.run_sync(
                text_message,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            routing_decision = routing_result.output

            log_handler(
                "request_logs.json", {"routing_decision": routing_decision.model_dump()}
            )

            if routing_decision.scenario not in self.specialized_agents:
                return ChatResponse(
                    message="UNDEFINED scenario. No specialized agent available.",
                    base_random_keys=[],
                    member_random_keys=[],
                )

            specialized_agent = self.specialized_agents[routing_decision.scenario]
            response_content = specialized_agent.process(request)

            return response_content
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")
        except Exception as e:
            raise Exception(f"An error occurred: {str(e)}")
