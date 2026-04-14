# Advisor Strategy Chat

A web application that demonstrates the **Advisor Strategy** pattern — pairing a fast, low-cost AI model (executor) with a high-intelligence AI model (advisor) to get better results at lower cost.

## What is Advisor Strategy?

Instead of using one expensive AI model for everything, this approach splits the work:

- **Executor** (fast, cheap): handles the main generation
- **Advisor** (smart, expensive): provides strategic guidance before the executor responds

The executor gets near-advisor-level quality while most of the work happens at lower cost.

## Features

This app supports **4 modes** to compare different configurations:

| Mode | Executor | Advisor | Cost |
|------|----------|---------|------|
| **Gemma 4 Only** | Gemma 4 (local via Ollama) | None | FREE |
| **Gemma 4 + Opus** | Gemma 4 (local) | Claude Opus 4.6 (API) | Low (only advisor costs) |
| **Haiku + Opus** | Claude Haiku 4.5 (API) | Claude Opus 4.6 (API) | Official Anthropic Advisor Tool |
| **Gemma 4 + Gemini** | Gemma 4 (local) | Gemini Pro (CLI) | FREE (with quota) |

### UI Features
- Dark-themed chat interface
- Mode selector to switch between configurations
- Displays advisor's guidance separately from the final response
- Shows token usage and cost breakdown per message

## Architecture

```
User
 |
 v
[Flask Web Server (port 5000)]
 |
 |-- /chat (POST) --> routes to selected mode:
 |     |
 |     |-- gemma_only -----> Ollama API (localhost:11434)
 |     |
 |     |-- gemma_advisor --> Opus 4.6 API (advisor) + Ollama (executor)
 |     |
 |     |-- haiku_advisor --> Anthropic Advisor Tool API (official)
 |     |
 |     |-- gemma_gemini --> Gemini CLI (advisor) + Ollama (executor)
 |
 |-- / (GET) -----------> static/index.html
```

## Prerequisites

- **Python 3.10+**
- **Ollama** with Gemma 4 model: https://ollama.com
- **Anthropic API key** (for Opus advisor and Haiku modes)
- **Gemini CLI** (optional, for Gemini advisor mode): `npm install -g @google/gemini-cli`

## Setup

### 1. Install dependencies

```bash
pip install flask anthropic python-dotenv
```

### 2. Pull Gemma 4 model (if not already)

```bash
ollama pull gemma4:e4b
```

### 3. Configure API key

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your-api-key-here
```

### 4. Start Ollama

```bash
ollama serve
```

### 5. Run the app

```bash
cd "Advisor Strategy"
python app.py
```

Open **http://localhost:5000** in your browser.

## Quick Start (Windows)

Double-click **"Advisor Chat.bat"** on your Desktop — it will start the server and open the browser automatically.

## How the Custom Advisor Pattern Works

For the **Gemma 4 + Opus** mode (custom implementation):

```
1. User sends a message
2. Flask server sends the message to Opus 4.6 API
   --> Opus analyzes the request and returns strategic advice
3. Flask server sends the message + Opus advice to Gemma 4 (local)
   --> Gemma 4 generates the final response following Opus guidance
4. Response is returned to the user with both the advice and final answer
```

This differs from the official **Haiku + Opus** Advisor Tool, where the advisor call happens server-side within a single API request.

## Cost Comparison

| Configuration | Quality | Cost per task |
|--------------|---------|---------------|
| Opus 4.6 alone | Highest | $$$$$ |
| Haiku + Opus Advisor (official) | High | $$ |
| Gemma 4 + Opus Advisor (custom) | Good+ | $ (only advisor) |
| Gemma 4 alone | Good | FREE |

## API References

- [Anthropic Advisor Tool Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool)
- [Anthropic Blog: The Advisor Strategy](https://claude.com/blog/the-advisor-strategy)
- [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md)

## Author

**khamphang**

## License

MIT
