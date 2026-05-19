"""HTTP route modules for the FastAPI app.

Each submodule exposes a `router: APIRouter` registered in `apps.api.main`.
Plan §1.4 directory map: auth, tasks, variants, exports, library, share,
jobs, health. Day 1 PR #3 ships only `health` — the rest land on Days 2-9.
"""
