# BudgetBuddy

BudgetBuddy is a student-focused budgeting app built with React, FastAPI, and SQLAlchemy. The current build implements milestones 1–4: account setup, money tracking and budgets, savings goals and alerts, analytics and exports, plus deployment and automated checks.

## What works

- Create an account and sign in with an expiring JWT session.
- Store data per account in SQLite for local development. The SQLAlchemy models can also use PostgreSQL by changing `DATABASE_URL`.
- Add, edit, search, filter, and delete income and expenses.
- Categorize expenses and income using the categories from the brief.
- Set, update, and remove monthly category budgets.
- Review this month's income, spending, savings, remaining budget, and category totals on the dashboard.
- Set a preferred display currency and an estimated monthly income in Settings.
- Use the responsive dashboard, activity list, budget view, and sign-in screens on desktop or mobile.
- Create and edit savings goals, add manual progress, and see 25%, 50%, 75%, and completion milestones. Goal progress is a tracker; it does not move money between accounts.
- Get in-app alerts when a category budget reaches 80% or is exceeded, plus goal deadline reminders and report-ready notifications.
- Review monthly income and spending trends, category totals, averages, and goal progress.
- Generate downloadable monthly PDF or Excel reports and review report history.
- Send SMTP email alerts after account, profile, income, expense, budget, savings-goal, progress, and report changes. The Settings page has a test-email action and password-change form.
- Use the `/api/health` database check, PostgreSQL support, production secret guard, GitHub Actions checks, and Render/Vercel deployment configuration.

## Project structure

```text
BudgetBuddy/
  backend/       FastAPI API, SQLAlchemy models, JWT authentication
  frontend/      React + Vite user interface
  .vscode/       Helpful VS Code tasks and workspace settings
```

## Run it in VS Code on Windows

You need Python 3.10 or newer and Node.js 18 or newer. Python 3.13 and Node.js 22 are used by the included CI workflow.

1. Open the `BudgetBuddy` folder in VS Code.
2. In a terminal, install and start the backend:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements-dev.txt
   Copy-Item .env.example .env
   python -m uvicorn app.main:app --reload --env-file .env
   ```

   The API is at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`. On the first run, the SQLite database is created at `backend/data/budgetbuddy.db`.

3. Open a second VS Code terminal and start the frontend:

   ```powershell
   cd frontend
   npm install
   Copy-Item .env.example .env
   npm run build
   npm run preview -- --host 127.0.0.1
   ```

4. Open `http://localhost:4173` and create an account.

To run the backend checks, use another terminal with the backend virtual environment active:

```powershell
cd backend
python -m pytest -q tests
python -m compileall -q app
```

When you are actively changing frontend code, you can use `npm run dev` for Vite's hot reload at `http://localhost:5173` instead of the build-and-preview commands above.

If PowerShell blocks virtual environment activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again.

## Run it on macOS or Linux

From the `BudgetBuddy` folder, use two terminals:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --env-file .env
```

```bash
cd frontend
npm install
cp .env.example .env
npm run build
npm run preview -- --host 127.0.0.1
```

## Configuration

The backend reads `DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_EXPIRE_MINUTES`, `CORS_ORIGINS`, and `APP_ENV` from its `.env` file when started from the `backend` folder. SQLite is the default. PostgreSQL is supported through the included `psycopg[binary]` dependency; set `DATABASE_URL` to your provider's PostgreSQL URL. Render's `postgres://` and `postgresql://` forms are normalized automatically.

The frontend reads `VITE_API_URL`; its local default is `http://localhost:8000/api`.

Replace the example JWT secret with a long private value before using a deployed environment. Production startup (`APP_ENV=production`) requires a private `JWT_SECRET_KEY` with at least 32 characters. Do not commit `.env` files or real secrets. Add the deployed frontend's exact origin to `CORS_ORIGINS`, for example `https://your-budgetbuddy.vercel.app`.

### SMTP email alerts

Copy the SMTP settings from `backend/.env.example` into `backend/.env` and enter the credentials from your mail provider. The default uses authenticated STARTTLS on port 587:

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

For implicit SSL, commonly port 465, set `SMTP_USE_TLS=false` and `SMTP_USE_SSL=true`. Authenticated connections require encryption. Keep SMTP credentials private and use a provider app password/token where available. Restart the backend after changing its environment. Sign in, open **Settings → Email notifications**, and choose **Send test email**; a successful result confirms that this account can receive mail. The app sends account-change notices for registration, profile preference and password changes, and income, expense, budget, goal, contribution, and report changes. Delivery runs after the database commit. If the mail server is unavailable, the saved change still succeeds and the backend logs the delivery error. If SMTP is not configured, email is disabled and the test action explains which setting is missing.

For deployment, add the same `SMTP_*` variables in the backend hosting provider's environment settings. Do not put mail credentials in the frontend's `VITE_*` variables.

## Milestone 4 deployment

The project includes a Render Blueprint for the API and PostgreSQL database (`render.yaml`) and a Vercel SPA config (`frontend/vercel.json`). These files prepare the deployment; you still need to connect your own Git repository and hosting accounts.

1. Push this project to a GitHub repository.
2. In Render, create a Blueprint from that repository and apply `render.yaml`. Render will create the API service and PostgreSQL database. Set the API service's `CORS_ORIGINS` value to your Vercel site origin once it is known.
3. In Vercel, import the same repository and set the project Root Directory to `frontend`. Add the environment variable `VITE_API_URL` with the Render API URL ending in `/api`, such as `https://budgetbuddy-api.onrender.com/api`, then deploy.
4. Add the resulting Vercel site origin to the Render service's `CORS_ORIGINS` and redeploy the API. Check `https://<your-api-host>/api/health`; it should return `"status":"ok"` and `"database":"ok"`.

The GitHub Actions workflow in `.github/workflows/ci.yml` runs backend compilation and tests plus the frontend production build for pushes and pull requests.

## API map

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Create an account and return a JWT |
| `POST` | `/api/auth/login` | Sign in and return a JWT |
| `POST` | `/api/auth/change-password` | Change password using the current password |
| `POST` | `/api/auth/test-email` | Send an SMTP test message to the signed-in account |
| `GET` | `/api/auth/me` | Read the current account and profile |
| `PUT` | `/api/profile` | Save monthly income estimate and currency |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/expenses` | Manage expenses (`?month=YYYY-MM` filters the list) |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/incomes` | Manage income entries (`?month=YYYY-MM` filters the list) |
| `GET`, `POST`, `DELETE` | `/api/budgets` | List, save/update, or remove category budgets |
| `GET` | `/api/summary?month=YYYY-MM` | Monthly totals and category spending |
| `GET`, `POST`, `PUT`, `DELETE` | `/api/goals` | Manage savings goals |
| `POST` | `/api/goals/{id}/contributions` | Add manual progress to a goal |
| `GET`, `PATCH`, `POST` | `/api/notifications` | List alerts; mark one or all as read |
| `GET` | `/api/analytics?months=6` | Monthly trends and spending mix |
| `GET`, `POST` | `/api/reports` | Review generated reports or create PDF/XLSX exports |
| `GET` | `/api/health` | Check that the API is available |

All user data endpoints require `Authorization: Bearer <token>`. The API scopes each record to the signed-in user.

## Database tables

The database uses SQLAlchemy tables for users, profiles, incomes, expenses, budgets, savings goals, notifications, and report history. Tables are created on startup for a new database. For a long-lived production database, use a migration tool before making future schema changes.
