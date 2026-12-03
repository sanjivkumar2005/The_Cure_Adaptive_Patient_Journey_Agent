from app.security.hashing import hash_password, verify_password
from app.security.jwt import create_access_token, decode_token

# rbac imports dependencies which imports security — import lazily to avoid cycles
def require_role(*roles):
    from app.security.rbac import require_role as _require_role
    return _require_role(*roles)

__all__ = ["hash_password", "verify_password", "create_access_token", "decode_token", "require_role"]
