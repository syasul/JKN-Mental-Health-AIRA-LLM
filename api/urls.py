
from django.urls import path
from .views import AIRAStart, AIRAChoice, AIRAQuestion, AIRAResult

app_name = 'api'

urlpatterns = [
    path('start/', AIRAStart.as_view(), name='aira_start'),
    path('choice/', AIRAChoice.as_view(), name='aira_choice'),
    path('question/', AIRAQuestion.as_view(), name='aira_question'),
    path('result/', AIRAResult.as_view(), name='aira_result'),
]
#    path('followup/receive/', AIRAReceiveFollowup.as_view()),  # sudah ada di versi lengkap
