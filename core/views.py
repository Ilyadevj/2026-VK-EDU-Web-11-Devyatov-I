from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import LoginForm, ProfileForm, SignupForm
from .models import Profile


class SiteLoginView(LoginView):
    template_name = "core/login.html"
    authentication_form = LoginForm


class SiteLogoutView(LogoutView):
    next_page = "index"


@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("index")
    form = SignupForm(request.POST, request.FILES) if request.method == "POST" else SignupForm()
    if request.method == "POST" and form.is_valid() and (user := form.save()) is not None:
        auth_login(request, user)
        messages.success(request, "Аккаунт создан.")
        return redirect("index")
    return render(request, "core/signup.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    if request.method == "POST":
        with transaction.atomic():
            account, _ = Profile.objects.select_for_update().get_or_create(
                user=request.user, defaults={"nick": request.user.get_username()[:80]},
            )
            form = ProfileForm(request.POST, request.FILES, instance=account)
            if form.is_valid():
                form.save()
                messages.success(request, "Профиль сохранён.")
                return redirect("profile")
    else:
        account = getattr(request.user, "profile", None) or Profile(
            user=request.user, nick=request.user.get_username()[:80],
        )
        form = ProfileForm(instance=account)
    return render(request, "core/profile.html", {"form": form})
