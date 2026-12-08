# triage.py: rules first, Gemini only for non-emergency cases.
import os
from typing import List, Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from rules import check_red_flags, classify_bp

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"

DISCLAIMER = "This is guidance, not a diagnosis. If you are worried, visit a doctor."

LEVEL_ORDER = {"home_care": 0, "visit_clinic": 1, "urgent": 2}


LANG_NOTE = {
    "Marathi": "Marathi (मराठी)",
    "Hindi": "Hindi (हिन्दी), NOT Marathi",
    "English": "English",
}


class TriageResult(BaseModel):
    level: Literal["home_care", "visit_clinic", "urgent"]
    reasons: List[str]
    advice: str            # simple English
    advice_local: str      # same advice in the requested local language
    follow_up_days: int    # when to recheck if not better


SYSTEM_PROMPT = """You are a health guidance assistant helping a village health worker (ASHA) in rural India.
You give general guidance only. You never diagnose and never name specific medicines or doses.
Use simple words a villager can understand.
When unsure between two levels, choose the safer (more serious) one.
Levels: home_care = rest and watch at home; visit_clinic = see a doctor within 1 to 2 days;
urgent = go to a hospital now.
Return the advice in simple English and also in the requested local language."""


def _fallback(reason):
    return TriageResult(
        level="visit_clinic",
        reasons=[reason],
        advice="We could not assess this properly. Please visit a nearby clinic.",
        advice_local="Please visit a nearby clinic.",
        follow_up_days=1,
    )
EMERGENCY_LOCAL = {
    "Marathi": "ताबडतोब जवळच्या रुग्णालयात जा. थांबू नका.",
    "Hindi": "तुरंत नज़दीकी अस्पताल जाएँ। इंतज़ार न करें।",
    "English": "Go to the nearest hospital now. Do not wait.",
}

def triage(symptoms, age_years, duration_days, temp_c=None,
           systolic=None, diastolic=None, language="Marathi"):
    # 1) Red-flag rules come first and the AI cannot override them.
    flags = check_red_flags(symptoms, age_months=int(age_years * 12), temp_c=temp_c)
    if flags:
        return TriageResult(
            level="urgent",
            reasons=flags,
            advice="Go to the nearest hospital now. Do not wait.",
            advice_local=EMERGENCY_LOCAL.get(
            language, EMERGENCY_LOCAL["English"]
        ),
            follow_up_days=0,
        )

    # 2) Ask Gemini, with structured output (up to 2 attempts).
    prompt = (
        f"Patient age: {age_years} years. Symptoms: {', '.join(symptoms)}. "
        f"Duration: {duration_days} days. Temperature: {temp_c} C. "
        f"BP: {systolic}/{diastolic}. "
        f"Write 'advice' in simple English. Write 'advice_local' strictly in "
        f"{LANG_NOTE.get(language, language)} and in no other language."
    )
    result = None
    for _ in range(2):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=TriageResult,
                    temperature=0.2,
                ),
            )
            result = resp.parsed
            if result is not None:
                break
        except Exception as e:
            print("Gemini call failed:", e)
    if result is None:
        return _fallback("AI unavailable")

    # 3) Rules can raise the level but never lower it.
    if systolic is not None and diastolic is not None:
        bp = classify_bp(systolic, diastolic)
        floor = "urgent" if bp.startswith("crisis") else (
            "visit_clinic" if "stage 2" in bp else "home_care")
        if LEVEL_ORDER[floor] > LEVEL_ORDER[result.level]:
            result.level = floor
            result.reasons.append(f"Blood pressure is {bp}")
    return result


if __name__ == "__main__":
    tests = [
        (["chest pain"], 50, 1, None, None, None),
        (["fever", "body ache"], 30, 2, 38.5, None, None),
        (["headache"], 55, 3, None, 150, 95),
    ]
    for t in tests:
        r = triage(*t)
        print(t[0], "->", r.level, "|", r.reasons)
        print("  ", r.advice)
        print("  ", r.advice_local)
    print(DISCLAIMER)