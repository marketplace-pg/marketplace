# BOXION deployment guide

## Development
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:BOXION_SECRET="use-a-long-random-secret"
$env:BOXION_ADMIN_PASSWORD="use-a-strong-random-password"
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

## Production prerequisites
- Use HTTPS through a managed reverse proxy or platform.
- Store secrets in a secret manager or protected environment variables.
- Use a PostgreSQL database and migrations before public deployment.
- Restrict CORS to deployed origins.
- Configure backup and restore monitoring.
- Configure external payment, email, SMS and logistics providers only after contracts and security review.
- Run independent security testing and legal review.

## Database operations
- Initialize: `py scripts\initialize_database.py <database-path>`
- Backup: `py scripts\backup_database.py <database-path> <backup-directory>`
- Restore: `py scripts\restore_database.py <backup-path> <destination-path>`
- Stop the application before restoring a live database and verify the restoration in an isolated environment.

## UAT release criteria
The supplied SQLite server is suitable for local development and controlled UAT only. Production release requires PostgreSQL migrations, HTTPS, production secrets, tested backups, legal and privacy review, monitoring and external-provider configuration.
