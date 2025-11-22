# ==============================================================
#  AIRA CLI FINAL — Mengganti cli_agentic_aira.py lama
# ==============================================================

import time, uuid, sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aira_jkn.persona import Persona
from aira_jkn.srq20 import SRQ20Engine, SRQ20_QUESTIONS
from aira_jkn.tools import call_ollama
from aira_jkn.followup_misi.agent import FollowUpAgent
from aira_jkn.followup_misi.sesi import FollowUpSession
from aira_jkn.logs.logger import log_start, log_finish


# ==============================================================
#  HELPER FUNCTION INPUT
# ==============================================================
def ask(prompt, valid=None):
    while True:
        x = input(prompt).strip().upper()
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
    gender = ask("Gender (L/P): ", ['L', 'P'])
    region = input("Provinsi Asal (mis. JAWA TMUR): ")

    persona = Persona(age=age, gender=gender.upper(), region=region)

    # Buat session_id unik & log start
    session_id = str(uuid.uuid4())
    log_start(session_id, persona)

    engine = SRQ20Engine(persona)

    greeting_prompt = SRQ20Engine.build_greeting_prompt(persona.as_dict())
    greeting = call_ollama(greeting_prompt)

    print("\n--- GREETING AIRA ---")
    print(greeting)
    print("----------------------\n")

    return persona, engine, session_id


# ==============================================================
#  PILIHAN AWAL: PSIKOLOG / SKRINING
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
#  SKRINING SRQ20
# ==============================================================
def run_srq20(engine: SRQ20Engine):
    print("=== MULAI PERTANYAAN SRQ20-WHO ===\n")
    for q_no, q_text, _ in SRQ20_QUESTIONS:
        print(f"[{q_no}] {q_text}")
        ans = ask("Jawaban Enter/Y = Ya, T = Tidak: ", ["", "Y", "T"])
        ans_bool = (ans == "Y" or ans == "")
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
#  FOLLOW UP SESSION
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
        msg = input("Anda (ketik keluhanmu apa saja, atau 'Enter=stop'): ").strip()
        if msg.lower() == "":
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
    persona, engine, session_id = start_session()
    choice = first_choice()

    if choice == "psikolog":
        log_finish(
            session_id=session_id,
            answers=[],
            skor=0,
            rekomendasi="Langsung ke psikolog",
            menerima_rekom="Ya",
            follow1="Langsung sesi psikolog",
            follow2="N/A",
            status="completed"
        )
        print("SELESAI — tes CLI untuk jalur psikolog.\n")
        return

    # Skrining SRQ20
    final = run_srq20(engine)

    print("=== HASIL AKHIR SRQ20 ===")
    print(f"Ringkasan: {final['summary']}")
    print(f"Rekomendasi: {final['recommendation']}")
    print(f"Micro Actions: {final['micro_actions']}")
    print(f"Follow Up: {final['follow_up']}")
    print("------------------------------\n")

    # Tentukan risk category
    if final["urgent"]:
        risk = "urgent"
    else:
        score = engine.score
        risk = "rendah" if score <= 4 else "sedang" if score <= 9 else "tinggi"

    print(f"Kategori Risiko: {risk.upper()}\n")

    # Follow-up berdasarkan risiko
    follow = ask("Mulai follow-up? (Enter/Y = Ya, T = Tidak): ", ["", "Y", "T"])
    if follow == "Y" or follow == "":
        run_followup(persona, risk, final["summary"])
        print("\nSimulasi pesan terjadwal…")
        scheduled_message_demo()

    # Log finish session
    log_finish(
        session_id=session_id,
        answers=engine.answers_list(),  # boolean list 0/1
        skor=engine.score,
        rekomendasi=final['recommendation'],
        menerima_rekom="Ya",
        follow1=final.get('micro_actions', ""),
        follow2=final.get('follow_up', ""),
        status="completed"
    )

    print("=== SELESAI UJI COBA CLI ===")


# Jalankan
if __name__ == "__main__":
    main()
# ==============================================================