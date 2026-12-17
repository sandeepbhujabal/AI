from openai import OpenAI

MODEL = "llama3.2"
client = OpenAI(base_url="http://localhost:11434/v1", api_key="not-needed")

response = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "Tell me a joke about llamas."}]
)

print(response.choices[0].message.content)
