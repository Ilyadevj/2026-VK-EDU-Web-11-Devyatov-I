from django.contrib import admin

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    readonly_fields = ("author",)
    show_change_link = True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "rating", "created_at")
    search_fields = ("title", "text", "author__username")
    list_filter = ("created_at",)
    list_select_related = ("author",)
    raw_id_fields = ("author",)
    autocomplete_fields = ("tags",)
    inlines = [AnswerInline]


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("snippet", "question", "author", "rating", "is_correct", "created_at")
    search_fields = ("text", "question__title", "author__username")
    list_filter = ("is_correct", "created_at")
    list_select_related = ("question", "author")
    raw_id_fields = ("question", "author")

    @admin.display(description="Текст")
    def snippet(self, obj):
        return str(obj)


class TagUsageFilter(admin.SimpleListFilter):
    title = "использование"
    parameter_name = "used"

    def lookups(self, request, model_admin):
        return [("yes", "Используется"), ("no", "Без вопросов")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(questions__isnull=False).distinct()
        if self.value() == "no":
            return queryset.filter(questions__isnull=True)
        return queryset


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    list_filter = (TagUsageFilter,)


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
    list_display = ("question", "author", "value")
    search_fields = ("question__title", "author__username")
    list_filter = ("value",)
    list_select_related = ("question", "author")
    raw_id_fields = ("question", "author")


@admin.register(AnswerLike)
class AnswerLikeAdmin(admin.ModelAdmin):
    list_display = ("answer", "author", "value")
    search_fields = ("answer__text", "author__username")
    list_filter = ("value",)
    list_select_related = ("answer", "author")
    raw_id_fields = ("answer", "author")
