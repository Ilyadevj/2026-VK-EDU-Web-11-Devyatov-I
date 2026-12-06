from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Count, Max
from django.utils import timezone

from .models import Answer, Question, Tag

POPULAR_TAGS_KEY = "sidebar:popular-tags"
BEST_MEMBERS_KEY = "sidebar:best-members"


def popular_tags():
    cutoff = timezone.now() - relativedelta(months=3)
    return list(
        Tag.objects.filter(questions__created_at__gte=cutoff)
        .annotate(total=Count("questions")).order_by("-total", "name")
        .values_list("name", flat=True)[:10],
    )


def best_members():
    cutoff = timezone.now() - timedelta(weeks=1)
    scores = {}
    for model in (Question, Answer):
        highest = (
            model.objects.filter(created_at__gte=cutoff).values("author_id")
            .annotate(score=Max("rating")).order_by("-score", "author_id")[:10]
        )
        for row in highest:
            user_id, score = row["author_id"], row["score"]
            scores[user_id] = max(score, scores.get(user_id, score))
    leaders = sorted(scores, key=lambda user_id: (-scores[user_id], user_id))[:10]
    users = User.objects.select_related("profile").in_bulk(leaders)
    members = []
    for user_id in leaders:
        member = users.get(user_id)
        if member is not None:
            profile = getattr(member, "profile", None)
            members.append({
                "name": profile.nick if profile and profile.nick else member.username,
                "avatar_url": profile.avatar.url if profile and profile.avatar else "",
            })
    return members


def sidebar_data():
    return {
        "popular_tags": cache.get_or_set(POPULAR_TAGS_KEY, popular_tags),
        "best_members": cache.get_or_set(BEST_MEMBERS_KEY, best_members),
    }
