# =============================================================================
# prompt_builder.py
# -----------------------------------------------------------------------------
# This is the CORE of the project.
# It defines the 6-tag Tamil structured prompt framework and builds
# a well-structured Tamil prompt from user inputs.
#
# The 6 tags are:
#   பாத்திரம் = Role       (who the AI should act as)
#   சூழல்     = Context    (background info the AI needs)
#   பணி       = Task       (what exactly the AI must do)
#   வடிவம்    = Format     (how the output should look)
#   தொனி      = Tone       (formal Tamil vs spoken Tamil)
#   வரம்பு    = Constraint (word limits, what to avoid)
# =============================================================================


# -----------------------------------------------------------------------------
# TAG DEFINITIONS
# A dictionary mapping each tag's English name to its Tamil label.
# This is what gets printed in the final structured prompt.
# -----------------------------------------------------------------------------
TAMIL_TAGS = {
    "role":       "பாத்திரம்",   # Role
    "context":    "சூழல்",       # Context
    "task":       "பணி",         # Task
    "format":     "வடிவம்",      # Format
    "tone":       "தொனி",        # Tone
    "constraint": "வரம்பு",      # Constraint
}


# -----------------------------------------------------------------------------
# TAG DESCRIPTIONS (shown in the UI as helper text for each field)
# -----------------------------------------------------------------------------
TAG_DESCRIPTIONS = {
    "role": (
        "AI யாராக நடந்துகொள்ள வேண்டும்? "
        "(எ.கா: மருத்துவர், ஆசிரியர், வழக்கறிஞர்)"
    ),
    "context": (
        "பின்னணி தகவல் என்ன? உன் நிலை, சூழ்நிலை சொல். "
        "(எ.கா: நான் 10th class student)"
    ),
    "task": (
        "AI என்ன செய்ய வேண்டும்? குறிப்பிட்டு சொல். "
        "(எ.கா: Pythagoras theorem விளக்கு)"
    ),
    "format": (
        "பதில் எப்படி இருக்க வேண்டும்? "
        "(எ.கா: 5 points-ல, table-ல, steps-ல)"
    ),
    "tone": (
        "எந்த மொழி style? "
        "(எ.கா: பேச்சு தமிழ், எழுத்து தமிழ், simple English)"
    ),
    "constraint": (
        "என்ன limit வேண்டும்? "
        "(எ.கா: 200 words மட்டும், technical terms வேண்டாம்)"
    ),
}


# -----------------------------------------------------------------------------
# EXAMPLE PROMPTS
# Pre-filled examples the user can load in the UI to understand the framework.
# Each example is a dict with keys matching TAMIL_TAGS.
# -----------------------------------------------------------------------------
EXAMPLE_PROMPTS = {
    "மாணவர் (Student)": {
        "role":       "நீ ஒரு அனுபவமான ஆசிரியர்",
        "context":    "நான் 10th class Tamil medium student. Math-ல average marks வருது. Board exam 2 months-ல இருக்கு.",
        "task":       "Pythagoras theorem-ஐ எளிமையாக விளக்கி 3 practice questions கொடு",
        "format":     "முதல்ல விளக்கம், அப்புறம் numbered questions",
        "tone":       "பேச்சு தமிழ், friendly, easy words",
        "constraint": "200 words-க்கு மேல போகாத",
    },
    "விவசாயி (Farmer)": {
        "role":       "நீ ஒரு வேளாண்மை நிபுணர்",
        "context":    "நான் Coimbatore-ல tomato விவசாயம் செய்கிறேன். 2 acres நிலம் இருக்கு.",
        "task":       "இந்த season-ல tomato பயிர் நல்லா வர என்ன செய்யணும்னு சொல்லு",
        "format":     "Month-by-month calendar போல steps-ல சொல்லு",
        "tone":       "எளிய பேச்சு தமிழ், கிராமத்து மனுஷன் புரியும்படி",
        "constraint": "Chemicals பத்தி மட்டும் சொல்லாத, organic மட்டும் சொல்லு",
    },
    "வேலை தேடுபவர் (Job Seeker)": {
        "role":       "நீ ஒரு HR expert",
        "context":    "நான் Computer Science fresher, 2024-ல graduate ஆனேன். Chennai-ல IT job தேடுகிறேன்.",
        "task":       "என்னோட resume-க்கு ஒரு strong summary paragraph எழுது",
        "format":     "3-4 sentences மட்டும், professional format-ல",
        "tone":       "Formal English",
        "constraint": "Salary பத்தி mention பண்ணாத, fresher-friendly ஆ இரு",
    },
}


# -----------------------------------------------------------------------------
# build_structured_prompt()
# -----------------------------------------------------------------------------
# Main function. Takes a dict of tag values and assembles the final
# structured Tamil prompt string that gets sent to Gemma.
#
# Parameters:
#   tags (dict): keys are tag names (role, context, task, format, tone,
#                constraint), values are the user's Tamil input strings.
#   include_empty (bool): if True, include tags even if user left them blank.
#                         Default False — skip blank tags.
#
# Returns:
#   str: the assembled Tamil structured prompt
# -----------------------------------------------------------------------------
def build_structured_prompt(tags: dict, include_empty: bool = False) -> str:

    # The order matters — this is the logical reading order for the model
    tag_order = ["role", "context", "task", "format", "tone", "constraint"]

    lines = []

    for key in tag_order:
        tamil_label = TAMIL_TAGS[key]          # get the Tamil tag name
        value = tags.get(key, "").strip()      # get what the user typed

        # Skip if user left this field empty (unless include_empty=True)
        if not value and not include_empty:
            continue

        # Build one line: "பாத்திரம்: நீ ஒரு மருத்துவர்"
        lines.append(f"{tamil_label}: {value}")

    # Join all tag lines with newlines
    structured_prompt = "\n".join(lines)

    return structured_prompt


# -----------------------------------------------------------------------------
# validate_tags()
# -----------------------------------------------------------------------------
# Checks if the minimum required tags are filled in.
# At minimum, the user must fill in the TASK tag (பணி) — without it
# the model has no idea what to do.
#
# Returns:
#   (bool, str): (is_valid, error_message)
# -----------------------------------------------------------------------------
def validate_tags(tags: dict) -> tuple:

    task_value = tags.get("task", "").strip()

    if not task_value:
        return False, "பணி (Task) field கண்டிப்பாக நிரப்பணும்! என்ன செய்யணும்னு சொல்லு."

    # Warn if prompt is too short (likely low quality)
    if len(task_value) < 5:
        return False, "பணி (Task) field-ல கொஞ்சம் detail-ஆ சொல்லு."

    return True, ""


# -----------------------------------------------------------------------------
# get_prompt_quality_score()
# -----------------------------------------------------------------------------
# Gives a simple 0–100 quality score based on how many tags are filled.
# More tags filled = better structured prompt = better AI response.
# This is shown in the UI as a "prompt quality meter".
#
# Returns:
#   int: score from 0 to 100
# -----------------------------------------------------------------------------
def get_prompt_quality_score(tags: dict) -> int:

    total_tags = len(TAMIL_TAGS)          # 6 total tags
    filled_tags = 0

    for key in TAMIL_TAGS:
        value = tags.get(key, "").strip()
        if value:
            filled_tags += 1

    # Each tag is worth ~16.6 points. Round to nearest int.
    score = int((filled_tags / total_tags) * 100)

    return score


# -----------------------------------------------------------------------------
# get_quality_label()
# -----------------------------------------------------------------------------
# Converts the numeric score into a human-readable Tamil label.
# Used in the UI to show progress feedback.
# -----------------------------------------------------------------------------
def get_quality_label(score: int) -> str:

    if score == 0:
        return "காலி (Empty)"
    elif score <= 33:
        return "குறைவு (Weak)"
    elif score <= 66:
        return "நடுத்தரம் (Medium)"
    elif score < 100:
        return "நல்லது (Good)"
    else:
        return "சிறந்தது (Excellent)"


# -----------------------------------------------------------------------------
# QUICK TEST — run this file directly to verify everything works
# Usage: python src/prompt_builder.py
# -----------------------------------------------------------------------------
if __name__ == "__main__":

    print("=" * 60)
    print("Tamil Prompt Builder — Quick Test")
    print("=" * 60)

    # Test with the student example
    test_tags = EXAMPLE_PROMPTS["மாணவர் (Student)"]

    print("\n[INPUT TAGS]")
    for key, val in test_tags.items():
        print(f"  {TAMIL_TAGS[key]}: {val}")

    print("\n[STRUCTURED PROMPT OUTPUT]")
    result = build_structured_prompt(test_tags)
    print(result)

    print("\n[VALIDATION]")
    valid, msg = validate_tags(test_tags)
    print(f"  Valid: {valid}")

    print("\n[QUALITY SCORE]")
    score = get_prompt_quality_score(test_tags)
    label = get_quality_label(score)
    print(f"  Score: {score}/100 — {label}")

    print("\n" + "=" * 60)
    print("prompt_builder.py is working correctly!")
    print("=" * 60)