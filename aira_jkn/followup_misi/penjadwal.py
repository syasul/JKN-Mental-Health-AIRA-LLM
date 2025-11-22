# followup_misi/penjadwal.py

import datetime
import threading
import time

SCHEDULE_DB = {}

def schedule_followup(user_id, delay_seconds, task_fn, *args, **kwargs):
    # validasi dulu
    try:
        delay = int(delay_seconds)
    except:
        print("[Scheduler] ERROR: delay_seconds harus integer →", delay_seconds)
        return False

    def worker():
        print(f"[Scheduler] Follow-up dijadwalkan dalam {delay} detik...")
        try:
            time.sleep(delay)
        except Exception as e:
            print("[Scheduler] ERROR saat sleep:", e)
            return

        print(f"[Scheduler] Menjalankan follow-up untuk user {user_id}...")
        try:
            task_fn(*args, **kwargs)
        except Exception as e:
            print("[Scheduler] ERROR menjalankan task:", e)

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    SCHEDULE_DB[user_id] = {
        "next_due": datetime.datetime.utcnow() +
                     datetime.timedelta(seconds=delay)
    }

    return True
