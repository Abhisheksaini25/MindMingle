"""Root URL configuration for MindMingle."""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('quizzes/', include('quizzes.urls')),
    path('attempts/', include('attempts.urls')),
    path('analytics/', include('analytics.urls')),
    path('ai/', include('ai_engine.urls')),
    path('', RedirectView.as_view(url='/quizzes/explore/', permanent=False)),
]
