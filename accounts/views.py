from typing import Any
from urllib.parse import urlencode

from django.contrib import auth
from django.contrib.auth.models import User
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.core.mail import EmailMessage
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode

from reservation.views import get_blog_posts
from .models import Profile
from .tokens import account_activation_token


def send_activation_email(
    request: HttpRequest, user: User, current_site: Any, uid: str, token: str
) -> None:
    message = render_to_string(
        "accounts/activation_email.html",
        {
            "user": user,
            "domain": current_site.domain,
            "uid": uid,
            "token": token,
        },
    )
    mail_title = "실험 장비 예약 시스템 계정 활성화 확인"
    email = EmailMessage(mail_title, message, to=[user.email])
    email.send()


def signup(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return render(request, "accounts/signup.html")

    password1 = request.POST.get("password1", "")
    password2 = request.POST.get("password2", "")
    if password1 != password2:
        return render(
            request,
            "accounts/signup.html",
            {"msg": "비밀번호가 일치하지 않습니다."},
        )

    mail_to = request.POST.get("email", "")
    if User.objects.filter(email=mail_to).exists():
        msg = (
            f"{mail_to}의 이메일로 인증한 학번 계정이 존재합니다. "
            "비밀번호 재설정을 이용해주세요"
        )
        return render(request, "accounts/login.html", {"msg": msg})

    user = User.objects.create_user(
        username=request.POST.get("username", ""),
        email=mail_to,
        password=password1,
    )
    user.is_active = True
    user.save()

    Profile.objects.create(user=user, realname=request.POST.get("realname", ""))

    query = urlencode({"msg": "회원가입이 완료되었습니다. 로그인 후 이용해주세요."})
    return redirect(f"{reverse('home')}?{query}")


def confirm(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/confirm.html")


def login(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return render(request, "accounts/login.html")

    username = request.POST.get("username", "")
    password = request.POST.get("password", "")
    user = auth.authenticate(request, username=username, password=password)
    if user is not None:
        auth.login(request, user)
        return redirect("home")

    return render(
        request,
        "accounts/login.html",
        {"msg": "학번 또는 비밀번호가 틀렸거나 웹 메일이 인증되지 않았습니다."},
    )


def logout(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        auth.logout(request)
    return redirect("home")


def activate(request: HttpRequest, uidb64: str, token: str) -> HttpResponse:
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and account_activation_token.check_token(user, token):
        user.is_active = True
        user.save()
        auth.login(request, user)
        return redirect("home")

    notices = get_blog_posts(category_name="공지사항", count=3)
    losts = get_blog_posts(category_name="분실물", count=3)
    return render(
        request,
        "reservation/home.html",
        {
            "notices": notices,
            "losts": losts,
            "msg": "이메일 인증 오류가 발생하였습니다",
        },
    )


class MyPasswordResetView(PasswordResetView):
    success_url = reverse_lazy("login")
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/password_reset.html"
    mail_title = "비밀번호 재설정"


class MyPasswordResetConfirmView(PasswordResetConfirmView):
    success_url = reverse_lazy("login")
    template_name = "accounts/password_reset_confirm.html"
