# Dynamic Workflow Automation System

**Version:** 1.0.0  
**Project Type:** Full-Stack Web Application

A full-stack dynamic form and workflow management application built using FastAPI, React, and PostgreSQL.

## 1. Project Overview

The Dynamic Workflow Automation System allows authenticated users to create, configure, publish, and manage dynamic forms.

Users can generate public sharing links, collect submissions, and review submitted responses through a dashboard.

## 2. Key Features

### Authentication
- User registration and login.
- Argon2 password hashing.
- JWT-based authentication.
- Protected API endpoints.

### Form Management
- Create, update, and archive forms.
- Add, delete, and reorder fields.
- Support multiple field types.
- Draft and published form versions.

### Supported Field Types
- Text and Textarea
- Email and URL
- Phone and Number
- Date
- Select, Radio, and Checkbox

### Publishing and Submissions
- Publish forms.
- Generate and deactivate public share links.
- Public form access without authentication.
- Submission validation and PostgreSQL storage.
- Authenticated response retrieval.

### Conditional Rules
- Equals and Not Equals.
- Contains.
- Greater Than and Less Than.
- Is Empty.
- Show, Hide, Enable, Disable, and Require actions.
- Create, update, and delete conditional rules.

### Responses Dashboard
- View submitted responses.
- Browse individual submissions.
- Review answers and submission timestamps.
- View submission analytics and seven-day activity.
- Export submission data to CSV.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2 |
| Migrations | Alembic |
| Validation | Pydantic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Testing | Pytest |

## 4. Project Architecture

The application follows a client-server architecture.

- React frontend: User interface and form management.
- FastAPI backend: REST API and application logic.
- PostgreSQL: Persistent data storage.
- SQLAlchemy: Database interaction.
- Alembic: Database schema migrations.

### Project Structure

- app/core: Application configuration and security.
- app/database: Database connection.
- app/models: SQLAlchemy database models.
- app/routers: API endpoints.
- app/schemas: Pydantic schemas.
- app/services: Business logic.
- frontend/src: React application and components.
- alembic/versions: Database migrations.
- tests: Automated test suite.

## 5. Database Structure

| Table | Purpose |
|---|---|
| users | User accounts |
| forms | Form information and ownership |
| form_versions | Draft and published versions |
| fields | Dynamic form field definitions |
| field_options | Selectable field options |
| conditional_rules | Field behavior conditions |
| submissions | Submitted form responses |
| response_values | Individual submitted answers |
| share_links | Public form access links |

Database schema changes are managed using Alembic migrations.

## 6. Requirements

Before installation, ensure the following are available:

- Python 3.11 or later
- PostgreSQL
- Node.js and npm
- Git

## 7. Backend Installation

Clone the repository:

    git clone <YOUR_GITHUB_REPOSITORY_URL>
    cd dynamic-workflow-automation

Create and activate a virtual environment:

    python -m venv .venv
    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Configure environment variables:

    cp .env.example .env

Edit the .env file and configure your PostgreSQL connection and secret key.

Apply database migrations:

    alembic upgrade head

Start the backend:

    uvicorn app.main:app --reload

Backend URL: http://127.0.0.1:8000

## 8. Frontend Installation

Open another terminal:

    cd dynamic-workflow-automation/frontend
    npm install
    npm run dev

Open the local URL displayed by Vite.

Public forms can be accessed through their generated sharing URL. The frontend public route uses:

    http://127.0.0.1:5173/public/<slug>

## 9. Production Build

Create the frontend production build:

    cd frontend
    npm run build

Generated files are placed in frontend/dist.


## 10. API Endpoints

All endpoints are served through the FastAPI backend.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/signup | Register a user |
| POST | /auth/signin | Authenticate a user |
| GET | /auth/me | Get current user |

### Form Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /forms | Create a form |
| GET | /forms | List user forms |
| GET | /forms/{form_id} | Get form details |
| PUT | /forms/{form_id} | Update a form |
| PATCH | /forms/{form_id}/archive | Archive a form |
| GET | /forms/{form_id}/versions | List form versions |
| POST | /forms/{form_id}/publish | Publish a form |
| POST | /forms/{form_id}/create-draft | Create a draft |

### Fields and Conditional Rules

| Method | Endpoint | Description |
|---|---|---|
| GET | /forms/{form_id}/fields | List fields |
| POST | /forms/{form_id}/fields | Add a field |
| DELETE | /fields/{field_id} | Delete a field |
| PATCH | /forms/{form_id}/reorder-fields | Reorder fields |
| GET | /forms/{form_id}/rules | List conditional rules |
| POST | /forms/{form_id}/rules | Create a rule |
| PUT | /forms/{form_id}/rules/{rule_id} | Update a rule |
| DELETE | /forms/{form_id}/rules/{rule_id} | Delete a rule |

### Sharing and Submissions

| Method | Endpoint | Description |
|---|---|---|
| POST | /forms/{form_id}/share-links | Generate share link |
| GET | /forms/{form_id}/share-links | List share links |
| PATCH | /share-links/{link_id}/deactivate | Deactivate link |
| GET | /public/forms/{slug} | Access public form |
| POST | /public/forms/{slug}/submissions | Submit a response |
| GET | /forms/{form_id}/submissions | View responses |

## 11. Automated Testing

The project uses Pytest for backend testing.

Run all tests:

    pytest -v

The test suite covers:

- Authentication
- Form management
- Field management
- Field validation
- Conditional rules
- Form versioning
- Public submissions
- Security checks

Tests use a separate test database.

## 12. Security

- Passwords are hashed using Argon2.
- JWT-based authentication protects private endpoints.
- Form ownership is checked by the backend.
- Input validation is handled using Pydantic.
- Environment secrets are stored outside source control.

Never commit your actual .env file or expose secret keys.

## 13. Future Improvements

- Excel response export.
- Docker deployment.
- CI/CD automation.
- Production deployment and monitoring.
