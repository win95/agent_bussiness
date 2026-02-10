# Repository Guidelines

## Project Structure & Modules
- `ai-pms-app/`: FastAPI backend, agents, workflows, Neo4j integrations, and tests in `ai-pms-app/tests/`.
- `frontend/`: React 18 + Vite admin dashboard; Tailwind for styling.
- `docker/`: Compose files and `deploy.sh` for dev/prod stacks; nginx config under `docker/nginx/`.
- `docs/`: Architecture, setup, and agent references; start with `docs/GETTING_STARTED.md`.
- `mock-data-generator/`, `consul/`, `vault/`, `config/`: environment and data helpers used by Docker stacks.

## Build, Run, and Dev Commands
- Full stack (recommended): `cd docker && ./deploy.sh dev` or `docker-compose -f docker/docker-compose.dev.yml up --build`.
- Backend only: `cd ai-pms-app && pip install -r requirements.txt && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.
- Frontend: `cd frontend && npm install && npm run dev` (preview with `npm run preview`, production build with `npm run build`).
- Logs/health: `docker-compose logs -f ai-app` and `curl http://localhost:8000/health`.

## Coding Style & Naming
- Python: 4-space indent, type hints required, favor absolute imports from `app.*`. Format with `black` and `isort`; lint with `flake8` (line length 100) when possible.
- JS/TS: Follow ESLint defaults in `frontend/.eslintrc`; use functional components and hooks. Run `npm run lint` (or `lint:fix`).
- Naming: snake_case for Python modules/functions, PascalCase for React components, kebab-case for file paths under `frontend/src/components`.

## Testing Guidelines
- Primary stack: `pytest ai-pms-app/tests -q`; async tests rely on `pytest-asyncio`. For coverage: `pytest --cov=app --cov-report=term-missing`.
- Add new tests beside code under `ai-pms-app/tests/` using `test_<feature>.py` and `test_<behavior>` functions.
- Keep tests isolated from external services; prefer fakes/mocks over live Neo4j/Redis unless the test explicitly needs them.

## Commit & Pull Request Flow
- Use conventional prefixes seen in history (`feat`, `fix`, `refactor`, `chore`, `docs`, `test`), e.g., `feat: add dynamic workflow checker`.
- Before opening a PR: run relevant tests/lints, note any failing legacy tests with context, and update docs if behavior changes.
- PRs should include: short summary, linked issue/reference, backend/frontend scope, steps to reproduce/validate, and screenshots for UI changes when applicable.

## Security & Configuration
- Copy `.env.example` to `.env` before running Docker; never commit secrets. Keep API keys in local env or secret stores (`vault/`, `consul/` when configured).
- Expose services only locally in dev; production compose enables nginx—avoid modifying exposed ports without review.
