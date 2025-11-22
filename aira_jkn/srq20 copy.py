# srq20.py -- implementasi mesin SRQ-20 WHO dengan penyesuaian persona dan LLM
# SRQ-20 adalah self rating questionaire: kuesioner skrining kesehatan mental 20 item dari WHO
# class SRQ20Engine mengelola alur tanya jawab, pencatatan jawaban, dan pembuatan ringkasan akhir
# SQR_20_QUESTIONS adalah bank pertanyaan SRQ-20, terdiri dari nomor, teks, dan faktor terkait (berdasarkan WHO)

import json
from tools import call_ollama
from rules import URGENT_RESPONSES, RISK_RESPONSES

# SRQ-20 Question Bank
SRQ20_QUESTIONS = [
    (1, "Apakah Anda sering merasa sakit kepala?", "Somatic"),
    (2, "Apakah Anda kehilangan nafsu makan?", "Somatic"),
    (3, "Apakah tidur Anda tidak nyenyak?", "Anxiety"),
    (4, "Apakah Anda mudah merasa takut?", "Anxiety"),
    (5, "Apakah Anda merasa cemas, tegang, atau khawatir?", "Anxiety"),
    (6, "Apakah tangan Anda gemetar?", "Anxiety"),
    (7, "Apakah Anda mengalami gangguan pencernaan?", "Somatic"),
    (8, "Apakah Anda merasa sulit berpikir jernih?", "Cognitive"),
    (9, "Apakah Anda merasa tidak bahagia?", "Depression"),
    (10, "Apakah Anda lebih sering menangis?", "Depression"),
    (11, "Apakah Anda merasa sulit untuk menikmati aktivitas sehari-hari?", "Depression"),
    (12, "Apakah Anda mengalami kesulitan untuk mengambil keputusan?", "Cognitive"),
    (13, "Apakah aktivitas/tugas sehari-hari Anda terbengkalai?", "Cognitive"),
    (14, "Apakah Anda merasa tidak mampu berperan dalam kehidupan ini?", "Depression"),
    (15, "Apakah Anda kehilangan minat terhadap banyak hal?", "Depression"),
    (16, "Apakah Anda merasa tidak berharga?", "Depression"),
    (17, "Apakah Anda mempunyai pikiran untuk mengakhiri hidup Anda?", "RedFlag"),
    (18, "Apakah Anda merasa lelah sepanjang waktu?", "Energy"),
    (19, "Apakah Anda merasa tidak enak di perut?", "Somatic"),
    (20, "Apakah Anda mudah lelah?", "Energy"),
]

def extract_positive_details(answers):
    positives = []
    for (num, text, factor) in SRQ20_QUESTIONS:
        if answers.get(num) is True:
            positives.append({"no": num, "text": text, "factor": factor})
    return positives

class SRQ20Engine:
    def __init__(self, persona):
        self.persona = persona
        self.answers = {}
        self.factor_count = {}
        self.score = 0

    # ---------------------------
    # greeting prompt (instance)
    # ---------------------------
    def build_greeting_prompt(self):
        """Build prompt greeting based on self.persona (instance method)."""
        persona = self.persona.as_dict()
        age = persona.get("age", 0)

        if age < 19:
            tone = (
                "Gunakan gaya bicara remaja Indonesia yang ringan, hangat, simple, "
                "tidak formal, seperti teman yang suportif. "
                "Gunakan 'aku' dan 'kamu', tidak memakai 'Anda'. "
                "Berikan rasa aman tanpa menggurui. "
                "Kalimat pendek, 1–3 kalimat saja."
            )
        elif age <= 25:
            tone = (
                "Gunakan gaya Gen-Z: hangat, santai, sopan, dan singkat. "
                "Bahasa ringan tanpa berlebihan."
            )
        elif age <= 40:
            tone = "Gunakan gaya profesional santai dan ramah."
        elif age <= 55:
            tone = "Gunakan gaya sopan, jelas, sedikit formal."
        else:
            tone = (
                "Gunakan gaya sangat sopan, lembut, menenangkan, dan penuh hormat."
            )

        return f"""
Kamu adalah AIRA, asisten kesehatan mental empatik untuk peserta JKN.

Tugasmu: Buat sapaan awal yang singkat (1–3 kalimat), ramah, aman, dan sesuai persona.
Tidak boleh memberikan diagnosis, klaim medis, atau nasihat yang terlalu rumit.
Fokusnya adalah membantu pengguna merasa nyaman untuk memulai skrining.

Persona pengguna:
- Usia: {persona.get('age')}
- Gender: {persona.get('gender')}
- Daerah: {persona.get('region')}

Instruksi gaya bicara khusus:
{tone}

Tugas:
1. Ucapkan terima kasih sudah bersedia melakukan skrining.
2. Jelaskan bahwa proses ini aman, sederhana, dan dilakukan bertahap.
3. Jelaskan bahwa ini hanya skrining awal, bukan diagnosis.
4. Tekankan bahwa jawaban pengguna bersifat rahasia.
5. Jangan menyebut nama.
6. Jangan menggurui atau terlalu formal.

Berikan hanya 1-3 kalimat.
"""

    def generate_greeting(self, use_llm=True):
        """Return greeting text. Falls back to simple rule if LLM unavailable."""
        prompt = self.build_greeting_prompt()
        if use_llm:
            try:
                return call_ollama(prompt)
            except Exception as e:
                # fallback sederhana
                age = self.persona.as_dict().get("age", 0)
                if age < 19:
                    return "Hai! Makasih ya sudah mau coba skrining singkat ini. Aku temenin ya — jawab santai aja, ini cuma cek awal."
                else:
                    return "Terima kasih sudah mengikuti skrining. Proses ini aman, sederhana, dan bersifat rahasia."
        else:
            # deterministic short greeting
            age = self.persona.as_dict().get("age", 0)
            if age < 19:
                return "Hai! Makasih ya sudah mau coba skrining singkat ini. Jawab santai aja."
            else:
                return "Terima kasih telah bersedia mengikuti skrining. Proses ini aman dan rahasia."

    # ---------------------------
    # per-item prompt already exists as build_prompt(self, question_text, answer)
    # add wrapper to generate response for a stored question_no
    # ---------------------------
    def generate_item_response(self, question_no, use_llm=True):
        """
        Build micro-response for a specific question number using stored answer.
        Returns a short text (either from LLM or simple rule fallback).
        """
        # ensure question exists
        q = next((q for q in SRQ20_QUESTIONS if q[0] == question_no), None)
        if q is None:
            return ""

        _, question_text, factor = q
        answer_bool = self.answers.get(question_no, False)

        # build prompt using existing build_prompt
        prompt = self.build_prompt(question_text, answer_bool)

        if use_llm:
            try:
                return call_ollama(prompt)
            except Exception as e:
                # fallback minimal
                if not answer_bool:
                    return "Baik, kita lanjutkan."
                else:
                    # simple empathetic fallback depending on factor
                    if factor.lower().startswith("somatic"):
                        return "Saya mengerti. Coba istirahat sebentar dan perhatikan tanda tubuhmu."
                    if factor.lower().startswith("depress") or factor.lower().startswith("anxiety"):
                        return "Saya mengerti, itu pasti berat. Coba tarik napas dalam dan istirahat sebentar."
                    return "Terima kasih sudah berbagi. Coba lakukan satu langkah kecil untuk menenangkan diri."
        else:
            # deterministic fallback
            if not answer_bool:
                return "Baik, kita lanjutkan."
            else:
                return "Saya mengerti. Coba ambil jeda sebentar dan tarik napas dalam."

    # ---------------------------
    # existing methods (record_answer, build_prompt, summary) remain unchanged
    # ---------------------------
    def build_prompt(self, question_text, answer):
        persona = self.persona.as_dict()
        age = persona.get("age", 0)

        # tone rules simplified for prompt
        if age < 19:
            tone = "Gunakan gaya remaja yang ringan, hangat, seperti teman. Pakai 'aku'/'kamu'."
        elif age < 26:
            tone = "Gunakan gaya Gen-Z: santai, singkat, hangat."
        elif age <= 40:
            tone = "Gunakan gaya profesional santai."
        elif age <= 55:
            tone = "Gunakan gaya sopan dan jelas."
        else:
            tone = "Gunakan gaya sangat sopan dan menenangkan."

        return (
            f"Kamu adalah AIRA, asisten kesehatan mental empatik untuk JKN.\\n\\n"
            f"Persona pengguna: usia {persona.get('age')}, gender {persona.get('gender')}, daerah {persona.get('region')}\\n"
            f"Gaya bicara: {tone}\\n\\n"
            f"Pertanyaan: {question_text}\\n"
            f"Jawaban pengguna: {'YA' if answer else 'TIDAK'}\\n\\n"
            "Aturan respons:\\n"
            "- Jika TIDAK → respons sangat singkat, netral.\\n"
            "- Jika YA → 1 kalimat empatik + 1 micro-recommendation.\\n"
            "- Jika Q17 = YA → sertakan FLAG: redflag.\\n"
        )
