import os
import logfire
from src import prompts
from pydantic_ai import Agent, UsageLimits, UsageLimitExceeded
from dotenv import load_dotenv
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai import Tool
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.messages import ImageUrl
import uuid
import base64
from src.schemas import (
    ScenarioType,
    ChatRequest,
    ChatResponse,
    RoutingDecision,
)
from src.tools import (
    product_search,
    calc_avg,
    price_avg,
    price_min,
    price_max,
    count_members,
    image_search,
    filtered_products,
)
from src.logger import log_handler
from src.db_connector import get_db_connection, return_db_connection


load_dotenv()

TOROB_API_KEY = os.getenv("TOROB_API_KEY")
TOROB_API_URL = os.getenv("TOROB_API_URL")

provider = OpenAIProvider(api_key=TOROB_API_KEY, base_url=TOROB_API_URL)

logfire.instrument_pydantic_ai()


class ConnectionCheckAgent:
    def __init__(self):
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
    def __init__(self):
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
    def __init__(self):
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
    def __init__(self):
        self.scenario = ScenarioType.MEMBER_SHOP_SEARCH
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Member_Shop_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="product_search",
                    function=product_search,
                    description="Search for a product by name or attributes and return its base random key(s).",
                ),
                Tool(
                    name="price_avg",
                    function=price_avg,
                    description="Calculate the average member's price by a product key and can filter members by city, warranty and score.",
                ),
                Tool(
                    name="price_min",
                    function=price_min,
                    description="Calculate the minimum member's price by a product key and can filter members by city, warranty and score.",
                ),
                Tool(
                    name="price_max",
                    function=price_max,
                    description="Calculate the maximum member's price by a product key and can filter members by city, warranty and score.",
                ),
                Tool(
                    name="count_members",
                    function=count_members,
                    description="Count the number of members by a product key and can filter members by city, warranty and score.",
                ),
            ],
        )

    def check_numeric(self, text: str) -> bool:
        try:
            float(text)
            return True
        except ValueError:
            return False

    def process(self, request: ChatRequest) -> ChatResponse:
        try:
            for i in range(3):
                result = self.agent.run_sync(
                    request.messages[-1].content,
                    usage_limits=UsageLimits(request_limit=5, tool_calls_limit=10),
                )
                if i < 2 and not self.check_numeric(result.output.message):
                    continue
                break
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MemberFindAgent:
    def __init__(self):
        self.scenario = ScenarioType.MEMBER_FIND
        self.first_agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Member_Find_First_Agent_Prompt,
            tools=[],
        )
        self.second_agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Member_Find_Second_Agent_Prompt,
            tools=[],
        )
        self.third_agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Member_Find_Third_Agent_Prompt,
            tools=[
                Tool(
                    name="filtered_products",
                    function=filtered_products,
                    description="Filter products by attributes and return their details.",
                ),
            ],
        )
        self.fourth_agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Member_Find_Fourth_Agent_Prompt,
            tools=[
                Tool(
                    name="filtered_products",
                    function=filtered_products,
                    description="Filter products by attributes and return their details.",
                ),
            ],
        )

    def get_data(self, chat_id: str) -> list:
        conn = None
        res = []
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                """
                SELECT data
                FROM chats
                WHERE id = %s
                """,
                (chat_id,),
            )
            result = cur.fetchone()
            cur.close()
            if result:
                res = result[0]
            else:
                res = []
        except Exception as e:
            try:
                logfire.error(f"Database query error: {e}")
            except Exception:
                print(f"Database query error: {e}")
            res = []
        finally:
            if conn:
                return_db_connection(conn)
        return res

    def save_data(self, chat_id: str, data: list, is_in_db: bool) -> None:
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            if is_in_db:
                cur.execute(
                    """
                    UPDATE chats
                    SET data = %s
                    WHERE id = %s
                    """,
                    (data, chat_id),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO chats (id, data)
                    VALUES (%s, %s)
                    """,
                    (chat_id, data),
                )
            conn.commit()
        except Exception as e:
            try:
                logfire.error(f"Database update error: {e}")
            except Exception:
                print(f"Database update error: {e}")
        finally:
            if conn:
                return_db_connection(conn)

    def process(self, request: ChatRequest, is_in_db: bool = False) -> ChatResponse:
        try:
            text_messages = []
            if not is_in_db:
                result = self.first_agent.run_sync(
                    request.messages[-1].content,
                    usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
                )
                text_messages.append("User: " + request.messages[-1].content)
                text_messages.append("AI: " + result.output)
                self.save_data(request.chat_id, text_messages, is_in_db)
                return ChatResponse(
                    message=result.output, base_random_keys=[], member_random_keys=[]
                )

            text_messages = self.get_data(request.chat_id)

            if len(text_messages) == 2:
                text_messages.append("User: " + request.messages[-1].content)
                result = self.second_agent.run_sync(
                    "\n".join(text_messages),
                    usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
                )
                text_messages.append("AI: " + result.output)
                self.save_data(request.chat_id, text_messages, is_in_db)
                return ChatResponse(
                    message=result.output, base_random_keys=[], member_random_keys=[]
                )
            if len(text_messages) == 4:
                text_messages.append("User: " + request.messages[-1].content)
                result = self.third_agent.run_sync(
                    "\n".join(text_messages),
                    usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
                )
                text_messages.append("AI: " + result.output)
                self.save_data(request.chat_id, text_messages, is_in_db)
                return ChatResponse(
                    message=result.output, base_random_keys=[], member_random_keys=[]
                )
            if len(text_messages) == 6:
                text_messages.append("User: " + request.messages[-1].content)
                result = self.fourth_agent.run_sync(
                    "\n".join(text_messages),
                    usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
                )
                text_messages.append("AI: " + result.output)
                self.save_data(request.chat_id, text_messages, is_in_db)
                return ChatResponse(
                    message="", base_random_keys=[], member_random_keys=[result.output]
                )

            return ChatResponse(
                message="",
                base_random_keys=[],
                member_random_keys=[],
            )

        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class CompareProductAgent:
    def __init__(self):
        self.scenario = ScenarioType.COMPARE_PRODUCT
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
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
    def __init__(self):
        self.scenario = ScenarioType.IMAGE_DETECTION
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Image_Detection_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="image_search",
                    function=image_search,
                    description="Search for a product by image and return its base random key.",
                ),
            ],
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

            base64_string = image_message.split(",")[1]
            image_data = base64.b64decode(base64_string)
            filename = str(uuid.uuid4()) + ".jpg"
            with open(os.path.join("data/images", filename), "wb") as f:
                f.write(image_data)

            result = self.agent.run_sync(
                text_message + "\n" + "آدرس فایل عکس: " + "\n" + filename,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )
            result.output.base_random_keys = []
            result.output.member_random_keys = []
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class ImageMappingAgent:
    def __init__(self):
        self.scenario = ScenarioType.IMAGE_MAPPING
        self.agent = Agent(
            model=OpenAIChatModel("gpt-4.1-mini", provider=provider),
            system_prompt=prompts.Image_Mapping_Agent_Prompt,
            output_type=ChatResponse,
            tools=[
                Tool(
                    name="image_search",
                    function=image_search,
                    description="Search for a product by image and return its base random key.",
                ),
            ],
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

            base64_string = image_message.split(",")[1]
            image_data = base64.b64decode(base64_string)
            filename = str(uuid.uuid4()) + ".jpg"
            with open(os.path.join("data/images", filename), "wb") as f:
                f.write(image_data)

            result = self.agent.run_sync(
                text_message + "\n" + "آدرس فایل عکس: " + "\n" + filename,
                usage_limits=UsageLimits(request_limit=5, tool_calls_limit=5),
            )

            result.output.message = ""
            result.output.member_random_keys = []
            return result.output
        except UsageLimitExceeded as e:
            raise Exception("Usage limit exceeded")


class MasterAgentSystem:
    def __init__(self):
        self.master_agent = Agent(
            model=OpenAIChatModel("gpt-4.1", provider=provider),
            system_prompt=prompts.Master_Agent_System_prompt,
            output_type=RoutingDecision,
        )

        self.specialized_agents = {
            ScenarioType.CONNECTION_CHECK: ConnectionCheckAgent(),
            ScenarioType.SPECIFIC_BASE_RANDOM_KEY: SpecificBaseRandomKeyAgent(),
            ScenarioType.PROPERTY_SEARCH: PropertySearchAgent(),
            ScenarioType.MEMBER_SHOP_SEARCH: MemberShopSearchAgent(),
            ScenarioType.MEMBER_FIND: MemberFindAgent(),
            ScenarioType.COMPARE_PRODUCT: CompareProductAgent(),
            ScenarioType.IMAGE_DETECTION: ImageDetectionAgent(),
            ScenarioType.IMAGE_MAPPING: ImageMappingAgent(),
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
