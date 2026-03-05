"""Analytics URL patterns."""
from django.urls import path
from analytics import views

app_name = 'analytics'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('chart/accuracy/', views.chart_accuracy, name='chart_accuracy'),
    path('chart/sections/', views.chart_sections, name='chart_sections'),
    path('chart/distribution/', views.chart_distribution, name='chart_distribution'),
    path('chart/time/', views.chart_time, name='chart_time'),
    path('chart/subjects/', views.chart_subjects, name='chart_subjects'),
]
