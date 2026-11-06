# BCAS Admin Workspace

A single-admin web application for managing the banking tables in `BCAS_DB`. It
uses React for the interface, FastAPI for the API, and reflects the existing
MySQL schema at runtime; it does not create or alter database tables.

## What it includes

- An admin-only overview with account totals, recent transactions, and branch
  summaries.
- Searchable, paginated management for branches, employees, customers, accounts,
  investments, and CIBIL scores.
- Read-only transaction history and a deposit/withdrawal operation that updates
  an account balance and records its transaction atomically.
- Read-only relational and balance-integrity checks.
- Signed, HTTP-only admin sessions. There is no user registration or SQL query
  console.

## Project layout

- `BCAS adbms.sql` — the MySQL schema, sample records, stored routines, views,
  reports, and data-integrity examples.
- `backend/` — FastAPI application and MySQL configuration.
  - `main.py` — admin authentication, data APIs, dashboard, and safe account
    transactions.
  - `database.py` — MySQL engine and mapping from API table names to BCAS
    tables.
  - `config.py` — loads local `.env` settings and constructs the database URL.
  - `tests/` — authentication, data API, transaction, and integrity tests using
    an isolated SQLite test database.
  - `requirements.txt` / `requirements-test.txt` — API and test dependencies.
- `frontend/` — React and Vite application.
  - `src/App.jsx` — login, dashboard, table management, and transaction UI.
  - `src/main.jsx` / `src/styles.css` — React entry point and application
    styling.
  - `index.html` / `vite.config.js` — browser entry point and local API proxy.
  - `package.json` / `package-lock.json` — frontend scripts and locked npm
    dependencies.
- `.env.example` — safe template for local settings. Copy it to `.env`; keep
  `.env` private.
- `.gitignore` — excludes credentials and generated build/dependency files.

## Requirements

- MySQL with the supplied schema loaded into `BCAS_DB`.
- Python 3.10 or later.
- Node.js 20.19+ or 22.12+ and npm.

## Local setup

1. Run `BCAS adbms.sql` against MySQL using MySQL Workbench or the MySQL command
   line. It creates the database, tables, procedures, and sample data. It does
   not create a MySQL login or contain a database password.
2. In Workbench, sign in with a MySQL administrator and create the application's
   restricted database account with a new, unique password:

   ```sql
   CREATE USER 'bcas_admin'@'localhost' IDENTIFIED BY 'choose-a-new-password';
   GRANT SELECT, INSERT, UPDATE, DELETE ON BCAS_DB.* TO 'bcas_admin'@'localhost';
   ```

   Replace the example password with your own. If `bcas_admin` already exists,
   change its password instead with
   `ALTER USER 'bcas_admin'@'localhost' IDENTIFIED BY 'choose-a-new-password';`,
   then run:

   ```sql
   REVOKE ALL PRIVILEGES ON BCAS_DB.* FROM 'bcas_admin'@'localhost';
   GRANT SELECT, INSERT, UPDATE, DELETE ON BCAS_DB.* TO 'bcas_admin'@'localhost';
   ```
3. From the project root, copy `.env.example` to `.env`. Set `DB_PASSWORD` to
   the password you just chose. Set `APP_SECRET_KEY` to a new random value
   (for example,
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
4. Install and start the API in PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r backend\requirements.txt
   python -m uvicorn backend.main:app --reload
   ```

5. In a second terminal, start the React app:

   ```powershell
   Set-Location frontend
   npm install
   npm run dev
   ```

6. Open the local URL printed by Vite. Sign in with the MySQL username and
   password configured in `.env`.

The development server proxies API requests to `http://127.0.0.1:8000`. Keep
MySQL and the API reachable from the machine running the application.

## Production build

Build the React assets and run the API from the project root:

```powershell
Set-Location frontend
npm run build
Set-Location ..
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The API serves the built interface from `frontend\dist`. Put it behind HTTPS
before exposing it to a network, set `APP_HTTPS_ONLY=true`, and configure
`APP_ALLOWED_ORIGINS` for the actual site origin.

## Tests

```powershell
python -m pip install -r backend\requirements-test.txt
python -m pytest -q
```

## Credential and deployment note

The app intentionally accepts only the configured MySQL administrator
credentials. This keeps the sample project to one admin account, but it also
means the web sign-in shares that database account. The SQL script seeds demo
banking data and an `admin_users` example hash; the app does not authenticate
against that table. Review the demo data before any real use. For a deployed
banking system, use a separate identity system, HTTPS, and a managed secrets
store. Never commit `.env`.
