# 실험 장비 예약 시스템 (Lab Equipment Reservation)

![실험 장비 예약 시스템 스크린샷](./screenshot.png)

실험실 장비를 효율적으로 예약하고 관리하기 위한 Django 기반 웹 애플리케이션입니다.

## 주요 기능

- **장비 목록 및 예약 현황**: 등록된 실험 장비 목록, 오늘의 예약 요약, 전체 예약 캘린더 제공
- **장비 예약 관리**: 주간 시간표 기반 예약 생성, 일일 최대 예약 건수(2건) 및 시간 중복 검사(AJAX), 내 예약 조회/수정/삭제
- **게시판**: 공지사항 및 분실물 카테고리별 게시판 (CKEditor 리치 텍스트 지원)
- **계정 관리**: 회원가입, 로그인/로그아웃, 비밀번호 재설정
- **관리자 페이지**: Django Admin을 통한 장비, 예약, 게시글, 사용자 관리

## 기술 스택

- **Backend**: Python 3.12+, Django, Gunicorn, WhiteNoise
- **Database**: SQLite (개발/기본 설정)
- **Editor / Media**: `django-ckeditor`, `Pillow`
- **Package Manager**: [`uv`](https://github.com/astral-sh/uv)
- **Deployment**: Docker / Render

## 프로젝트 구조

```text
lab-equipment-reservation/
├── accounts/          # 회원가입, 로그인, 비밀번호 재설정, 프로필
├── mysite/            # Django 프로젝트 설정, URL, WSGI/ASGI
├── reservation/       # 장비, 예약 CRUD, 캘린더, 공지/분실물 게시판
├── static/            # 정적 파일 (CSS, JS, 이미지)
├── Dockerfile         # 컨테이너 빌드 및 실행 설정
├── docker-compose.yml # 로컬 Docker 개발 환경
├── manage.py
├── pyproject.toml
├── utils.py           # 공용 유틸리티 함수
└── uv.lock
```

## 로컬 개발 환경 설정

### 요구 사항

- Python 3.12+
- [uv](https://github.com/astral-sh/uv)

### 설치 및 실행

```bash
# 저장소 복제
git clone <repository-url>
cd lab-equipment-reservation

# 의존성 설치 및 가상환경 구성
uv sync

# 데이터베이스 마이그레이션
uv run python manage.py migrate

# (선택) 관리자 계정 생성
uv run python manage.py createsuperuser

# 개발 서버 실행
uv run python manage.py runserver
```

서버 실행 후 브라우저에서 `http://127.0.0.1:8000`으로 접속합니다.

## 환경 변수

운영 환경(Render 등)에서는 아래 환경 변수를 설정하는 것을 권장합니다.

| 변수명 | 설명 | 기본값 |
| --- | --- | --- |
| `SECRET_KEY` | Django 시크릿 키 | `dummy_secret_key_for_testing` |
| `DEBUG` | 디버그 모드 여부 (`True`/`False`) | `True` |
| `ALLOWED_HOSTS` | 허용 호스트 (쉼표로 구분) | `*` |
| `EMAIL_BACKEND` | 이메일 백엔드 클래스 | `django.core.mail.backends.console.EmailBackend` |
| `EMAIL_HOST` | SMTP 호스트 | `smtp.gmail.com` |
| `EMAIL_PORT` | SMTP 포트 | `587` |
| `EMAIL_HOST_USER` | SMTP 사용자 이메일 | `dummyuser@example.com` |
| `EMAIL_HOST_PASSWORD` | SMTP 비밀번호 | `dummypassword` |

## Render 배포 가이드

1. Render 대시보드에서 **New → Web Service**를 선택하고 저장소를 연결합니다.
2. 런타임으로 **Docker**를 선택하거나(저장소의 `Dockerfile` 사용), Python 환경에서 아래 명령을 지정합니다.
   - **Build Command**: `uv sync --frozen --no-dev && uv run python manage.py collectstatic --noinput && uv run python manage.py migrate`
   - **Start Command**: `uv run gunicorn --bind 0.0.0.0:$PORT mysite.wsgi:application`
3. 위 표의 환경 변수(`SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` 등)를 설정한 뒤 배포합니다.

> **참고**: SQLite 파일은 컨테이너 재배포 시 초기화될 수 있으므로, 영구 저장이 필요한 경우 Render Disk를 연결하거나 PostgreSQL 같은 외부 데이터베이스를 사용하는 것을 권장합니다.
