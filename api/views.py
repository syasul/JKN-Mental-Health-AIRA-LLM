from django.shortcuts import render
from django.http import JsonResponse, HttpResponseBadRequest
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json
from datetime import datetime


# AIRA core logic
from aira_jkn.persona import Persona
from aira_jkn.srq20 import SRQ20Engine, SRQ20_QUESTIONS
from aira_jkn.tools import call_ollama
from aira_jkn.followup_misi.agent import FollowUpAgent
from aira_jkn.followup_misi.sesi import FollowUpSession
from aira_jkn.followup_misi.penjadwal import schedule_followup


# ====================================================================
#  STORAGE (DEMO): session memory + scheduled messages + log
# ====================================================================
ACTIVE_SESSIONS = {}
SCHEDULED_MESSAGES = {}  # scheduler notifikasi follow up

LOG_FILE = "aira_usage_log.jsonl"


def log_event(data: dict):
    """
    Simpel: append JSON ke file .jsonl.
    Format jsonl → 1 log per baris.
    """
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")


def get_session(session_id):
    return ACTIVE_SESSIONS.get(session_id)


# ====================================================================
# 0. USER CHOICE: psikolog / skrining dulu
# ====================================================================
class AIRAChoice(View):
    """
    Dipanggil SETELAH greeting → user memilih:
    - "hubungkan_psikolog" → langsung urgent (tanpa skrining)
    - "skrining_dulu" → lanjut pertanyaan pertama SRQ20
    """

    def post(self, request):
        data = json.loads(request.body.decode("utf-8"))
        session_id = data.get("session_id")
        choice = data.get("choice")

        session = get_session(session_id)
        if session is None:
            return JsonResponse({"error": "Session not found"}, status=404)

        session["log"]["choice"] = choice

        # 1. Jika user minta psikolog langsung
        if choice == "hubungkan_psikolog":
            session["direct_psychologist"] = True
            session["risk"] = "urgent"

            # Update log
            session["log"]["risk_level"] = "urgent"
            session["log"]["score"] = 999
            session["log"]["answers"] = ["psikolog"]
            session["log"]["timestamp_end"] = datetime.now().isoformat()

            # Tulis log ke file
            log_event(session["log"])

            return JsonResponse({
                "status": "redirect_psychologist",
                "urgent": True,
                "message": "Anda diarahkan ke psikolog. AIRA siap mendampingi Anda."
            })

        # 2. Jika skrining
        session["direct_psychologist"] = False

        return JsonResponse({
            "status": "continue_screening",
            "next_question": SRQ20_QUESTIONS[0][0],
        })


# ====================================================================
# 1. START SESSION
# ====================================================================
class AIRAStart(View):
    """
    Memulai sesi:
    - membuat session_id
    - greeting awal
    - user nanti memilih psikolog / skrining
    """

    # api/views.py (di dalam class AIRAStart)

    def post(self, request):
        # Log permintaan
        print("=== Permintaan Masuk ke AIRAStart ===")
        print("Request Body:", request.body.decode("utf-8"))
        print("Headers:", dict(request.headers))

        data = json.loads(request.body.decode("utf-8"))

        # Log data yang diterima
        print("Data JSON yang diterima:", data)

        age = data.get("age")
        gender = data.get("gender", "L")
        region = data.get("region", "-")

        # Validasi input
        if not age or not isinstance(age, int):
            print(f"Usia tidak valid: {age}")
            return JsonResponse({"error": "Age is required and must be an integer"}, status=400)
        if not gender:
            print(f"Gender tidak valid: {gender}")
            return JsonResponse({"error": "Gender is required"}, status=400)
        if not region:
            print(f"Region tidak valid: {region}")
            return JsonResponse({"error": "Region is required"}, status=400)

        # Lanjutkan logika normal...
        persona = Persona(age=age, gender=gender, region=region)
        engine = SRQ20Engine(persona)

        session_id = f"s{len(ACTIVE_SESSIONS)+1}"

        ACTIVE_SESSIONS[session_id] = {
            "persona": persona,
            "engine": engine,
            "followup": None,
            "direct_psychologist": False,
            "risk": None,
            "log": {
                "session_id": session_id,
                "age": age,
                "gender": gender,
                "region": region,
                "answers": [],
                "choice": None,
                "score": None,
                "risk_level": None,
                "followup_messages": [],
                "timestamp_start": datetime.now().isoformat(),
                "timestamp_end": None
            }
        }

        greeting_prompt = SRQ20Engine.build_greeting_prompt(persona.as_dict())
        greeting = call_ollama(greeting_prompt)

        print("Session ID baru dibuat:", session_id) # <-- Logging
        return JsonResponse({
            "session_id": session_id,
            "message": greeting,
            "options": [
                "hubungkan_psikolog",
                "skrining_dulu"
            ]
        })

# ====================================================================
# 2. JAWABAN PER PERTANYAAN SRQ20
# ====================================================================
@method_decorator(csrf_exempt, name='dispatch')
class AIRAQuestion(View):
    """
    Input: answer YA / TIDAK
    Output: micro-response + nomor pertanyaan berikutnya
    """

    def post(self, request):
        data = json.loads(request.body.decode("utf-8"))

        session_id = data.get("session_id")
        q_no = data.get("question_no")
        answer = data.get("answer")

        session = get_session(session_id)
        if session is None:
            return JsonResponse({"error": "Session not found"}, status=404)

        engine = session["engine"]

        ans_bool = (answer.strip().upper() == "YA")
        engine.record_answer(q_no, ans_bool)

        # log jawaban
        session["log"]["answers"].append(1 if ans_bool else 0)

                # micro response
                # micro response
        question_text = next(q[1] for q in SRQ20_QUESTIONS if q[0] == q_no)
        prompt = engine.build_prompt(question_text, ans_bool)

        try:
            reply = call_ollama(prompt)
            if not reply or not reply.strip():
                reply = "Terima kasih telah menjawab. 😊"
        except Exception as e:
            print(f"[ERROR call_ollama] Q{q_no}={answer}: {e}")
            reply = "Maaf, saat ini AIRA sedang offline. Silakan lanjutkan — saya tetap mencatat jawaban Anda."

        print(f"✅ Micro-response Q{q_no} ({answer}): {reply[:50]}...")
        # next question
        idx = [q[0] for q in SRQ20_QUESTIONS].index(q_no)
        next_q = SRQ20_QUESTIONS[idx + 1][0] if idx + 1 < len(SRQ20_QUESTIONS) else None

        return JsonResponse({
            "micro_response": reply,
            "next_question": next_q,
            "done": next_q is None,
        })


# ====================================================================
# 3. RINGKASAN AKHIR SRQ20
# ====================================================================
class AIRAResult(View):
    """
    Setelah selesai skrining → ringkasan + follow-up pertama + schedule
    """

    def post(self, request):
        data = json.loads(request.body.decode("utf-8"))
        session_id = data.get("session_id")

        session = get_session(session_id)
        if session is None:
            return JsonResponse({"error": "Session not found"}, status=404)

        engine = session["engine"]
        persona = session["persona"]

        final = engine.generate_final_summary(use_llm=False)

        # risk
        if final["urgent"]:
            risk = "urgent"
        else:
            risk = (
                "rendah" if engine.score <= 4
                else "sedang" if engine.score <= 9
                else "tinggi"
            )

        session["risk"] = risk

        # update log
        session["log"]["risk_level"] = risk
        session["log"]["score"] = engine.score
        session["log"]["timestamp_end"] = datetime.now().isoformat()

        # tulis log
        log_event(session["log"])

        # buat followup session
        follow_sess = FollowUpSession(persona, risk, summary=final["summary"])
        session["followup"] = follow_sess

        # jadwalkan follow-up
        def push_message():
            SCHEDULED_MESSAGES[session_id] = f"Pesan follow-up untuk risiko {risk}"

        schedule_followup(session_id, 5, push_message)

        return JsonResponse({
            "summary": final["summary"],
            "recommendation": final["recommendation"],
            "micro_actions": final["micro_actions"],
            "follow_up": final["follow_up"],
            "risk_level": risk,
            "message": "AIRA akan menghubungi Anda kembali (demo: 5 detik)."
        })


# ====================================================================
# 4. FOLLOW-UP START ("YA saya setuju")
# ====================================================================
class AIRAStartFollowup(View):

    def post(self, request):
        data = json.loads(request.body.decode("utf-8"))
        session_id = data.get("session_id")

        session = get_session(session_id)
        if session is None:
            return JsonResponse({"error": "Session not found"}, status=404)

        persona = session["persona"]
        risk = session["risk"]

        agent = FollowUpAgent()
        first_reply = agent.generate(persona, risk)

        # log
        session["log"]["followup_messages"].append({"aira_first_reply": first_reply})

        return JsonResponse({
            "reply": first_reply,
            "status": "follow-up started"
        })


# ====================================================================
# 5. CHAT DALAM FOLLOW-UP (Opsional, 1–2 pesan)
# ====================================================================
class AIRAChatFollowup(View):

    def post(self, request):
        data = json.loads(request.body.decode("utf-8"))
        session_id = data.get("session_id")
        message = data.get("message", "")

        session = get_session(session_id)
        if session is None:
            return JsonResponse({"error": "Session not found"}, status=404)

        persona = session["persona"]
        risk = session["risk"]

        agent = FollowUpAgent()
        reply = agent.generate(persona, risk, message)

        # log chat
        session["log"]["followup_messages"].append({
            "user": message,
            "aira": reply
        })

        return JsonResponse({"reply": reply})


# ====================================================================
# 6. POLLING SCHEDULED MESSAGES
# ====================================================================
class AIRAGetScheduled(View):

    def get(self, request):
        session_id = request.GET.get("session_id")

        if session_id in SCHEDULED_MESSAGES:
            msg = SCHEDULED_MESSAGES.pop(session_id)
            return JsonResponse({"followup_message": msg})

        return JsonResponse({"followup_message": None})


# ====================================================================
# 7. VIEWS UNTUK UI (TEMPLATE) — DITAMBAHKAN DI BAWAH
# ====================================================================

def demografi_view(request):
    """Langkah 1: Input demografi"""
    if request.method == 'POST':
        gender = request.POST.get('gender')
        age = request.POST.get('age')
        region = request.POST.get('region')

        if not all([gender, age, region]):
            return HttpResponseBadRequest("Semua field wajib diisi")

        try:
            age = int(age)
            if age < 10 or age > 100:
                return HttpResponseBadRequest("Usia harus antara 10-100 tahun")
        except ValueError:
            return HttpResponseBadRequest("Usia harus angka")

        # Simpan ke session
        request.session['gender'] = gender
        request.session['age'] = age
        request.session['region'] = region

        return render(request, 'pilihan_awal.html')

    return render(request, 'demografi.html')


def pilihan_awal_view(request):
    """Pilihan: Langsung Psikolog / Skrining Dulu"""
    gender = request.session.get('gender')
    age = request.session.get('age')
    region = request.session.get('region')

    if not all([gender, age, region]):
        return JsonResponse({"error": "Data demografi belum lengkap"}, status=400)

    return render(request, 'pilihan_awal.html')


def kuis_view(request, question_no):
    """Tampilkan pertanyaan SRQ20"""
    q_data = next((q for q in SRQ20_QUESTIONS if q[0] == question_no), None)
    if not q_data:
        return JsonResponse({"error": "Pertanyaan tidak ditemukan"}, status=404)

    context = {
        'question_no': question_no,
        'question_text': q_data[1],
        'category': q_data[2],
        'progress_percent': int((question_no / 20) * 100),
        'gender': request.session.get('gender'),
        'age': request.session.get('age'),
        'region': request.session.get('region'),
    }
    return render(request, 'kuis.html', context)


def hasil_view(request):
    """Tampilkan hasil skrining — versi simple (hanya sum)"""
    # Ambil session_id dari cookie
    session_id = request.COOKIES.get('session_id')
    if not session_id:
        return render(request, 'hasil.html', {
            'score': 0,
            'risk_level': 'belum',
            'recommendation': 'Anda belum menyelesaikan skrining. Silakan selesaikan dulu.',
        })

    # Ambil hasil dari session
    session = get_session(session_id)
    if not session:
        return render(request, 'hasil.html', {
            'score': 0,
            'risk_level': 'error',
            'recommendation': 'Data skrining tidak ditemukan.',
        })

    # Hitung skor dari jawaban (sum)
    score = sum(session["log"]["answers"])  # ← hanya jumlah YA

    # Tentukan risiko
    if session.get("risk") == "urgent":
        risk_level = "urgent"
    else:
        if score <= 4:
            risk_level = "rendah"
        elif score <= 9:
            risk_level = "sedang"
        else:
            risk_level = "tinggi"

    # Rekomendasi sederhana berdasarkan risiko
    if risk_level == "tinggi":
        recommendation = "Skrining positif: Risiko Gangguan Mental Tinggi. Dianjurkan konsultasi langsung dengan psikolog atau dokter."
    elif risk_level == "sedang":
        recommendation = "Skrining positif: Risiko Gangguan Mental Sedang. Pertimbangkan dukungan lanjutan dari AIRA atau profesional."
    elif risk_level == "rendah":
        recommendation = "Skrining negatif: Tidak ada indikasi gangguan mental. Tetap jaga kesehatan mental Anda!"
    else:
        recommendation = "Hasil belum tersedia."

    # Render template
    return render(request, 'hasil.html', {
        'score': score,
        'risk_level': risk_level,
        'recommendation': recommendation,
        'summary': "Skor Anda: {} / 20".format(score),
    })