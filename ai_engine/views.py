"""
AI Engine views: Quiz generation form and performance insights.
"""
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.views.decorators.http import require_POST
from ai_engine import services
from quizzes import mongo
from attempts.models import QuizAttempt
from analytics.models import AnalyticsSummary


def _require_auth(request):
    return getattr(request, 'user_profile', None)


# ─── AI QUIZ GENERATOR ──────────────────────────────────────────

def generate_form(request):
    """Render the AI quiz generation form."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    context = {'profile': profile}
    return render(request, 'ai_engine/generate_form.html', context)


@require_POST
def generate_quiz(request):
    """Process AI quiz generation request."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    subject = request.POST.get('subject', '')
    num_questions = int(request.POST.get('num_questions', 10))
    difficulty = request.POST.get('difficulty', 'medium')
    num_sections = int(request.POST.get('num_sections', 1))
    
    question_types = {
        'mcq': int(request.POST.get('num_mcq', 0)),
        'msq': int(request.POST.get('num_msq', 0)),
        'integer': int(request.POST.get('num_integer', 0)),
        'short': int(request.POST.get('num_short', 0)),
    }
    
    # If no specific types chosen, default all to MCQ
    if sum(question_types.values()) == 0:
        question_types['mcq'] = num_questions
    
    try:
        result = services.generate_quiz_with_ai(
            subject=subject,
            num_questions=num_questions,
            difficulty=difficulty,
            question_types=question_types,
            num_sections=num_sections,
        )
        
        # Save to MongoDB
        quiz_data = {
            'title': result.get('title', f'{subject} Quiz'),
            'description': result.get('description', f'AI-generated quiz on {subject}'),
            'subject': subject,
            'tags': [subject.lower(), difficulty, 'ai-generated'],
            'is_public': False,
            'sections': result.get('sections', []),
        }
        
        quiz_id = mongo.create_quiz(profile.id, quiz_data)
        
        if request.headers.get('HX-Request'):
            return HttpResponse(
                f'<script>window.location.href="/quizzes/{quiz_id}/edit/"</script>',
                content_type='text/html'
            )
        
        return redirect('quizzes:edit', quiz_id=quiz_id)
        
    except Exception as e:
        error_msg = str(e)
        if request.headers.get('HX-Request'):
            return render(request, 'ai_engine/partials/generation_error.html', {
                'error': error_msg,
                'profile': profile,
            })
        
        context = {
            'profile': profile,
            'error': error_msg,
            'form_data': request.POST,
        }
        return render(request, 'ai_engine/generate_form.html', context)


# ─── AI PERFORMANCE INSIGHTS ────────────────────────────────────

def get_insights(request, attempt_id):
    """Generate and display AI performance insights for an attempt."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile).first()
    if not attempt or attempt.status != 'completed':
        return redirect('quizzes:explore')
    
    # Check for existing insights
    existing = AnalyticsSummary.objects.filter(quiz_attempt=attempt).first()
    if existing:
        context = {
            'insights': existing,
            'attempt': attempt,
            'profile': profile,
        }
        return render(request, 'ai_engine/insights.html', context)
    
    # Build attempt data for AI analysis
    quiz = mongo.get_quiz(attempt.quiz_id)
    sections_data = []
    
    for sa in attempt.section_attempts.all():
        section_info = {'name': sa.section_name, 'score': sa.score, 'max_score': sa.max_score, 'questions': []}
        
        quiz_section = None
        if quiz and sa.section_index < len(quiz.get('sections', [])):
            quiz_section = quiz['sections'][sa.section_index]
        
        for qa in sa.question_attempts.all():
            q_info = {
                'text': '',
                'user_answer': qa.selected_answer,
                'correct_answer': '',
                'is_correct': qa.is_correct,
                'time_taken': qa.time_taken,
            }
            
            if quiz_section and qa.question_index < len(quiz_section.get('questions', [])):
                q_data = quiz_section['questions'][qa.question_index]
                q_info['text'] = q_data.get('question_text', '')
                q_info['correct_answer'] = q_data.get('correct_answer', '')
            
            section_info['questions'].append(q_info)
        
        sections_data.append(section_info)
    
    attempt_data = {
        'quiz_title': attempt.quiz_title,
        'total_score': attempt.total_score,
        'max_score': attempt.max_score,
        'percentage': attempt.percentage,
        'sections': sections_data,
    }
    
    try:
        result = services.generate_performance_insights(attempt_data)
        
        # Save to database
        summary = AnalyticsSummary.objects.create(
            user=profile,
            quiz_attempt=attempt,
            strengths='\n'.join(result.get('strengths', [])),
            weaknesses='\n'.join(result.get('weaknesses', [])),
            recommendations='\n'.join(result.get('recommendations', [])),
            ai_insights_json=result,
        )
        
        context = {
            'insights': summary,
            'insights_data': result,
            'attempt': attempt,
            'profile': profile,
        }
        return render(request, 'ai_engine/insights.html', context)
        
    except Exception as e:
        context = {
            'error': str(e),
            'attempt': attempt,
            'profile': profile,
        }
        return render(request, 'ai_engine/insights.html', context)
