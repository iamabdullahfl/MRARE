# MRARE — Multimodal Retrieval-Augmented Recommendation Engine

MRARE is a recommendation-system application organized around a Flask backend and a separate frontend workspace.

![Application structure](docs/application-structure.svg)

*Conceptual repository diagram; it does not represent a verified live deployment.*

## Current repository structure

```text
.
├── backend/
│   ├── run.py
│   └── app/
│       ├── __init__.py
│       ├── config.py
│       ├── models/
│       ├── routes/
│       └── services/
└── frontend/
```

## Backend architecture

The backend uses the Flask application-factory pattern. The factory initializes Flask-CORS and Flask-SQLAlchemy, loads development or production configuration, registers dashboard, recommendation, and copilot blueprints under the `/api` prefix, and initializes the database models.

The configuration supports environment-provided database and Tavily settings. Production startup uses Waitress; development startup uses Flask's development server.

## Run the backend

From the `backend` directory, install the backend dependencies for your environment, configure the required environment variables, and run:

```bash
python run.py
```

Development defaults to port 5000. Production mode uses Waitress on port 8000 when `FLASK_ENV=production`.

## Configuration and security

Provide `SECRET_KEY`, `DATABASE_URL`, and any required external-service keys through environment variables. Do not commit real `.env` files, tokens, or database credentials. Replace the development fallback secret before deploying.

## Project status

The backend source currently defines dashboard, recommendation, and copilot route groups. The frontend directory in this repository is currently a placeholder; the interface assets and HTML prototype are maintained separately in the related `Multimodal-Recommender-and-Recommendation-Engine` repository.

Before presenting MRARE as a complete deployed product, document the API contracts, model/retrieval pipeline, dataset provenance, setup steps, and a working end-to-end demo.
