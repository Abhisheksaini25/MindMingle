"""Quiz URL patterns."""
from django.urls import path
from quizzes import views

app_name = 'quizzes'

urlpatterns = [
    path('explore/', views.explore, name='explore'),
    path('my/', views.my_quizzes, name='my_quizzes'),
    path('create/', views.quiz_create, name='create'),
    path('<str:quiz_id>/', views.quiz_detail, name='detail'),
    path('<str:quiz_id>/edit/', views.quiz_edit, name='edit'),
    path('<str:quiz_id>/delete/', views.quiz_delete, name='delete'),
    path('<str:quiz_id>/clone/', views.quiz_clone, name='clone'),
    path('<str:quiz_id>/leaderboard/', views.leaderboard, name='leaderboard'),
    # HTMX endpoints
    path('<str:quiz_id>/add-section/', views.add_section, name='add_section'),
    path('<str:quiz_id>/section/<int:section_index>/add-question/', views.add_question, name='add_question'),
    path('<str:quiz_id>/section/<int:section_index>/remove/', views.remove_section, name='remove_section'),
    path('<str:quiz_id>/section/<int:section_index>/question/<int:question_index>/remove/', views.remove_question, name='remove_question'),
    path('<str:quiz_id>/section/<int:section_index>/question-form/', views.question_form, name='question_form'),
]
