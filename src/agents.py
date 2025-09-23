import os
import logfire
import json
from src import prompts
from pydantic_ai import Agent, UsageLimits, UsageLimitExceeded
from dotenv import load_dotenv
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai import Tool
from pydantic_ai.providers.openai import OpenAIProvider
from src.schemas import (
    ScenarioType,
    ChatRequest,
    ChatResponse,
    RoutingDecision,
)
from src.tools import (
    product_search,
    get_members,
    get_shops,
    calc_avg,
    calc_max,
    calc_min,
    calc_sum,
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
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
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
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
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
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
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
        self.scenario = ScenarioType.PROPERTY_SEARCH
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
            system_prompt=prompts.Member_Shop_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                ),
                Tool(
                    name="get_members",
                    function=get_members,
                    description="Retrieve member details using their random keys.",
                ),
                Tool(
                    name="get_shops",
                    function=get_shops,
                    description="Retrieve shop details using their IDs.",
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
            ],
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            result = self.agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=6, tool_calls_limit=6),
            )
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MasterAgentSystem:
    def __init__(self):
        self.master_agent = Agent(
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
            system_prompt=prompts.Master_Agent_System_prompt,
            output_type=RoutingDecision,
        )

        self.specialized_agents = {
            ScenarioType.CONNECTION_CHECK: ConnectionCheckAgent(provider),
            ScenarioType.SPECIFIC_BASE_RANDOM_KEY: SpecificBaseRandomKeyAgent(provider),
            ScenarioType.PROPERTY_SEARCH: PropertySearchAgent(provider),
            ScenarioType.MEMBER_SHOP_SEARCH: MemberShopSearchAgent(provider),
        }

    def process_request(self, request: ChatRequest):
        log_handler("request_logs.json", {"request": request.model_dump()})

        try:
            routing_result = self.master_agent.run_sync(
                request.messages[-1].content,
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
