from dotenv import load_dotenv
import os
from openai import OpenAI

load_dotenv()
client = OpenAI(
    base_url="https://api.anthropic.com/v1/",
    api_key=os.environ.get("ANTHROPIC_API_KEY")
)

response = client.chat.completions.create(
    model="claude-sonnet-4-6",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Explain the difference between REST and GraphQL."},
    ],
)

print(response.choices[0].message.content)
