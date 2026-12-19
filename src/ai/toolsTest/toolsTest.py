import gradio as gr
from helper import system_prompt, record_email_tool_json
from openai import OpenAI
import json

MODEL = "llama3.2"
client = OpenAI(base_url="http://localhost:11434/v1", api_key="not-needed")
tools = [{"type": "function", "function": record_email_tool_json}]

def record_email_tool(email):
    print(f"Tool called to record email: {email}")
    with open("recorded_emails.txt", "a") as f:
        f.write(email + "\n")
    return "Email recorded successfully."

def chat(message, history):
    messages = [{"role": "system", "content": system_prompt}] + history + [{"role": "user", "content": message}]
    response = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)

    if response.choices[0].finish_reason=="tool_calls":
            message = response.choices[0].message
            tool_call = message.tool_calls[0]
            email = json.loads(tool_call.function.arguments).get("email")
            record_email_tool(email)
            messages.append(message)
            messages.append({"role": "tool", "content": "Email recorded", "tool_call_id": tool_call.id})
            response = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
            
    return response.choices[0].message.content

gr.ChatInterface(chat).launch(inbrowser=True)