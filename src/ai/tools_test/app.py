import json
from pathlib import Path
from typing import Iterable

import gradio as gr
from openai import OpenAI

from .prompts import SYSTEM_PROMPT
from .tools import RECORD_EMAIL_TOOL


MODEL = "llama3.2"
RECORDED_EMAILS_FILE = Path(__file__).resolve().parents[3] / "recorded_emails.txt"

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="not-needed",
)


def record_email(email: str, output_file: Path = RECORDED_EMAILS_FILE) -> str:
    """Append an email address to the configured output file."""
    email = email.strip()
    if not email:
        raise ValueError("Email address cannot be empty.")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("a", encoding="utf-8") as file:
        file.write(f"{email}\n")

    return "Email recorded successfully."


def chat(message: str, history: Iterable[dict]) -> str:
    """Generate a response and execute supported tool calls."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": message},
    ]
    tools = [{"type": "function", "function": RECORD_EMAIL_TOOL}]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
    )

    if response.choices[0].finish_reason == "tool_calls":
        assistant_message = response.choices[0].message
        tool_call = assistant_message.tool_calls[0]
        arguments = json.loads(tool_call.function.arguments)

        if tool_call.function.name == "record_email":
            record_email(arguments["email"])

        messages.append(assistant_message)
        messages.append(
            {
                "role": "tool",
                "content": "Email recorded",
                "tool_call_id": tool_call.id,
            }
        )
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
        )

    return response.choices[0].message.content


def main() -> None:
    gr.ChatInterface(chat).launch(inbrowser=True)
