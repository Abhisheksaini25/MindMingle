"""
Gemini AI integration services.
Provides two core capabilities:
1. AI Quiz Generation — generate quiz content from a prompt
2. AI Performance Insights — analyze user performance and provide feedback
"""
import json
import re
from django.conf import settings

try:
    import google.generativeai as genai
except ImportError:
    genai = None


def _get_model():
    """Initialize and return the Gemini generative model."""
    if not genai:
        raise ImportError("google-generativeai package is not installed")
    
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in environment variables")
    
    genai.configure(api_key=api_key)
    return genai.GenerativeModel('gemini-2.5-flash')


def _extract_json(text):
    """Extract JSON from AI response text (handles markdown code blocks)."""
    # Try to find JSON in code blocks
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    
    # Try to parse the entire response as JSON
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        # Try to find JSON object/array in the text
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            end = text.rfind(end_char)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end + 1])
                except json.JSONDecodeError:
                    continue
        
        raise ValueError(f"Could not extract valid JSON from AI response")


# ─── AI QUIZ GENERATION ─────────────────────────────────────────

def generate_quiz_with_ai(subject, num_questions, difficulty, question_types, num_sections=1):
    """
    Generate a quiz using Gemini AI.
    
    Args:
        subject: Subject/topic for the quiz
        num_questions: Total number of questions
        difficulty: 'easy', 'medium', or 'hard'
        question_types: dict with counts, e.g. {'mcq': 5, 'msq': 2, 'integer': 2, 'short': 1}
        num_sections: Number of sections to divide questions into
    
    Returns:
        dict: Quiz structure ready for MongoDB insertion
    """
    model = _get_model()
    
    # Build question type breakdown
    type_breakdown = []
    for q_type, count in question_types.items():
        if count > 0:
            type_names = {
                'mcq': 'MCQ (Multiple Choice, Single Correct Answer)',
                'msq': 'MSQ (Multiple Select, Multiple Correct Answers)',
                'integer': 'Integer Answer (numerical answer)',
                'short': 'Short Answer (1-2 word answer)',
            }
            type_breakdown.append(f"- {count} {type_names.get(q_type, q_type)} questions")
    
    type_str = "\n".join(type_breakdown) if type_breakdown else f"- {num_questions} MCQ questions"
    
    prompt = f"""Generate a quiz on the subject: "{subject}"

Requirements:
- Difficulty level: {difficulty}
- Total questions: {num_questions}
- Number of sections: {num_sections}
- Question type breakdown:
{type_str}

IMPORTANT: Respond with ONLY valid JSON in the following exact format. No explanation, no markdown, just JSON:

{{
  "title": "Quiz title here",
  "description": "Brief description of the quiz",
  "subject": "{subject}",
  "sections": [
    {{
      "name": "Section Name",
      "timer": 0,
      "passing_percentage": 40,
      "questions": [
        {{
          "type": "mcq",
          "question_text": "The question text here?",
          "options": ["Option A", "Option B", "Option C", "Option D"],
          "correct_answer": "Option A",
          "marks": 1,
          "negative_marks": 0,
          "explanation": "Brief explanation of the answer"
        }},
        {{
          "type": "msq",
          "question_text": "Select all that apply...",
          "options": ["Option A", "Option B", "Option C", "Option D"],
          "correct_answer": ["Option A", "Option C"],
          "marks": 2,
          "negative_marks": 0,
          "explanation": "Explanation here"
        }},
        {{
          "type": "integer",
          "question_text": "What is the value of...?",
          "options": [],
          "correct_answer": "42",
          "marks": 1,
          "negative_marks": 0,
          "explanation": "Explanation here"
        }},
        {{
          "type": "short",
          "question_text": "Name the...",
          "options": [],
          "correct_answer": "Answer",
          "marks": 1,
          "negative_marks": 0,
          "explanation": "Explanation here"
        }}
      ]
    }}
  ]
}}

Rules:
1. Each section should contain a roughly equal distribution of questions
2. For MCQ: exactly 4 options, one correct answer (string)
3. For MSQ: 4-6 options, multiple correct answers (array of strings)
4. For Integer: no options, correct_answer is a number as string
5. For Short: no options, correct_answer is 1-2 words
6. Questions should be factually accurate and educationally valuable
7. Difficulty should match: {difficulty}
8. Split into {num_sections} section(s) with descriptive names
"""

    response = model.generate_content(prompt)
    result = _extract_json(response.text)
    
    # Validate structure
    if 'sections' not in result:
        raise ValueError("AI response missing 'sections' field")
    
    for section in result['sections']:
        if 'questions' not in section:
            section['questions'] = []
        if 'name' not in section:
            section['name'] = 'General'
        if 'timer' not in section:
            section['timer'] = 0
        if 'passing_percentage' not in section:
            section['passing_percentage'] = 40
        
        for q in section['questions']:
            # Ensure required fields
            q.setdefault('type', 'mcq')
            q.setdefault('question_text', '')
            q.setdefault('options', [])
            q.setdefault('correct_answer', '')
            q.setdefault('marks', 1)
            q.setdefault('negative_marks', 0)
            q.setdefault('explanation', '')
            
            # Type validation
            if q['type'] not in ('mcq', 'msq', 'integer', 'short'):
                q['type'] = 'mcq'
    
    return result


# ─── AI PERFORMANCE INSIGHTS ────────────────────────────────────

def generate_performance_insights(attempt_data):
    """
    Generate performance insights using Gemini AI.
    
    Args:
        attempt_data: dict with user's attempt info:
            - quiz_title, total_score, max_score, percentage
            - sections: [{name, score, max_score, questions: [{text, user_answer, correct_answer, is_correct, time_taken}]}]
    
    Returns:
        dict: { strengths, weaknesses, recommendations, study_plan, summary }
    """
    model = _get_model()
    
    # Build the analysis prompt
    sections_text = ""
    for section in attempt_data.get('sections', []):
        sections_text += f"\n\n### Section: {section.get('name', 'Unknown')}"
        sections_text += f"\nScore: {section.get('score', 0)}/{section.get('max_score', 0)}"
        
        for q in section.get('questions', []):
            status = '✓ Correct' if q.get('is_correct') else '✗ Incorrect'
            sections_text += f"\n- Q: {q.get('text', 'N/A')}"
            sections_text += f"\n  User Answer: {q.get('user_answer', 'Not answered')}"
            sections_text += f"\n  Correct Answer: {q.get('correct_answer', 'N/A')}"
            sections_text += f"\n  Status: {status}"
    
    prompt = f"""Analyze this quiz performance and provide insights:

Quiz: {attempt_data.get('quiz_title', 'Unknown')}
Overall Score: {attempt_data.get('total_score', 0)}/{attempt_data.get('max_score', 0)} ({attempt_data.get('percentage', 0):.1f}%)

{sections_text}

Respond with ONLY valid JSON:
{{
  "strengths": ["List of areas where the student performed well"],
  "weaknesses": ["List of areas where improvement is needed"],
  "recommendations": ["Specific study recommendations"],
  "study_plan": "A brief personalized study plan",
  "summary": "A 2-3 sentence overall performance summary",
  "score_rating": "excellent/good/average/needs_improvement/poor"
}}
"""

    response = model.generate_content(prompt)
    result = _extract_json(response.text)
    
    # Ensure required fields
    result.setdefault('strengths', [])
    result.setdefault('weaknesses', [])
    result.setdefault('recommendations', [])
    result.setdefault('study_plan', '')
    result.setdefault('summary', '')
    result.setdefault('score_rating', 'average')
    
    return result
