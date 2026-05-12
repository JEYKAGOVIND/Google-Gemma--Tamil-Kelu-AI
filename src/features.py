# =============================================================================
# features.py
# -----------------------------------------------------------------------------
# All feature modules for the கேளு AI app:
#   1. Auto Tag Detector     — detect intent from raw Tamil and suggest tags
#   2. Tanglish Converter    — convert Tanglish (Tamil in English letters) to Tamil
#   3. Prompt History        — save / load / delete past prompts (JSON file)
#   4. Community Prompts     — shared prompt board (local JSON store)
#   5. Response Utils        — copy text, download as text, share as link
#   6. Voice Input JS        — browser speech-to-text snippet (injected via HTML)
#   7. Benchmark Scorer      — score response quality using heuristics
# =============================================================================

import json
import os
import re
import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
DATA_DIR          = Path("data")
HISTORY_FILE      = DATA_DIR / "prompt_history.json"
COMMUNITY_FILE    = DATA_DIR / "community_prompts.json"

DATA_DIR.mkdir(exist_ok=True)


# =============================================================================
# 1. AUTO TAG DETECTOR
# =============================================================================
# Analyses raw Tamil / Tanglish input and suggests which tags to fill.
# Uses simple keyword + pattern matching (no external model needed).
# Returns a dict of suggested tag values.

# Keyword banks — extend these freely
_ROLE_KEYWORDS = {
    "மருத்துவர்":  ["நோய்", "வலி", "மருந்து", "doctor", "health", "உடல்", "symptom", "fever", "காய்ச்சல்"],
    "ஆசிரியர்":   ["படிப்பு", "exam", "study", "கணக்கு", "math", "science", "school", "college", "marks"],
    "வேளாண்மை நிபுணர்": ["விவசாயம்", "பயிர்", "நிலம்", "farm", "crop", "seed", "fertilizer", "soil"],
    "HR expert":   ["resume", "job", "interview", "வேலை", "salary", "work", "career", "நேர்காணல்"],
    "financial advisor": ["money", "பணம்", "loan", "savings", "invest", "bank", "கடன்", "சேமிப்பு"],
    "govt scheme expert": ["scheme", "government", "அரசு", "apply", "subsidy", "yojana", "benefit"],
    "legal advisor": ["law", "சட்டம்", "case", "court", "rights", "complaint", "FIR", "police"],
}

_FORMAT_HINTS = {
    "steps-ல":     ["எப்படி", "how", "steps", "process", "procedure", "வழிமுறை"],
    "points-ல":    ["list", "points", "items", "top", "best", "reasons", "காரணங்கள்"],
    "table-ல":     ["compare", "difference", "vs", "ஒப்பிடு", "table", "chart"],
    "explanation": ["என்ன", "what is", "explain", "விளக்கு", "meaning", "பொருள்"],
    "week-wise":   ["plan", "schedule", "week", "month", "calendar", "daily", "routine"],
}

_TONE_HINTS = {
    "பேச்சு தமிழ், easy words":       ["simple", "easy", "basic", "beginner", "புரியும்படி"],
    "Formal English":                  ["english", "professional", "formal", "corporate", "official"],
    "எழுத்து தமிழ், formal":           ["formal", "official", "government", "letter", "கடிதம்"],
    "friendly, தமிழ்-English mix":     ["friendly", "casual", "mix", "fun", "informal"],
}

def detect_tags(raw_input: str) -> dict:
    """
    Given raw Tamil / Tanglish input, return suggested tag values as a dict.
    Keys: role, context, task, format, tone, constraint
    Values are strings (empty string = not detected)
    """
    text = raw_input.lower()
    suggestions = {
        "role": "", "context": "", "task": raw_input.strip(),
        "format": "", "tone": "", "constraint": "",
    }

    # Detect role
    for role, keywords in _ROLE_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            suggestions["role"] = f"நீ ஒரு {role}"
            break

    # Detect format
    for fmt, keywords in _FORMAT_HINTS.items():
        if any(kw in text for kw in keywords):
            suggestions["format"] = fmt
            break

    # Detect tone
    for tone, keywords in _TONE_HINTS.items():
        if any(kw in text for kw in keywords):
            suggestions["tone"] = tone
            break
    if not suggestions["tone"]:
        # Default: if input has Tamil script, suggest Tamil tone
        if re.search(r'[\u0B80-\u0BFF]', raw_input):
            suggestions["tone"] = "பேச்சு தமிழ், easy words"

    # Detect word count constraint from phrases like "100 words", "50 words"
    wc_match = re.search(r'(\d+)\s*words?', text)
    if wc_match:
        suggestions["constraint"] = f"{wc_match.group(1)} words மட்டும்"

    return suggestions


# =============================================================================
# 2. TANGLISH CONVERTER
# =============================================================================
# Converts common Tanglish words (Tamil typed in English) to Tamil script.
# This is a starter dictionary — works for the most common words.
# For production, use a library like `indic-transliteration`.

TANGLISH_MAP = {
    "vanakkam": "வணக்கம்",
    "enna":     "என்ன",
    "sollu":    "சொல்லு",
    "vilakku":  "விளக்கு",
    "padippu":  "படிப்பு",
    "maruthuvam": "மருத்துவம்",
    "vivasayam": "விவசாயம்",
    "velaai":   "வேலை",
    "panam":    "பணம்",
    "govt":     "அரசு",
    "help":     "உதவி",
    "pannunga": "பண்ணுங்க",
    "solunga":  "சொல்லுங்க",
    "theriyum": "தெரியும்",
    "theriyala": "தெரியல",
    "kastam":   "கஷ்டம்",
    "easy":     "எளிமை",
    "naan":     "நான்",
    "nee":      "நீ",
    "avan":     "அவன்",
    "aval":     "அவள்",
    "avanga":   "அவங்க",
    "yaar":     "யார்",
    "enge":     "எங்கே",
    "eppo":     "எப்போ",
    "eppadi":   "எப்படி",
    "yenum":    "ஏன்",
    "paaru":    "பாரு",
    "vaanga":   "வாங்க",
    "poi":      "போய்",
    "va":       "வா",
}

def convert_tanglish(text: str) -> str:
    """
    Replace known Tanglish words with Tamil script equivalents.
    Word-boundary aware — won't replace substrings.
    Returns the partially-converted string.
    """
    words = text.split()
    converted = []
    changed = 0
    for word in words:
        clean = word.lower().strip(".,!?;:")
        if clean in TANGLISH_MAP:
            converted.append(TANGLISH_MAP[clean])
            changed += 1
        else:
            converted.append(word)
    return " ".join(converted), changed


# =============================================================================
# 3. PROMPT HISTORY
# =============================================================================
# Saves each submitted prompt + response to a local JSON file.
# Supports: save, load all, delete by id, clear all.

def _load_history() -> list:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []

def _save_history(data: list):
    HISTORY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def history_add(tags: dict, structured_prompt: str, response: str, model: str = ""):
    """Add a new history entry."""
    data = _load_history()
    entry = {
        "id":       len(data) + 1,
        "time":     datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "task":     tags.get("task", "")[:80],
        "domain":   _guess_domain(tags),
        "tags":     tags,
        "prompt":   structured_prompt,
        "response": response,
        "model":    model,
        "score":    0,     # user can rate later
    }
    data.insert(0, entry)
    data = data[:100]   # keep last 100 entries
    _save_history(data)

def history_get_all() -> list:
    return _load_history()

def history_delete(entry_id: int):
    data = [e for e in _load_history() if e["id"] != entry_id]
    _save_history(data)

def history_clear():
    _save_history([])

def history_rate(entry_id: int, score: int):
    """Rate a history entry 1–5."""
    data = _load_history()
    for e in data:
        if e["id"] == entry_id:
            e["score"] = score
            break
    _save_history(data)

def _guess_domain(tags: dict) -> str:
    text = " ".join(tags.values()).lower()
    if any(k in text for k in ["மருத்துவர்", "doctor", "health", "நோய்"]): return "health"
    if any(k in text for k in ["ஆசிரியர்", "exam", "study", "school"]): return "education"
    if any(k in text for k in ["விவசாயம்", "farm", "crop", "பயிர்"]): return "agriculture"
    if any(k in text for k in ["resume", "job", "interview", "வேலை"]): return "jobs"
    if any(k in text for k in ["scheme", "govt", "government", "அரசு"]): return "government"
    if any(k in text for k in ["money", "loan", "bank", "பணம்"]): return "finance"
    return "general"


# =============================================================================
# 4. COMMUNITY PROMPTS
# =============================================================================
# A local shared prompt board. In production, replace with a database.
# Users can submit prompts and upvote others.

STARTER_COMMUNITY = [
    {
        "id": 1, "author": "Meena S", "time": "2025-01-10 09:15",
        "title": "Best exam prep prompt",
        "task": "Board exam-க்கு ஒரு மாத study plan கொடு",
        "tags": {"role":"நீ ஒரு ஆசிரியர்","context":"10th class Tamil medium","task":"1 month study plan for board exam","format":"week-by-week schedule","tone":"motivating Tamil","constraint":"8hrs/day max"},
        "upvotes": 42, "domain": "education",
    },
    {
        "id": 2, "author": "Ravi K", "time": "2025-01-11 14:30",
        "title": "Tomato farming guide",
        "task": "Tomato payer organic farming guide",
        "tags": {"role":"வேளாண்மை நிபுணர்","context":"Coimbatore, 1 acre, first time farmer","task":"Tomato organic farming step-by-step guide","format":"monthly calendar","tone":"village Tamil","constraint":"organic only, no chemicals"},
        "upvotes": 38, "domain": "agriculture",
    },
    {
        "id": 3, "author": "Priya M", "time": "2025-01-12 11:00",
        "title": "Diabetes diet Tamil",
        "task": "Diabetes patient-க்கு Tamil food diet plan",
        "tags": {"role":"Nutritionist","context":"South Indian, diabetes type 2","task":"Weekly diet plan for diabetes","format":"7-day table","tone":"simple Tamil","constraint":"local south Indian foods only"},
        "upvotes": 35, "domain": "health",
    },
    {
        "id": 4, "author": "Kumar A", "time": "2025-01-13 16:45",
        "title": "IT fresher resume",
        "task": "Computer science fresher resume summary",
        "tags": {"role":"HR expert","context":"CS 2024 graduate Chennai","task":"Write professional resume summary","format":"3-4 sentences","tone":"Formal English","constraint":"no salary, fresher-friendly"},
        "upvotes": 29, "domain": "jobs",
    },
    {
        "id": 5, "author": "Lakshmi R", "time": "2025-01-14 08:20",
        "title": "PM Kisan scheme guide",
        "task": "PM Kisan scheme eligibility and application",
        "tags": {"role":"Govt scheme expert","context":"Small farmer Tamil Nadu","task":"PM Kisan scheme details and how to apply","format":"3 clear sections","tone":"Simple village Tamil","constraint":"Tamil Nadu specific info"},
        "upvotes": 24, "domain": "government",
    },
]

def _load_community() -> list:
    if COMMUNITY_FILE.exists():
        try:
            return json.loads(COMMUNITY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return STARTER_COMMUNITY.copy()
    # First run: seed with starter prompts
    _save_community(STARTER_COMMUNITY.copy())
    return STARTER_COMMUNITY.copy()

def _save_community(data: list):
    COMMUNITY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def community_get_all(sort_by: str = "upvotes") -> list:
    data = _load_community()
    if sort_by == "upvotes":
        return sorted(data, key=lambda x: x["upvotes"], reverse=True)
    elif sort_by == "newest":
        return sorted(data, key=lambda x: x["time"], reverse=True)
    return data

def community_upvote(prompt_id: int):
    data = _load_community()
    for p in data:
        if p["id"] == prompt_id:
            p["upvotes"] += 1
            break
    _save_community(data)

def community_submit(author: str, title: str, tags: dict) -> bool:
    data = _load_community()
    new_id = max((p["id"] for p in data), default=0) + 1
    data.insert(0, {
        "id":      new_id,
        "author":  author or "Anonymous",
        "time":    datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "title":   title,
        "task":    tags.get("task", ""),
        "tags":    tags,
        "upvotes": 0,
        "domain":  _guess_domain(tags),
    })
    _save_community(data)
    return True


# =============================================================================
# 5. RESPONSE UTILS
# =============================================================================

def format_response_for_download(tags: dict, prompt: str, response: str) -> str:
    """Format a complete prompt+response as plain text for download."""
    lines = [
        "=" * 60,
        "கேளு AI — Tamil Prompt Framework",
        f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "=" * 60,
        "",
        "STRUCTURED PROMPT:",
        "-" * 40,
        prompt,
        "",
        "RESPONSE:",
        "-" * 40,
        response,
        "",
        "=" * 60,
    ]
    return "\n".join(lines)

def make_shareable_text(tags: dict) -> str:
    """Create a shareable text version of the prompt tags."""
    lines = ["🗣️ கேளு AI Tamil Prompt:", ""]
    from prompt_builder import TAMIL_TAGS
    for key, tam in TAMIL_TAGS.items():
        val = tags.get(key, "").strip()
        if val:
            lines.append(f"{tam}: {val}")
    lines += ["", "Try it: github.com/your-repo/kelu-ai"]
    return "\n".join(lines)


# =============================================================================
# 6. VOICE INPUT HTML SNIPPET
# =============================================================================
# Injects a browser speech-recognition button.
# When user clicks the mic and speaks, the text is shown in a Streamlit
# text_area via JS→Python communication (we use a workaround with URL params
# since Streamlit doesn't support direct JS callbacks easily).

VOICE_INPUT_JS = """
<div style="display:flex;align-items:center;gap:10px;margin:8px 0;">
  <button id="mic-btn" onclick="startVoice()"
    style="background:#6c47ff;color:#fff;border:none;border-radius:50%;
           width:40px;height:40px;font-size:18px;cursor:pointer;
           display:flex;align-items:center;justify-content:center;">
    🎤
  </button>
  <span id="mic-status" style="font-size:13px;color:#888;">
    Mic click பண்ணி தமிழில் பேசுங்க
  </span>
  <div id="voice-result"
    style="display:none;background:#f0f0f0;padding:8px 12px;
           border-radius:8px;font-size:13px;flex:1;
           font-family:'Noto Sans Tamil',sans-serif;">
  </div>
</div>
<script>
function startVoice() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    document.getElementById('mic-status').textContent = 'Browser speech API support இல்ல. Chrome use பண்ணுங்க.';
    return;
  }
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  const rec = new Rec();
  rec.lang = 'ta-IN';   // Tamil India
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  document.getElementById('mic-btn').textContent = '⏹️';
  document.getElementById('mic-status').textContent = 'கேட்கிறேன்...';
  rec.start();
  rec.onresult = function(event) {
    const text = event.results[0][0].transcript;
    document.getElementById('voice-result').style.display = 'block';
    document.getElementById('voice-result').textContent = '🎤 ' + text;
    document.getElementById('mic-status').textContent = 'பேச்சு கேட்டது! Copy பண்ணி Task field-ல paste பண்ணுங்க.';
    document.getElementById('mic-btn').textContent = '🎤';
    // Try to auto-fill if Streamlit text area is accessible
    try {
      const areas = window.parent.document.querySelectorAll('textarea');
      areas.forEach(a => { if (a.placeholder && a.placeholder.includes('செய்யணும்')) { a.value = text; a.dispatchEvent(new Event('input', {bubbles:true})); } });
    } catch(e) {}
  };
  rec.onerror = function(e) {
    document.getElementById('mic-status').textContent = 'Error: ' + e.error;
    document.getElementById('mic-btn').textContent = '🎤';
  };
}
</script>
"""


# =============================================================================
# 7. BENCHMARK SCORER
# =============================================================================
# Heuristic-based scoring — no external model needed.
# Scores 1–5 on: length, Tamil presence, structure, relevance.

def score_response(response: str, tags: dict) -> dict:
    """
    Score a model response on 4 dimensions, each 1–5.
    Returns dict with individual scores + overall average.
    """
    scores = {}

    # 1. Length adequacy (short responses = lower score)
    words = len(response.split())
    if   words < 20:  scores["length"] = 1
    elif words < 50:  scores["length"] = 2
    elif words < 100: scores["length"] = 3
    elif words < 200: scores["length"] = 4
    else:             scores["length"] = 5

    # 2. Tamil script presence (more Tamil = better for this app)
    tamil_chars = len(re.findall(r'[\u0B80-\u0BFF]', response))
    ratio = tamil_chars / max(len(response), 1)
    if   ratio > 0.4:  scores["tamil_presence"] = 5
    elif ratio > 0.2:  scores["tamil_presence"] = 4
    elif ratio > 0.1:  scores["tamil_presence"] = 3
    elif ratio > 0.02: scores["tamil_presence"] = 2
    else:              scores["tamil_presence"] = 1

    # 3. Structure (numbered lists, bullets, newlines = structured)
    has_numbers = bool(re.search(r'\n\s*\d+[\.\)]\s', response))
    has_bullets = bool(re.search(r'\n\s*[-•*]\s', response))
    has_sections = response.count('\n') > 3
    struct_score = 2 + (2 if has_numbers or has_bullets else 0) + (1 if has_sections else 0)
    scores["structure"] = min(struct_score, 5)

    # 4. Task keyword overlap (response contains words from task)
    task_words = set(tags.get("task","").lower().split())
    resp_words = set(response.lower().split())
    overlap = len(task_words & resp_words) / max(len(task_words), 1)
    if   overlap > 0.5:  scores["relevance"] = 5
    elif overlap > 0.3:  scores["relevance"] = 4
    elif overlap > 0.15: scores["relevance"] = 3
    elif overlap > 0.05: scores["relevance"] = 2
    else:                scores["relevance"] = 1

    scores["overall"] = round(sum(scores.values()) / 4, 2)
    return scores
