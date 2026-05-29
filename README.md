# EduFeedback

AI-powered educational feedback platform built with React, FastAPI, and MongoDB. Students submit course feedback analyzed by DistilBERT (sentiment), BERTopic (topics), and BART (summarization). Admins get an analytics dashboard with ML insights, course management, and JWT role-based authentication.

## Architecture
edufeedback/
├── edufeedback-frontend/     # React.js — student & admin UI
├── edufeedback-backend/      # FastAPI — REST API, MongoDB Atlas, JWT auth
└── edufeedback-ml/           # FastAPI — DistilBERT + BERTopic + BART microservice
React (port 3000)
      │  HTTP
FastAPI Backend (port 8000)
      │  MongoDB Atlas (cloud)
      │  HTTP
ML Microservice (port 8001)
      └── DistilBERT · BERTopic · distilbart-cnn-12-6

## Features
### Student
- Register / login with JWT authentication
- View active courses
- Submit feedback with 5-dimension star ratings (Content, Instructor, Resources, Difficulty, Overall)
- View personal feedback history with sentiment badges

### Admin
- Course management — create, edit, delete, activate/deactivate
- View all feedback with filters by course and sentiment
- Analytics dashboard — KPI cards, bar chart, pie chart, radar chart
- ML-powered insights — top performer, courses needing attention, resource gaps, sentiment trends
- BERTopic extracted themes and BART abstractive summary per course (on-demand refresh)
- User management — list, activate/deactivate accounts

### ML Pipeline
- **DistilBERT** — 3-class sentiment (positive / neutral / negative) with per-class probabilities and confidence score. Fine-tuned on 45 domain-specific course feedback samples. Falls back to SST-2 pretrained model if not yet fine-tuned.
- **BERTopic** — topic keyword extraction (Sentence-BERT + UMAP + HDBSCAN). TF-IDF fallback for small corpora (< 10 texts).
- **distilbart-cnn-12-6** — abstractive summarization using Map-Reduce strategy (per-review summaries merged into a final course summary).

## Tech Stack
| Layer | Tech |
|-------|------|
| Frontend | React 18, Recharts, CSS Variables |
| Backend | FastAPI, MongoDB Atlas, Beanie ODM, python-jose (JWT), bcrypt |
| ML Service | HuggingFace Transformers, BERTopic, Sentence-Transformers, PyTorch |
| Database | MongoDB Atlas (free M0 tier) |
| Auth | JWT Bearer tokens, role-based (admin / student) |

## Quick Start
### Prerequisites
- Node.js v16+
- Python 3.9+
- MongoDB Atlas account (free)

### 1. Frontend
```bash
cd edufeedback-frontend
npm install
npm start
```Runs at **http://localhost:3000**

### 2. Backend
```bash
cd edufeedback-backend
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
cp .env.example .env
# Add your MongoDB Atlas connection string to .env
uvicorn main:app --reload --port 8000
```API at **http://localhost:8000** · Swagger UI at **http://localhost:8000/docs**

### 3. ML Service
```bash
cd edufeedback-ml
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8001
```ML API at **http://localhost:8001** · Swagger UI at **http://localhost:8001/docs**
> First startup downloads model weights from HuggingFace (~500 MB). Subsequent starts are instant.

## Environment Variables
### Backend (`.env`)
```env
MONGODB_URL=mongodb+srv://USER:PASS@cluster0.xxxxx.mongodb.net/edufeedback
DATABASE_NAME=edufeedback
JWT_SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:3000
ML_SERVICE_URL=http://localhost:8001
SEED_ADMIN_EMAIL=admin@edu.com
SEED_ADMIN_PASSWORD=admin123
```

### ML Service (`.env`)
```env
MODEL_DIR=./models
DEVICE=cpu
SUMMARIZER_MODEL=sshleifer/distilbart-cnn-12-6
BERTOPIC_MIN_TOPIC_SIZE=2
```
## Default Login
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@edu.com | admin123 |
Students register via the Sign Up page. Admin accounts cannot be created through the API.

## API Overview
### Backend — `http://localhost:8000/api/v1`
| Method | Endpoint | Role | Description |
|--------|----------|------|-------------|
| POST | `/auth/signup` | Public | Register student |
| POST | `/auth/login` | Public | Login → JWT |
| GET | `/courses/` | Any | List courses |
| POST | `/courses/` | Admin | Create course |
| PUT | `/courses/{id}` | Admin | Update course |
| DELETE | `/courses/{id}` | Admin | Delete course |
| POST | `/feedback/` | Student | Submit feedback (triggers ML) |
| GET | `/feedback/my` | Student | My feedback history |
| GET | `/feedback/all` | Admin | All feedback |
| GET | `/feedback/analytics/overview` | Admin | Full ML analytics |
| GET | `/users/` | Admin | List all users |
| PATCH | `/users/{id}/deactivate` | Admin | Deactivate user |

### ML Service — `http://localhost:8001/ml`
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/sentiment/analyze` | Single text DistilBERT sentiment |
| POST | `/sentiment/batch` | Batch sentiment analysis |
| POST | `/topics/extract` | BERTopic / TF-IDF keyword extraction |
| POST | `/summarize/corpus` | BART Map-Reduce course summary |
| POST | `/analyze/feedback` | Single feedback: sentiment + summary |
| POST | `/analyze/course` | Full course: sentiment + topics + summary |
| POST | `/train/sentiment` | Fine-tune DistilBERT (background task) |
| GET | `/status` | Model load status |

## Fine-tuning DistilBERT
The ML service ships with a built-in 45-sample synthetic training corpus (15 positive, 15 neutral, 15 negative). To fine-tune:
```bash
# On built-in data
python scripts/train_distilbert.py
# With real exported feedback
python scripts/train_distilbert.py --data data/sample_feedback.json --epochs 5
```Or trigger via the API: `POST http://localhost:8001/ml/train/sentiment`

## Running Tests
```bash
# Backend
cd edufeedback-backend
pytest tests/ -v

# ML Service
cd edufeedback-ml
pytest tests/ -v
```
## Folder READMEs
Each service has its own detailed README:
- [`edufeedback-backend/README.md`](./edufeedback-backend/README.md)
- [`edufeedback-frontend/README.md`](./edufeedback-frontend/README.md)
- [`edufeedback-ml/README.md`](./edufeedback-ml/README.md)
