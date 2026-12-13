# CLI Chatbot with Memory

A command-line chatbot in pure Python that talks to a large language model (LLM) through the [OpenRouter](https://openrouter.ai) API and **remembers the conversation**. It uses no AI framework, so every moving part is visible and easy to learn from.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![API](https://img.shields.io/badge/API-OpenRouter-6366f1)
![Dependencies](https://img.shields.io/badge/dependencies-2-brightgreen)
![Status](https://img.shields.io/badge/status-learning%20project-orange)

---

## Table of contents

1. [Overview](#overview)
2. [Features](#features)
3. [Example session](#example-session)
4. [How it works](#how-it-works)
5. [Core concepts explained](#core-concepts-explained)
6. [Project structure](#project-structure)
7. [Getting started](#getting-started)
8. [Configuration](#configuration)
9. [Usage and commands](#usage-and-commands)
10. [Code walkthrough](#code-walkthrough)
11. [Design decisions](#design-decisions)
12. [Testing](#testing)
13. [Troubleshooting](#troubleshooting)
14. [Known limitations](#known-limitations)
15. [Ideas to extend it](#ideas-to-extend-it)
16. [Learning resources](#learning-resources)
17. [Author](#author)

---

## Overview

Chat apps like ChatGPT feel like they remember you, but the underlying model does not. **An LLM is stateless**: every API request is independent, and the model only knows what you send in that single request.

This project shows how "memory" is actually built. The program keeps a list of past messages, sends the recent ones with every new question, and saves the list to disk so the conversation survives a restart.

It is deliberately small (one Python file, two dependencies) so you can read all of it in ten minutes and understand exactly what happens between pressing Enter and seeing a reply.

## Features

- Chat with any model available on OpenRouter, including free ones
- **Sliding-window memory**: the last N messages are sent with each request
- **Persistent memory**: the conversation is saved to `history.json` and restored on the next start
- A **system prompt** that sets the bot's behavior
- In-chat commands: `/help`, `/history`, `/reset`, `/quit`
- Clear error messages for a wrong API key, rate limits, an unknown model, timeouts, and no internet
- Secrets kept in a `.env` file and out of Git
- Works on Windows, macOS, and Linux with no compiler needed

## Example session

This is an illustrative transcript. Your model's wording will differ.

```
CLI chatbot  |  model: meta-llama/llama-3.1-8b-instruct:free  |  memory: last 10 messages
Type /help for commands.

You: My name is Mueez and I study data science in Berlin.
Bot: Nice to meet you, Mueez! Data science in Berlin sounds exciting. What are you working on?

You: Which city do I study in?
Bot: You study in Berlin.

You: /reset
Memory cleared.

You: Which city do I study in?
Bot: I don't know yet. Could you tell me?
```

The second answer works because the first message is sent again with the second request. After `/reset` the list is empty, so the information is gone.

## How it works

```
                +---------------------------------------------+
                |                 chatbot.py                  |
                |                                             |
  You type  --> |  history list  --trim-->  last N messages   |
                |                              |              |
                |              [system prompt] + messages     |
                |                              |              |
                |                         HTTP POST           |
                +------------------------------|--------------+
                                               v
                                   OpenRouter API (the LLM)
                                               |
                                            reply
                                               |
                +------------------------------v--------------+
  You read  <-- |  append reply to history, save on /quit     |
                +---------------------------------------------+
```

The loop for each turn:

1. Read what you typed.
2. If it is a command (starts with `/`), handle it and go back to step 1.
3. Append your message to the history as `{"role": "user", ...}`.
4. Trim the history to the last `MAX_HISTORY` messages.
5. Send `[system prompt] + history` to the API.
6. Append the reply as `{"role": "assistant", ...}`, trim again, and print it.
7. If the API call fails, remove your message from the history and show the error, so the memory never holds a question without an answer.

## Core concepts explained

### An LLM has no memory

The model computes a reply from the text in the current request and then forgets it. If you do not resend earlier messages, the model cannot know them. Everything called "memory" in a chatbot is the application choosing what text to send again.

### Message roles

Every message in the request has a `role`:

| Role | Meaning |
|---|---|
| `system` | Instructions for how the bot should behave. Sent first, never trimmed |
| `user` | What you typed |
| `assistant` | What the model replied |

### Tokens and the context window

Models read text as **tokens** (roughly three-quarters of an English word). Every request has a limit on how many tokens it can hold, called the **context window**, and providers charge or rate-limit by tokens. Sending the entire history forever would eventually exceed the limit and make every call slower and more expensive.

### Sliding-window memory

The simplest fix is to keep only the most recent messages:

```python
history[-MAX_HISTORY:]
```

Old messages fall off the front like a conveyor belt. The trade-off is that the bot forgets anything older than the window.

### The chat completions format

OpenRouter uses the same request and response shape as the OpenAI API, which many providers copy. A request looks like this:

```json
{
  "model": "meta-llama/llama-3.1-8b-instruct:free",
  "messages": [
    {"role": "system", "content": "You are a friendly, concise assistant."},
    {"role": "user", "content": "Hello"}
  ]
}
```

The reply text is at `response["choices"][0]["message"]["content"]`.

### Secrets and environment variables

An API key is a password. If it is committed to GitHub, anyone can use your account. The project keeps it in a `.env` file, which `.gitignore` excludes from Git, and `python-dotenv` loads it into environment variables when the program starts. The repository contains only `.env.example`, a template with a placeholder.

## Project structure

```
cli-chatbot/
├── chatbot.py          # The entire application
├── requirements.txt    # requests, python-dotenv
├── .env.example        # Template for your settings (copy to .env)
├── .gitignore          # Keeps .env and history.json out of Git
├── README.md           # This file
└── history.json        # Created automatically when you quit (git-ignored)
```

## Getting started

### Prerequisites

- Python 3.10 or newer (the code uses `list[dict]` type hints)
- An OpenRouter account and API key, free at <https://openrouter.ai/keys>
- Git (to clone the repository)

### Installation

```bash
git clone https://github.com/<your-username>/cli-chatbot.git
cd cli-chatbot
```

Create a virtual environment so the project's packages stay separate from the rest of your system.

**Windows (PowerShell or Command Prompt)**

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

**macOS and Linux**

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` in a text editor, paste your key, and choose a model (see [Configuration](#configuration)).

### Run

```bash
python chatbot.py
```

## Configuration

All settings live in `.env`.

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENROUTER_API_KEY` | Yes | none | Your key from openrouter.ai/keys |
| `OPENROUTER_MODEL` | No | `meta-llama/llama-3.1-8b-instruct:free` | The model ID to use |
| `MAX_HISTORY` | No | `10` | How many past messages to remember (10 = 5 exchanges) |

Free model IDs on OpenRouter change over time. If you get a "model not found" error, open <https://openrouter.ai/models>, filter by **free**, copy a current model ID, and paste it into `OPENROUTER_MODEL`.

To change the bot's personality, edit `SYSTEM_PROMPT` near the top of `chatbot.py`.

## Usage and commands

| Command | What it does |
|---|---|
| `/help` | Show the list of commands |
| `/history` | Print what the bot currently remembers |
| `/reset` | Clear memory and empty `history.json` |
| `/quit` | Save the conversation and exit |

Pressing `Ctrl+C` or `Ctrl+D` also saves and exits.

## Code walkthrough

| Function or section | Responsibility |
|---|---|
| Configuration block | Loads `.env`, reads the API key, model, and memory size |
| `SYSTEM_PROMPT` | The fixed instruction sent first with every request |
| `load_history()` | Reads `history.json`; starts fresh if the file is missing or damaged |
| `save_history()` | Writes the message list to `history.json` as readable JSON |
| `trim_history()` | Returns only the last `MAX_HISTORY` messages |
| `ask_llm()` | Builds the request, calls the API, translates errors, returns the reply text |
| `show_history()` | Prints the stored messages for `/history` |
| `main()` | The input loop: commands, memory updates, API calls, saving |

Error handling in `ask_llm()`:

| Condition | Message to the user |
|---|---|
| Timeout | The request timed out, try again |
| No connection | Cannot reach OpenRouter, check your internet |
| HTTP 401 | API key rejected, check `.env` |
| HTTP 429 | Rate limit reached, wait and retry |
| HTTP 404 | Model not found, pick a current one |
| Anything else | The status code and the start of the response body |

## Design decisions

- **No framework.** Libraries like LangChain hide how a chat request is built. Writing it with `requests` first makes later frameworks easier to understand.
- **Message-count window instead of token counting.** It is simple and predictable. Counting tokens is more accurate and is listed under extensions.
- **System prompt stored separately from history.** Trimming can never remove it.
- **Failed questions are removed from memory.** This keeps the history a clean sequence of question and answer pairs.
- **JSON file for persistence.** Human-readable, no database needed, easy to inspect or delete.
- **OpenAI-compatible format.** Switching providers later mostly means changing `API_URL`, the key, and the model name.

## Testing

The memory logic was tested by running the real `main()` loop against a fake API (`requests.post` replaced with a stub) in a temporary folder. The checks were:

- The history is trimmed to the configured window
- The system prompt is always the first message sent
- The conversation is saved on `/quit` and restored on the next start
- `/reset` empties both memory and `history.json`
- A failed API call (HTTP 429) leaves no dangling question in memory

No live OpenRouter calls were made as part of those tests. To check your own setup end to end, run the program and use the memory exercise in [Example session](#example-session).

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `Missing OPENROUTER_API_KEY` | `.env` does not exist or the key line is empty. Run `copy .env.example .env` and add your key |
| `API key rejected` (401) | The key is wrong or was revoked. Create a new one at openrouter.ai/keys |
| `Rate limit reached` (429) | Free models are shared and limited. Wait a minute, or try a different free model |
| `Model ... was not found` (404) | The model ID is outdated. Pick a current one at openrouter.ai/models |
| `pip` fails to build a package on Windows | Use Python 3.11 or 3.12 in a fresh virtual environment and run `python -m pip install --upgrade pip` first |
| `ModuleNotFoundError: requests` or `dotenv` | The virtual environment is not active or packages are not installed. Activate it and run `pip install -r requirements.txt` |
| The bot forgot something | That message fell outside the window. Increase `MAX_HISTORY` |
| `history.json` appears in the wrong folder | It is saved in the folder you run the script from. Run it from the project folder |

## Known limitations

- **Old messages are forgotten.** The window is a fixed number of messages, so facts older than the window are lost.
- **Messages are counted, not tokens.** One very long message counts the same as one short one.
- **The window can start with a bot reply.** Once the history is full, trimming can remove the oldest user message and leave a reply first. Most models handle this, but some may reject it. A fix is to drop leading assistant messages after trimming.
- **No streaming.** The full reply appears only when the model has finished.
- **Single conversation.** There is one `history.json`, not named sessions.
- **Free models vary.** Quality, speed, and availability depend on the model and the time of day.

## Ideas to extend it

Roughly from easiest to hardest:

1. Change `SYSTEM_PROMPT` to give the bot a role, such as a German tutor or a code reviewer.
2. Fix the window so it always starts with a user message.
3. Add a `/model` command that switches models without restarting.
4. Stream the reply token by token by sending `"stream": true` and reading the response line by line.
5. Show an estimated token count per message and trim by tokens instead of message count.
6. Summarize old messages with the model itself instead of dropping them.
7. Add `/save <name>` and `/load <name>` for several named conversations.
8. Add retry with waiting when a 429 rate limit is returned.
9. Write unit tests with `pytest` and a mocked `requests.post`.
10. Turn it into a web chat with FastAPI. This is the natural bridge to the RAG project.

## Learning resources

- [OpenRouter documentation](https://openrouter.ai/docs)
- [Python tutorial](https://docs.python.org/3/tutorial/)
- [CS50P: Harvard's free Python course](https://cs50.harvard.edu/python)
- [Requests library quickstart](https://requests.readthedocs.io/en/latest/user/quickstart/)
- [python-dotenv](https://pypi.org/project/python-dotenv/)
- [Anthropic prompt engineering guide](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)

## Author

Your Name  
[GitHub](https://github.com/<your-username>) · [LinkedIn](https://www.linkedin.com/in/<your-profile>)

Part of a learning path toward AI engineering: CLI chatbot, then summarizer, semantic search, RAG over a PDF, FastAPI and Docker, and a tool-calling agent.