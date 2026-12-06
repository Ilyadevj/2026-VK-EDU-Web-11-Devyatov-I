from .demo import MEMBERS, TAGS


def sidebar(request):
    return {"popular_tags": TAGS, "best_members": MEMBERS, "preview": True}
