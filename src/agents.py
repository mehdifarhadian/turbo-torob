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
from src.search_tools import product_search_tool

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
                    function=product_search_tool,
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
                    function=product_search_tool,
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
        }

    def process_request(self, request: ChatRequest) -> ChatResponse:
        # Log request
        try:
            with open("data/request_logs.json", "a", encoding="utf-8") as log_file:
                json.dump(
                    request.dict(),
                    log_file,
                    ensure_ascii=False,
                )
                log_file.write("\n")
        except Exception as e:
            try:
                logfire.error(f"Error logging request: {e}")
            except Exception:
                print(f"Error logging request: {e}")

        try:
            routing_result = self.master_agent.run_sync(
                request.messages[-1].content,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            routing_decision = routing_result.output
            # Log scenario
            try:
                with open("data/request_logs.json", "a", encoding="utf-8") as log_file:
                    json.dump(
                        {"scenario": routing_decision.scenario},
                        log_file,
                        ensure_ascii=False,
                    )
                    log_file.write("\n")
            except Exception as e:
                try:
                    logfire.error(f"Error logging scenario: {e}")
                except Exception:
                    print(f"Error logging scenario: {e}")

            if routing_decision.scenario not in self.specialized_agents:
                return ChatResponse(
                    message="UNDEFINED scenario. No specialized agent available.",
                    base_random_keys=[],
                    member_random_keys=[],
                )

            specialized_agent = self.specialized_agents[routing_decision.scenario]
            response_content = specialized_agent.process(request)

            # Log response
            try:
                with open("data/responses.json", "a", encoding="utf-8") as log_file:
                    json.dump(response_content.dict(), log_file, ensure_ascii=False)
                    log_file.write("\n")
            except Exception as e:
                try:
                    logfire.error(f"Error logging response: {e}")
                except Exception:
                    print(f"Error logging response: {e}")

            return response_content
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")
