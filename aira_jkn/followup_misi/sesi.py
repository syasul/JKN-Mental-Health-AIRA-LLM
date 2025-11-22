# followup_misi/sesi.py

from datetime import datetime

class FollowUpSession:
    """
    Menyimpan status follow-up: persona, risiko, pesan user, respons LLM, timestamp.
    Bisa dipakai untuk database nanti.
    """
    def __init__(self, persona, risk_level, summary):
        self.persona = persona
        self.risk_level = risk_level
        self.summary = summary
        self.user_message = None
        self.agent_reply = None
        self.created_at = datetime.now()

    def collect_user_message_cli(self):
        """Digunakan pada mode CLI — user mengetik pesan singkat opsional."""
        print("\nSebelum kita lanjut, kamu boleh cerita sedikit.")
        message = input("(Opsional — Enter jika tidak ada): ").strip()
        self.user_message = message
        return message

    def attach_message(self, msg: str):
        """Digunakan pada mode API/WEB."""
        self.user_message = msg

    def set_reply(self, reply: str):
        self.agent_reply = reply
