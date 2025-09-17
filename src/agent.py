import os
import logfire
import prompts
from pydantic_ai import Agent
from dotenv import load_dotenv
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from schemas import (
    ScenarioType,
    ChatRequest,
    ChatResponse,
    RoutingDecision,
)

load_dotenv()

TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")
LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN")
LOGFIRE_ENV = os.getenv("LOGFIRE_ENV", "local")

logfire.configure(
    service_name="turbo torob", token=LOGFIRE_TOKEN, environment=LOGFIRE_ENV
)

logfire.instrument_pydantic_ai()

provider = OpenAIProvider(api_key=TOROB_API_KEY, base_url=TOROB_API_URL)


class ConnectionCheckAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.CONNECTION_CHECK
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
            system_prompt=prompts.Connection_Check_Agent_Prompt,
            output_type=ChatResponse,
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        result = self.agent.run_sync(request.messages[-1].content)
        return result.output


class SpecificBaseRandomKeyAgent:
    def __init__(self, provider: OpenAIProvider):
        self.scenario = ScenarioType.SPECIFIC_BASE_RANDOM_KEY
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
            system_prompt=prompts.Specific_Base_Random_Key_Agent_Prompt,
            output_type=ChatResponse,
        )

    def process(self, request: ChatRequest) -> ChatResponse:
        result = self.agent.run_sync(request.messages[-1].content)
        return result.output


class MasterAgentSystem:
    def __init__(self):
        self.master_agent = Agent(
            model=OpenAIChatModel("gpt-4o-mini", provider=provider),
            system_prompt=prompts.Master_Agent_System_prompt,
            output_type=RoutingDecision,  # type: ignore[arg-type]
        )

        self.specialized_agents = {
            ScenarioType.CONNECTION_CHECK: ConnectionCheckAgent(provider),
            ScenarioType.SPECIFIC_BASE_RANDOM_KEY: SpecificBaseRandomKeyAgent(provider),
        }

    def process_request(self, request: ChatRequest) -> ChatResponse:
        routing_result = self.master_agent.run_sync(request.messages[-1].content)
        routing_decision = routing_result.output

        specialized_agent = self.specialized_agents[routing_decision.scenario]

        response_content = specialized_agent.process(request)

        return response_content
