from fastapi import Depends, HTTPException, status


def require_role(*roles: str):
    # Import lazily to avoid circular dependency with app.dependencies
    from app.dependencies import get_current_user

    async def _check(current_user=Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _check
