from django.urls import path
from . import views

app_name = 'ui'

urlpatterns = [
    path('', views.demografi_view, name='demografi'),
    path('pilihan/', views.pilihan_awal_view, name='pilihan_awal'),
    path('kuis/<int:question_no>/', views.kuis_view, name='kuis'),
    path('hasil/', views.hasil_view, name='hasil'),
]