# api/serializers.py
# Serializer untuk API AIRA SRQ-20
# Berfungsi untuk memvalidasi dan membersihkan data input dari request API

import json

class ValidationError(Exception):
    pass

class BaseSerializer:
    required_fields = []

    def __init__(self, data):
        self.data = data
        self.validated = {}

    def is_valid(self):
        # cek field wajib
        for f in self.required_fields:
            if f not in self.data:
                raise ValidationError(f"Field '{f}' wajib disertakan.")

        # custom validator jika ada
        self.validate()

        return True

    def validate(self):
        # override jika perlu
        pass


# -------------------------------
# START SESSION SERIALIZER
# -------------------------------
class StartSerializer(BaseSerializer):
    required_fields = ["age", "gender", "region"]

    def validate(self):
        age = self.data["age"]
        gender = self.data["gender"].upper()
        region = self.data["region"].upper()

        if not isinstance(age, int) or age <= 0:
            raise ValidationError("Usia harus angka positif.")

        if gender not in ("L", "P"):
            raise ValidationError("Gender harus L atau P.")

        self.validated = {
            "age": age,
            "gender": gender,
            "region": region
        }


# -------------------------------
# QUESTION ANSWER SERIALIZER
# -------------------------------
class QuestionSerializer(BaseSerializer):
    required_fields = ["session_id", "question_no", "answer"]

    def validate(self):
        if not isinstance(self.data["answer"], bool):
            raise ValidationError("Answer harus bernilai boolean (true/false).")

        if not isinstance(self.data["question_no"], int):
            raise ValidationError("Nomor pertanyaan harus integer.")

        self.validated = self.data


# -------------------------------
# RESULT SERIALIZER
# -------------------------------
class ResultSerializer(BaseSerializer):
    required_fields = ["session_id"]


# -------------------------------
# CONSENT SERIALIZER
# -------------------------------
class FollowupConsentSerializer(BaseSerializer):
    required_fields = ["session_id", "consent"]

    def validate(self):
        if not isinstance(self.data["consent"], bool):
            raise ValidationError("Consent harus berupa boolean.")

        self.validated = self.data


# -------------------------------
# FOLLOW-UP CHAT SERIALIZER
# -------------------------------
class FollowupChatSerializer(BaseSerializer):
    required_fields = ["session_id", "message"]

    def validate(self):
        msg = self.data["message"].strip()
        if len(msg) < 1:
            raise ValidationError("Message tidak boleh kosong.")

        self.validated = self.data
