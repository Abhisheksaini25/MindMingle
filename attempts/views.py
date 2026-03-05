"""
Attempt views: start quiz, navigate questions, save answers, submit sections/quiz.
Heavy use of HTMX for auto-save and dynamic navigation.
"""
import json
from datetime import datetime, timezone
from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from attempts.models import QuizAttempt, SectionAttempt, QuestionAttempt
from quizzes import mongo


def _require_auth(request):
    return getattr(request, 'user_profile', None)


# ─── START ATTEMPT ───────────────────────────────────────────────

def start_attempt(request, quiz_id):
    """Start a new quiz attempt or resume an existing one."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    quiz = mongo.get_quiz(quiz_id)
    if not quiz:
        return redirect('quizzes:explore')
    
    # Check for existing in-progress attempt (resume support)
    existing = QuizAttempt.objects.filter(
        user=profile,
        quiz_id=quiz_id,
        status='in_progress'
    ).first()
    
    if existing:
        attempt = existing
    else:
        # Calculate max score
        max_score = 0
        for section in quiz.get('sections', []):
            for q in section.get('questions', []):
                max_score += q.get('marks', 1)
        
        # Create new attempt
        attempt = QuizAttempt.objects.create(
            user=profile,
            quiz_id=quiz_id,
            quiz_title=quiz.get('title', 'Untitled'),
            max_score=max_score,
        )
        
        # Create section and question attempt records
        for s_idx, section in enumerate(quiz.get('sections', [])):
            section_max = sum(q.get('marks', 1) for q in section.get('questions', []))
            sa = SectionAttempt.objects.create(
                quiz_attempt=attempt,
                section_index=s_idx,
                section_name=section.get('name', f'Section {s_idx + 1}'),
                max_score=section_max,
            )
            
            for q_idx in range(len(section.get('questions', []))):
                QuestionAttempt.objects.create(
                    section_attempt=sa,
                    question_index=q_idx,
                )
    
    return redirect('attempts:attempt_page', attempt_id=attempt.id)


# ─── ATTEMPT PAGE ────────────────────────────────────────────────

def attempt_page(request, attempt_id):
    """Main attempt interface with timer, palette, and question display."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile).first()
    if not attempt or attempt.status != 'in_progress':
        if attempt and attempt.status == 'completed':
            return redirect('attempts:result', attempt_id=attempt.id)
        return redirect('quizzes:explore')
    
    quiz = mongo.get_quiz(attempt.quiz_id)
    if not quiz:
        return redirect('quizzes:explore')
    
    sections = quiz.get('sections', [])
    section_attempts = attempt.section_attempts.all()
    
    # Build question palette data
    palette = []
    for sa in section_attempts:
        section_questions = []
        for qa in sa.question_attempts.all():
            section_questions.append({
                'index': qa.question_index,
                'is_answered': qa.is_answered,
                'is_bookmarked': qa.is_bookmarked,
                'section_index': sa.section_index,
            })
        palette.append({
            'name': sa.section_name,
            'index': sa.section_index,
            'questions': section_questions,
            'submitted': sa.submitted,
            'passed': sa.passed,
        })
    
    # Current question data
    current_s = attempt.current_section
    current_q = attempt.current_question
    
    current_section = sections[current_s] if current_s < len(sections) else None
    current_question = None
    current_qa = None
    
    if current_section:
        questions = current_section.get('questions', [])
        if current_q < len(questions):
            current_question = questions[current_q]
        
        sa = section_attempts.filter(section_index=current_s).first()
        if sa:
            current_qa = sa.question_attempts.filter(question_index=current_q).first()
    
    # Compute navigation indices for template
    total_questions_in_section = len(current_section.get('questions', [])) if current_section else 0
    is_last_question = current_q >= total_questions_in_section - 1
    next_question_index = min(current_q + 1, total_questions_in_section - 1)
    prev_question_index = max(current_q - 1, 0)

    context = {
        'attempt': attempt,
        'quiz': quiz,
        'palette': palette,
        'current_section': current_section,
        'current_section_index': current_s,
        'current_question': current_question,
        'current_question_index': current_q,
        'current_qa': current_qa,
        'navigation_rules': quiz.get('navigation_rules', {}),
        'timer_config': quiz.get('timer_config', {}),
        'is_last_question': is_last_question,
        'next_question_index': next_question_index,
        'prev_question_index': prev_question_index,
        'profile': profile,
    }
    return render(request, 'attempts/attempt.html', context)


# ─── NAVIGATE TO QUESTION ────────────────────────────────────────

def navigate_question(request, attempt_id, section_index, question_index):
    """HTMX: navigate to a specific question."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if not attempt:
        return HttpResponse('Not found', status=404)
    
    quiz = mongo.get_quiz(attempt.quiz_id)
    if not quiz:
        return HttpResponse('Quiz not found', status=404)
    
    nav_rules = quiz.get('navigation_rules', {})
    sections = quiz.get('sections', [])
    
    # Check navigation rules
    if not nav_rules.get('allow_section_switch', True) and section_index != attempt.current_section:
        # Check if previous sections are cleared
        if nav_rules.get('lock_next_section', False):
            for i in range(section_index):
                sa = attempt.section_attempts.filter(section_index=i).first()
                if sa and not sa.passed:
                    return HttpResponse('Section locked', status=403)
    
    if not nav_rules.get('allow_revisit', True):
        # Can only go forward
        if section_index < attempt.current_section or \
           (section_index == attempt.current_section and question_index < attempt.current_question):
            return HttpResponse('Cannot revisit', status=403)
    
    # Update current position
    attempt.current_section = section_index
    attempt.current_question = question_index
    attempt.save(update_fields=['current_section', 'current_question'])
    
    # Get question data
    current_section = sections[section_index] if section_index < len(sections) else None
    current_question = None
    current_qa = None
    
    if current_section:
        questions = current_section.get('questions', [])
        if question_index < len(questions):
            current_question = questions[question_index]
        
        sa = attempt.section_attempts.filter(section_index=section_index).first()
        if sa:
            current_qa = sa.question_attempts.filter(question_index=question_index).first()
    
    context = {
        'attempt': attempt,
        'quiz': quiz,
        'current_section': current_section,
        'current_section_index': section_index,
        'current_question': current_question,
        'current_question_index': question_index,
        'current_qa': current_qa,
        'navigation_rules': nav_rules,
        'prev_question_index': max(question_index - 1, 0),
        'next_question_index': min(question_index + 1, len(current_section.get('questions', [])) - 1) if current_section else 0,
        'is_last_question': question_index >= len(current_section.get('questions', [])) - 1 if current_section else True,
    }
    return render(request, 'attempts/partials/question_display.html', context)


# ─── SAVE ANSWER (HTMX Auto-save) ───────────────────────────────

@require_POST
def save_answer(request, attempt_id):
    """HTMX: auto-save an answer without page reload."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if not attempt:
        return HttpResponse('Not found', status=404)
    
    section_index = int(request.POST.get('section_index', 0))
    question_index = int(request.POST.get('question_index', 0))
    answer = request.POST.get('answer', '')
    
    # Handle MSQ (multiple answers)
    answer_list = request.POST.getlist('answer_msq', [])
    if answer_list:
        answer = answer_list
    
    sa = attempt.section_attempts.filter(section_index=section_index).first()
    if not sa:
        return HttpResponse('Section not found', status=404)
    
    qa, created = QuestionAttempt.objects.get_or_create(
        section_attempt=sa,
        question_index=question_index,
    )
    qa.selected_answer = answer
    qa.is_answered = bool(answer) if isinstance(answer, str) else len(answer) > 0
    qa.save()
    
    # Update palette
    palette_data = []
    for sa_item in attempt.section_attempts.all():
        section_questions = []
        for qa_item in sa_item.question_attempts.all():
            section_questions.append({
                'index': qa_item.question_index,
                'is_answered': qa_item.is_answered,
                'is_bookmarked': qa_item.is_bookmarked,
                'section_index': sa_item.section_index,
            })
        palette_data.append({
            'name': sa_item.section_name,
            'index': sa_item.section_index,
            'questions': section_questions,
            'submitted': sa_item.submitted,
        })
    
    context = {
        'attempt': attempt,
        'palette': palette_data,
    }
    return render(request, 'attempts/partials/question_palette.html', context)


# ─── BOOKMARK QUESTION ───────────────────────────────────────────

@require_POST
def bookmark_question(request, attempt_id):
    """Toggle bookmark on a question."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if not attempt:
        return HttpResponse('Not found', status=404)
    
    section_index = int(request.POST.get('section_index', 0))
    question_index = int(request.POST.get('question_index', 0))
    
    sa = attempt.section_attempts.filter(section_index=section_index).first()
    if sa:
        qa = sa.question_attempts.filter(question_index=question_index).first()
        if qa:
            qa.is_bookmarked = not qa.is_bookmarked
            qa.save(update_fields=['is_bookmarked'])
    
    # Return updated palette
    quiz = mongo.get_quiz(attempt.quiz_id)
    section_attempts = attempt.section_attempts.all()
    palette = []
    for sa_item in section_attempts:
        section_questions = []
        for qa_item in sa_item.question_attempts.all():
            section_questions.append({
                'index': qa_item.question_index,
                'is_answered': qa_item.is_answered,
                'is_bookmarked': qa_item.is_bookmarked,
                'section_index': sa_item.section_index,
            })
        palette.append({
            'name': sa_item.section_name,
            'index': sa_item.section_index,
            'questions': section_questions,
            'submitted': sa_item.submitted,
            'passed': sa_item.passed,
        })
    
    context = {
        'attempt': attempt,
        'palette': palette,
    }
    return render(request, 'attempts/partials/question_palette.html', context)


# ─── SUBMIT SECTION ──────────────────────────────────────────────

@require_POST
def submit_section(request, attempt_id, section_index):
    """Submit a section and calculate score."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if not attempt:
        return HttpResponse('Not found', status=404)
    
    quiz = mongo.get_quiz(attempt.quiz_id)
    if not quiz:
        return HttpResponse('Quiz not found', status=404)
    
    sections = quiz.get('sections', [])
    if section_index >= len(sections):
        return HttpResponse('Invalid section', status=400)
    
    section = sections[section_index]
    questions = section.get('questions', [])
    passing_pct = section.get('passing_percentage', 0)
    
    sa = attempt.section_attempts.filter(section_index=section_index).first()
    if not sa:
        return HttpResponse('Section attempt not found', status=404)
    
    # Grade each question
    total_score = 0
    max_score = 0
    
    for q_idx, question in enumerate(questions):
        qa = sa.question_attempts.filter(question_index=q_idx).first()
        if not qa:
            continue
        
        marks = question.get('marks', 1)
        neg_marks = question.get('negative_marks', 0)
        max_score += marks
        
        correct = question.get('correct_answer', '')
        user_answer = qa.selected_answer
        
        is_correct = _check_answer(question['type'], user_answer, correct)
        
        if is_correct:
            qa.is_correct = True
            qa.marks_awarded = marks
            total_score += marks
        elif qa.is_answered:
            qa.is_correct = False
            qa.marks_awarded = -neg_marks
            total_score -= neg_marks
        
        qa.save()
    
    # Update section attempt
    sa.score = max(0, total_score)
    sa.max_score = max_score
    sa.percentage = (sa.score / max_score * 100) if max_score > 0 else 0
    sa.passed = sa.percentage >= passing_pct
    sa.submitted = True
    sa.save()
    
    # Check if all sections are submitted (auto-submit quiz)
    all_submitted = all(
        s.submitted for s in attempt.section_attempts.all()
    )
    
    if all_submitted:
        return _finalize_attempt(attempt, quiz)
    
    # Move to next section if available
    next_section = section_index + 1
    if next_section < len(sections):
        attempt.current_section = next_section
        attempt.current_question = 0
        attempt.save(update_fields=['current_section', 'current_question'])
    
    return redirect('attempts:attempt_page', attempt_id=attempt.id)


# ─── SUBMIT QUIZ ─────────────────────────────────────────────────

@require_POST
def submit_quiz(request, attempt_id):
    """Submit the entire quiz."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('Unauthorized', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if not attempt:
        return redirect('quizzes:explore')
    
    quiz = mongo.get_quiz(attempt.quiz_id)
    if not quiz:
        return redirect('quizzes:explore')
    
    # Grade any unsubmitted sections
    sections = quiz.get('sections', [])
    for s_idx, section in enumerate(sections):
        sa = attempt.section_attempts.filter(section_index=s_idx).first()
        if sa and not sa.submitted:
            _grade_section(sa, section)
    
    return _finalize_attempt(attempt, quiz)


# ─── RESULT PAGE ─────────────────────────────────────────────────

def result(request, attempt_id):
    """Quiz result page with score breakdown."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile).first()
    if not attempt:
        return redirect('quizzes:explore')
    
    quiz = mongo.get_quiz(attempt.quiz_id)
    section_attempts = attempt.section_attempts.all()
    
    # Build detailed results
    results = []
    for sa in section_attempts:
        section_data = {
            'name': sa.section_name,
            'score': sa.score,
            'max_score': sa.max_score,
            'percentage': sa.percentage,
            'passed': sa.passed,
            'questions': [],
        }
        
        # Get quiz section for question texts
        quiz_section = None
        if quiz and sa.section_index < len(quiz.get('sections', [])):
            quiz_section = quiz['sections'][sa.section_index]
        
        for qa in sa.question_attempts.all():
            q_data = {
                'index': qa.question_index,
                'selected_answer': qa.selected_answer,
                'is_correct': qa.is_correct,
                'marks_awarded': qa.marks_awarded,
            }
            
            if quiz_section and qa.question_index < len(quiz_section.get('questions', [])):
                q_info = quiz_section['questions'][qa.question_index]
                q_data['question_text'] = q_info.get('question_text', '')
                q_data['correct_answer'] = q_info.get('correct_answer', '')
                q_data['explanation'] = q_info.get('explanation', '')
                q_data['type'] = q_info.get('type', 'mcq')
                q_data['options'] = q_info.get('options', [])
            
            section_data['questions'].append(q_data)
        
        results.append(section_data)
    
    context = {
        'attempt': attempt,
        'quiz': quiz,
        'results': results,
        'profile': profile,
    }
    return render(request, 'attempts/result.html', context)


# ─── TRACK FOCUS LOSS ────────────────────────────────────────────

@require_POST
def track_focus_loss(request, attempt_id):
    """HTMX: increment focus loss counter (anti-cheat)."""
    profile = _require_auth(request)
    if not profile:
        return HttpResponse('', status=401)
    
    attempt = QuizAttempt.objects.filter(id=attempt_id, user=profile, status='in_progress').first()
    if attempt:
        attempt.focus_loss_count += 1
        attempt.save(update_fields=['focus_loss_count'])
    
    return HttpResponse('')


# ─── ATTEMPT HISTORY ─────────────────────────────────────────────

def attempt_history(request):
    """User's attempt history page."""
    profile = _require_auth(request)
    if not profile:
        return redirect('accounts:login')
    
    attempts = QuizAttempt.objects.filter(user=profile).order_by('-started_at')[:50]
    
    context = {
        'attempts': attempts,
        'profile': profile,
    }
    
    if request.headers.get('HX-Request'):
        return render(request, 'attempts/partials/attempt_list.html', context)
    
    return render(request, 'attempts/attempt_history.html', context)


# ─── HELPER FUNCTIONS ────────────────────────────────────────────

def _check_answer(q_type, user_answer, correct_answer):
    """Check if user's answer is correct based on question type."""
    if not user_answer:
        return False
    
    if q_type == 'mcq':
        return str(user_answer).strip().lower() == str(correct_answer).strip().lower()
    
    elif q_type == 'msq':
        if isinstance(user_answer, str):
            user_set = {a.strip().lower() for a in user_answer.split(',') if a.strip()}
        else:
            user_set = {str(a).strip().lower() for a in user_answer}
        
        if isinstance(correct_answer, str):
            correct_set = {a.strip().lower() for a in correct_answer.split(',') if a.strip()}
        else:
            correct_set = {str(a).strip().lower() for a in correct_answer}
        
        return user_set == correct_set
    
    elif q_type == 'integer':
        try:
            return int(user_answer) == int(correct_answer)
        except (ValueError, TypeError):
            return False
    
    elif q_type == 'short':
        return str(user_answer).strip().lower() == str(correct_answer).strip().lower()
    
    return False


def _grade_section(sa, section):
    """Grade all questions in a section."""
    questions = section.get('questions', [])
    total_score = 0
    max_score = 0
    
    for q_idx, question in enumerate(questions):
        qa = sa.question_attempts.filter(question_index=q_idx).first()
        if not qa:
            max_score += question.get('marks', 1)
            continue
        
        marks = question.get('marks', 1)
        neg_marks = question.get('negative_marks', 0)
        max_score += marks
        
        correct = question.get('correct_answer', '')
        is_correct = _check_answer(question['type'], qa.selected_answer, correct)
        
        if is_correct:
            qa.is_correct = True
            qa.marks_awarded = marks
            total_score += marks
        elif qa.is_answered:
            qa.is_correct = False
            qa.marks_awarded = -neg_marks
            total_score -= neg_marks
        
        qa.save()
    
    sa.score = max(0, total_score)
    sa.max_score = max_score
    sa.percentage = (sa.score / max_score * 100) if max_score > 0 else 0
    passing = section.get('passing_percentage', 0)
    sa.passed = sa.percentage >= passing
    sa.submitted = True
    sa.save()


def _finalize_attempt(attempt, quiz):
    """Finalize the quiz attempt and calculate totals."""
    total_score = 0
    max_score = 0
    
    for sa in attempt.section_attempts.all():
        total_score += sa.score
        max_score += sa.max_score
    
    attempt.total_score = total_score
    attempt.max_score = max_score
    attempt.percentage = (total_score / max_score * 100) if max_score > 0 else 0
    attempt.status = 'completed'
    attempt.finished_at = datetime.now(timezone.utc)
    attempt.save()
    
    return redirect('attempts:result', attempt_id=attempt.id)
