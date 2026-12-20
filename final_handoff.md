# BGV Request Management System: Final Handoff

## Status and scope

This application is prepared for handoff and a **synthetic-data portfolio demo**.
It has not yet been deployed or verified against live Render, Vercel, or Neon
services. Docker and a live PostgreSQL connection have not been verified here.

**Do not use real background-verification data yet.** Login rate limiting,
MFA/SSO, password reset, and an independent security and privacy review remain
outstanding.

The application uses React and Vite for the frontend, FastAPI for the backend,
SQLite for local development, and PostgreSQL for hosting. Accounts are
provisioned by administrators; there is no public registration.

## Changes to carry over to the Spring Boot application

This section describes the **Python application's current behavior and changes**
for a developer working on the separate Spring Boot application. The Spring Boot
codebase was not inspected in this session, so do not assume any item is missing
there: compare first, preserve its existing behavior, and implement or adapt
what is needed. The Python deployment commands below are not Spring Boot
commands.

### Authentication and account provisioning

- Replace the old demo role/PS-number login flow with email and password login.
  `POST /api/auth/login` verifies a stored bcrypt password hash and rejects
  missing, invalid, or disabled users with HTTP 401.
- A successful login returns `success` and `data`, with `token`, `userId`,
  `email`, `fullName`, `role`, `organizationId`, `candidateId`, and `psNumber`.
  The token is an HS256 JWT; the current default lifetime is 24 hours.
- Require a bearer token for protected APIs. After validating the token,
  look up the account again and reject disabled or missing accounts. Use the
  current account record for authorization rather than trusting UI controls.
- There is no public signup. `POST /api/users` creates accounts:
  - Super Admin can provision PM, PMO Admin, and Super Admin.
  - PMO Admin can provision PM accounts only, in their own organization.
  - PM accounts require a unique numeric `psNumber`; admin roles cannot have
    a `psNumber`. New accounts inherit the provisioning actor's organization.
  - Email and PS-number conflicts return HTTP 409. Never return password hashes.
  - Python account creation validates passwords as 12–128 characters; the
    separate bootstrap password setting accepts 12–72 UTF-8 bytes. Review and
    enforce a consistent password policy for Spring's chosen password encoder,
    especially bcrypt's input-length limits.
- `GET /api/users` is available only to admins. PMO Admin sees accounts in their
  organization; Super Admin can see all. The current user-management UI asks
  for only the first 200 accounts and has no pagination controls.
- In development, demo users are created only when the user table is empty.
  Production does not seed demo users. Optional bootstrap credentials provision
  an initial Super Admin only when appropriate; they do not reset existing
  passwords. Remove both bootstrap settings after verifying initial access.

### Server-side roles and data access

- Enforce roles and record access on the backend, not just in the frontend.
  Recognized active roles are `PM`, `PMO_ADMIN`, and `SUPER_ADMIN`. Legacy
  `SYSTEM_ADMIN` and `CLIENT_USER` are mapped to Super Admin and PM respectively.
- PM can create requests only for their own PS number and read matching
  requests/history. PM cannot update request records or perform bulk updates.
- PMO Admin can read and modify records in their organization. Super Admin can
  read and modify records across organizations.
- The Python PM scope matches the request's PS number; PM PS numbers are
  globally unique. Reassess the intended tenant/organization isolation in
  Spring rather than assuming PS-number filtering alone is sufficient.
- Request creation derives organization and creator from the authenticated
  user. Updates cannot change the request PS number. Inaccessible individual
  records are generally returned as 404; an explicit PM lookup for another PS
  number returns 403.

### API and validation contract

Compare these routes and camelCase JSON fields with the Spring application
before changing either side:

| Method and route | Purpose |
|---|---|
| `POST /api/auth/login` | Sign in with `email` and `password` |
| `POST /api/users`, `GET /api/users` | Provision and list users |
| `POST /api/bgv-requests`, `PUT /api/bgv-requests/{id}` | Create and update a request |
| `GET /api/bgv-requests`, `GET /api/bgv-requests/{id}` | List and read requests |
| `GET /api/bgv-requests/ps/{psNumber}` | List requests for a PS number |
| `POST /api/bgv-requests/bulk-status` | Transactionally update multiple statuses |
| `GET /api/bgv-requests/history/ps/{psNumber}` | Search history by PS number |
| `GET /api/bgv-requests/history/resource-ps/{resourcePsNo}` | Search history by resource PS number |
| `GET /api/bgv-requests/history/candidate/{candidateId}` | Search history by candidate ID |
| `GET /api/bgv-requests/history/search/{term}` | Search scoped history by term |
| `GET /api/bgv-requests/config/country-georegion-mapping` | Get configured country/region mapping |
| `GET /healthz` | Process health only; does not check the database |

- List and history APIs accept `offset` (default 0) and `limit` (default 50,
  maximum 200), and return `success`, `data`, `total`, `offset`, and `limit`.
  The frontend fetches all pages for dashboards/history when no explicit
  pagination parameters are supplied; it does not yet expose page controls.
- Errors use `success: false`, `message`, and `timestamp`. Validation errors
  also include an `errors` object keyed by camelCase field name and use HTTP
  400. Unexpected errors are logged server-side and return a generic HTTP 500.
- Input validation includes numeric PM PS number, required request fields,
  non-negative RR number, enum values, and a request-submission date that is
  not in the future. Preserve the existing Spring app's valid business rules
  and compare the models before changing their contract.
- Bulk status input contains `requestIds`, `status`, `comment`, and optional
  `stoppedReason`. The list must contain 1–200 distinct IDs; comment is required;
  `ON_HOLD` requires a stopped reason. All records must exist and be accessible:
  otherwise nothing is updated. The comment is appended with a timestamp and
  the operation and its audit entries commit together.

### Audit history and database changes

- Request creation, update, and bulk status changes write snapshots in the
  same database transaction. History records include the request, action,
  actor, organization, snapshot time, and fields including interim/final BGV
  status and dates. History searches apply the same role scope.
- Relevant tables are `organizations`, `users`, `bgv_requests`, and
  `bgv_request_history`. The current model includes user `ps_number`,
  request `organization_id` and `created_by_user_id`, and history
  `organization_id`, `actor_user_id`, interim/final fields, and snapshot time.
- Candidate ID and resource PS number on requests, and user PS number, have
  uniqueness constraints for non-null values. Account emails are unique.
  Check existing duplicates before adding equivalent constraints.
- The Python Alembic baseline creates the current schema and adopts certain
  legacy SQLite columns, organizations, and roles. Spring should use migrations
  appropriate to **its own existing schema** (for example Flyway or Liquibase),
  with a backup and tested upgrade path; do not copy the Python migration
  blindly. Schema migrations do not transfer SQLite data to PostgreSQL.
- SQLite is the local Python default; hosted configuration uses PostgreSQL.
  For Spring/Neon, configure the appropriate JDBC URL, driver, TLS parameters,
  credentials, pool sizing, backups, and tested restores. The Neon URL accepted
  by Python is not necessarily a ready-to-use Spring JDBC URL.

### Frontend, configuration, and delivery

- Store the returned session user and bearer token in `sessionStorage`, clear
  old demo credentials from `localStorage`, and clear the session on protected
  API HTTP 401 responses. Route users to their role's dashboard. This is the
  current demo approach, not a substitute for a production session review.
- Add the admin **User management** screen and role-appropriate account-creation
  options. Add **“Developed by Anapana Karthik Reddy”** to the shared footer.
- Set CORS to exact configured frontend origins. `VITE_API_BASE` identifies the
  hosted API origin at build time; locally, Vite proxies `/api` to the backend.
  Vercel builds validate that the configured hosted API origin is HTTPS.
- Production/staging Python configuration rejects the default JWT secret,
  secrets shorter than 32 characters, and SQLite. Bootstrap email and password
  must be supplied together or omitted together. Configuration and secrets
  come from environment variables, not committed files.
- The Python project added Dockerfiles, Nginx/Compose demo scaffolding, a
  Render Blueprint, Vercel build configuration, GitHub Actions, secret/data
  ignore rules, and hosting documentation. The Spring service needs its own
  Java-specific build/start command, port configuration, database settings,
  and migration strategy; do not use the Python `render.yaml` unchanged.
- Frontend dependency advisories were remediated in the Python project's npm
  manifests and lockfile. Audit the Spring application's own dependencies and
  any separate frontend independently; previous audit results do not carry over.

### Spring parity acceptance checklist

- [ ] Valid and invalid login, disabled account, expired token, and protected
      endpoint behavior are verified.
- [ ] PM, PMO Admin, and Super Admin permissions and cross-user/cross-organization
      access are tested on both list and individual/history endpoints.
- [ ] Provisioning permissions, duplicate email/PS numbers, and password handling
      are tested without exposing hashes or secrets.
- [ ] Create/update/bulk operations produce accurate audit snapshots; a failed
      bulk request leaves all records and history unchanged.
- [ ] Pagination, validation, error envelopes, legacy data migration, and
      database constraints are tested against the Spring application's actual
      schema and frontend contract.
- [ ] A disposable PostgreSQL integration test verifies migrations, bootstrap,
      login, and account persistence; the actual Neon/Render/Vercel deployment
      and backup restore are separately verified.
- [ ] Rate limiting, MFA/SSO, password reset, session security, retention policies,
      and an independent security/privacy review are completed before real data.

Python reference files: [API](backend/app/main.py),
[security](backend/app/security.py), [models](backend/app/models.py),
[configuration](backend/app/config.py), [database bootstrap](backend/app/database.py),
[migration](backend/migrations/versions/0001_portfolio_baseline.py),
[frontend API client](frontend/src/services/bgvService.js),
[session handling](frontend/src/services/session.js), and
[user management](frontend/src/components/UserManagement.jsx).

## Local setup (Python version)

From the `backend` folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force -Path data
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload
```

In a separate terminal, from the `frontend` folder:

```powershell
npm ci
npm run dev
```

Open the URL Vite prints, normally `http://localhost:5173`. The API documentation
is at `http://localhost:8080/docs`. Development demo accounts are documented
in the [README](README.md); they are not created in production.

## Hosting architecture (Python version)

| Component | Host |
|---|---|
| Source code | GitHub |
| Frontend | Vercel |
| Backend API | Render |
| PostgreSQL database | Neon |

Never commit or share database URLs, passwords, JWT secrets, `.env` files, local
database files, `.venv`, or `node_modules`. Store secrets in Render's environment
settings. `VITE_API_BASE` is public and must never contain a secret.

## 1. Push the project to GitHub

Create a new, empty GitHub repository. In PowerShell, open the project root:
the folder containing `backend`, `frontend`, and `render.yaml`. The path below
is for the current machine; replace it with the project path on another machine.

```powershell
cd C:\Users\10844334\Downloads\bgv-python-main\bgv-python-main
git init
git add .
git diff --cached --name-only
```

Review the staged files before committing. The list must not include secrets,
`.env`, `.venv`, `node_modules`, or your local SQLite database. `.gitignore`
does not remove files that were already tracked; inspect the staged contents
and remove anything sensitive before committing.

```powershell
git commit -m "Initial BGV portfolio release" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
git branch -M main
```

Replace the example URL with your own GitHub repository URL:

```powershell
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

If Git asks for authentication or author details, follow GitHub's sign-in
instructions and configure your Git identity before retrying.

## 2. Create the Neon database

1. Sign in to [Neon](https://neon.com/) and create a project with a fresh
   PostgreSQL database. Choose a region near your Render service.
2. Select **Connect** and copy the **pooled connection string**, including its
   TLS parameters, such as `sslmode=require`.
3. Keep the connection string private. You will enter it as Render's
   `DATABASE_URL`.

The database starts empty. Existing SQLite accounts and requests are **not**
copied by Alembic. This handoff assumes a fresh database; migrating existing
data requires a separate export/import and validation process.

## 3. Deploy the backend on Render

1. In [Render](https://render.com/), choose **New → Blueprint** and connect the
   GitHub repository.
2. Select the root `render.yaml`. The Blueprint configures one free Python web
   service, `bgv-api`.
3. Supply the requested environment values:

| Variable | Value |
|---|---|
| `DATABASE_URL` | The complete private Neon connection string, including TLS parameters |
| `CORS_ORIGINS` | A temporary HTTPS origin, for example `https://placeholder.vercel.app` |
| `BOOTSTRAP_ADMIN_EMAIL` | The initial administrator's email |
| `BOOTSTRAP_ADMIN_PASSWORD` | A unique password of 12–72 UTF-8 bytes |

Render generates `JWT_SECRET`. Keep it private and stable: changing it
invalidates existing sessions. Do not reuse the development demo password.

Deploy the service. The start command runs `alembic upgrade head`, then starts
the API on Render's assigned port. The first startup creates the bootstrap
administrator only when no Super Admin exists.

Once deployed, open:

```text
https://YOUR-RENDER-SERVICE.onrender.com/healthz
```

The expected response is `{"status":"ok"}`. This checks the API process, **not**
the database connection.

## 4. Deploy the frontend on Vercel

1. In [Vercel](https://vercel.com/), import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Select the **Vite** preset and Node.js **22**.
4. Add this environment variable for the deployment:

| Variable | Value |
|---|---|
| `VITE_API_BASE` | `https://YOUR-RENDER-SERVICE.onrender.com` |

Use the Render HTTPS origin without `/api`, a trailing path, or credentials.
The value is embedded in the frontend bundle and is public.

5. Deploy the frontend and copy its production URL.

## 5. Connect and verify

1. In Render, replace `CORS_ORIGINS` with the exact Vercel production URL,
   without a trailing slash. Redeploy the backend.
2. Open the Vercel URL and sign in with the bootstrap administrator credentials.
3. Create a synthetic test account through **User management** and sign in
   with it.
4. Restart or redeploy Render, then verify the test account still exists. This
   checks that account data persists in Neon.
5. After confirming admin access, remove **both** bootstrap variables from
   Render and redeploy. Store the administrator password securely.
6. Configure Neon backups appropriate to your plan and test a restore. Check
   your plan's actual retention and recovery limits.

Vercel preview URLs are not automatically allowed by CORS. For previews, use a
separate test backend/database or explicitly configure the exact preview origin.
Free services can have cold-start delays.

The Blueprint uses Render's native Python runtime; Docker is not required for
this deployment. Keep the current startup migration approach to a
**single-instance demo**. Before scaling, run migrations once in a serialized
release process rather than on every application instance.

## Validation and remaining work

The last local validation reported **17 backend tests passed**, with one
PostgreSQL test skipped; **4 frontend tests passed**, and the frontend
production build succeeded. GitHub Actions includes an isolated PostgreSQL
integration test, but its result must be checked after pushing.

Before deploying real personal data, implement reliable login rate limiting,
MFA/SSO, password reset, appropriate session management and retention/access
policies, then complete an independent security and privacy review. Confirm
provider configuration, backups, restore procedures, and the complete live
deployment before considering it production-ready.

For further project details, see the [README](README.md).
