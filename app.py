# =============================================================================
# app.py
# -----------------------------------------------------------------------------
# This is the main Streamlit web app for the Tamil Prompt Framework.
# It provides a simple UI where Tamil users can:
#   1. Fill in the 6 structured Tamil prompt tags
#   2. Send the structured prompt to Gemma
#   3. See the response side-by-side with an unstructured prompt response
#   4. See a quality score for their prompt
#
# HOW TO RUN:
#   streamlit run app.py
# =============================================================================

import streamlit as st
import sys
import os

# Add the src/ folder to Python's path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from prompt_builder import (
    TAMIL_TAGS,
    TAG_DESCRIPTIONS,
    EXAMPLE_PROMPTS,
    build_structured_prompt,
    validate_tags,
    get_prompt_quality_score,
    get_quality_label,
)
from gemma_client import (
    check_ollama_running,
    get_installed_models,
    send_prompt,
    send_raw_prompt,
    OLLAMA_MODEL,
)


# =============================================================================
# PAGE CONFIGURATION
# Must be the first Streamlit command in the file
# =============================================================================
st.set_page_config(
    page_title="கேளு AI",
    page_icon="",
    layout="wide",          # use full screen width for side-by-side comparison
    initial_sidebar_state="expanded",
)


# =============================================================================
# CUSTOM CSS
# Light styling to make the Tamil text readable and the UI clean
# =============================================================================
st.markdown("""
<style>
    /* Make Tamil text slightly larger for readability */
    .tamil-text { font-size: 1.1rem; line-height: 1.8; }

    /* Style the structured prompt display box */
    .prompt-box {
        background-color: #f8f9fa;
        border-left: 4px solid #7F77DD;
        padding: 1rem;
        border-radius: 4px;
        font-family: monospace;
        white-space: pre-wrap;
    }

    /* Quality score color coding */
    .score-low    { color: #E24B4A; font-weight: bold; }
    .score-medium { color: #BA7517; font-weight: bold; }
    .score-good   { color: #1D9E75; font-weight: bold; }
    .score-great  { color: #534AB7; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# =============================================================================
# SIDEBAR — Configuration and Status
# =============================================================================
with st.sidebar:

    st.title("⚙️ Settings")

    # --- Ollama connection status ---
    st.subheader("Ollama Status")

    if check_ollama_running():
        st.success("Ollama running!")

        # Show installed models in a dropdown
        installed = get_installed_models()
        if installed:
            selected_model = st.selectbox(
                "Select Gemma model",
                options=installed,
                index=0,
                help="gemma3:1b is fastest. gemma3:4b is better quality."
            )
        else:
            st.warning("No models found. Run: ollama pull gemma3:1b")
            selected_model = OLLAMA_MODEL
    else:
        st.error("Ollama not running!")
        st.code("ollama serve", language="bash")
        st.info("Open a new PowerShell and run the command above.")
        selected_model = OLLAMA_MODEL

    st.divider()

    # --- Temperature slider ---
    st.subheader("Response Settings")

    temperature = st.slider(
        "Temperature (creativity)",
        min_value=0.1,
        max_value=1.0,
        value=0.7,
        step=0.1,
        help="Low = factual answers. High = creative answers."
    )

    st.divider()

    # --- About section ---
    st.subheader("About")
    st.markdown("""
    **தமிழ் கேளு AI Prompt Framework**

    Tamil users-க்கு structured prompts எழுத help பண்றோம்.

    6 tags:
    - **பாத்திரம்** — Role
    - **சூழல்** — Context
    - **பணி** — Task
    - **வடிவம்** — Format
    - **தொனி** — Tone
    - **வரம்பு** — Constraint

    Built for Google DeepMind Gemma Hackathon
    """)


# =============================================================================
# MAIN PAGE
# =============================================================================
st.title("தமிழ் கேளு AI")
st.markdown("**Tamil users-க்கு AI-யை சரியா பயன்படுத்த உதவும் tool**")
st.divider()


# =============================================================================
# SECTION 1 — Load Example (optional, helps new users understand the tags)
# =============================================================================
st.subheader("உதாரணம் load செய்க (Optional)")

col_ex1, col_ex2 = st.columns([2, 1])

with col_ex1:
    example_choice = st.selectbox(
        "ஒரு உதாரணம் தேர்வு செய்யுங்க:",
        options=["— தேர்வு செய்யுங்க —"] + list(EXAMPLE_PROMPTS.keys()),
        index=0,
    )

with col_ex2:
    load_example = st.button("உதாரணம் load செய்", use_container_width=True)

# When user clicks "load example", store it in session state
if load_example and example_choice != "— தேர்வு செய்யுங்க —":
    st.session_state["loaded_example"] = EXAMPLE_PROMPTS[example_choice]
    st.success(f"'{example_choice}' example loaded!")

# Retrieve loaded example from session state (or use empty defaults)
loaded = st.session_state.get("loaded_example", {})

st.divider()


# =============================================================================
# SECTION 2 — The 6 Tamil Prompt Tags (the main input form)
# =============================================================================
st.subheader("உங்கள் Prompt உருவாக்குங்க")
st.markdown("கீழே உள்ள fields-ல தமிழில் நிரப்புங்க. **பணி** field மட்டும் கட்டாயம்.")

# Create two columns for the tag inputs (3 tags on left, 3 on right)
left_col, right_col = st.columns(2)

with left_col:

    # Tag 1: Role (பாத்திரம்)
    role_value = st.text_input(
        label=f"1. {TAMIL_TAGS['role']} (Role)",
        value=loaded.get("role", ""),
        placeholder="எ.கா: நீ ஒரு மருத்துவர்",
        help=TAG_DESCRIPTIONS["role"],
    )

    # Tag 2: Context (சூழல்)
    context_value = st.text_area(
        label=f"2. {TAMIL_TAGS['context']} (Context)",
        value=loaded.get("context", ""),
        placeholder="எ.கா: நான் 10th class student, math weak",
        help=TAG_DESCRIPTIONS["context"],
        height=100,
    )

    # Tag 3: Task (பணி) — REQUIRED
    task_value = st.text_area(
        label=f"3. {TAMIL_TAGS['task']} (Task) *கட்டாயம்",
        value=loaded.get("task", ""),
        placeholder="எ.கா: Pythagoras theorem எளிமையாக விளக்கு",
        help=TAG_DESCRIPTIONS["task"],
        height=100,
    )

with right_col:

    # Tag 4: Format (வடிவம்)
    format_value = st.text_input(
        label=f"4. {TAMIL_TAGS['format']} (Format)",
        value=loaded.get("format", ""),
        placeholder="எ.கா: 5 points-ல, table-ல, steps-ல",
        help=TAG_DESCRIPTIONS["format"],
    )

    # Tag 5: Tone (தொனி)
    tone_value = st.text_input(
        label=f"5. {TAMIL_TAGS['tone']} (Tone)",
        value=loaded.get("tone", ""),
        placeholder="எ.கா: பேச்சு தமிழ், simple English",
        help=TAG_DESCRIPTIONS["tone"],
    )

    # Tag 6: Constraint (வரம்பு)
    constraint_value = st.text_input(
        label=f"6. {TAMIL_TAGS['constraint']} (Constraint)",
        value=loaded.get("constraint", ""),
        placeholder="எ.கா: 200 words மட்டும்",
        help=TAG_DESCRIPTIONS["constraint"],
    )

# Collect all tags into a dict for processing
user_tags = {
    "role":       role_value,
    "context":    context_value,
    "task":       task_value,
    "format":     format_value,
    "tone":       tone_value,
    "constraint": constraint_value,
}


# =============================================================================
# SECTION 3 — Prompt Quality Score (live feedback as user fills form)
# =============================================================================
score = get_prompt_quality_score(user_tags)
label = get_quality_label(score)

# Show progress bar and label
st.markdown(f"**Prompt Quality: {label} ({score}/100)**")
st.progress(score / 100)

st.divider()


# =============================================================================
# SECTION 4 — Show the Built Prompt Preview
# =============================================================================
built_prompt = build_structured_prompt(user_tags)

if built_prompt:
    with st.expander("உருவாக்கப்பட்ட Prompt பாருங்க (Preview)", expanded=False):
        st.code(built_prompt, language=None)


# =============================================================================
# SECTION 5 — Submit Button and Response
# =============================================================================
st.subheader("Gemma-விடம் கேளுங்க")

# Two buttons side by side:
# Button 1: Structured prompt (with our framework)
# Button 2: Raw prompt (without framework — for comparison)
btn_col1, btn_col2 = st.columns(2)

with btn_col1:
    submit_structured = st.button(
        "Structured Prompt அனுப்பு",
        type="primary",
        use_container_width=True,
        help="6 tags-உடன் structured-ஆக Gemma-விடம் கேளுங்க"
    )

with btn_col2:
    submit_raw = st.button(
        "Raw Prompt அனுப்பு (Compare)",
        use_container_width=True,
        help="Tags இல்லாமல் just task மட்டும் அனுப்பி compare பாருங்க"
    )


# =============================================================================
# HANDLE STRUCTURED PROMPT SUBMISSION
# =============================================================================
if submit_structured:

    # Validate that at minimum the task field is filled
    is_valid, error_msg = validate_tags(user_tags)

    if not is_valid:
        st.error(error_msg)

    else:
        # Build the structured prompt
        structured_prompt = build_structured_prompt(user_tags)

        # Show a spinner while waiting for Gemma
        with st.spinner("Gemma யோசிக்குது... கொஞ்சம் wait பண்ணுங்க"):
            result = send_prompt(
                structured_prompt=structured_prompt,
                model=selected_model,
                temperature=temperature,
            )

        # Display result
        if result["success"]:
            st.success(f"Response in {result['time_taken']}s")

            st.markdown("### Structured Prompt Response")
            st.markdown("**(6 tags உடன் — இது நம்ம framework)**")

            # Show the prompt that was sent
            with st.expander("அனுப்பிய prompt"):
                st.code(structured_prompt, language=None)

            # Show Gemma's response
            st.markdown(result["response"])

        else:
            st.error(f"Error: {result['error']}")


# =============================================================================
# HANDLE RAW PROMPT SUBMISSION (comparison mode)
# =============================================================================
if submit_raw:

    raw_task = user_tags.get("task", "").strip()

    if not raw_task:
        st.error("பணி (Task) field-ல என்னாவது type பண்ணுங்க first!")

    else:
        # Show side-by-side comparison
        st.markdown("### Comparison: Structured vs Raw")
        st.markdown("இடது: நம்ம framework | வலது: Raw prompt (tags இல்லாம)")

        comp_col1, comp_col2 = st.columns(2)

        # --- Left: Structured ---
        with comp_col1:
            st.markdown("**Structured (Framework)**")
            structured_prompt = build_structured_prompt(user_tags)

            with st.spinner("Structured response..."):
                structured_result = send_prompt(
                    structured_prompt=structured_prompt,
                    model=selected_model,
                    temperature=temperature,
                )

            if structured_result["success"]:
                st.info(f"Time: {structured_result['time_taken']}s")
                st.markdown(structured_result["response"])
            else:
                st.error(structured_result["error"])

        # --- Right: Raw ---
        with comp_col2:
            st.markdown("**Raw (No Framework)**")

            with st.spinner("Raw response..."):
                raw_result = send_raw_prompt(
                    raw_prompt=raw_task,
                    model=selected_model,
                )

            if raw_result["success"]:
                st.info(f"Time: {raw_result['time_taken']}s")
                st.markdown(raw_result["response"])
            else:
                st.error(raw_result["error"])

        st.divider()
        st.caption(
            "மேலே உள்ள இரண்டு responses-ஐ compare பாருங்க. "
            "Structured prompt எவ்வளவு better-ஆ respond பண்றதுன்னு தெரியும்!"
        )


# =============================================================================
# FOOTER
# =============================================================================
st.divider()
st.caption(
    "தமிழ் Structured Prompt Framework · Built for Google DeepMind Gemma Hackathon · "
    "Digital Equity & Inclusivity Track"
)
