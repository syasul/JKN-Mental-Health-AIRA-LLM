# srq20.py -- implementasi mesin SRQ-20 WHO dengan penyesuaian persona dan LLM
# SRQ-20 adalah self rating questionaire: kuesioner skrining kesehatan mental 20 item dari WHO
# class SRQ20Engine mengelola alur tanya jawab, pencatatan jawaban, dan pembuatan ringkasan akhir
# SQR_20_QUESTIONS adalah bank pertanyaan SRQ-20, terdiri dari nomor, teks, dan faktor terkait (berdasarkan WHO)

import json
from .tools import call_ollama
from .rules import URGENT_RESPONSES, RISK_RESPONSES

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

# ----------------------------------------------------------------------------------------
# Helper kecil
# ----------------------------------------------------------------------------------------

def extract_positive_details(answers_dict):
    """Kumpulkan nomor pertanyaan yang dijawab YA."""
    return [str(k) for k, v in answers_dict.items() if v]


# ----------------------------------------------------------------------------------------
# Rule-based fallback risk summary
# ----------------------------------------------------------------------------------------

RISK_RESPONSES = {
    "rendah": {
        "summary": "Mayoritas jawabanmu menunjukkan keluhan ringan dan masih dalam batas wajar.",
        "recommendation": "Tetap jaga rutinitas sehat dan tidur cukup.",
        "micro_actions": ["Coba latihan napas 4-4-4", "Luangkan 5 menit relaksasi ringan"],
        "follow_up": "Cek ulang kondisi dalam 5–7 hari."
    },
    "sedang": {
        "summary": "Ada beberapa area yang membuatmu lebih terbebani belakangan ini.",
        "recommendation": "Pertimbangkan berbicara dengan tenaga profesional melalui telekonsultasi.",
        "micro_actions": ["Lakukan 5-4-3-2-1 grounding", "Kurangi stimulasi sebelum tidur"],
        "follow_up": "Sebaiknya cek ulang dalam 3–5 hari."
    },
    "tinggi": {
        "summary": "Pola jawaban menunjukkan beban emosional yang cukup kuat.",
        "recommendation": "Sebaiknya segera menjadwalkan telekonsultasi psikolog/dokter.",
        "micro_actions": ["Tarik napas dalam 3 kali", "Hubungi orang terdekat yang kamu percaya"],
        "follow_up": "Follow-up 1–2 hari sangat disarankan."
    }
}

URGENT_RESPONSES = {
    "summary": "Ada tanda penting yang perlu segera diperhatikan.",
    "recommendation": "Hubungi fasilitas kesehatan atau tenaga profesional sesegera mungkin.",
    "micro_actions": ["Tetap bersama orang yang kamu percaya saat ini"],
    "follow_up": "Tindak lanjut harus dilakukan hari ini.",
    "urgent": True
}


# ----------------------------------------------------------------------------------------
# SRQ20 Engine (FINAL VERSION)
# ----------------------------------------------------------------------------------------

class SRQ20Engine:
    def __init__(self, persona):
        self.persona = persona
        self.answers = {}        # nomor → bool
        self.factor_count = {}
        self.score = 0

    # ----------------------------------------------------------------------
    # RECORD ANSWER
    # ----------------------------------------------------------------------
    def record_answer(self, question_no, answer_bool):
        """Simpan jawaban YA/TIDAK dan update skor serta faktor."""
        self.answers[question_no] = answer_bool
        if answer_bool:
            self.score += 1

            # update faktor
            for (n, _, f) in SRQ20_QUESTIONS:
                if n == question_no:
                    self.factor_count[f] = self.factor_count.get(f, 0) + 1
                    break

    # ----------------------------------------------------------------------
    # GREETING
    # ----------------------------------------------------------------------
    def build_greeting_prompt(self):
        persona = self
        age = persona["age"]

        if age < 19:
            tone = "Gaya remaja hangat, pakai 'aku-kamu', santai, ramah."
        elif age <= 25:
            tone = "Gaya Gen-Z santai dan sopan."
        elif age <= 40:
            tone = "Gaya profesional santai."
        elif age <= 55:
            tone = "Gaya sopan dan jelas."
        else:
            tone = "Gaya sangat sopan dan menenangkan."

        return f"""
Kamu adalah AIRA, asisten kesehatan mental empatik JKN.

Buat sapaan 1–3 kalimat, ramah, aman, dan sesuai persona.
Jelaskan bahwa skrining ini sederhana, rahasia, dan bukan diagnosis.

Persona:
- Usia {persona['age']}
- Gender {persona['gender']}
- Daerah {persona['region']}

Gaya bicara:
{tone}
"""

    def generate_greeting(self):
        try:
            return call_ollama(self.build_greeting_prompt())
        except:
            return "Terima kasih sudah bersedia melakukan skrining. Proses ini aman, singkat, dan rahasia."

    # ----------------------------------------------------------------------
    # PER-ITEM PROMPT
    # ----------------------------------------------------------------------
    def build_prompt(self, question_text, answer_bool):
        persona = self.persona.as_dict()
        age = persona["age"]

        if age < 19:
            tone = "gaya remaja hangat"
        elif age <= 25:
            tone = "gaya Gen-Z singkat"
        elif age <= 40:
            tone = "gaya profesional santai"
        elif age <= 55:
            tone = "gaya sopan"
        else:
            tone = "gaya sangat sopan"

        return f"""
Kamu adalah AIRA, asisten kesehatan mental empatik JKN.

Persona: usia {persona['age']}, gender {persona['gender']}, daerah {persona['region']}
Gaya bicara: {tone}

Pertanyaan: {question_text}
Jawaban pengguna: {"YA" if answer_bool else "TIDAK"}

Aturan:
- Jika TIDAK → respons sangat singkat.
- Jika YA → 1 kalimat empatik + 1 micro-action sederhana.
"""

    def generate_item_response(self, question_no):
        q = next((q for q in SRQ20_QUESTIONS if q[0] == question_no), None)
        if q is None:
            return ""

        _, q_text, factor = q
        ans = self.answers.get(question_no, False)

        prompt = self.build_prompt(q_text, ans)

        try:
            return call_ollama(prompt)
        except:
            if not ans:
                return "Baik, kita lanjutkan."
            else:
                return "Terima kasih sudah berbagi. Coba tarik napas pelan dan beri dirimu jeda sejenak."

    # ----------------------------------------------------------------------
    # FINAL SUMMARY
    # ----------------------------------------------------------------------
    def build_final_summary_prompt(self, positives):
        persona = self.persona.as_dict()
        factors = ", ".join([f"{k}:{v}" for k, v in self.factor_count.items()]) or "tidak ada"

        return f"""
Kamu adalah AIRA, asisten kesehatan mental empatik JKN.
Jangan memberi diagnosis.

Persona: usia {persona['age']}, gender {persona['gender']}, daerah {persona['region']}
Skor total: {self.score}
Pola faktor: {factors}
Jawaban YA: {positives}

Tugas:
Buat JSON dengan key: summary, recommendation, micro_actions, follow_up, urgent.
Panjang ringkasan 2–3 kalimat, empatik, aman.
"""

    def generate_final_summary(self, use_llm=False):
        if self.answers.get(17):
            return URGENT_RESPONSES

        positives = extract_positive_details(self.answers)

        if use_llm:
            try:
                prompt = self.build_final_summary_prompt(positives)
                resp = call_ollama(prompt)
                data = json.loads(resp)
                return data
            except:
                pass

        # fallback rule-based
        if self.score <= 4:
            risk = "rendah"
        elif self.score <= 9:
            risk = "sedang"
        else:
            risk = "tinggi"

        base = RISK_RESPONSES[risk]

        age = self.persona.age
        if age < 19:
            prefix = "Oke, aku jelasin singkat ya: "
        elif age <= 25:
            prefix = "Singkat aja ya: "
        elif age <= 55:
            prefix = ""
        else:
            prefix = "Baik, saya sampaikan dengan tenang: "

        return {
            "summary": prefix + base["summary"],
            "recommendation": base["recommendation"],
            "micro_actions": base["micro_actions"],
            "follow_up": base["follow_up"],
            "urgent": False
        }
    
    def answers_list(self):
        """
        Mengembalikan daftar jawaban SRQ20 dalam urutan SRQ20_QUESTIONS,
        berupa 1 untuk True (Ya) dan 0 untuk False (Tidak)
        """
        return [int(self.answers[q_no]) for q_no, _, _ in SRQ20_QUESTIONS]