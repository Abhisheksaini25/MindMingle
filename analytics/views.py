"""
Analytics views: Dashboard with Chart.js data endpoints.
Provides JSON data for charts and renders the analytics dashboard.
"""
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.db.models import Avg, Count, Sum, F
from attempts.models import QuizAttempt, SectionAttempt, QuestionAttempt
from analytics.models import AnalyticsSummary


def _require_auth(request):
    return getattr(request, 'user_profile', None)


# ─── DASHBOARD ───────────────────────────────────────────────────

def dashboard(request):
    """Main analytics dashboard page."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    # Quick stats
    attempts = QuizAttempt.objects.filter(user=profile, status='completed')
    total_attempts = attempts.count()
    avg_score = attempts.aggregate(avg=Avg('percentage'))['avg'] or 0
    total_quizzes = attempts.values('quiz_id').distinct().count()
    
    # Recent AI insights
    recent_insights = AnalyticsSummary.objects.filter(user=profile).first()
    
    context = {
        'profile': profile,
        'total_attempts': total_attempts,
        'avg_score': round(avg_score, 1),
        'total_quizzes': total_quizzes,
        'recent_insights': recent_insights,
    }
    return render(request, 'analytics/dashboard.html', context)


# ─── CHART DATA: ACCURACY OVER TIME ─────────────────────────────

def chart_accuracy(request):
    """JSON endpoint: accuracy percentage over recent attempts."""
    profile = _require_auth(request)
    if not profile:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    attempts = QuizAttempt.objects.filter(
        user=profile, status='completed'
    ).order_by('started_at')[:20]
    
    data = {
        'labels': [a.started_at.strftime('%b %d') for a in attempts],
        'data': [round(a.percentage, 1) for a in attempts],
    }
    return JsonResponse(data)


# ─── CHART DATA: SECTION PERFORMANCE ────────────────────────────

def chart_sections(request):
    """JSON endpoint: average score per section name."""
    profile = _require_auth(request)
    if not profile:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    sections = SectionAttempt.objects.filter(
        quiz_attempt__user=profile,
        quiz_attempt__status='completed'
    ).values('section_name').annotate(
        avg_score=Avg('percentage')
    ).order_by('-avg_score')[:10]
    
    data = {
        'labels': [s['section_name'] or 'Unknown' for s in sections],
        'data': [round(s['avg_score'], 1) for s in sections],
    }
    return JsonResponse(data)


# ─── CHART DATA: CORRECT VS INCORRECT ───────────────────────────

def chart_distribution(request):
    """JSON endpoint: overall correct vs incorrect vs unanswered."""
    profile = _require_auth(request)
    if not profile:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    questions = QuestionAttempt.objects.filter(
        section_attempt__quiz_attempt__user=profile,
        section_attempt__quiz_attempt__status='completed'
    )
    
    total = questions.count()
    correct = questions.filter(is_correct=True).count()
    answered = questions.filter(is_answered=True).count()
    incorrect = answered - correct
    unanswered = total - answered
    
    data = {
        'labels': ['Correct', 'Incorrect', 'Unanswered'],
        'data': [correct, incorrect, unanswered],
    }
    return JsonResponse(data)


# ─── CHART DATA: TIME DISTRIBUTION ──────────────────────────────

def chart_time(request):
    """JSON endpoint: average time per attempt."""
    profile = _require_auth(request)
    if not profile:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    attempts = QuizAttempt.objects.filter(
        user=profile, status='completed', finished_at__isnull=False
    ).order_by('started_at')[:20]
    
    data = {
        'labels': [a.quiz_title[:20] for a in attempts],
        'data': [round(a.duration_seconds / 60, 1) for a in attempts],  # in minutes
    }
    return JsonResponse(data)


# ─── CHART DATA: SUBJECT HEATMAP ────────────────────────────────

def chart_subjects(request):
    """JSON endpoint: performance by quiz subject (from quiz title)."""
    profile = _require_auth(request)
    if not profile:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    attempts = QuizAttempt.objects.filter(
        user=profile, status='completed'
    ).values('quiz_title').annotate(
        avg_score=Avg('percentage'),
        count=Count('id')
    ).order_by('-count')[:10]
    
    data = {
        'labels': [a['quiz_title'][:25] for a in attempts],
        'data': [round(a['avg_score'], 1) for a in attempts],
        'counts': [a['count'] for a in attempts],
    }
    return JsonResponse(data)
