# persona.py -- definisi persona pengguna untuk penyesuaian respons

class Persona:
    def __init__(self, age: int, gender: str = None, region: str = None):
        self.age = int(age) if age is not None else None
        self.gender = gender
        self.region = region

    def tone_rule(self):
        age = self.age or 0
        if age < 19:
            return ("remaja",
                "Gunakan gaya remaja yang ringan, hangat, simple, seperti teman. "
                "Gunakan 'aku'/'kamu', hindari 'Anda'. Kalimat pendek (1-2 kalimat).")
        elif age < 26:
            return ("genz",
                "Gunakan gaya Gen-Z: santai, singkat, hangat, tetap sopan.")
        elif age <= 40:
            return ("milenial",
                "Gunakan gaya profesional santai, tenang, ramah.")
        elif age <= 55:
            return ("genx",
                "Gunakan gaya sopan, jelas, sedikit formal.")
        else:
            return ("lansia",
                "Gunakan gaya sangat sopan, lembut, dan menenangkan.")

    def as_dict(self):
        return {"age": self.age, "gender": self.gender, "region": self.region}
