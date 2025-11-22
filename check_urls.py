
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aira_web.settings')
django.setup()

from django.urls import reverse

print("🔍 Mengecek URL Patterns...\n")

try:
    print("✅ /api/aira/start/      →", reverse('api:aira_start'))
    print("✅ /api/aira/choice/     →", reverse('api:aira_choice'))
    print("✅ /api/aira/question/   →", reverse('api:aira_question'))
    print("✅ /api/aira/result/     →", reverse('api:aira_result'))
    print("✅ /kuis/1/              →", reverse('ui:kuis', args=[1]))
except Exception as e:
    print("❌ Error:", e)