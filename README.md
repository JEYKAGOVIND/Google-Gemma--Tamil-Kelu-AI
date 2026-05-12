# Google-Gemma--Tamil-Kelu-AI
கேளு AI — Tamil Structured Prompt Framework for Gemma 4. Helps 80M Tamil speakers prompt AI effectively using 6 structured Tamil tags. Built for Google DeepMind Gemma 4 Good Hackathon.
# கேளு AI — Tamil Structured Prompt Framework

**First standardized Tamil prompt framework for LLMs**  
Built for the [Gemma 4 Good Hackathon](https://kaggle.com/competitions/gemma-4-good-hackathon) · Digital Equity & Inclusivity Track

---

## The Problem

Tamil speakers get poor results from AI because they prompt informally:  
> "நீரிழிவு நோய் என்ன சொல்லு"

English users get great results because they use structure:  
> Role: You are a doctor. Task: Explain diabetes simply. Format: 3 bullet points.

**No standardized Tamil prompt structure existed — until now.**

---

## The Solution — 6 Tamil Prompt Tags

| Tag | Tamil | Meaning |
|-----|-------|---------|
| Role | பாத்திரம் | Who the AI should be |
| Context | சூழல் | Background info |
| Task | பணி | What to do (required) |
| Format | வடிவம் | How to respond |
| Tone | தொனி | Language style |
| Constraint | வரம்பு | Limits |

**Example structured Tamil prompt:**
பாத்திரம்: நீ ஒரு மருத்துவர்.
சூழல்: நான் 45 வயது, சர்க்கரை நோய் உள்ளது.
பணி: நீரிழிவு நோயை எளிமையாக விளக்கு.
வடிவம்: 5 புள்ளிகளில்.
தொனி: பேச்சு தமிழ்.
வரம்பு: 200 words மட்டும்.
## Architecture
Tamil user input
↓
Tamil Prompt Structuring Engine (prompt_builder.py)
↓
Gemma 4 via Ollama (gemma_client.py)
↓
Tamil response

---

## How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Install and start Ollama
ollama serve
ollama pull gemma3:4b

# 3. Run the app
streamlit run app.py
```

---

## Benchmarks

Structured prompts outperformed raw Tamil prompts across 50+ test pairs.  
See `benchmarks/results.csv` for full results.

---

## Track

**Digital Equity & Inclusivity** — Breaking language barriers for 80 million Tamil speakers worldwide.
