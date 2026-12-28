import json
from datetime import date, datetime, timedelta
from typing import List, Tuple

from django.contrib.auth.decorators import login_required
from django.db.models import Q, QuerySet
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from utils import myrange
from .models import Blog, Equipment, Reservation

MAX_DAILY_RESERVATIONS = 2


def _get_week_start_day_and_params(today: datetime) -> Tuple[datetime, int, int, int]:
    today_day = today.weekday()
    weekday_mark = 0
    if today_day < 5:  # Weekday
        start_day = today - timedelta(days=today_day)
        start_day_diff = -today_day
    else:  # Weekend
        start_day_diff = 7 - today_day
        weekday_mark = 7 - today_day
        start_day = today + timedelta(days=weekday_mark)
        today_day -= 7
    date_diff = 4 - today_day
    return start_day, start_day_diff, weekday_mark, date_diff


def _get_daily_reservations_list(
    reservations_qs: QuerySet,
    equipment_id: int,
    start_day: datetime,
) -> List[List[float]]:
    day_list: List[List[float]] = []
    for i in range(5):  # Monday to Friday
        day = start_day + timedelta(days=i)
        reservations_day = reservations_qs.filter(
            equipment_id=equipment_id, room_date=day
        ).order_by("room_start_time")
        temp_list: List[float] = []
        for res in reservations_day:
            temp_list.extend(myrange(res.room_start_time, res.room_finish_time, 0.5))
        day_list.append(temp_list)
    return day_list


def _check_reservation_overlap(
    reservations_qs: QuerySet,
    equipment_id: int,
    reserve_date: date,
    start_time: float,
    finish_time: float,
) -> bool:
    return reservations_qs.filter(
        equipment_id=equipment_id,
        room_date=reserve_date,
        room_start_time__lt=finish_time,
        room_finish_time__gt=start_time,
    ).exists()


def _parse_date(date_str: str) -> date:
    return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()


def _float_hour_to_datetime(day: date, float_hour: float) -> datetime:
    hour = int(float_hour)
    minute = int((float_hour % 1) * 60)
    return datetime.combine(day, datetime.min.time().replace(hour=hour, minute=minute))


def new(request: HttpRequest, equipment_id: int) -> HttpResponse:
    today = datetime.now()
    start_day, start_day_diff, weekday_mark, date_diff = _get_week_start_day_and_params(
        today
    )

    equipment = get_object_or_404(Equipment, pk=equipment_id)
    day_list = _get_daily_reservations_list(
        Reservation.objects.all(), equipment_id, start_day
    )

    return render(
        request,
        "reservation/new.html",
        {
            "equipment": equipment,
            "date_diff": date_diff,
            "weekday_mark": weekday_mark,
            "day_list": day_list,
            "start_day_diff": start_day_diff,
        },
    )


@login_required
def check(request: HttpRequest) -> JsonResponse:
    equipment_id = request.POST.get("equipment_id")
    room_date_vr = request.POST.get("room_date", "")
    try:
        room_start_time_vr = float(request.POST.get("room_start_time", ""))
        room_finish_time_vr = float(request.POST.get("room_finish_time", ""))
    except (ValueError, TypeError):
        return JsonResponse(
            {"message": "잘못된 시간 형식입니다.", "check_error": 1}
        )

    try:
        reserve_date = _parse_date(room_date_vr)
    except ValueError:
        return JsonResponse(
            {"message": "잘못된 날짜 형식입니다.", "check_error": 1}
        )

    reservations = Reservation.objects.all()
    check_error = 0
    message = ""

    if (
        reservations.filter(user=request.user.username, room_date=reserve_date).count()
        >= MAX_DAILY_RESERVATIONS
    ):
        message = f"해당일에 이미 {MAX_DAILY_RESERVATIONS}건의 예약을 하셨습니다"
        check_error = 1
    elif _check_reservation_overlap(
        reservations, equipment_id, reserve_date, room_start_time_vr, room_finish_time_vr
    ):
        message = "이미 예약된 시간입니다"
        check_error = 1

    return JsonResponse({"message": message, "check_error": check_error})


@login_required
def create(request: HttpRequest) -> HttpResponse:
    equipment = get_object_or_404(Equipment, pk=request.GET["equipment_id"])
    reserve_date = _parse_date(request.GET["room_date"])

    Reservation.objects.create(
        user=request.GET["user"],
        equipment=equipment,
        room_date=reserve_date,
        room_start_time=request.GET["room_start_time"],
        room_finish_time=request.GET["room_finish_time"],
        pub_date=timezone.now(),
    )

    return redirect("myreservation")


def home(request: HttpRequest) -> HttpResponse:
    equipments = Equipment.objects.all()
    notices = get_blog_posts(category_name="공지사항", count=3)
    losts = get_blog_posts(category_name="분실물", count=3)
    msg = request.GET.get("msg")

    today = date.today()
    reservations_today = Reservation.objects.filter(room_date=today).select_related(
        "equipment"
    )

    all_reservations = Reservation.objects.select_related("equipment").all()
    calendar_events = []
    for res in all_reservations:
        equipment_name = res.equipment.name if res.equipment else "N/A"
        equipment_pk = res.equipment.pk if res.equipment else 0
        start_dt = _float_hour_to_datetime(res.room_date, res.room_start_time)
        end_dt = _float_hour_to_datetime(res.room_date, res.room_finish_time)

        calendar_events.append(
            {
                "title": f"[{equipment_name}] {res.user}",
                "start": start_dt.isoformat(),
                "end": end_dt.isoformat(),
                "color": "#3788d8" if equipment_pk % 2 == 0 else "#2c3e50",
            }
        )

    return render(
        request,
        "reservation/home.html",
        {
            "equipments": equipments,
            "notices": notices,
            "losts": losts,
            "msg": msg,
            "reservations_today": reservations_today,
            "calendar_events": json.dumps(calendar_events),
        },
    )


def detail(request: HttpRequest, blog_id: int) -> HttpResponse:
    blog_detail = get_object_or_404(Blog, pk=blog_id)
    return render(request, "reservation/detail.html", {"blog": blog_detail})


def index(request: HttpRequest, category_name: str) -> HttpResponse:
    blogs = Blog.objects.filter(category=category_name).order_by("-pub_date")
    return render(
        request, "reservation/index.html", {"category": category_name, "blogs": blogs}
    )


def get_blog_posts(category_name: str, count: int) -> QuerySet:
    return Blog.objects.filter(category=category_name).order_by("-pub_date")[:count]


@login_required
def edit(request: HttpRequest, reservation_id: int) -> HttpResponse:
    reservation = get_object_or_404(Reservation, pk=reservation_id)
    today = datetime.now()
    min_date = today.strftime("%Y-%m-%d")
    max_date = (today + timedelta(days=14)).strftime("%Y-%m-%d")
    return render(
        request,
        "reservation/edit.html",
        {"reservation": reservation, "min_date": min_date, "max_date": max_date},
    )


@login_required
def update(request: HttpRequest, reservation_id: int) -> HttpResponse:
    reservation = get_object_or_404(Reservation, pk=reservation_id)
    if reservation.user == request.user.username:
        reservation.room_date = request.GET["room_date"]
        reservation.room_start_time = request.GET["room_start_time"]
        reservation.room_finish_time = request.GET["room_finish_time"]
        reservation.save()
    return redirect("myreservation")


@login_required
def delete(request: HttpRequest, reservation_id: int) -> HttpResponse:
    reservation = get_object_or_404(Reservation, pk=reservation_id)
    if reservation.user == request.user.username:
        reservation.delete()
    return redirect("myreservation")


@login_required
def myreservation(request: HttpRequest) -> HttpResponse:
    today = date.today()
    now_time = datetime.now()
    now = now_time.hour + (now_time.minute / 60)
    reservation_list = Reservation.objects.filter(
        Q(user=request.user.username, room_date__gt=today)
        | Q(user=request.user.username, room_date=today, room_finish_time__gte=now)
    ).select_related("equipment")
    return render(
        request,
        "reservation/myreservation.html",
        {"reservation_list": reservation_list},
    )
