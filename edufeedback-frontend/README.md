# EduFeedback — Frontend

React.js · Recharts · CSS Variables · Real API (FastAPI backend)

---

## Quick Start

### Prerequisites
- Node.js v16+
- Backend running at `http://localhost:8000` (see [backend README](../edufeedback-backend/README.md))

### Install & Run

```bash
cd edufeedback
npm install
npm start
```

App opens at **http://localhost:3000**

---

## Demo Credentials

| Role  | Email         | Password |
|-------|---------------|----------|
| Admin | admin@edu.com | admin123 |

Students register via the **Sign Up** page — no demo student accounts are hardcoded. The Login page has **"Demo Admin"** and **"Demo Student"** autofill buttons for convenience.

> New student accounts are created in MongoDB via `POST /api/v1/auth/signup`. Sessions persist across page refreshes via `localStorage`.

---

## Architecture

The frontend talks **directly to the FastAPI backend** — there is no mock data layer. All state lives in two React contexts:

**`AuthContext`** — login, signup, logout, JWT token storage, and an `apiFetch` helper that injects `Authorization: Bearer <token>` on every request and auto-logs-out on 401.

**`DataContext`** — loads courses and feedback on login, exposes CRUD actions (admin) and submission (student), and computes local stats via `getCourseStats()` / `getOverallStats()`. ML analytics (`loadAnalytics`) are **not** triggered on login — they run only when the admin clicks **↻ Refresh ML Analysis** (see why below).

---

## Project Structure

```
edufeedback/
├── public/
│   └── index.html
└── src/
    ├── context/
    │   ├── AuthContext.js      # Auth state, JWT, apiFetch helper
    │   └── DataContext.js      # Courses + feedback state, CRUD, stats helpers
    ├── hooks/
    │   └── useToast.js         # Toast notification hook
    ├── components/
    │   ├── Sidebar.js          # Role-aware navigation (4 items per role)
    │   └── Toast.js            # Success/error popup
    ├── pages/
    │   ├── auth/
    │   │   ├── LoginPage.js    # Login form + demo autofill buttons
    │   │   └── SignupPage.js   # Student self-registration
    │   ├── admin/
    │   │   ├── AdminDashboard.js     # KPI cards, bar/pie/radar charts, recent feed
    │   │   ├── AdminCourses.js       # Full course CRUD table
    │   │   ├── AdminAnalytics.js     # ML insights, BERTopic, BART summary, charts
    │   │   └── AdminFeedbackList.js  # Filterable feedback browser with ML badges
    │   └── student/
    │       ├── StudentDashboard.js   # Pending vs submitted overview
    │       ├── StudentCourses.js     # Course cards with submission status
    │       ├── SubmitFeedback.js     # 5-dimension star rating form
    │       └── MyFeedback.js         # Personal submission history
    ├── App.js                  # Providers, auth gate, role-based page switching
    ├── index.js                # React root
    └── index.css               # Global design system (CSS variables, utility classes)
```

> **No React Router** — navigation is state-based (`page` string in `App.js`, switched via `setPage`). No URL changes on navigation.

---

## Feature Walkthrough

### Admin

#### Dashboard (`dashboard`)
- 4 KPI stat cards: Total Courses, Total Feedback, Avg Rating, Positive Rate (labelled "DistilBERT sentiment")
- Bar chart: avg rating per course (Recharts `BarChart`)
- Pie chart: sentiment distribution — positive / neutral / negative (Recharts `PieChart`)
- Radar chart: 5-dimension quality profile for the first course that has feedback (Recharts `RadarChart`)
- Recent feedback feed (newest 4), showing student name, sentiment badge, T5 summary if available, and recommend status
- "**+ New Course**" shortcut button → navigates to Courses page

#### Course Management (`courses`)
- Full CRUD: create, edit, delete courses
- Fields: Title, Course Code (unique), Instructor, Description, Category, Credits, Active toggle
- Search bar + status filter (All / Active / Inactive)
- Table shows feedback count and avg rating per course

#### Feedback Analytics (`analytics`)
- **Model badges**: DistilBERT Sentiment · BERTopic Themes · distilbart-cnn-12-6 (BART)
- **↻ Refresh ML Analysis** button — manually triggers `GET /feedback/analytics/overview` which runs the full ML pipeline on the backend. Not auto-called on login because it's a heavy 30–120s pipeline and previously caused stale sentiment totals in the pie chart
- **ML Insight Cards** — populated from `analytics.insights` after refresh:
  - Top performer detection
  - Courses needing attention (avg < 3.5)
  - Resource gap detection
  - Positive/negative sentiment trend alerts
- **Per-course section** (one tab/card per course):
  - Rating dimension progress bars (content, instructor, resources, difficulty, overall)
  - Radar chart (5-dimension profile)
  - DistilBERT sentiment pie (counts from live `feedback[]`, always accurate)
  - BERTopic extracted topic keywords (chip display) — requires ML refresh
  - BART abstractive course summary + key themes — requires ML refresh
- **Cross-course bar chart**: side-by-side rating comparison

#### All Feedback (`feedbackList`)
- Lists all submissions, newest first
- Filter by **sentiment** (All / Positive / Neutral / Negative) and **course**
- Each card shows: student name, course, date, star rating, sentiment badge, `sentiment_model` label (e.g. `distilbert` or `rating-fallback`), text feedback, and T5 summary if present

---

### Student

#### Dashboard (`dashboard`)
- Shows pending courses (not yet submitted) with "Submit Feedback" CTA
- Shows submitted courses with a completion badge

#### My Courses (`courses`)
- All active courses with details
- Submission status badge per course
- Quick link to submit feedback for pending courses

#### Submit Feedback (`submit`)
- Course selector dropdown (only courses the student hasn't submitted yet)
- **5-dimension interactive star rating** (1–5):
  - Content Quality
  - Instructor Effectiveness
  - Resources & Materials
  - Difficulty Level
  - Overall Satisfaction
- Hover star effects
- Text feedback (min 10 characters)
- "Would Recommend?" toggle
- Full validation before submit
- On success: feedback is saved to MongoDB, ML pipeline runs (DistilBERT + T5), result shown immediately

#### My Feedback (`myFeedback`)
- Personal submission history
- Rating breakdown per submission
- Sentiment badge + recommendation status

---

## State & Data Flow Notes

### Why ML analytics aren't auto-loaded
`DataContext` explicitly does **not** call `loadAnalytics()` on login. The comment in the code explains it:

- The BERTopic + BART pipeline takes 30–120 seconds depending on corpus size
- Auto-running it on every admin login caused stale sentiment totals to appear in the analytics pie chart (it was summing all historical MongoDB records instead of using the live `feedback[]` array)
- **Fix:** KPI cards, sentiment pie, radar, and bar charts all derive from `getCourseStats()` over the live `feedback[]` — always accurate without an ML run. BERTopic keywords and BART summaries only appear after an explicit admin-triggered refresh

### Field naming
All components handle both `snake_case` API fields and legacy `camelCase` fields via safe readers like:
```js
const getOverall = (f) => f.rating_overall ?? f.ratings?.overall ?? 0;
```

---

## Tech Stack

| Concern | Library |
|---------|---------|
| UI framework | React 18 |
| Charts | Recharts (BarChart, PieChart, RadarChart) |
| Styling | Custom CSS variables (`index.css`) — no Tailwind, no CSS-in-JS |
| Routing | State-based (no React Router) |
| HTTP | Native `fetch` via `apiFetch` helper in AuthContext |
| Auth persistence | `localStorage` (token + user object) |
