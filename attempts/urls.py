"""Attempt URL patterns."""
from django.urls import path
from attempts import views

app_name = 'attempts'

urlpatterns = [
    path('start/<str:quiz_id>/', views.start_attempt, name='start'),
    path('<int:attempt_id>/', views.attempt_page, name='attempt_page'),
    path('<int:attempt_id>/save-answer/', views.save_answer, name='save_answer'),
    path('<int:attempt_id>/bookmark/', views.bookmark_question, name='bookmark'),
    path('<int:attempt_id>/navigate/<int:section_index>/<int:question_index>/',
         views.navigate_question, name='navigate'),
    path('<int:attempt_id>/submit-section/<int:section_index>/',
         views.submit_section, name='submit_section'),
    path('<int:attempt_id>/submit/', views.submit_quiz, name='submit_quiz'),
    path('<int:attempt_id>/result/', views.result, name='result'),
    path('<int:attempt_id>/focus-loss/', views.track_focus_loss, name='focus_loss'),
    path('history/', views.attempt_history, name='history'),
]
