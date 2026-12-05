# BudgetBuddy

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=222222)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite%20%7C%20PostgreSQL-4169E1?logo=postgresql&logoColor=white)

**A student-focused budgeting app for tracking income, expenses, budgets, and savings goals.** BudgetBuddy combines a responsive React interface with a FastAPI backend, account-scoped data, monthly insights, downloadable reports, and optional SMTP email alerts.

## Contents

- [Features](#features)
- [Technology](#technology)
- [Run locally](#run-locally)
- [Configuration](#configuration)
- [Email notifications](#email-notifications)
- [API overview](#api-overview)
- [Testing and CI](#testing-and-ci)
- [Deployment](#deployment)
- [Project structure](#project-structure)
- [Known limitations](#known-limitations)
- [Contributing](#contributing)
- [License](#license)

## Features

- Register and sign in with expiring bearer-token sessions.
- Track, edit, search, filter, and remove income and expense records.
- Create monthly category budgets and see spending against each limit.
- Review monthly totals, category breakdowns, and multi-month income and expense trends.
- Set savings goals, add progress manually, and receive in-app milestone and deadline reminders.
- Receive in-app budget alerts when spending reaches 80% of a category limit or exceeds it.
- Export monthly summaries as PDF or Excel files and view report history.
- Change the account password and send an SMTP test message from Settings.
- Receive optional email notices for account, profile, financial-record, goal, and report changes.
- Use SQLite for local development or PostgreSQL for a hosted database.
- Use the included Render Blueprint, Vercel configuration, and GitHub Actions workflow as deployment and CI starting points.

> Savings goals are manual trackers. BudgetBuddy does not move money between bank accounts.

## Technology

| Area | Tools |
| --- | --- |
| Frontend | React 18, Vite, Lucide |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | SQLite by default; PostgreSQL supported |
| Reports | ReportLab (PDF), openpyxl (Excel) |
| Email | Python SMTP with STARTTLS or SSL |
| Deployment examples | Render, Vercel |

### Architecture

```mermaid
flowchart LR
    Browser[React app] -->|HTTPS / JSON + bearer token| API[FastAPI]
    API --> ORM[SQLAlchemy]
    ORM --> DB[(SQLite or PostgreSQL)]
    API --> PDF[PDF and XLSX reports]
    API --> SMTP[Optional SMTP server]
```

## Run locally

### Requirements

- Python 3.10 or newer
- Node.js 18 or newer and npm
- Git (recommended)

### Windows with VS Code

Open the project root in VS Code. Start the backend in the first terminal:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --env-file .env
```

If `.env` already exists, keep it and edit its settings instead of copying over it. The backend runs at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`. On first startup, the default SQLite database is created at `backend/data/budgetbuddy.db`.

Start the frontend in a second terminal:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`) and create an account. If `frontend/.env` already exists, edit it instead of overwriting it.

To check a production frontend build:

```powershell
npm run build
```

### macOS or Linux

Run the backend and frontend in separate terminals from the project root.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --env-file .env
```

```bash
cd frontend
npm ci
cp .env.example .env
npm run dev
```

## Configuration

The backend loads environment variables from `backend/.env` when started with `--env-file .env` from the `backend` directory. See [`backend/.env.example`](backend/.env.example). The frontend reads `VITE_API_URL` from `frontend/.env`; its local default is `http://localhost:8000/api`.

| Variable | Purpose | Local default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy database connection | `sqlite:///./data/budgetbuddy.db` |
| `JWT_SECRET_KEY` | Signs authentication tokens | Development placeholder; replace for production |
| `JWT_EXPIRE_MINUTES` | Token lifetime | `1440` |
| `CORS_ORIGINS` | Comma-separated frontend origins permitted by the API | Local Vite and preview URLs |
| `APP_ENV` | Enables production checks when set to `production` | `development` |
| `VITE_API_URL` | Frontend API base URL | `http://localhost:8000/api` |
| `SMTP_*` | Optional outgoing mail server configuration | Email disabled until configured |

For PostgreSQL, set `DATABASE_URL` to the connection URL provided by your database host. The backend accepts `postgres://` and `postgresql://` URLs and adapts them for the included psycopg driver.

Before production use:

- Set a private `JWT_SECRET_KEY` of at least 32 characters.
- Set `CORS_ORIGINS` to the exact deployed frontend origin(s).
- Keep `.env` files, passwords, app passwords, and database credentials out of Git.

## Email notifications

Email is optional for local development. To enable it, add your provider's SMTP values to `backend/.env`. The default setup uses authenticated STARTTLS on port 587:

```dotenv
SMTP_HOST=smtp.your-provider.example
SMTP_PORT=587
SMTP_USERNAME=your-sender@example.com
SMTP_PASSWORD=your-provider-app-password
SMTP_FROM_EMAIL=your-sender@example.com
SMTP_FROM_NAME=BudgetBuddy
SMTP_USE_TLS=true
SMTP_USE_SSL=false
SMTP_TIMEOUT_SECONDS=10
```

For implicit SSL, commonly port 465, use `SMTP_USE_TLS=false` and `SMTP_USE_SSL=true`. Authenticated SMTP requires encryption. Use a provider app password or mail token when available, and never put these values in frontend `VITE_*` variables.

Restart the backend after editing its environment. Sign in, open **Settings → Email notifications**, and click **Send test email**. Account-change messages are sent after the related database change succeeds. If SMTP is not configured, email is skipped; if delivery fails, the saved account change still succeeds and the backend logs the error.

Email notices are sent for registration, profile preference changes, password changes, income and expense changes, budget changes, savings goal changes and contributions, and report generation.

## API overview

Interactive OpenAPI documentation is available at `http://localhost:8000/docs` while the backend is running.

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Create an account |
| `POST` | `/api/auth/login` | Sign in |
| `GET` | `/api/auth/me` | Read the signed-in account and profile |
| `POST` | `/api/auth/change-password` | Change the password using the current password |
| `POST` | `/api/auth/test-email` | Send an SMTP test message to the signed-in email |
| `PUT` | `/api/profile` | Save monthly income estimate and display currency |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/expenses` | Manage expense records; list accepts `?month=YYYY-MM` |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/incomes` | Manage income records; list accepts `?month=YYYY-MM` |
| `GET`, `POST`, `DELETE` | `/api/budgets` | List, save, or delete monthly category budgets |
| `GET` | `/api/summary?month=YYYY-MM` | Read monthly totals and category totals |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/goals` | Manage savings goals |
| `POST` | `/api/goals/{id}/contributions` | Add manual progress to a savings goal |
| `GET` | `/api/notifications` | Read in-app notifications and unread count |
| `PATCH` | `/api/notifications/{id}/read` | Mark one notification as read |
| `POST` | `/api/notifications/read-all` | Mark all notifications as read |
| `GET` | `/api/analytics?months=6` | Read monthly trends and spending mix |
| `GET` | `/api/reports` | List report history |
| `POST` | `/api/reports/generate` | Generate a PDF or XLSX monthly report |
| `GET` | `/api/health` | Check API and database availability |

All user-data endpoints require `Authorization: Bearer <token>`. Records are scoped to the signed-in user.

## Testing and CI

Install the backend development requirements, activate the backend virtual environment, then run:

```bash
cd backend
python -m compileall -q app
python -m pytest -q -p no:cacheprovider tests
```

Build the frontend with:

```bash
cd frontend
npm ci
npm run build
```

The workflow at [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs the backend compilation and tests plus the frontend production build on pushes and pull requests.

## Deployment

The repository includes a Render Blueprint in [`render.yaml`](render.yaml) for the API and PostgreSQL database, and [`frontend/vercel.json`](frontend/vercel.json) for the frontend SPA. These are deployment configurations; they do not publish the app until connected to your hosting accounts.

1. Push the project to a GitHub repository.
2. Create a Render Blueprint from the repository. Set the API service's `CORS_ORIGINS` to the Vercel site origin and add any required `SMTP_*` variables in the Render environment settings.
3. Import the repository into Vercel with `frontend` as the Root Directory. Set `VITE_API_URL` to the Render API URL ending in `/api`.
4. After deployment, check `https://<your-api-host>/api/health`; the response should report both the service and database as healthy.

Do not commit production secrets or `.env` files. Use your hosting providers' secret/environment settings.

## Project structure

```text
BudgetBuddy/
├── .github/workflows/ci.yml   # GitHub Actions checks
├── .vscode/                   # VS Code settings and tasks
├── backend/
│   ├── app/
│   │   ├── routers/           # FastAPI route modules
│   │   ├── email_service.py   # SMTP sender and account-change notices
│   │   ├── models.py          # SQLAlchemy database models
│   │   └── main.py            # FastAPI application
│   ├── tests/                 # API and feature tests
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/                   # React app and styles
│   ├── .env.example
│   └── vercel.json
├── render.yaml
└── README.md
```

## Known limitations

- Savings goal progress is manual and is not synchronized with a bank account.
- Email delivery uses FastAPI background tasks. Delivery failures are logged, but there is no persistent mail queue or automatic retry.
- Reports are generated on request. The database stores report history, not the generated file itself.
- SQLAlchemy creates missing tables at startup; schema migrations are not configured. Use a migration tool before evolving an established production database.

## Contributing

Contributions are welcome. For a change, create a focused branch, describe the behavior being changed, and include relevant tests. Before opening a pull request, run the backend tests and frontend build shown above. Avoid committing secrets, local databases, virtual environments, or generated build files.

## License

No `LICENSE` file is included yet. Until the project owner adds one, the repository does not grant an open-source license.
