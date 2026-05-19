"""Auth subsystem — bcrypt hashing, JWT issue/verify, FastAPI dependency.

Plan §1.4 carve-out: `apps/api/auth/{jwt.py, hashing.py}`. We're a single
small product — no need for OAuth, no need for refresh tokens. Email +
password + short-lived JWT in Authorization header is enough for MVP.

The route handlers live in `apps/api/routes/auth.py`; this package only
holds the primitives so they can be reused from middleware, scripts, and
future role checks without dragging in FastAPI.
"""
