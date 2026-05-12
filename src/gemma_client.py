# =============================================================================
# gemma_client.py
# -----------------------------------------------------------------------------
# This file handles all communication with the Gemma model running locally
# via Ollama. It sends the structured Tamil prompt and gets back a response.
#
# HOW OLLAMA WORKS:
#   - Ollama runs as a local server on your machine at http://localhost:11434
#   - We send HTTP POST requests to it with our prompt
#   - It returns Gemma's response as JSON
#   - No internet needed, no API key needed, completely free
# =============================================================================

import requests   # to send HTTP requests to Ollama
import json       # to parse Ollama's JSON response
import time       # to measure how long Gemma takes to respond


# -----------------------------------------------------------------------------
# CONFIGURATION
# Change OLLAMA_MODEL to switch between Gemma sizes:
#   "gemma3:1b"  — fastest, least accurate, good for testing
#   "gemma3:4b"  — balanced, recommended for demo
#   "gemma3:12b" — best quality, needs good GPU/RAM
# -----------------------------------------------------------------------------
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL    = "gemma3:1b"       # change this after testing

# System prompt tells Gemma HOW to behave for Tamil inputs
# This is sent with every request, hidden from the user
SYSTEM_PROMPT = """You are a helpful AI assistant that understands Tamil language.
When the user sends a structured Tamil prompt with tags like பாத்திரம், சூழல், பணி, வடிவம், தொனி, வரம்பு,
follow those instructions exactly.
Respond in Tamil unless the user's தொனி (tone) tag specifies English.
Keep your response clear, accurate, and appropriate for the audience described."""


# -----------------------------------------------------------------------------
# check_ollama_running()
# -----------------------------------------------------------------------------
# Before sending a prompt, check if Ollama is actually running.
# If it's not running, give a clear error message to the user.
#
# Returns:
#   bool: True if Ollama is running, False if not
# -----------------------------------------------------------------------------
def check_ollama_running() -> bool:

    try:
        # Ollama has a simple /api/tags endpoint that lists installed models
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return response.status_code == 200

    except requests.exceptions.ConnectionError:
        # Ollama server is not running
        return False

    except requests.exceptions.Timeout:
        # Ollama took too long to respond
        return False


# -----------------------------------------------------------------------------
# get_installed_models()
# -----------------------------------------------------------------------------
# Returns a list of Gemma/LLM models currently installed on this machine.
# Used in the UI to show the user which models are available.
#
# Returns:
#   list[str]: model names like ["gemma3:1b", "gemma3:4b"]
# -----------------------------------------------------------------------------
def get_installed_models() -> list:

    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)

        if response.status_code == 200:
            data = response.json()
            # Extract just the model names from Ollama's response
            models = [model["name"] for model in data.get("models", [])]
            return models
        else:
            return []

    except Exception:
        return []


# -----------------------------------------------------------------------------
# send_prompt()
# -----------------------------------------------------------------------------
# Sends a structured Tamil prompt to Gemma and returns the response.
#
# Parameters:
#   structured_prompt (str): the full Tamil prompt built by prompt_builder.py
#   model (str): which Gemma model to use (default: OLLAMA_MODEL)
#   temperature (float): creativity of response
#                        0.1 = very focused/factual
#                        0.7 = balanced (default)
#                        1.0 = very creative
#   max_tokens (int): maximum length of Gemma's response
#
# Returns:
#   dict with keys:
#     "success" (bool): whether the call worked
#     "response" (str): Gemma's Tamil response text
#     "time_taken" (float): seconds taken to generate response
#     "error" (str): error message if success is False
# -----------------------------------------------------------------------------
def send_prompt(
    structured_prompt: str,
    model: str = OLLAMA_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> dict:

    # Step 1: Check if Ollama is even running before trying
    if not check_ollama_running():
        return {
            "success": False,
            "response": "",
            "time_taken": 0,
            "error": (
                "Ollama server கிடைக்கவில்லை!\n"
                "PowerShell-ல 'ollama serve' command run பண்ணுங்க."
            ),
        }

    # Step 2: Build the request payload for Ollama's /api/generate endpoint
    payload = {
        "model": model,
        "prompt": structured_prompt,
        "system": SYSTEM_PROMPT,
        "stream": False,           # we want the full response at once, not streamed
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }

    # Step 3: Send the request and track time
    start_time = time.time()

    try:
        response = requests.post(
            url=f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=120,    # give Gemma up to 2 minutes to respond
        )

        end_time = time.time()
        time_taken = round(end_time - start_time, 2)

        # Step 4: Check if the request was successful
        if response.status_code == 200:
            data = response.json()
            gemma_response = data.get("response", "").strip()

            return {
                "success": True,
                "response": gemma_response,
                "time_taken": time_taken,
                "error": "",
            }

        else:
            # Ollama returned an error status code
            return {
                "success": False,
                "response": "",
                "time_taken": time_taken,
                "error": f"Ollama error: HTTP {response.status_code} — {response.text}",
            }

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "response": "",
            "time_taken": 0,
            "error": (
                "Gemma respond பண்ண 2 minutes-க்கும் மேல் ஆச்சு. "
                "Smaller model try பண்ணுங்க (gemma3:1b)."
            ),
        }

    except Exception as e:
        return {
            "success": False,
            "response": "",
            "time_taken": 0,
            "error": f"Unexpected error: {str(e)}",
        }


# -----------------------------------------------------------------------------
# send_raw_prompt()
# -----------------------------------------------------------------------------
# Sends an UNSTRUCTURED raw Tamil prompt (no tags) to Gemma.
# This is used in the comparison/benchmark view — to show how badly
# Gemma responds WITHOUT the structured framework.
#
# Parameters and return value: same as send_prompt()
# -----------------------------------------------------------------------------
def send_raw_prompt(raw_prompt: str, model: str = OLLAMA_MODEL) -> dict:

    # Raw prompt uses a simpler system message — no structure guidance
    payload = {
        "model": model,
        "prompt": raw_prompt,
        "system": "You are a helpful assistant. Answer the user's question.",
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 1024,
        },
    }

    start_time = time.time()

    try:
        response = requests.post(
            url=f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=120,
        )

        end_time = time.time()
        time_taken = round(end_time - start_time, 2)

        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "response": data.get("response", "").strip(),
                "time_taken": time_taken,
                "error": "",
            }
        else:
            return {
                "success": False,
                "response": "",
                "time_taken": time_taken,
                "error": f"HTTP {response.status_code}",
            }

    except Exception as e:
        return {
            "success": False,
            "response": "",
            "time_taken": 0,
            "error": str(e),
        }


# -----------------------------------------------------------------------------
# QUICK TEST — run this file directly to verify Ollama connection
# Usage: python src/gemma_client.py
# -----------------------------------------------------------------------------
if __name__ == "__main__":

    print("=" * 60)
    print("Gemma Client — Connection Test")
    print("=" * 60)

    # Test 1: Is Ollama running?
    print("\n[TEST 1] Checking if Ollama is running...")
    if check_ollama_running():
        print("  Ollama is running!")
    else:
        print("  Ollama is NOT running. Run 'ollama serve' first.")
        exit(1)

    # Test 2: What models are installed?
    print("\n[TEST 2] Installed models:")
    models = get_installed_models()
    for m in models:
        print(f"  - {m}")

    # Test 3: Send a simple Tamil prompt
    print("\n[TEST 3] Sending test prompt to Gemma...")
    test_prompt = """பாத்திரம்: நீ ஒரு ஆசிரியர்
பணி: Python என்றால் என்ன என்று ஒரே வரியில் சொல்லு
தொனி: பேச்சு தமிழ்"""

    print(f"  Prompt:\n{test_prompt}\n")
    result = send_prompt(test_prompt)

    if result["success"]:
        print(f"  Response: {result['response']}")
        print(f"  Time taken: {result['time_taken']}s")
    else:
        print(f"  Error: {result['error']}")

    print("\n" + "=" * 60)
    print("gemma_client.py test complete!")
    print("=" * 60)
