# BOXION + PNG National Business Activities Master Database

A development kit containing:
- A structured, editable PNG business-sector/category/activity reference dataset.
- A FastAPI + SQLite backend.
- BOXION marketplace starter application with buyer/seller registration, storefront profiles, product/service listings, search, RFQs, quotations, orders, messages, reviews and admin endpoints.
- CSV import/export scripts and API documentation.

## Important scope and compliance notes
This is a development starter kit, not an official government register or a certified complete copy of PNGSIC. The taxonomy is a practical draft reference and must be reconciled with the current PNG National Statistical Office classification before statutory/statistical use. Business verification is an internal workflow, not a live check against IPA, IRC, banks or regulators. Payment records are records only: no funds are collected or transferred. Logistics status is manually updated; no carrier is connected. Do not enter real payment-card data or sensitive identity documents into this demo.

## Requirements
- Python 3.10+
- pip

## Run on Windows 11
1. Extract the ZIP.
2. Open PowerShell in the extracted `BOXION_PNG_Master_Kit` folder.
3. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Start the application:
   ```powershell
   uvicorn backend.main:app --reload
   ```
6. Open `http://127.0.0.1:8000` for BOXION and `http://127.0.0.1:8000/docs` for API docs.

## First administrator
On first startup the app creates an admin account using environment variables:
- `BOXION_ADMIN_EMAIL` (default `admin@boxion.local`)
- `BOXION_ADMIN_PASSWORD` (default `ChangeThis-Admin-Password-2026!`)

Change the default password before any network deployment. The demo authentication uses signed bearer tokens and PBKDF2 password hashing. For production, use a managed identity provider, HTTPS, secret manager, rate limiting, backups, audit logging, security review and a managed database.

## Data layout
- `database/sectors.csv`
- `database/categories.csv`
- `database/activities.csv`
- `database/provinces.csv`
- `database/data_dictionary.md`

## Core workflows
Buyer: register -> browse/search -> view listing -> message seller / request quote -> place order -> review.
Seller: register -> complete profile -> create listing -> manage inventory -> respond to RFQ -> process orders -> update fulfilment.
Admin: review users and listings -> verify business profiles -> manage categories -> monitor marketplace records.

## Integrated workflow features
- Buyer and seller account registration and signed bearer-token sessions.
- Seller listing submission and administrator listing moderation.
- Buyer orders, seller fulfilment updates and buyer reviews.
- Buyer/seller messages and RFQ/quotation exchange.
- Seller and administrator dashboards in the browser application.
- PNG sector, category, activity and province reference APIs.
- SQLite CSV import/export utilities.

## API overview
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/sectors`, `/api/categories`, `/api/activities`, `/api/provinces`
- `GET/POST /api/listings`
- `GET /api/listings/{id}`
- `POST /api/rfqs`, `POST /api/quotes`
- `POST /api/orders`, `GET /api/orders`
- `POST /api/messages`
- `POST /api/reviews`
- `GET /api/admin/summary`
- `GET /api/admin/users`, `PATCH /api/admin/users/{id}/verify`
- `GET /api/admin/listings`, `PATCH /api/admin/listings/{id}/status`
- `GET /api/me/listings`, `GET /api/quotes`, `POST /api/quotes/{id}/accept`
- `PATCH /api/orders/{id}`

## Run the workflow test
Start the server on port 8000 with the test admin password configured:
```powershell
$env:BOXION_DB="C:\BOXION_PNG_Master_Kit\boxion.test.sqlite3"
$env:BOXION_ADMIN_PASSWORD="Test-Admin-Password-2026!"
py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
In a second PowerShell:
```powershell
py tests/test_workflows.py
```
The test creates isolated workflow accounts and verifies 21 sectors, 22 provinces, listing approval, RFQ/quote exchange, order/delivery, review and admin summary operations.

## Production roadmap
1. Confirm taxonomy with NSO/PNGSIC and regulatory agencies.
2. Add province/district/LLG master data from authoritative sources.
3. Integrate PNG-compatible payment providers only after commercial approval and security review.
4. Contract logistics partners and build carrier tracking adapters.
5. Add seller KYC/business verification through authorised channels.
6. Conduct privacy, consumer protection, tax, cyber-security and penetration testing reviews.
7. Deploy with monitoring, backups, incident response and customer support.

## Utility scripts
- Initialize or migrate the local SQLite database:
  ```powershell
  py scripts\initialize_database.py
  ```
- Import the reference CSV datasets:
  ```powershell
  py scripts\import_reference_csv.py boxion.sqlite3 database
  ```
- Export database tables to CSV:
  ```powershell
  py scripts\export_database.py boxion.sqlite3 database_export
  ```
- Create a timestamped SQLite backup:
  ```powershell
  py scripts\backup_database.py boxion.sqlite3 backups
  ```
- Restore a backup:
  ```powershell
  py scripts\restore_database.py backups\boxion-YYYYMMDDTHHMMSSZ.sqlite3 boxion.sqlite3
  ```

## Controlled UAT
Before a public launch, test buyer and seller journeys using separate accounts, verify listing moderation with the administrator account, and document every external-service limitation.

Deployment and security documentation:
- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Security checklist](docs/SECURITY_CHECKLIST.md)
- [Deployment guide](docs/DEPLOYMENT.md)
- [Draft policies](docs/POLICIES.md)
