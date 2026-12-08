# smartcare
SmartCare healthcare appointment scheduling system — COMP 425

Project author: Franck Ohachosim.

## Run SmartCare with Docker

From the repository root, copy the example configuration and set a local signing secret in .env.

```sh
cp .env.example .env
docker compose up --build
```

Open http://127.0.0.1:8000. To stop the app, press Ctrl+C or run
`docker compose down`. The named volume preserves the SQLite database.

`frontend/` contains the React app, `backend/app/` contains the FastAPI
service, `backend/tests/` contains the automated tests, and `docs/` contains
the design diagrams and manual checklist.

## How to run the tests

From the repository root, use Python 3.12:

```sh
cd backend
python3 -m venv .venv-qa
source .venv-qa/bin/activate
python -m pip install -r requirements.txt pytest-cov==7.1.0 ruff==0.17.6 mypy==2.4.1
python -m pytest -q
```

The API tests use a temporary in-memory SQLite database. The appointment tests
cover booking, cancellation and reopening a slot, rejecting a repeat booking,
and rejecting a slot whose start time has already passed.

Run `python -m ruff check .` and `python -m mypy` from `backend` for the
configured checks. Ruff covers the validation module and tests, and mypy covers
the validation module.

## How to run the smoke test

Start Docker Desktop. From the repository root, run:

```sh
docker compose up --build -d
docker compose ps
curl -fsS http://127.0.0.1:8000/api/health
```

Expect `docker compose ps` to show the SmartCare service running and the health endpoint to return `{"status":"ok"}`.

Open http://127.0.0.1:8000 in a browser. The SmartCare homepage should load.

For the recorded browser results, see [the manual MVP checklist](docs/manual-tests-mvp.md).

## Final release documentation

This release candidate was prepared from [Milestone 4](https://github.com/L-oha/smartcare/tree/m4).
Public HTTPS deployment, the remote verification run and final tag are pending. The local release passed 35 automated tests and 83.75% branch coverage.

- [Requirements and delivery status](docs/requirements.md)
- [System design](docs/design.md)
- [Scheduling assistant](docs/ai-feature.md)
- [Testing and traceability](docs/testing.md)
- [Deployment and rollback](docs/deployment.md)
- [User guide](docs/user-guide.md)
