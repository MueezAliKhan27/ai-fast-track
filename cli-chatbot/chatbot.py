"""
CLI chatbot with memory
-----------------------
Pure Python + the OpenRouter API. No framework, so you can see exactly
how a chat with an LLM works.

Key idea: an LLM has NO memory of its own. Every request must contain the
whole conversation so far. "Memory" = the list of messages we keep and
send again on every turn.
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()  # reads OPENROUTER_API_KEY and OPENROUTER_MODEL from .env

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.1-8b-instruct:free")

# How many past messages (user + assistant) we keep. 10 = last 5 exchanges.
# Smaller = cheaper and faster. Larger = the bot remembers more.
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "10"))

HISTORY_FILE = Path("history.json")

# The system message tells the model how to behave. It is always sent first
# and is never trimmed away.
SYSTEM_PROMPT = {
    "role": "system",
    "content": (
        "You are a friendly, concise assistant. Answer clearly. "
        "If you are not sure about something, say so."
    ),
}

HELP_TEXT = """Commands:
  /help      show this help
  /history   show what the bot currently remembers
  /reset     forget everything and start fresh
  /quit      save the conversation and exit
"""


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------
def load_history() -> list[dict]:
    """Load the saved conversation from disk (if there is one)."""
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("(history.json was damaged, starting fresh)")
    return []


def save_history(history: list[dict]) -> None:
    """Write the conversation to disk so it survives a restart."""
    HISTORY_FILE.write_text(
        json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def trim_history(history: list[dict]) -> list[dict]:
    """Keep only the most recent MAX_HISTORY messages (sliding window)."""
    return history[-MAX_HISTORY:]


# ---------------------------------------------------------------------------
# Talking to the model
# ---------------------------------------------------------------------------
def ask_llm(history: list[dict]) -> str:
    """Send system prompt + history to OpenRouter and return the reply."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [SYSTEM_PROMPT] + history,
    }

    try:
        response = requests.post(API_URL, json=payload, headers=headers, timeout=60)
    except requests.exceptions.Timeout:
        raise RuntimeError("The request timed out. Try again.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Cannot reach OpenRouter. Check your internet connection.")

    if response.status_code == 401:
        raise RuntimeError("API key rejected. Check OPENROUTER_API_KEY in your .env file.")
    if response.status_code == 429:
        raise RuntimeError("Rate limit reached (common on free models). Wait a minute and retry.")
    if response.status_code == 404:
        raise RuntimeError(
            f"Model '{MODEL}' was not found. Free models change often: "
            "pick a current one at https://openrouter.ai/models and set OPENROUTER_MODEL in .env."
        )
    if not response.ok:
        raise RuntimeError(f"API error {response.status_code}: {response.text[:200]}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError):
        raise RuntimeError(f"Unexpected response from API: {str(data)[:200]}")


# ---------------------------------------------------------------------------
# Chat loop
# ---------------------------------------------------------------------------
def show_history(history: list[dict]) -> None:
    if not history:
        print("(memory is empty)")
        return
    for message in history:
        who = "You" if message["role"] == "user" else "Bot"
        print(f"  {who}: {message['content']}")


def main() -> None:
    if not API_KEY:
        sys.exit("Missing OPENROUTER_API_KEY. Copy .env.example to .env and add your key.")

    history = trim_history(load_history())

    print(f"CLI chatbot  |  model: {MODEL}  |  memory: last {MAX_HISTORY} messages")
    if history:
        print(f"(restored {len(history)} messages from your last session)")
    print("Type /help for commands.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            user_input = "/quit"

        if not user_input:
            continue

        if user_input == "/quit":
            save_history(history)
            print("Conversation saved. Bye!")
            break
        if user_input == "/help":
            print(HELP_TEXT)
            continue
        if user_input == "/history":
            show_history(history)
            continue
        if user_input == "/reset":
            history = []
            save_history(history)
            print("Memory cleared.\n")
            continue

        history.append({"role": "user", "content": user_input})
        history = trim_history(history)

        try:
            reply = ask_llm(history)
        except RuntimeError as error:
            history.pop()  # drop the failed question so memory stays consistent
            print(f"[error] {error}\n")
            continue

        history.append({"role": "assistant", "content": reply})
        history = trim_history(history)
        print(f"Bot: {reply}\n")


if __name__ == "__main__":
    main()
