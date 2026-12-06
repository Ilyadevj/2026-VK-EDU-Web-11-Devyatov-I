from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone


def answer_channel(question_id):
    return f"question:{question_id}"


def connection_token(user):
    expiration = timezone.now() + timedelta(minutes=15)
    return jwt.encode({
        "sub": str(user.pk) if user.is_authenticated else "guest",
        "exp": expiration,
    }, settings.CENTRIFUGO_TOKEN_KEY, algorithm="HS256")
