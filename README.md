# Dynamic Portfolio

A Flask portfolio site backed by MySQL/SQLAlchemy, with a private content-management dashboard. Public content, settings, uploaded media, skills, projects, articles, resume, social links, and contact messages are managed from `/admin`.

## Requirements

- Python 3.10+
- MySQL 8+ (or MariaDB supported by XAMPP)
- A modern browser

The app falls back to a local SQLite database when `DATABASE_URL` is unset, which is useful for a quick local evaluation. Set `DATABASE_URL` to MySQL for the intended deployment.

## Windows local setup (XAMPP)

1. Start **MySQL** in the XAMPP Control Panel. Create a database and a dedicated user with full privileges on that database. For example, in phpMyAdmin:

   ```sql
   CREATE DATABASE portfolio CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'portfolio_user'@'localhost' IDENTIFIED BY 'use-a-unique-password';
   GRANT ALL PRIVILEGES ON portfolio.* TO 'portfolio_user'@'localhost';
   FLUSH PRIVILEGES;
   ```

2. From PowerShell in this project folder:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

3. Edit `.env`. Use a unique random `SECRET_KEY`, set the MySQL URL (URL-encode special characters in the password), and set a strong initial admin password:

   ```dotenv
   SECRET_KEY=your-long-random-secret
   DATABASE_URL=mysql+pymysql://portfolio_user:your-password@127.0.0.1:3306/portfolio
   INITIAL_ADMIN_USERNAME=admin
   INITIAL_ADMIN_EMAIL=you@example.com
   INITIAL_ADMIN_PASSWORD=use-a-unique-long-password
   ```

   To generate a key: `python -c "import secrets; print(secrets.token_hex(32))"`.

4. Create and apply the database migration, then initialize the site and initial administrator:

   ```powershell
   flask --app run.py db init
   flask --app run.py db migrate -m "Initial portfolio schema"
   flask --app run.py db upgrade
   flask --app run.py init-db
   ```

   Run `flask db init` only once per checkout. For later model changes, use `flask db migrate -m "describe change"` followed by `flask db upgrade`.

5. Start locally:

   ```powershell
   python run.py
   ```

   Browse to `http://127.0.0.1:5000`; sign in at `http://127.0.0.1:5000/admin/login`.

### Initial administrator

`flask init-db` creates the administrator from `INITIAL_ADMIN_USERNAME`, `INITIAL_ADMIN_EMAIL`, and `INITIAL_ADMIN_PASSWORD` only if that username does not already exist. Never publish `.env` or use the example password. Alternatively, create an administrator interactively with:

```powershell
flask --app run.py create-admin
```

There is no public registration route. Change the password from **Admin → Account settings** after signing in.

## MySQL connection examples

- XAMPP default port: `mysql+pymysql://portfolio_user:password@127.0.0.1:3306/portfolio`
- Remote database: `mysql+pymysql://user:password@db-host:3306/portfolio`

Do not commit credentials. Store the complete `DATABASE_URL` in the host's secret/environment-variable settings.

## Production

The app is deployable as a Docker container or with a platform that supports a Procfile. Set `APP_ENV=production`, `SECRET_KEY`, and a MySQL `DATABASE_URL` in the hosting platform's secret settings. `APP_ENV=production` enables HTTPS-only session cookies and requires both the secret key and MySQL configuration at startup.

### Render + Filess.io

The repository includes a Render Blueprint at [`render.yaml`](./render.yaml). To deploy:

1. Create a MySQL database in [Filess.io](https://panel.filess.io/) and allow remote connections from Render if the database panel requires it. Copy its hostname, port, database name, username, and password. Keep these credentials private.
2. Open [Render New Blueprint](https://dashboard.render.com/blueprint/new), connect GitHub, and select `Isaac951-stack/portfolio` on the `main` branch. Render reads `render.yaml` and asks for the values marked `sync: false`.
3. Enter `DATABASE_URL` in this SQLAlchemy format, using the Filess connection details:

   ```text
   mysql+pymysql://DB_USER:DB_PASSWORD@DB_HOST:DB_PORT/DB_NAME
   ```

   URL-encode special characters in the username or password. Do not paste the connection string into GitHub or chat. Render generates `SECRET_KEY`; provide a unique admin username, email, and password of at least 12 characters in the initial admin fields.
4. Review the Blueprint's paid web-service and persistent-disk resources before confirming. The disk is mounted at `/app/app/static/uploads` so project images and CV uploads survive deploys. A persistent disk requires a paid Render web service.
5. The configured pre-deploy command runs `flask init-db` before each deployment. It creates missing tables and initial site records, and creates the initial administrator only if that username is not already present. It does not migrate changed columns in an existing database; generate and commit Alembic migrations for future schema changes.
6. Wait for the service health check to pass at `/healthz`, then open the `onrender.com` URL shown in the Render dashboard. Sign in at `/admin/login`. Remove `INITIAL_ADMIN_PASSWORD` from the Render service environment after the administrator has been created.

The app requires an externally reachable Filess MySQL endpoint. If Filess enforces inbound IP allowlisting or TLS, configure those options in Filess and use its required connection settings. Do not use a local `127.0.0.1` database address for a hosted service.

### Docker

Build and run locally (use a reachable MySQL server and replace the example values):

```powershell
docker build -t dynamic-portfolio .
docker run --name portfolio `
  -p 8000:8000 `
  -e APP_ENV=production `
  -e SECRET_KEY=replace-with-a-long-random-secret `
  -e DATABASE_URL=mysql+pymysql://portfolio_user:password@host.docker.internal:3306/portfolio `
  -e INITIAL_ADMIN_USERNAME=admin `
  -e INITIAL_ADMIN_EMAIL=you@example.com `
  -e INITIAL_ADMIN_PASSWORD=replace-with-a-long-unique-password `
  -v portfolio-uploads:/app/app/static/uploads `
  dynamic-portfolio
```

In production, add these environment values in the hosting provider's secret manager, provision MySQL, and attach durable storage at `/app/app/static/uploads`. The volume must be writable by the container's non-root `app` user (UID/GID assigned by the image). Configure the platform health probe to `GET /healthz`; it returns `200` only when the database is reachable. The container listens on `PORT` (defaults to `8000`).

Initialize a new database once after deploying the image:

```sh
docker exec -it portfolio flask --app run.py init-db
```

The command creates the tables and, when all `INITIAL_ADMIN_*` values are set, the initial admin. For upgrades to an existing installation, run committed Alembic migrations with `flask --app run.py db upgrade` as a one-off release step before starting the new web version. Do not run `flask db init` on every deploy; generate the migration repository once, commit it, and create migrations during development when models change.

After the first administrator is provisioned, remove `INITIAL_ADMIN_PASSWORD` from the deployment environment; keep the other bootstrap variables only if needed for a future first-time setup.

### Procfile platforms

For platforms that build from `requirements.txt` and honor a `Procfile`, the included `Procfile` starts Gunicorn. Configure the same production environment variables, MySQL database, and persistent upload storage. Provision a durable volume mounted at `app/static/uploads` (relative to the project root) so uploaded assets remain available across restarts and deploys. Run `flask --app run.py init-db` once as a one-off command for a new database.

For either option, apply migrations during deployment, then run:

```sh
gunicorn "run:app"
```

Production mode enables secure session and remember-cookie flags; serve behind HTTPS. Back up uploaded media along with the database. Set request/file-size limits at the reverse proxy as well as Flask. Do not use Flask's development server in production. Never put secrets in the image, source control, or deployment manifests.

## Admin capabilities

- Change site identity, hero content and images, contact details, theme colors, font stack, and footer.
- Edit About information and maintain education/experience timeline items.
- Full skill, project (thumbnail and multi-image gallery), blog post, and social-link CRUD.
- Publish or save draft articles/projects; drafts are not publicly visible.
- Replace/delete the active PDF resume and preview it.
- Read, mark read/unread, and delete contact messages.
- Change the administrator password.

Uploaded file names are randomized, extensions and image/PDF signatures are checked, and files over 8 MB are rejected. Admin forms use CSRF protection; contact submissions are validated, honeypot-protected, rate-limited per session, and stored in the database.

## Tests

With dependencies installed:

```powershell
python -m unittest discover -s tests -v
```

The tests use an isolated in-memory SQLite database and temporary upload directory; they do not touch your configured development database.
