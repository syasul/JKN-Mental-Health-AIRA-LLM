import csv
import os
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(__file__), "aira_usage.csv")

if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "session_id",
            "timestamp_start",
            "timestamp_stop",
            "usia",
            "gender",
            "daerah",
            "srq_answers",
            "skor",
            "rekomendasi_utama",
            "menerima_rekomendasi",
            "follow_up_1",
            "follow_up_2",
            "status_akhir",
        ])

def log_start(session_id, persona):
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            session_id,
            datetime.utcnow().isoformat(),  # timestamp_start
            "",
            persona.age,
            persona.gender,
            persona.region,
            "",
            "",
            "",
            "",
            "",
            "",
            "started",
        ])

def log_finish(
    session_id,
    answers,
    skor,
    rekomendasi,
    menerima_rekom,
    follow1,
    follow2,
    status
):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    updated = [rows[0]]

    for row in rows[1:]:
        if row[0] == session_id:
            row[2] = datetime.utcnow().isoformat()    # timestamp_stop
            row[6] = ",".join(map(str, answers))
            row[7] = skor
            row[8] = rekomendasi
            row[9] = menerima_rekom
            row[10] = follow1
            row[11] = follow2
            row[12] = status
        updated.append(row)

    with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(updated)

