from django.contrib import admin
from attempts.models import QuizAttempt, SectionAttempt, QuestionAttempt


class SectionAttemptInline(admin.TabularInline):
    model = SectionAttempt
    extra = 0
    readonly_fields = ('section_index', 'score', 'max_score', 'percentage', 'passed')


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('user', 'quiz_title', 'status', 'total_score', 'percentage', 'started_at')
    list_filter = ('status',)
    search_fields = ('user__email', 'quiz_title')
    inlines = [SectionAttemptInline]


@admin.register(SectionAttempt)
class SectionAttemptAdmin(admin.ModelAdmin):
    list_display = ('quiz_attempt', 'section_name', 'score', 'max_score', 'passed')


@admin.register(QuestionAttempt)
class QuestionAttemptAdmin(admin.ModelAdmin):
    list_display = ('section_attempt', 'question_index', 'is_correct', 'marks_awarded')
