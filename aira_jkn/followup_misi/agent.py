# followup_misi/agent.py

from ..tools import call_ollama
from .actions import FOLLOWUP_ACTIONS


class FollowUpAgent:

    def generate(self, persona, risk_level, user_message=""):
        actions = FOLLOWUP_ACTIONS.get(risk_level, [])

        prompt = f"""
Kamu adalah AIRA, asisten kesehatan mental empatik JKN.

Persona:
- Usia {persona.age}
- Gender {persona.gender}
- Daerah {persona.region}

Level risiko: {risk_level}
Pesan pengguna: "{user_message}"

Instruksi:
- Buat respons 2–3 kalimat, empatik, aman, tanpa diagnosis.
- Gaya sesuai usia (remaja santai, dewasa tenang, lansia sopan).
- Pilih salah satu aksi dari daftar admin: {actions}
- Tambahkan 1 micro-action praktis.
- Jika risiko 'urgent' → jangan improvisasi.

Output berupa teks singkat.
"""

        try:
            return call_ollama(prompt)
        except:
            return self.rule_based_fallback(risk_level)

    def rule_based_fallback(self, risk):
        if risk == "rendah":
            return "AIRA cek kabar kamu ya. Coba 5 menit napas 4-4-4."
        if risk == "sedang":
            return "Terima kasih sudah berbagi. Jika makin berat, telekonsultasi bisa membantu."
        if risk == "tinggi":
            return "Kondisimu penting. Sebaiknya segera telekonsultasi."
        return "Ini situasi penting. Segera hubungi tenaga kesehatan atau layanan darurat."
