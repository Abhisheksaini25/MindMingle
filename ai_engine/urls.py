"""AI Engine URL patterns."""
from django.urls import path
from ai_engine import views

app_name = 'ai_engine'

urlpatterns = [
    path('generate/', views.generate_form, name='generate_form'),
    path('generate/submit/', views.generate_quiz, name='generate_quiz'),
    path('insights/<int:attempt_id>/', views.get_insights, name='insights'),
]
