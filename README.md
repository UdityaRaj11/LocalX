# LocalX MVP — Days 1 to 4

**Pilot Scope:** Jamshedpur, Jharkhand (`831001` Bistupur & Sakchi, `831005` Kadma & Sonari)  
**Pilot Categories:** Electricians & Plumbers only  
**Architecture:** Modular Monolith (`FastAPI + PostgreSQL` backend, `Groq` LLM intake, free `WebSocket + In-App DB + ntfy` notifications, single `Flutter` Android app)

---

## Repository Layout

- `backend/` — FastAPI backend, SQLAlchemy 2.0 models, Alembic migrations, PostgreSQL DDL, Groq AI intake, compressed image upload, broadcast & atomic acceptance, booking lifecycle + ratings, operator `/admin` console, and pytest suite.
- `mobile/` — Flutter Android app (`localx_app`) with Customer Mode, Professional Mode, Groq AI Request Intake, Job Feed + Atomic Accept, Booking Lifecycle + Call/WhatsApp + Direct Payment Confirm, and 1–5★ Rating.
- `localx_init.md`, `localx_mvp_plan.md` — Product and 5-day MVP execution documents.

---

## 1. Backend Setup (Days 1 to 4)

### 1.1 PostgreSQL Schema & Environment
```powershell
cd backend
copy .env.example .env
# Edit .env with PostgreSQL credentials, GROQ_API_KEY, and ADMIN_PASSWORD
python -m pip install -r requirements.txt
python -m alembic upgrade head
```

Or run the raw PostgreSQL DDL directly:
```powershell
psql -U postgres -d localx -f backend/sql/schema.sql
```

### 1.2 Run the FastAPI Server
```powershell
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Swagger API Docs:** `http://localhost:8000/docs`
- **Operator Admin Console:** `http://localhost:8000/admin` (protected by `ADMIN_PASSWORD` in `.env`)

### 1.3 Implemented Endpoints
**Day 1:**
- `GET /api/v1/health`, `GET /api/v1/meta/pilot`
- `POST /api/v1/auth/otp/request`, `POST /api/v1/auth/otp/verify`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`
- `POST /api/v1/professionals/profile`, `GET /api/v1/professionals/me`, `PATCH /api/v1/professionals/me`, `PATCH /api/v1/professionals/me/availability`
- `GET /api/v1/professionals`, `PATCH /api/v1/professionals/{id}/verification`

**Day 2:**
- `GET /api/v1/requests/rate-card`, `POST /api/v1/requests/analyze` (Groq + Jamshedpur rate card)
- `POST /api/v1/uploads/request-images` (max 3 compressed JPEG/PNG/WEBP images)
- `POST /api/v1/requests`, `GET /api/v1/requests/my`

**Day 3:**
- `GET /api/v1/bookings/feed`, `GET /api/v1/bookings/my-jobs`
- `POST /api/v1/bookings/{id}/accept` (atomic SQL conditional update: `200 OK` winner, `409 Conflict` losers)
- `POST /api/v1/bookings/{id}/broadcast`
- `GET /api/v1/notifications/my`, `POST /api/v1/notifications/{id}/read`, `WS /api/v1/ws/notifications`

**Day 4:**
- `GET /api/v1/bookings/{id}` — Full booking details + `booking_events` timeline
- `POST /api/v1/bookings/{id}/status` — Transitions (`ARRIVED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`) with `booking_events` audit log
- `POST /api/v1/bookings/{id}/confirm-payment` — Professional confirms direct UPI/cash payment
- `POST /api/v1/bookings/{id}/rating` — Customer submits 1-to-5 star rating & feedback (updates `Professional.rating_avg`)
- `GET /admin`, `POST /admin/login`, `POST /admin/logout`, `GET /api/v1/admin/overview`, `POST /api/v1/admin/bookings/{id}/rebroadcast`, `POST /api/v1/admin/bookings/{id}/assign`

### 1.4 Run Backend Tests
```powershell
cd backend
python -m pytest tests -v
```

---

## 2. Flutter App & Signed Release APK (Days 1 to 4)

```powershell
cd mobile
flutter pub get
flutter analyze
flutter test
flutter build apk --release --dart-define=API_BASE_URL=https://YOUR_API_HOST/api/v1
```

Signed release APK output path: `mobile/build/app/outputs/flutter-apk/app-release.apk`.

---

## 3. Two-Phone Physical Test Loop (Day 4 Item 4)
1. Start FastAPI on your LAN IP (`uvicorn app.main:app --host 0.0.0.0 --port 8000`) and build the APK with `--dart-define=API_BASE_URL=http://<LAN_IP>:8000/api/v1`.
2. Install `app-release.apk` on Phone A (Customer) and Phone B (Professional).
3. On Phone B, register a Professional profile (`electrician` or `plumber`, `831001` or `831005`), approve `is_verified` via `http://<LAN_IP>:8000/admin`, and toggle **Online**.
4. On Phone A, describe an issue, review the Groq AI INR estimate, attach optional photo(s), and tap **Submit Request**.
5. On Phone B, tap **Accept Job** -> test **Call/WhatsApp** -> **Mark Arrived** -> **Start Work** -> **Confirm Payment & Complete**.
6. On Phone A, tap **Rate Service (1–5★)** and verify the completed booking & rating in `/admin`.
