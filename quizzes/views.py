"""
Quiz views for CRUD operations.
Quiz data lives in MongoDB; these views use quizzes.mongo helpers.
HTMX partials are used for dynamic form interactions.
"""
import json
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST, require_GET
from quizzes import mongo


def _require_auth(request):
    """Helper: return user_profile or None."""
    return getattr(request, 'user_profile', None)


# ─── EXPLORE (Public Quizzes) ────────────────────────────────────

def explore(request):
    """Public quiz discovery page with search and filters."""
    profile = _require_auth(request)
    
    search = request.GET.get('search', '')
    subject = request.GET.get('subject', '')
    tags = request.GET.get('tags', '')
    
    if search or subject or tags:
        quizzes = mongo.search_quizzes(search, subject=subject, tags=tags)
    else:
        quizzes = mongo.list_quizzes(is_public=True, limit=50)
    
    # Enrich with stats
    for quiz in quizzes:
        stats = mongo.get_quiz_stats(quiz['_id'])
        quiz['total_questions'] = stats['total_questions']
        quiz['max_score'] = stats['max_score']
    
    context = {
        'quizzes': quizzes,
        'search': search,
        'subject': subject,
        'tags': tags,
        'profile': profile,
    }
    
    # HTMX partial response
    if request.headers.get('HX-Request'):
        return render(request, 'quizzes/partials/quiz_grid.html', context)
    
    return render(request, 'quizzes/explore.html', context)


# ─── MY QUIZZES ──────────────────────────────────────────────────

def my_quizzes(request):
    """List quizzes created by the current user."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    quizzes = mongo.list_quizzes(creator_id=profile.id)
    for quiz in quizzes:
        stats = mongo.get_quiz_stats(quiz['_id'])
        quiz['total_questions'] = stats['total_questions']
    
    context = {
        'quizzes': quizzes,
        'profile': profile,
    }
    return render(request, 'quizzes/my_quizzes.html', context)


# ─── CREATE QUIZ ─────────────────────────────────────────────────

def quiz_create(request):
    """Multi-step quiz creation form."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    if request.method == 'POST':
        # Parse tags from comma-separated string
        tags_str = request.POST.get('tags', '')
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]
        
        data = {
            'title': request.POST.get('title', 'Untitled Quiz'),
            'description': request.POST.get('description', ''),
            'subject': request.POST.get('subject', ''),
            'tags': tags,
            'is_public': request.POST.get('is_public') == 'on',
            'quiz_timer': int(request.POST.get('quiz_timer', 0)),
            'per_section_timer': request.POST.get('per_section_timer') == 'on',
            'per_question_timer': int(request.POST.get('per_question_timer', 0)),
            'allow_revisit': request.POST.get('allow_revisit') == 'on',
            'allow_section_switch': request.POST.get('allow_section_switch') == 'on',
            'lock_next_section': request.POST.get('lock_next_section') == 'on',
            'sections': [],
        }
        
        quiz_id = mongo.create_quiz(profile.id, data)
        return redirect('quizzes:edit', quiz_id=quiz_id)
    
    context = {'profile': profile}
    return render(request, 'quizzes/quiz_form.html', context)


# ─── EDIT QUIZ ───────────────────────────────────────────────────

def quiz_edit(request, quiz_id):
    """Edit quiz — main builder page with sections and questions."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    quiz = mongo.get_quiz(quiz_id)
    if not quiz or quiz['creator_id'] != profile.id:
        return redirect('quizzes:my_quizzes')
    
    if request.method == 'POST':
        tags_str = request.POST.get('tags', '')
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]
        
        update_data = {
            'title': request.POST.get('title', quiz['title']),
            'description': request.POST.get('description', quiz['description']),
            'subject': request.POST.get('subject', quiz.get('subject', '')),
            'tags': tags,
            'is_public': request.POST.get('is_public') == 'on',
            'timer_config': {
                'quiz_timer': int(request.POST.get('quiz_timer', 0)),
                'per_section_timer': request.POST.get('per_section_timer') == 'on',
                'per_question_timer': int(request.POST.get('per_question_timer', 0)),
            },
            'navigation_rules': {
                'allow_revisit': request.POST.get('allow_revisit') == 'on',
                'allow_section_switch': request.POST.get('allow_section_switch') == 'on',
                'lock_next_section': request.POST.get('lock_next_section') == 'on',
            },
        }
        mongo.update_quiz(quiz_id, update_data)
        quiz = mongo.get_quiz(quiz_id)
    
    context = {
        'quiz': quiz,
        'profile': profile,
        'question_types': [
            ('mcq', 'MCQ (Single Correct)'),
            ('msq', 'MSQ (Multiple Correct)'),
            ('integer', 'Integer Answer'),
            ('short', 'Short Answer (1-2 words)'),
        ],
    }
    return render(request, 'quizzes/quiz_edit.html', context)


# ─── QUIZ DETAIL ─────────────────────────────────────────────────

def quiz_detail(request, quiz_id):
    """View quiz details (read-only preview)."""
    profile = _require_auth(request)
    quiz = mongo.get_quiz(quiz_id)
    
    if not quiz:
        return redirect('quizzes:explore')
    
    # Check access
    if not quiz['is_public'] and (not profile or quiz['creator_id'] != profile.id):
        return redirect('quizzes:explore')
    
    stats = mongo.get_quiz_stats(quiz_id)
    is_owner = profile and quiz['creator_id'] == profile.id
    
    context = {
        'quiz': quiz,
        'stats': stats,
        'is_owner': is_owner,
        'profile': profile,
    }
    return render(request, 'quizzes/quiz_detail.html', context)


# ─── DELETE QUIZ ──────────────────────────────────────────────────

@require_POST
def quiz_delete(request, quiz_id):
    """Delete a quiz (owner only)."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    quiz = mongo.get_quiz(quiz_id)
    if quiz and quiz['creator_id'] == profile.id:
        mongo.delete_quiz(quiz_id)
    
    if request.headers.get('HX-Request'):
        return HttpResponse('')
    return redirect('quizzes:my_quizzes')


# ─── CLONE QUIZ ──────────────────────────────────────────────────

@require_POST
def quiz_clone(request, quiz_id):
    """Clone a public quiz to user's collection."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    new_id = mongo.clone_quiz(quiz_id, profile.id)
    if new_id:
        return redirect('quizzes:edit', quiz_id=new_id)
    return redirect('quizzes:explore')


# ─── HTMX: ADD SECTION ──────────────────────────────────────────

@require_POST
def add_section(request, quiz_id):
    """HTMX endpoint: add a new section to a quiz."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    section_data = {
        'name': request.POST.get('section_name', 'New Section'),
        'timer': int(request.POST.get('section_timer', 0)),
        'passing_percentage': int(request.POST.get('passing_percentage', 0)),
    }
    
    mongo.add_section(quiz_id, section_data)
    quiz = mongo.get_quiz(quiz_id)
    
    context = {
        'quiz': quiz,
        'profile': profile,
        'question_types': [
            ('mcq', 'MCQ (Single Correct)'),
            ('msq', 'MSQ (Multiple Correct)'),
            ('integer', 'Integer Answer'),
            ('short', 'Short Answer (1-2 words)'),
        ],
    }
    return render(request, 'quizzes/partials/sections_list.html', context)


# ─── HTMX: ADD QUESTION ─────────────────────────────────────────

@require_POST
def add_question(request, quiz_id, section_index):
    """HTMX endpoint: add a question to a section."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    q_type = request.POST.get('type', 'mcq')
    
    # Parse options for MCQ/MSQ
    options = []
    if q_type in ('mcq', 'msq'):
        option_count = int(request.POST.get('option_count', 4))
        for i in range(option_count):
            opt = request.POST.get(f'option_{i}', '')
            if opt:
                options.append(opt)
    
    # Parse correct answer
    correct_answer = request.POST.get('correct_answer', '')
    if q_type == 'msq':
        # Multiple correct answers as comma-separated
        correct_answer = request.POST.getlist('correct_answers', [])
        if not correct_answer:
            correct_answer = [a.strip() for a in request.POST.get('correct_answer', '').split(',') if a.strip()]
    
    question_data = {
        'type': q_type,
        'question_text': request.POST.get('question_text', ''),
        'options': options,
        'correct_answer': correct_answer,
        'marks': request.POST.get('marks', 1),
        'negative_marks': request.POST.get('negative_marks', 0),
        'explanation': request.POST.get('explanation', ''),
    }
    
    mongo.add_question(quiz_id, section_index, question_data)
    quiz = mongo.get_quiz(quiz_id)
    
    context = {
        'quiz': quiz,
        'section_index': section_index,
        'section': quiz['sections'][section_index],
        'profile': profile,
    }
    return render(request, 'quizzes/partials/questions_list.html', context)


# ─── HTMX: REMOVE QUESTION ──────────────────────────────────────

@require_POST
def remove_question(request, quiz_id, section_index, question_index):
    """HTMX endpoint: remove a question from a section."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    mongo.remove_question(quiz_id, section_index, question_index)
    quiz = mongo.get_quiz(quiz_id)
    
    context = {
        'quiz': quiz,
        'section_index': section_index,
        'section': quiz['sections'][section_index],
        'profile': profile,
    }
    return render(request, 'quizzes/partials/questions_list.html', context)


# ─── HTMX: REMOVE SECTION ───────────────────────────────────────

@require_POST
def remove_section(request, quiz_id, section_index):
    """HTMX endpoint: remove a section from a quiz."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    mongo.remove_section(quiz_id, section_index)
    quiz = mongo.get_quiz(quiz_id)
    
    context = {
        'quiz': quiz,
        'profile': profile,
        'question_types': [
            ('mcq', 'MCQ (Single Correct)'),
            ('msq', 'MSQ (Multiple Correct)'),
            ('integer', 'Integer Answer'),
            ('short', 'Short Answer (1-2 words)'),
        ],
    }
    return render(request, 'quizzes/partials/sections_list.html', context)


# ─── HTMX: QUESTION FORM ────────────────────────────────────────

def question_form(request, quiz_id, section_index):
    """HTMX: render the appropriate question form based on type."""
    q_type = request.GET.get('type', 'mcq')
    
    context = {
        'quiz_id': quiz_id,
        'section_index': section_index,
        'question_type': q_type,
    }
    return render(request, 'quizzes/partials/question_form.html', context)


# ─── LEADERBOARD ─────────────────────────────────────────────────

def leaderboard(request, quiz_id):
    """Leaderboard for a public quiz."""
    from attempts.models import QuizAttempt
    from accounts.models import UserProfile
    
    quiz = mongo.get_quiz(quiz_id)
    if not quiz or not quiz['is_public']:
        return redirect('quizzes:explore')
    
    attempts = QuizAttempt.objects.filter(
        quiz_id=quiz_id,
        status='completed'
    ).select_related('user').order_by('-percentage', 'finished_at')[:50]
    
    context = {
        'quiz': quiz,
        'attempts': attempts,
        'profile': _require_auth(request),
    }
    return render(request, 'quizzes/leaderboard.html', context)
