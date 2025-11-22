# followup_misi/risk.py

def detect_risk(score, answers):
    if answers.get(17):
        return "urgent"
    if score <= 4:
        return "rendah"
    elif score <= 9:
        return "sedang"
    else:
        return "tinggi"
