# Sports Events Management System

A comprehensive REST API for managing sports events, teams, registrations, matches, results, and payments.

## Tech Stack

- **Backend**: Django 5.0 + Django REST Framework
- **Authentication**: OAuth2 (django-oauth-toolkit)
- **Database**: PostgreSQL
- **Caching**: Redis
- **Payments**: Stripe
- **API Docs**: drf-spectacular (OpenAPI 3.0 / Swagger)
- **Testing**: pytest + pytest-django + factory-boy
- **Deployment**: Docker + Docker Compose + Nginx + Gunicorn

## Project Structure

```
├── apps/
│   ├── users/           # Custom User, OAuth2, profiles, auth endpoints
│   ├── sports/          # Sport model + CRUD
│   ├── venues/          # Venue + VenueImage CRUD
│   ├── events/          # Event, EventImage, Category + status workflow
│   ├── teams/           # Team + TeamMember management
│   ├── registrations/   # Registration workflow (approve/reject/waitlist)
│   ├── matches/         # Match scheduling + bracket generation
│   ├── results/         # Results, leaderboards, standings, disputes
│   ├── notifications/   # In-app + email notifications
│   └── payments/        # Stripe integration, webhooks, refunds, invoices
├── core/                # Shared utilities (permissions, pagination, responses)
├── sports_management/   # Django settings (base/dev/prod)
├── templates/emails/    # Email templates
├── tests/               # Test fixtures and factories
├── nginx/               # Nginx configuration
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Prerequisites

- Python 3.12+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

## Local Setup (Without Docker)

### 1. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your database credentials and other settings
```

### 4. Create PostgreSQL database

```sql
CREATE DATABASE sports_management;
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create superuser

```bash
python manage.py createsuperuser
```

### 7. Run development server

```bash
python manage.py runserver
```

## Docker Setup

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

## API Documentation

- **Swagger UI**: `http://localhost:8000/api/v1/schema/swagger-ui/`
- **ReDoc**: `http://localhost:8000/api/v1/schema/redoc/`
- **OpenAPI Schema**: `http://localhost:8000/api/v1/schema/`

## OAuth2 Setup

### 1. Create an OAuth2 Application

Via Django Admin (`/admin/`) or API:

```bash
python manage.py createapplication \
    --name="My App" \
    --client-type=confidential \
    --authorization-grant-type=password \
    --redirect-uris="http://localhost:3000/callback"
```

### 2. Get Access Token (Resource Owner Password Grant)

```bash
curl -X POST http://localhost:8000/api/v1/o/token/ \
  -d "grant_type=password" \
  -d "username=admin@example.com" \
  -d "password=adminpass123" \
  -d "client_id=YOUR_CLIENT_ID" \
  -d "client_secret=YOUR_CLIENT_SECRET"
```

### 3. Use Token in Requests

```bash
curl -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  http://localhost:8000/api/v1/events/
```

### Available Scopes

| Scope | Description |
|---|---|
| `read` | Read access |
| `write` | Write access |
| `admin` | Admin access |
| `events:read` | Read events |
| `events:write` | Create/update events |
| `registrations:read` | Read registrations |
| `registrations:write` | Create/update registrations |
| `payments:read` | Read payments |
| `payments:write` | Create payments |

## User Roles

| Role | Permissions |
|---|---|
| `ADMIN` | Full access to everything |
| `ORGANIZER` | Create/manage events, manage registrations |
| `ATHLETE` | Register for events, view results |
| `COACH` | Manage teams, register teams |
| `SPECTATOR` | View public events and results |
| `OFFICIAL` | Submit/verify match results |

## API Endpoints

### Authentication
- `POST /api/v1/auth/register/` - Register new user
- `GET /api/v1/auth/verify-email/?token=TOKEN` - Verify email
- `POST /api/v1/auth/password-reset/` - Request password reset
- `POST /api/v1/auth/password-reset/confirm/` - Reset password
- `PUT /api/v1/auth/change-password/` - Change password
- `GET /api/v1/auth/profile/` - Get profile
- `PUT /api/v1/auth/profile/update/` - Update profile
- `POST /api/v1/auth/avatar/upload/` - Upload avatar

### OAuth2 Token Endpoints
- `POST /api/v1/o/token/` - Get access token
- `POST /api/v1/o/revoke_token/` - Revoke token

### Sports
- `GET /api/v1/sports/` - List sports
- `POST /api/v1/sports/create/` - Create sport (admin)
- `GET /api/v1/sports/<id>/` - Get sport
- `PUT /api/v1/sports/<id>/update/` - Update sport (admin)
- `DELETE /api/v1/sports/<id>/delete/` - Deactivate sport (admin)

### Venues
- `GET /api/v1/venues/` - List venues
- `POST /api/v1/venues/create/` - Create venue
- `GET /api/v1/venues/<id>/` - Get venue
- `PUT /api/v1/venues/<id>/update/` - Update venue
- `DELETE /api/v1/venues/<id>/delete/` - Deactivate venue
- `POST /api/v1/venues/<id>/images/upload/` - Upload venue image
- `DELETE /api/v1/venues/images/<id>/delete/` - Delete venue image

### Events
- `GET /api/v1/events/` - List events
- `POST /api/v1/events/create/` - Create event (organizer)
- `GET /api/v1/events/<id>/` - Get event
- `PUT /api/v1/events/<id>/update/` - Update event
- `DELETE /api/v1/events/<id>/delete/` - Delete event
- `POST /api/v1/events/<id>/publish/` - Publish event
- `POST /api/v1/events/<id>/open-registration/` - Open registration
- `POST /api/v1/events/<id>/close-registration/` - Close registration
- `POST /api/v1/events/<id>/start/` - Start event
- `POST /api/v1/events/<id>/complete/` - Complete event
- `POST /api/v1/events/<id>/cancel/` - Cancel event
- `POST /api/v1/events/<id>/gallery/` - Upload gallery images
- `GET /api/v1/events/<id>/statistics/` - Event statistics
- `GET /api/v1/events/<id>/registrants/` - List registrants
- `GET /api/v1/events/categories/` - List categories
- `POST /api/v1/events/categories/create/` - Create category

### Teams
- `GET /api/v1/teams/` - List teams
- `POST /api/v1/teams/create/` - Create team
- `GET /api/v1/teams/<id>/` - Get team with members
- `PUT /api/v1/teams/<id>/update/` - Update team
- `DELETE /api/v1/teams/<id>/delete/` - Deactivate team
- `GET /api/v1/teams/<id>/members/` - List members
- `POST /api/v1/teams/<id>/members/add/` - Add member
- `POST /api/v1/teams/<id>/members/<id>/remove/` - Remove member
- `PUT /api/v1/teams/<id>/members/<id>/update/` - Update member

### Registrations
- `GET /api/v1/registrations/` - List registrations
- `POST /api/v1/registrations/create/` - Register individual
- `POST /api/v1/registrations/team/` - Register team
- `GET /api/v1/registrations/<id>/` - Get registration
- `PUT /api/v1/registrations/<id>/update/` - Update registration
- `POST /api/v1/registrations/<id>/approve/` - Approve registration
- `POST /api/v1/registrations/<id>/reject/` - Reject registration
- `POST /api/v1/registrations/<id>/cancel/` - Cancel registration
- `POST /api/v1/registrations/bulk-approve/` - Bulk approve
- `POST /api/v1/registrations/bulk-reject/` - Bulk reject
- `GET /api/v1/registrations/event/<id>/export/` - Export CSV

### Matches
- `GET /api/v1/matches/` - List matches
- `POST /api/v1/matches/create/` - Create match
- `GET /api/v1/matches/<id>/` - Get match
- `PUT /api/v1/matches/<id>/update/` - Update match
- `DELETE /api/v1/matches/<id>/delete/` - Delete match
- `POST /api/v1/matches/<id>/start/` - Start match
- `POST /api/v1/matches/<id>/complete/` - Complete match
- `POST /api/v1/matches/<id>/postpone/` - Postpone match
- `POST /api/v1/matches/<id>/cancel/` - Cancel match
- `POST /api/v1/matches/brackets/create/` - Create bracket
- `GET /api/v1/matches/brackets/<id>/` - Get bracket
- `POST /api/v1/matches/event/<id>/generate-bracket/` - Auto-generate bracket
- `GET /api/v1/matches/event/<id>/schedule/` - Get event schedule

### Results
- `POST /api/v1/results/create/` - Submit result
- `GET /api/v1/results/<id>/` - Get result
- `PUT /api/v1/results/<id>/update/` - Update result
- `POST /api/v1/results/<id>/verify/` - Verify result
- `POST /api/v1/results/<id>/dispute/` - Dispute result
- `GET /api/v1/results/leaderboard/?event_id=X` - Get leaderboard
- `GET /api/v1/results/standings/<event_id>/` - Team standings
- `GET /api/v1/results/athlete-stats/?user_id=X` - Athlete stats
- `GET /api/v1/results/event-summary/<event_id>/` - Event summary

### Notifications
- `GET /api/v1/notifications/` - List notifications
- `GET /api/v1/notifications/<id>/` - Get notification
- `POST /api/v1/notifications/<id>/mark-read/` - Mark as read
- `POST /api/v1/notifications/mark-all-read/` - Mark all as read
- `GET /api/v1/notifications/unread-count/` - Unread count
- `GET/PUT /api/v1/notifications/preferences/` - Notification preferences

### Payments
- `POST /api/v1/payments/create/` - Create payment
- `GET /api/v1/payments/<id>/` - Get payment status
- `POST /api/v1/payments/webhook/` - Stripe webhook
- `POST /api/v1/payments/<id>/refund/` - Refund payment
- `GET /api/v1/payments/history/` - Payment history
- `GET /api/v1/payments/event/<id>/revenue/` - Event revenue report
- `GET /api/v1/payments/<id>/invoice/` - Download invoice PDF

## Running Tests

```bash
pytest
pytest --cov=. --cov-report=html  # With coverage
pytest -v -k test_event  # Run specific tests
```

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Django secret key | - |
| `DEBUG` | Debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1` |
| `DB_NAME` | PostgreSQL database name | `sports_management` |
| `DB_USER` | PostgreSQL user | `postgres` |
| `DB_PASSWORD` | PostgreSQL password | `postgres` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `STRIPE_SECRET_KEY` | Stripe secret key | - |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook secret | - |
| `REDIS_URL` | Redis connection URL | `redis://127.0.0.1:6379/0` |
| `SENTRY_DSN` | Sentry DSN for error tracking | - |

## Deployment

See `docker-compose.yml` for production deployment with:
- Gunicorn (4 workers)
- Nginx (reverse proxy + static files)
- PostgreSQL 15
- Redis 7

## License

MIT
