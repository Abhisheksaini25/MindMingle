"""
MongoDB helper functions for Quiz CRUD operations.
All quiz data (structure, sections, questions) lives in MongoDB.
"""
from datetime import datetime, timezone
from bson import ObjectId
from mindmingle.settings import get_mongo_db


def _get_collection():
    """Get the quizzes MongoDB collection."""
    db = get_mongo_db()
    return db['quizzes']


# ─── CREATE ───────────────────────────────────────────────────────

def create_quiz(creator_id, data):
    """
    Create a new quiz document in MongoDB.
    
    Args:
        creator_id: UserProfile ID (from Postgres)
        data: dict with quiz fields (title, description, sections, etc.)
    
    Returns:
        str: Inserted document ID as string
    """
    doc = {
        'creator_id': creator_id,
        'title': data.get('title', 'Untitled Quiz'),
        'description': data.get('description', ''),
        'subject': data.get('subject', ''),
        'tags': data.get('tags', []),
        'is_public': data.get('is_public', False),
        'timer_config': {
            'quiz_timer': data.get('quiz_timer', 0),  # 0 = no timer
            'per_section_timer': data.get('per_section_timer', False),
            'per_question_timer': data.get('per_question_timer', 0),
        },
        'navigation_rules': {
            'allow_revisit': data.get('allow_revisit', True),
            'allow_section_switch': data.get('allow_section_switch', True),
            'lock_next_section': data.get('lock_next_section', False),
        },
        'sections': data.get('sections', []),
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc),
    }
    
    result = _get_collection().insert_one(doc)
    return str(result.inserted_id)


# ─── READ ─────────────────────────────────────────────────────────

def get_quiz(quiz_id):
    """Get a single quiz by its MongoDB _id."""
    try:
        doc = _get_collection().find_one({'_id': ObjectId(quiz_id)})
        if doc:
            doc['_id'] = str(doc['_id'])
            doc['id'] = doc['_id']  # Django templates can't access _id
        return doc
    except Exception:
        return None


def list_quizzes(creator_id=None, is_public=None, limit=50, skip=0):
    """
    List quizzes with optional filters.
    
    Args:
        creator_id: Filter by creator (UserProfile ID)
        is_public: Filter by visibility
        limit: Max results
        skip: Offset for pagination
    """
    query = {}
    if creator_id is not None:
        query['creator_id'] = creator_id
    if is_public is not None:
        query['is_public'] = is_public
    
    cursor = _get_collection().find(query).sort('created_at', -1).skip(skip).limit(limit)
    quizzes = []
    for doc in cursor:
        doc['_id'] = str(doc['_id'])
        doc['id'] = doc['_id']
        quizzes.append(doc)
    return quizzes


def search_quizzes(query_text, subject=None, tags=None, difficulty=None, limit=50):
    """Search public quizzes with filters."""
    query = {'is_public': True}
    
    if query_text:
        query['$or'] = [
            {'title': {'$regex': query_text, '$options': 'i'}},
            {'description': {'$regex': query_text, '$options': 'i'}},
            {'subject': {'$regex': query_text, '$options': 'i'}},
        ]
    
    if subject:
        query['subject'] = {'$regex': subject, '$options': 'i'}
    
    if tags:
        tag_list = [t.strip() for t in tags.split(',') if t.strip()]
        if tag_list:
            query['tags'] = {'$in': tag_list}
    
    cursor = _get_collection().find(query).sort('created_at', -1).limit(limit)
    quizzes = []
    for doc in cursor:
        doc['_id'] = str(doc['_id'])
        doc['id'] = doc['_id']
        quizzes.append(doc)
    return quizzes


def count_quizzes(creator_id=None, is_public=None):
    """Count quizzes matching filters."""
    query = {}
    if creator_id is not None:
        query['creator_id'] = creator_id
    if is_public is not None:
        query['is_public'] = is_public
    return _get_collection().count_documents(query)


# ─── UPDATE ───────────────────────────────────────────────────────

def update_quiz(quiz_id, data):
    """Update quiz fields."""
    data['updated_at'] = datetime.now(timezone.utc)
    result = _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {'$set': data}
    )
    return result.modified_count > 0


def add_section(quiz_id, section_data):
    """Add a section to a quiz."""
    section = {
        'name': section_data.get('name', 'Untitled Section'),
        'timer': section_data.get('timer', 0),
        'passing_percentage': section_data.get('passing_percentage', 0),
        'questions': [],
    }
    result = _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {
            '$push': {'sections': section},
            '$set': {'updated_at': datetime.now(timezone.utc)}
        }
    )
    return result.modified_count > 0


def add_question(quiz_id, section_index, question_data):
    """Add a question to a specific section."""
    question = {
        'type': question_data.get('type', 'mcq'),
        'question_text': question_data.get('question_text', ''),
        'options': question_data.get('options', []),
        'correct_answer': question_data.get('correct_answer', ''),
        'marks': float(question_data.get('marks', 1)),
        'negative_marks': float(question_data.get('negative_marks', 0)),
        'explanation': question_data.get('explanation', ''),
    }
    
    field = f'sections.{section_index}.questions'
    result = _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {
            '$push': {field: question},
            '$set': {'updated_at': datetime.now(timezone.utc)}
        }
    )
    return result.modified_count > 0


def update_question(quiz_id, section_index, question_index, question_data):
    """Update a specific question in a section."""
    updates = {}
    prefix = f'sections.{section_index}.questions.{question_index}'
    
    for key in ['type', 'question_text', 'options', 'correct_answer', 'marks', 'negative_marks', 'explanation']:
        if key in question_data:
            value = question_data[key]
            if key in ('marks', 'negative_marks'):
                value = float(value)
            updates[f'{prefix}.{key}'] = value
    
    updates['updated_at'] = datetime.now(timezone.utc)
    
    result = _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {'$set': updates}
    )
    return result.modified_count > 0


def remove_question(quiz_id, section_index, question_index):
    """Remove a question from a section by index (uses $unset + $pull null)."""
    field = f'sections.{section_index}.questions.{question_index}'
    _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {'$unset': {field: 1}}
    )
    field_arr = f'sections.{section_index}.questions'
    _get_collection().update_one(
        {'_id': ObjectId(quiz_id)},
        {'$pull': {field_arr: None}}
    )
    return True


def remove_section(quiz_id, section_index):
    """Remove a section by index."""
    quiz = get_quiz(quiz_id)
    if not quiz or section_index >= len(quiz.get('sections', [])):
        return False
    
    sections = quiz['sections']
    sections.pop(section_index)
    
    return update_quiz(quiz_id, {'sections': sections})


# ─── DELETE ───────────────────────────────────────────────────────

def delete_quiz(quiz_id):
    """Delete a quiz document."""
    result = _get_collection().delete_one({'_id': ObjectId(quiz_id)})
    return result.deleted_count > 0


# ─── CLONE ────────────────────────────────────────────────────────

def clone_quiz(quiz_id, new_creator_id):
    """Clone a quiz for a different user."""
    quiz = get_quiz(quiz_id)
    if not quiz:
        return None
    
    # Remove MongoDB-specific fields
    quiz.pop('_id', None)
    quiz['creator_id'] = new_creator_id
    quiz['title'] = f"Copy of {quiz.get('title', 'Untitled')}"
    quiz['is_public'] = False
    quiz['created_at'] = datetime.now(timezone.utc)
    quiz['updated_at'] = datetime.now(timezone.utc)
    
    result = _get_collection().insert_one(quiz)
    return str(result.inserted_id)


# ─── LEADERBOARD ──────────────────────────────────────────────────

def get_quiz_stats(quiz_id):
    """Get total questions and max score for a quiz."""
    quiz = get_quiz(quiz_id)
    if not quiz:
        return {'total_questions': 0, 'max_score': 0}
    
    total_q = 0
    max_score = 0
    for section in quiz.get('sections', []):
        for question in section.get('questions', []):
            total_q += 1
            max_score += question.get('marks', 1)
    
    return {'total_questions': total_q, 'max_score': max_score}
