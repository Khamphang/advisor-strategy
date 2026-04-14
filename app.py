from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
import anthropic
import requests
import os

load_dotenv()

app = Flask(__name__, static_folder="static")

OLLAMA_URL = "http://localhost:11434"
GEMMA_MODEL = "gemma4:e4b"


def ask_gemma(message, system_prompt=""):
    """Call Gemma 4 via Ollama local API"""
    payload = {
        "model": GEMMA_MODEL,
        "messages": [],
        "stream": False,
    }
    if system_prompt:
        payload["messages"].append({"role": "system", "content": system_prompt})
    payload["messages"].append({"role": "user", "content": message})

    resp = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]


def ask_opus_advisor(user_message, gemma_context=""):
    """Call Opus 4.6 as advisor via Anthropic API"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)

    advisor_prompt = f"""You are a strategic advisor. A smaller local AI model (Gemma 4) is handling a user's request but needs your expert guidance before responding.

USER'S REQUEST:
{user_message}

{f"GEMMA'S INITIAL ANALYSIS:{chr(10)}{gemma_context}" if gemma_context else ""}

Provide a clear, structured plan for how to best answer this request. Focus on:
1. Key points that must be covered
2. Common mistakes to avoid
3. The best structure for the response
Keep your advice concise (under 200 words)."""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": advisor_prompt}],
    )

    advice = ""
    for block in response.content:
        if hasattr(block, "text"):
            advice += block.text

    usage = {
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }
    return advice, usage


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "")
    mode = data.get("mode", "gemma_advisor")  # gemma_only, gemma_advisor, haiku_advisor

    load_dotenv(override=True)
    api_key = os.environ.get("ANTHROPIC_API_KEY")

    try:
        # === Mode 1: Gemma 4 only (FREE) ===
        if mode == "gemma_only":
            result_text = ask_gemma(user_message)
            return jsonify({
                "response": result_text,
                "advisor_used": False,
                "advisor_advice": "",
                "usage": {"input_tokens": 0, "output_tokens": 0, "cost_note": "FREE (local)"},
                "model": f"Gemma 4 ({GEMMA_MODEL})",
                "mode": "gemma_only",
            })

        # === Mode 2: Gemma 4 + Opus Advisor (CUSTOM) ===
        elif mode == "gemma_advisor":
            if not api_key:
                return jsonify({"error": "ANTHROPIC_API_KEY not set (needed for Opus advisor)"}), 500

            # Step 1: Get advice from Opus
            advice, opus_usage = ask_opus_advisor(user_message)

            # Step 2: Gemma generates response using Opus advice
            system_prompt = f"""You received strategic advice from an expert advisor. Follow this advice carefully to produce the best response.

ADVISOR'S GUIDANCE:
{advice}

Now respond to the user's request following this guidance. Be thorough and well-structured."""

            result_text = ask_gemma(user_message, system_prompt=system_prompt)

            return jsonify({
                "response": result_text,
                "advisor_used": True,
                "advisor_advice": advice,
                "usage": {
                    "opus_input_tokens": opus_usage["input_tokens"],
                    "opus_output_tokens": opus_usage["output_tokens"],
                    "gemma_tokens": "FREE (local)",
                    "cost_note": "Only Opus advisor costs money",
                },
                "model": f"Gemma 4 ({GEMMA_MODEL}) + Opus 4.6 Advisor",
                "mode": "gemma_advisor",
            })

        # === Mode 3: Haiku + Opus Advisor (OFFICIAL API) ===
        elif mode == "haiku_advisor":
            if not api_key:
                return jsonify({"error": "ANTHROPIC_API_KEY not set"}), 500

            client = anthropic.Anthropic(api_key=api_key)
            response = client.beta.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=2048,
                betas=["advisor-tool-2026-03-01"],
                tools=[{
                    "type": "advisor_20260301",
                    "name": "advisor",
                    "model": "claude-opus-4-6",
                }],
                messages=[{"role": "user", "content": user_message}],
            )

            result_text = ""
            advisor_used = False
            advisor_advice = ""

            for block in response.content:
                if hasattr(block, "type"):
                    if block.type == "text":
                        result_text += block.text
                    elif block.type == "advisor_tool_result":
                        advisor_used = True
                        if hasattr(block, "content") and hasattr(block.content, "text"):
                            advisor_advice = block.content.text

            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }

            return jsonify({
                "response": result_text,
                "advisor_used": advisor_used,
                "advisor_advice": advisor_advice,
                "usage": usage,
                "model": response.model,
                "mode": "haiku_advisor",
            })

    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Ollama not running. Start with: ollama serve"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
