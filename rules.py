# rules.py: safety rules, no AI calls in this file.
# Guidance only, not a diagnosis.

RED_FLAG_SYMPTOMS = {
    "chest pain", "difficulty breathing", "seizure", "unconscious",
    "confusion", "heavy bleeding", "vomiting blood", "slurred speech",
    "face drooping", "sudden weakness", "severe headache with blurred vision",
}

def check_red_flags(symptoms, age_months=None, temp_c=None):
    """Return a list of reasons that make this an emergency (empty = none found)."""
    found = [s for s in symptoms if s.lower().strip() in RED_FLAG_SYMPTOMS]
    # Fever in a baby under 3 months is always an emergency
    if age_months is not None and age_months < 3 and temp_c is not None and temp_c >= 38.0:
        found.append("fever in infant under 3 months")
    return found

def classify_bp(systolic, diastolic):
    """Adult BP categories (AHA/ACC style)."""
    if systolic > 180 or diastolic > 120:
        return "crisis: seek urgent care"
    if systolic >= 140 or diastolic >= 90:
        return "high (stage 2)"
    if systolic >= 130 or diastolic >= 80:
        return "high (stage 1)"
    if systolic >= 120:
        return "elevated"
    return "normal"

def classify_sugar(value_mg_dl, kind="fasting"):
    """Blood sugar in mg/dL (ADA style). kind: 'fasting' or 'random'."""
    if value_mg_dl < 70:
        return "low: needs attention"
    if kind == "fasting":
        if value_mg_dl < 100:
            return "normal"
        if value_mg_dl < 126:
            return "pre-diabetes range"
        return "diabetes range: see a doctor"
    # random sugar
    if value_mg_dl >= 200:
        return "very high: see a doctor"
    return "normal or borderline"

if __name__ == "__main__":
    print(check_red_flags(["chest pain", "cough"]))
    print(check_red_flags(["fever"], age_months=2, temp_c=38.5))
    print(classify_bp(150, 95))
    print(classify_sugar(130, "fasting"))