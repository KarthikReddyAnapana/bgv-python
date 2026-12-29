# BGV Request Management System

DEPLOYED URL ::::::::::::                         https://bgv-python-frontend-beryl.vercel.app/

A full-stack background-verification request tracker with PM, PMO Admin, and Super Admin workflows.

**Deployment scope:** the hosted configuration below is for a portfolio demo using
synthetic data only. It is not approved for real background-verification data:
MFA/SSO, password reset, and an independent security and privacy review are
still required. Login attempts are limited per normalized email using Render
Key Value; there is no IP-based limit.

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Axios |
| API | Python 3.12, FastAPI, SQLModel |
| Database | SQLite for local development; PostgreSQL for hosted deployments |
| Authentication | Password hashing with bcrypt and signed JWTs |
| Schema changes | Alembic migrations |

## Run locally

### Backend

From `backend/`:

```powershell
.\run.ps1
```

The script creates a virtual environment, installs dependencies, applies Alembic migrations, and starts the API on port 8080. API docs are available at `http://localhost:8080/docs`.

If your PowerShell execution policy blocks unsigned scripts, use these commands
from `backend/` instead (skip creating the virtual environment if it already exists):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force -Path data
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload
```

Development mode creates two demo accounts on an empty database:

| Role | Email | Password | PS Number |
|---|---|---|---|
| Super Admin | `admin@demo.com` | `Password123!` | — |
| PM | `hr@demo.com` | `Password123!` | `12345` |

These credentials are for local development only. They are never seeded in production.

IF YOU ARE CHECKING OUT THE ONLINE VERSION AND WANT TO TRY OUT: 
EMAIL: admin@demo.com
password: Password123!

i AM THE BOOTSTRAP OWNER AND USER.

You can check the functionality having the most superior access of super admin through these credentials

Note: this is not a security concern in any ways, because this is just a demo intended to be used and tested simulating real life.

### Frontend

From `frontend/`:

```sh
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests to the local backend.

The backend requires a reachable Redis-compatible service for login. Set
`REDIS_URL` privately in the backend environment; local login also fails closed
with HTTP 503 when it is missing or Redis is unavailable. The default policy is
10 attempts per normalized email in a fixed 15-minute window. Override it with
`LOGIN_RATE_LIMIT` and `LOGIN_RATE_WINDOW_SECONDS`. The counter is shared across
backend instances and applies equally to existing and nonexistent emails.

## Account provisioning

There is no public registration. Sign in as a PMO Admin or Super Admin, then open **User management** to create PM, PMO Admin, or Super Admin accounts. PM accounts require a unique numeric PS Number. PMO Admins can create PM accounts in their organization; only Super Admins can provision admin accounts.

The API also exposes `POST /api/users` for controlled provisioning. Passwords must be at least 12 characters. Role and organization access are checked by the backend, not just by the UI.

## Database and hosting

SQLite is convenient for local development, but its file can be lost when a container or host is replaced, and it is a poor fit for multiple app instances. For hosting, use a managed PostgreSQL database (for example, Azure Database for PostgreSQL, Amazon RDS, or a managed provider from your hosting platform).

Set `DATABASE_URL` to the provider's PostgreSQL connection URL and keep it in the hosting platform's secret manager—never commit it. The app accepts `postgres://`, `postgresql://`, and `postgresql+psycopg://` URLs. For hosted databases:

- Enable TLS/SSL using the provider's required connection option.
- Use a dedicated database and least-privilege database user.
- Configure automated backups and test restores.
- Apply schema updates with `python -m alembic upgrade head` before deploying new app versions.
- Keep enough connection capacity for all backend instances; the SQLAlchemy pool performs connection health checks.
- URL-encode reserved characters in credentials embedded in `DATABASE_URL`.
- Don't use local container storage for production database files.

The initial Alembic migration also adopts the original SQLite schema, adds identity/scope/audit fields, and enforces uniqueness for candidate and resource PS numbers. It changes the schema of the database selected by `DATABASE_URL`; it does **not** copy existing SQLite rows into PostgreSQL. If you need to keep existing records, export/import them as a separate data migration and verify row counts and relationships. Back up an existing SQLite file before running the migration. Resolve any existing duplicate candidate/resource identifiers before upgrading.

## Portfolio deployment: GitHub, Neon, Render, and Vercel

The repository root is this folder (the one containing `render.yaml`,
`backend/`, and `frontend/`). Push that folder to GitHub. Review the files to
be committed first: `.env` files, virtual environments, local databases, and
`node_modules` must not be committed. Never put passwords or database URLs in
GitHub, frontend environment variables, screenshots, or chat messages.

1. **Neon database.** Create a project and a fresh database. Choose a region
   close to Render. In Neon **Connect**, copy the pooled PostgreSQL connection
   string, keeping the provided TLS parameters (such as `sslmode=require`).
   Store it privately; you will paste it only into Render's `DATABASE_URL`.
   The database starts empty; local SQLite accounts and requests are not copied.
2. **Render API.** In Render, create a **Blueprint** from the GitHub repository
   and select the root `render.yaml`. This creates a single free Python web
   service, `bgv-api`. Render asks for:
   - `DATABASE_URL`: the complete Neon connection string, including TLS options.
   - `REDIS_URL`: the private connection URL for a Render Key Value instance
     (create it using the instructions below).
   - `CORS_ORIGINS`: the exact Vercel frontend origin, such as
     `https://your-project.vercel.app`, without a trailing slash. If you do not
     yet know it, enter a temporary HTTPS origin and replace it after step 3.
   - `BOOTSTRAP_ADMIN_EMAIL`: your initial administrator's email.
   - `BOOTSTRAP_ADMIN_PASSWORD`: a unique password of 12–72 UTF-8 bytes,
     stored privately. Do not reuse the development demo password.
   - `JWT_SECRET` is generated by Render and must remain secret and stable
     across deployments; changing it invalidates existing sessions.

   The start command runs `alembic upgrade head`, then starts Uvicorn on
   Render's assigned port. The first startup provisions the administrator if
   no Super Admin exists. After verifying you can log in, remove **both**
   bootstrap variables from Render and redeploy. The app does not reset existing
   passwords or seed the local demo accounts in production.
3. **Vercel frontend.** Import the same GitHub repository. Set the project root
   directory to `frontend`, select the Vite preset, and set Node.js to 22.
   Set `VITE_API_BASE` to the Render API's HTTPS origin, for example
   `https://bgv-api-example.onrender.com` (no `/api` path). This value is
   public and embedded in the browser bundle: never put credentials in it.
   The included `vercel.json` requires this setting during the Vercel build.
   Deploy, copy the Vercel production URL, and update Render's `CORS_ORIGINS`
   to match it exactly. Multiple origins can be comma-separated. Redeploy
   Render after changing its environment. Vercel preview URLs are not
   automatically trusted: use a separate test backend/database or explicitly
   configure the exact preview origin.
4. **Verify.** Open `https://<render-host>/healthz`: it checks the API process,
   not the database. Open the Vercel URL, sign in with the bootstrap account,
   create a synthetic test account, and sign in with that account. Restart or
   redeploy Render and verify the account still exists. Check browser network
   errors and Render logs if login fails; cold starts on free services can
   cause delays.

### Render Key Value for login rate limiting

1. In the same Render workspace and region as the backend, create **New →
   Key Value → Free**. Use the private/internal connection URL where Render
   offers it.
2. On the backend web service only, add `REDIS_URL` using that connection URL
   as a secret environment variable. Do not put it in the frontend, source
   control, logs, or chat. Configure `LOGIN_RATE_LIMIT` and
   `LOGIN_RATE_WINDOW_SECONDS` only if changing the defaults (10 and 900).
3. Configure and verify this in staging first, using a dedicated synthetic
   test account. Confirm that incorrect credentials still return 401, that the
   next attempt after the configured limit returns 429 with `Retry-After`, and
   that login becomes available after the window expires. Then deploy the same
   configuration to production and verify with a dedicated test account.
4. Monitor backend logs for the generic rate-limiter unavailable or
   not-configured errors. Since login fails closed when Redis is unavailable,
   an outage can block all login attempts. If that happens, roll back the
   application change or restore a healthy Key Value service; do not remove the
   limiter by silently disabling it.

Render's Free Key Value can lose its counters on restart and may be unavailable
during maintenance. The limit is per normalized email only; trusted proxy/IP
handling was not verified, so no IP-based limit is implemented. This is a demo
improvement, not a production-grade security guarantee.

The Blueprint uses a native Python runtime, so Docker is not required on
Render. Its startup migration is suitable only for this single-instance demo:
do not run concurrent migrations or scale the service with that start command.
For paid Render services, run migrations once in a pre-deploy step and remove
them from the start command; for any scale-up, design a serialized migration
process and compatible rollouts. Render's managed HTTPS protects browser/API
traffic; Neon TLS protects the database connection.

Configure and test backups/restores according to your Neon plan, including its
actual retention and recovery limits; do not assume any plan provides a
particular backup schedule. Before using real personal data, also add robust
distributed and IP-aware login protections, MFA/SSO, a secure password reset
workflow, appropriate session management and retention/access policies, and
complete an independent security/privacy review. This demo currently lacks
those guarantees.

## Docker Compose demo deployment

Copy `.env.example` to `.env`, replace every sample value with unique secrets, then run from the project root:

```sh
docker compose up --build
```

The stack starts PostgreSQL, migrates the schema, bootstraps the first Super Admin if no Super Admin exists, and serves the React app through Nginx at `http://localhost:3000`. Data is stored in the named `postgres_data` volume. Remove `BOOTSTRAP_ADMIN_PASSWORD` from the deployment environment after initial account creation. Compose is a convenient demo/single-host deployment; use a managed database and platform-managed secrets/backups for a real public deployment.

Production requires:

- `APP_ENV=production`
- A unique `JWT_SECRET` of at least 32 characters
- A PostgreSQL `DATABASE_URL`
- Bootstrap administrator credentials for the first startup

Production startup fails closed if a default JWT secret or SQLite database is configured.

## Verification

```sh
# Backend
cd backend
python -m pytest

# Frontend
cd ../frontend
npm test
npm run build
```

GitHub Actions runs backend tests, frontend tests/builds, and an isolated
PostgreSQL migration/bootstrap/account test on pushes and pull requests. The
PostgreSQL test is skipped locally unless `PG_TEST_DATABASE_URL` points to a
**fresh, disposable, empty test database**; it writes test data and must never
point at Neon production or another database containing data.

## Main capabilities

- Password-based login; JWT identity and roles are returned by the API.
- Backend role checks, PM request ownership, and PMO organization scoping.
- PM request creation and dashboards; admin request review and updates.
- Transactional bulk status changes and same-transaction audit snapshots.
- History search and query pagination (`offset`/`limit`, maximum 200 records per page).
- Admin-provisioned accounts and organization-bound request records.
