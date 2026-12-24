"""Build the AI prompt, call Gemini, and check the answer."""
import os
import re

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
WORD_LIMIT = 120


def build_prompt(facts, language="English"):
    fact_lines = "\n".join(f"- {name}: {value}" for name, value in facts.items())
    return f"""You are a loan support assistant. Explain this result to the applicant in simple {language}.

Facts:
{fact_lines}

Write the result in one sentence, the reason in two sentences, then up to three practical next steps.

Rules:
- Use only the facts above. Do not add, recalculate, round or guess any number.
- Do not promise approval. Do not suggest false documents or hiding debt.
- Do not number the steps. Stay under {WORD_LIMIT} words. Plain text only.
- End by saying, in {language}, that this is a learning project and not a lending decision."""


def has_api_key():
    return bool(os.getenv("GEMINI_API_KEY"))


def ask_gemini(prompt):
    """Send the prompt to Gemini. The key is read from GEMINI_API_KEY."""
    from google import genai

    answer = genai.Client().interactions.create(model=MODEL, input=prompt).output_text
    if not answer:
        raise RuntimeError("Gemini returned an empty answer.")
    return answer


def _numbers(text):
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}


def check_answer(answer, facts):
    """Return simple automatic checks. A person should still read the answer."""
    allowed = _numbers(" ".join(f"{k} {v}" for k, v in facts.items()))
    return {
        "made_up_numbers": sorted(_numbers(answer) - allowed),
        "within_word_limit": len(answer.split()) <= WORD_LIMIT,
    }
