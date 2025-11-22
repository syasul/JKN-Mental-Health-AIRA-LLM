# ==============================================================
#  AIRA CLI TESTER — Menguji seluruh flow tanpa Django
# ==============================================================

import time
from aira_jkn.persona import Persona
from aira_jkn.srq20 import SRQ20Engine, SRQ20_QUESTIONS
from aira_jkn.tools import call_ollama
from aira_jkn.followup_misi.agent import FollowUpAgent
from aira_jkn.followup_misi.sesi import FollowUpSession


# ==============================================================
#  MENU UTAMA
# ==============================================================

def ask(prompt, valid=None):
    """
    Input helper. Jika valid=None → bebas.
    Jika valid=list → harus match.
    """
    while True:
        x = input(prompt).strip().lower()
        if valid is None:
            return x
        if x in valid:
            return x
        print(f"Input harus salah satu dari: {valid}")


# ==============================================================
#  START SESSION
# ==============================================================

def start_session():
    print("\n=== MULAI SESI AIRA (CLI) ===")
    age = int(input("Usia: "))
    gender = ask("Gender (l/p): ", ["l", "p"])
    region = input("Daerah: ")

    persona = Persona(age=age, gender=gender.upper(), region=region)
    engine = SRQ20Engine(persona)

    greeting_prompt = SRQ20Engine.build_greeting_prompt(persona.as_dict())
    greeting = call_ollama(greeting_prompt)

    print("\n--- GREETING AIRA ---")
    print(greeting)
    print("----------------------\n")

    return persona, engine


# ==============================================================
#  MENU PILIHAN AWAL: PSIKOLOG / SKRINING
# ==============================================================

def first_choice():
    print("AIRA menawarkan dua pilihan:")
    print("1. Hubungkan ke psikolog segera")
    print("2. Skrining saja dulu")

    choice = ask("Pilih (1/2): ", ["1", "2"])
    if choice == "1":
        print("\n⚠ Anda memilih langsung ke psikolog.")
        print("➡ Sistem menetapkan kategori URGENT / BERAT.\n")
        return "psikolog"

    print("\n➡ Baik, kita akan melanjutkan skrining SRQ-20.\n")
    return "skrining"


# ==============================================================
#  SKRINING SRQ20 — CLI
# ==============================================================

def run_srq20(engine: SRQ20Engine):
    print("=== MULAI PERTANYAAN SRQ20 ===\n")

    for q_no, q_text in SRQ20_QUESTIONS:
        print(f"[{q_no}] {q_text}")
        ans = ask("Jawaban (ya/tidak): ", ["ya", "tidak"])
        ans_bool = (ans == "ya")

        engine.record_answer(q_no, ans_bool)

        # Micro-response
        prompt = engine.build_prompt(q_text, ans_bool)
        response = call_ollama(prompt)

        print("\n--- AIRA MICRO-RESPONSE ---")
        print(response)
        print("---------------------------\n")

    print("=== SELESAI PERTANYAAN ===\n")
    return engine.generate_final_summary(use_llm=False)


# ==============================================================
#  FOLLOW UP SESSION — CLI
# ==============================================================

def run_followup(persona, risk, summary_text):
    print("\n=== MULAI FOLLOW-UP ===")
    print(f"Kategori Risiko: {risk.upper()}\n")

    session = FollowUpSession(persona, risk, summary=summary_text)
    agent = FollowUpAgent()

    first_reply = agent.generate(persona, risk)
    print("\n--- AIRA FOLLOW-UP PESAN 1 ---")
    print(first_reply)
    print("------------------------------\n")

    while True:
        msg = input("Anda (ketik apa saja, atau 'stop'): ").strip()
        if msg.lower() == "stop":
            print("\nFollow-up dihentikan.\n")
            break

        reply = agent.generate(persona, risk, msg)
        print("\n--- AIRA ---")
        print(reply)
        print("-------------\n")


# ==============================================================
#  SCHEDULED MESSAGE DEMO
# ==============================================================

def scheduled_message_demo():
    print("Mensimulasikan pesan follow-up terjadwal...")
    print("Tunggu 5 detik...")
    for i in range(5, 0, -1):
        print(f" {i}...", end="", flush=True)
        time.sleep(1)
    print("\n\n--- SCHEDULED MESSAGE ---")
    print("Ini pesan follow-up yang dikirim otomatis oleh sistem.")
    print("---------------------------------------------\n")


# ==============================================================
#  MAIN CLI
# ==============================================================

def main():
    persona, engine = start_session()
    choice = first_choice()

    if choice == "psikolog":
        print("SELESAI — tes CLI untuk jalur psikolog.\n")
        return

    # Lanjut skrining
    final = run_srq20(engine)

    print("=== HASIL AKHIR SRQ20 ===")
    print(f"Ringkasan: {final['summary']}")
    print(f"Rekomendasi: {final['recommendation']}")
    print(f"Micro Actions: {final['micro_actions']}")
    print(f"Follow Up: {final['follow_up']}")
    print("------------------------------\n")

    # Risk category
    if final["urgent"]:
        risk = "urgent"
    else:
        score = engine.score
        risk = "rendah" if score <= 4 else "sedang" if score <= 9 else "tinggi"

    print(f"Kategori Risiko: {risk.upper()}\n")

    # Follow-up berdasarkan risiko
    follow = ask("Mulai follow-up? (ya/tidak): ", ["ya", "tidak"])
    if follow == "ya":
        run_followup(persona, risk, final["summary"])

        print("\nSimulasi pesan terjadwal…")
        scheduled_message_demo()

    print("=== SELESAI UJI COBA CLI ===")


# Jalankan
if __name__ == "__main__":
    main()
