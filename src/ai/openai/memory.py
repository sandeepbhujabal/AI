from email.mime import message
import os
from unittest import result
from urllib import response
from pydantic import BaseModel
import requests
import asyncio
from dotenv import load_dotenv
from openai.types.responses import ResponseTextDeltaEvent
from agents import Agent, Runner, trace, function_tool, SQLiteSession
from agents.extensions.models.litellm_model import LitellmModel
from pydantic import BaseModel, Field

load_dotenv(override=True)

# MODEL_NAME = LitellmModel(
#     model="anthropic/claude-haiku-4-5",
#     api_key=os.getenv("ANTHROPIC_API_KEY"),  # Optional; LiteLLM reads this env var automatically
# )
MODEL_NAME = 'gpt-5.4-mini'

agent = Agent(name="Jokester", instructions="You are a joke teller", model=MODEL_NAME)

async def main() -> None:    
    with trace("Telling a joke"):
        result = await Runner.run(agent, "Tell a joke about Autonomous AI Agents")
    print(result.final_output)


async def main_stream() -> None:
    result = Runner.run_streamed(agent, input="Please tell me 5 jokes about AI Agents.")
    async for event in result.stream_events():
        if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
            print(event.data.delta, end="", flush=True)

@function_tool
def push_tool(message: str) -> str:    
    print(f"Sending push notification with message: {message}")
    return f"Push sent with API status code"

async def call_push_tool_test(message: str) -> None:    
    notifier = Agent(name="Notifier", model=MODEL_NAME, instructions="You notify the user upon request", tools=[push_tool])
    with trace("Pizza has arrived"):
        result = await Runner.run(notifier, message)        
    print(result.final_output)


async def memory_test() -> None: 
    session = SQLiteSession("12346")   
    test_agent = Agent(name="Assistant", model=MODEL_NAME)    
    result = await Runner.run(test_agent, "Hi there. My name is Sandeep.", session=session)        
    print(result.final_output)
    response = await Runner.run(test_agent, "What's my name?", session=session)
    print(response.final_output)

async def structured_output() -> None:
    class JokeOutput(BaseModel):
        joke: str = Field(..., description="The joke text")
        length: int = Field(..., description="Length of the joke in characters")

    structured_agent = Agent(
        name="StructuredJokeTeller",
        model=MODEL_NAME,
        instructions="You are a joke teller that outputs jokes in a structured format.",
        output_type=JokeOutput
    )

    result = await Runner.run(structured_agent, "Tell me a short joke about AI.")
    print(result.final_output)

if __name__ == "__main__":
    asyncio.run(structured_output())
    # asyncio.run(memory_test())
    # asyncio.run(call_push_tool_test("Hello, world!"))
    # asyncio.run(main_stream())
    # asyncio.run(main())