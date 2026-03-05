"""
Analytics models stored in Supabase Postgres.
Stores AI-generated performance insights and summary data.
"""
from django.db import models
from accounts.models import UserProfile
from attempts.models import QuizAttempt


class AnalyticsSummary(models.Model):
    """AI-generated performance insights for a quiz attempt."""
    
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='analytics')
    quiz_attempt = models.OneToOneField(QuizAttempt, on_delete=models.CASCADE,
                                         related_name='analytics_summary', null=True, blank=True)
    strengths = models.TextField(blank=True, default='')
    weaknesses = models.TextField(blank=True, default='')
    recommendations = models.TextField(blank=True, default='')
    ai_insights_json = models.JSONField(default=dict, blank=True,
                                         help_text="Full AI response data")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'analytics_summaries'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Analytics for {self.user.email} — {self.created_at.strftime('%Y-%m-%d')}"
