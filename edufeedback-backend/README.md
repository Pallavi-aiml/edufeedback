# EduFeedback — Backend

FastAPI · MongoDB Atlas · Beanie ODM · bcrypt · ML Microservice

---

## Quick Start

```bash
cd edufeedback-backend

# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# → Open .env and fill in the values below

# 4. Run server
uvicorn main:app --reload --port 8000
```

Swagger UI → http://localhost:8000/docs  
ReDoc → http://localhost:8000/redoc  
Health check → http://localhost:8000/health

---

## Environment Variables

```env
# App
APP_NAME=EduFeedback
APP_VERSION=1.0.0
DEBUG=True

# MongoDB Atlas
MONGODB_URL=mongodb+srv://USER:PASS@cluster0.xxxxx.mongodb.net/edufeedback?retryWrites=true&w=majority
DATABASE_NAME=edufeedback

# JWT
JWT_SECRET_KEY=change-this-secret-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440   # 24 hours

# CORS (comma-separated)
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Seed admin (created automatically on first startup)
SEED_ADMIN_NAME=Admin User
SEED_ADMIN_EMAIL=admin@edu.com
SEED_ADMIN_PASSWORD=admin123

# ML Microservice (DistilBERT + T5 + BERTopic)
ML_SERVICE_URL=http://localhost:8001
```

---

## MongoDB Atlas Setup

1. Go to https://cloud.mongodb.com → **Build a Database** → Free **M0**
2. **Security → Database Access** → Add user with Read/Write permissions
3. **Security → Network Access** → Add `0.0.0.0/0` (allow all IPs)
4. **Connect → Drivers → Python** → Copy the connection string
5. Paste into `.env` as `MONGODB_URL`, replacing `<username>` and `<password>`

On first startup the server auto-creates the admin account and 3 sample courses (CS401, CS302, BUS201).

---

## Default Login

| Role  | Email         | Password |
|-------|---------------|----------|
| Admin | admin@edu.com | admin123 |

Students self-register via `POST /api/v1/auth/signup`. Public signup always assigns the `student` role — admin accounts cannot be created through the API.

---

## API Endpoints

Base URL: `http://localhost:8000/api/v1`  
Protected endpoints require: `Authorization: Bearer <token>`

### Auth
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/signup` | ❌ | Register student account → returns JWT |
| POST | `/auth/login` | ❌ | Login → returns JWT |
| GET | `/auth/me` | ✅ | Get current user profile |

### Courses
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/courses/` | Any | List courses (students see active only; admins see all) |
| GET | `/courses/{id}` | Any | Get single course by ID |
| POST | `/courses/` | Admin | Create course |
| PUT | `/courses/{id}` | Admin | Update course |
| DELETE | `/courses/{id}` | Admin | Delete course |

### Feedback
| Method | Path | Role | Description |
|--------|------|------|-------------|
| POST | `/feedback/` | Student | Submit feedback (triggers ML pipeline) |
| GET | `/feedback/my` | Student | My submission history |
| GET | `/feedback/check/{course_id}` | Any | Check if already submitted |
| GET | `/feedback/all` | Admin | All feedback (filterable by `course_id` and `sentiment`) |
| GET | `/feedback/course/{id}` | Admin | All raw feedback for a course |
| GET | `/feedback/course/{id}/stats` | Admin | Aggregated stats + BERTopic keywords |
| GET | `/feedback/analytics/overview` | Admin | Full platform analytics + ML insights |

### Users (Admin)
| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | `/users/` | Admin | List all users |
| GET | `/users/students` | Admin | List all students |
| PATCH | `/users/{id}/deactivate` | Admin | Deactivate a user account |
| PATCH | `/users/{id}/activate` | Admin | Reactivate a user account |

---

## ML Pipeline

The backend integrates with a separate ML microservice (`ML_SERVICE_URL`, default port 8001).

### Per-submission — `POST /ml/analyze/feedback`
Called automatically when a student submits feedback.
- **DistilBERT** sentiment classification: `positive` / `neutral` / `negative` with per-class probabilities and confidence score
- **BART** abstractive summary of the feedback text
- Falls back to a rating-based heuristic if the ML service is unavailable (`ml_processed: false`)

### Per-course analytics — `POST /ml/analyze/course`
Called when an admin requests `GET /feedback/analytics/overview`.
- **DistilBERT** re-runs over all course texts with per-review ratings for accurate neutral detection
- **BERTopic** extracts topic keywords across all feedback for that course (runs with ≥ 1 submission)
- **BART** generates a corpus-level summary across all feedback

ML results feed directly into course stats (`top_keywords`, `summaries`) and the insights panel on the admin dashboard.

---

## Feedback Model Fields

The `Feedback` document stores 5-dimension ratings alongside full ML output:

| Field | Description |
|-------|-------------|
| `rating_content` / `rating_instructor` / `rating_resources` / `rating_difficulty` / `rating_overall` | 1–5 star ratings |
| `sentiment` | `positive` / `neutral` / `negative` |
| `sentiment_score` | Scalar –1.0 → 1.0 |
| `sentiment_confidence` | DistilBERT confidence 0.0 → 1.0 |
| `sentiment_model` | Model name or `rating-fallback` |
| `sentiment_positive` / `_negative` / `_neutral` | Per-class probabilities |
| `keywords` | BERTopic keywords (populated at course level) |
| `summary` | BART per-review summary |
| `ml_processed` | `true` if ML service was reachable at submission time |

---

## bcrypt / passlib Fix

**Error you may encounter:**
```
(trapped) error reading bcrypt version
AttributeError: module 'bcrypt' has no attribute '__about__'
ValueError: password cannot be longer than 72 bytes
```

**Root cause:** `passlib 1.7.4` is incompatible with `bcrypt >= 4.x`. Its internal wrap-bug detection tries to hash a >72-byte string, which newer bcrypt rejects.

**Fix applied:** `passlib` is not used. `app/core/security.py` calls `bcrypt` directly with `bcrypt==4.1.3` pinned.

If you still see the error on an existing venv:
```bash
pip uninstall passlib bcrypt -y
pip install bcrypt==4.1.3
```

---

## Project Structure

```
edufeedback-backend/
├── main.py                         # FastAPI app, CORS, lifespan, health routes
├── requirements.txt
├── .env.example
├── app/
│   ├── core/
│   │   ├── config.py               # Pydantic settings from .env
│   │   ├── database.py             # MongoDB Atlas connection, Beanie init, seed
│   │   └── security.py             # bcrypt (direct) + JWT
│   ├── models/                     # Beanie ODM documents
│   │   ├── user.py                 # User (role, is_active, indexes)
│   │   ├── course.py               # Course (code unique, enrolled_count)
│   │   └── feedback.py             # Feedback (5-dim ratings, full ML fields)
│   ├── schemas/                    # Pydantic request/response schemas
│   │   ├── auth.py
│   │   ├── course.py
│   │   └── feedback.py             # Includes FeedbackStats, OverallAnalytics, MLInsight
│   ├── routers/
│   │   ├── auth_router.py
│   │   ├── course_router.py
│   │   ├── feedback_router.py      # Student + admin endpoints, inline filtering
│   │   └── users_router.py         # Admin user management (list, activate/deactivate)
│   ├── services/
│   │   ├── auth_service.py         # Signup (blocks public admin), login, token
│   │   ├── course_service.py
│   │   └── feedback_service.py     # ML calls, fallback, stats, insights
│   ├── middleware/
│   │   └── auth_middleware.py      # get_current_user, require_admin, require_student
│   └── ml/
│       └── (sentiment_analyzer removed — ML logic moved to external microservice)
└── tests/
    └── test_auth.py                # pytest-asyncio: health, login, signup, RBAC
```

---

## Running Tests

```bash
pip install pytest pytest-asyncio
pytest tests/ -v
```

Tests cover: health check, admin login, student signup, course listing as student, admin course creation, and RBAC enforcement (student blocked from creating courses).

---

## Tech Stack

| Layer | Library |
|-------|---------|
| Web framework | FastAPI 0.109 + Uvicorn |
| Database | MongoDB Atlas via Motor 3.3 (async) |
| ODM | Beanie 1.24 |
| Auth | python-jose (JWT) + bcrypt 4.1.3 |
| Validation | Pydantic v2 + pydantic-settings |
| HTTP client | httpx (async, for ML service calls) |
| ML (external service) | DistilBERT · T5/BART · BERTopic |
| Testing | pytest + pytest-asyncio + httpx |
