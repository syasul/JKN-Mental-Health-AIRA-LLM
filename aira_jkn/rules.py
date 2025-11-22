# rules.py — respon statik berbasis rule (safe, deterministic)
# Urgent bersifat statik dan tidak merupakan hasil LLM
# Respon risiko berdasarkan level risiko (rendah, sedang, tinggi)
# Respon ini digunakan sebagai fallback jika LLM gagal atau dimatikan

URGENT_RESPONSES = {
    "summary": (
        "Kami mendeteksi tanda yang memerlukan perhatian segera. "
        "Mohon hubungi tenaga kesehatan atau hotline darurat jika merasa tidak aman."
    ),
    "recommendation": (
        "Segera hubungi layanan kesehatan atau telekonsultasi prioritas; "
        "jika dalam bahaya, segera hubungi layanan darurat."
    ),
    "micro_actions": [
        "Hubungi orang kepercayaan sekarang.",
        "Jika memungkinkan, jangan sendirian sampai mendapat bantuan."
    ],
    "follow_up": (
        "Hubungi profesional sekarang; AIRA akan mengecek kondisi Anda dalam 24 jam."
    ),
    "urgent": True
}

RISK_RESPONSES = {
    "rendah": {
        "summary": (
            "Beberapa gejala ringan terlihat, tetapi secara umum kondisi berada pada tingkat risiko rendah."
        ),
        "recommendation": (
            "Lanjutkan pemantauan mandiri dan coba satu atau dua teknik relaksasi harian."
        ),
        "micro_actions": [
            "Latihan pernapasan 4-4-4 selama 5 menit.",
            "Dengarkan musik yang menenangkan selama 10–15 menit."
        ],
        "follow_up": "AIRA akan menanyakan perkembangan Anda dalam 7 hari."
    },

    "sedang": {
        "summary": (
            "Terdapat beberapa gejala yang perlu mendapatkan perhatian, "
            "seperti kecemasan atau beban pikiran yang menetap."
        ),
        "recommendation": (
            "Pertimbangkan untuk menjadwalkan sesi telekonsultasi dengan psikolog BPJS."
        ),
        "micro_actions": [
            "Tulis 3 hal positif hari ini.",
            "Lakukan grounding 5-4-3-2-1 selama 5 menit."
        ],
        "follow_up": "AIRA akan follow-up kembali dalam 3 hari."
    },

    "tinggi": {
        "summary": (
            "Tingkat gejala tergolong tinggi dan membutuhkan tindak lanjut profesional."
        ),
        "recommendation": (
            "Segera jadwalkan telekonsultasi prioritas dengan psikolog atau tenaga kesehatan BPJS."
        ),
        "micro_actions": [
            "Beritahu orang terdekat tentang kondisi Anda.",
            "Jika merasa tidak aman, segera hubungi layanan darurat."
        ],
        "follow_up": (
            "AIRA akan melakukan follow-up dalam 24 jam untuk memastikan kondisi Anda."
        )
    }
}
