"""
Authentication middleware for protected routes.
Verifies JWT tokens and extracts user information.
"""

from fastapi import Header, HTTPException, Depends, status
from typing import Dict, Optional
from backend.database import verify_user_token


async def get_current_user(authorization: str = Header(...)) -> Dict[str, str]:
    """
    Verify JWT token and return current user.

    Dependency injected into all protected routes.

    Args:
        authorization: Authorization header value (Bearer token)

    Returns:
        User dict with 'id' and 'email'

    Raises:
        HTTPException: 401 if token is invalid/missing
    """
    # Extract token from Bearer header
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected: Bearer <token>"
        )

    token = authorization.split(" ")[1]

    # Verify token with Supabase
    user = await verify_user_token(token)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_current_user_optional(authorization: Optional[str] = Header(None)) -> Optional[Dict[str, str]]:
    """
    Optional authentication - returns user if token valid, None otherwise.
    Useful for routes that work both authenticated and unauthenticated.
    """
    if not authorization:
        return None

    if not authorization.startswith("Bearer "):
        return None

    token = authorization.split(" ")[1]
    return await verify_user_token(token)
