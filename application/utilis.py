from functools import wraps
from flask import session, redirect

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):

            # Not logged in
            if "user_id" not in session:
                return redirect("/login")

            # Role mismatch
            if role and session.get("role") != role:
                return "Access Denied", 403

            return f(*args, **kwargs)

        return wrapper
    return decorator