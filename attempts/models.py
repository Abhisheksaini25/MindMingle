"""
Attempt models stored in Supabase Postgres.
Tracks quiz attempts, section attempts, and individual question responses.
"""
from django.db import models
from accounts.models import UserProfile


class QuizAttempt(models.Model):
    """A user's attempt at a quiz."""
    
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('timed_out', 'Timed Out'),
        ('abandoned', 'Abandoned'),
    ]
    
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz_id = models.CharField(max_length=100, db_index=True,
                                help_text="MongoDB quiz document _id")
    quiz_title = models.CharField(max_length=500, default='')
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    total_score = models.FloatField(default=0)
    max_score = models.FloatField(default=0)
    percentage = models.FloatField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    current_section = models.IntegerField(default=0)
    current_question = models.IntegerField(default=0)
    bookmarked_questions = models.JSONField(default=list, blank=True,
                                            help_text="List of bookmarked question indices")
    focus_loss_count = models.IntegerField(default=0,
                                           help_text="Number of times user lost focus (anti-cheat)")
    
    class Meta:
        db_table = 'quiz_attempts'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.user.email} — {self.quiz_title} ({self.status})"
    
    @property
    def duration_seconds(self):
        """Total time spent on the quiz in seconds."""
        if self.finished_at and self.started_at:
            return (self.finished_at - self.started_at).total_seconds()
        return 0


class SectionAttempt(models.Model):
    """A user's attempt at one section within a quiz."""
    
    quiz_attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='section_attempts')
    section_index = models.IntegerField()
    section_name = models.CharField(max_length=500, default='')
    score = models.FloatField(default=0)
    max_score = models.FloatField(default=0)
    percentage = models.FloatField(default=0)
    passed = models.BooleanField(default=False)
    time_taken = models.IntegerField(default=0, help_text="Time in seconds")
    submitted = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'section_attempts'
        ordering = ['section_index']
        unique_together = ['quiz_attempt', 'section_index']
    
    def __str__(self):
        return f"Section {self.section_index}: {self.section_name} — {self.score}/{self.max_score}"


class QuestionAttempt(models.Model):
    """A user's response to a single question."""
    
    section_attempt = models.ForeignKey(SectionAttempt, on_delete=models.CASCADE, related_name='question_attempts')
    question_index = models.IntegerField()
    selected_answer = models.JSONField(default=str, blank=True,
                                        help_text="User's answer (string for MCQ/integer/short, list for MSQ)")
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.FloatField(default=0)
    time_taken = models.IntegerField(default=0, help_text="Time in seconds")
    is_answered = models.BooleanField(default=False)
    is_bookmarked = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'question_attempts'
        ordering = ['question_index']
        unique_together = ['section_attempt', 'question_index']
    
    def __str__(self):
        status = "✓" if self.is_correct else "✗"
        return f"Q{self.question_index} {status} ({self.marks_awarded} marks)"
