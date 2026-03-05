# MindMingle — Walkthrough

## What Was Built

A full-stack AI-powered Quiz Application with **69 files** across the following stack:

| Layer | Technology |
|-------|-----------|
| Backend | Django 4.2 |
| Frontend | Django Templates + HTMX + minimal JS |
| Relational DB | Supabase Postgres |
| Non-Relational DB | MongoDB Atlas (via pymongo) |
| AI | Gemini API (google-generativeai) |
| Charts | Chart.js 4 |
| Styling | Custom CSS with dark mode |
| Auth | Supabase Auth (JWT) |

---

## Project Structure

```
MindMingle/
├── manage.py
├── requirements.txt
├── .env                           # Placeholder credentials
├── .gitignore
├── mindmingle/                    # Django project config
│   ├── settings.py                # Dual DB, auth, AI config
│   ├── urls.py                    # Root router
│   ├── wsgi.py / asgi.py
├── accounts/                      # Auth & profiles
│   ├── models.py                  # UserProfile (Postgres)
│   ├── middleware.py              # Supabase JWT verification
│   ├── views.py                   # Login/Signup/Callback/Profile
├── quizzes/                       # Quiz CRUD
│   ├── mongo.py                   # MongoDB CRUD helpers
│   ├── views.py                   # Create/Edit/Detail/Explore/Leaderboard
├── attempts/                      # Quiz attempt engine
│   ├── models.py                  # QuizAttempt, SectionAttempt, QuestionAttempt
│   ├── views.py                   # Start/Navigate/Save/Submit/Result
├── analytics/                     # Dashboard
│   ├── models.py                  # AnalyticsSummary
│   ├── views.py                   # Chart data endpoints
├── ai_engine/                     # Gemini integration
│   ├── services.py                # Quiz generation + Performance insights
│   ├── views.py                   # Generate form + Insights page
├── static/
│   ├── css/style.css              # 700+ line design system
│   ├── js/timer.js                # Countdown timer
│   ├── js/anticheat.js            # Tab-switch detection
│   ├── js/charts.js               # Chart.js analytics
│   └── js/app.js                  # Dark mode, sidebar toggle
└── templates/                     # 20+ Django templates
    ├── base.html                  # Master layout with sidebar
    ├── accounts/                  # Login, Signup, Profile
    ├── quizzes/                   # Explore, Create, Edit, Detail, Leaderboard
    ├── attempts/                  # Exam interface, Result, History
    ├── analytics/                 # Dashboard with charts
    └── ai_engine/                 # AI generate form, Insights
```

---

## Key Features Implemented

- **Supabase JWT Auth** — Client-side Supabase JS login → JWT stored in Django session → middleware verification
- **MongoDB Quiz Storage** — Full CRUD with sections, questions, tags, timer config, navigation rules
- **4 Question Types** — MCQ, MSQ, Integer, Short Answer with dynamic form rendering
- **HTMX Everywhere** — Auto-save answers, dynamic section/question builders, search filters, palette updates
- **Timer System** — Server-synced countdown with warning/danger states, auto-submit on expiry
- **Anti-Cheat** — Copy/paste disabled, tab-switch detection with focus-loss counter
- **AI Quiz Generator** — Gemini API creates quizzes with structured JSON prompts, validates and saves to MongoDB
- **AI Performance Insights** — Post-quiz analysis with strengths, weaknesses, recommendations, study plan
- **Analytics Dashboard** — 4 Chart.js charts (accuracy trend, section performance, answer distribution, time per quiz)
- **Dark Mode** — CSS custom properties with `[data-theme="dark"]` toggle
- **Advanced Features** — Leaderboard, quiz cloning, bookmarks, resume incomplete attempts, question palette

---

## Setup Instructions

### 1. Install Dependencies
```bash
cd c:\LocaldiskE\Projects\MindMingle
pip install -r requirements.txt
```

### 2. Configure `.env`
Edit `.env` and fill in your actual credentials:
- **Supabase**: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET`, `SUPABASE_DB_*`
- **MongoDB**: `MONGODB_URI`, `MONGODB_DB_NAME`
- **Gemini**: `GEMINI_API_KEY`
- **Django**: `SECRET_KEY`

### 3. Run Migrations
```bash
python manage.py makemigrations accounts attempts analytics
python manage.py migrate
```

### 4. Create Superuser (optional)
```bash
python manage.py createsuperuser
```

### 5. Start Development Server
```bash
python manage.py runserver
```

### 6. Access the App
- **Main**: http://127.0.0.1:8000/
- **Admin**: http://127.0.0.1:8000/admin/

---

## Testing Checklist

| Feature | How to Test |
|---------|-------------|
| Auth | Sign up / Login via Supabase on login page |
| Create Quiz | Sidebar → Create Quiz → Fill form → Add sections/questions |
| AI Generate | Sidebar → AI Generate → Enter subject → Submit |
| Take Quiz | Explore → Click quiz → Start Quiz |
| Results | Submit quiz → View results with explanations |
| AI Insights | Results page → Click "AI Insights" |
| Analytics | Sidebar → Analytics (need ≥1 completed attempt) |
| Dark Mode | Click 🌙 in sidebar footer |
| Leaderboard | Quiz detail → Leaderboard (public quizzes only) |
