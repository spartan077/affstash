"""
Supabase database client initialization.
Provides both admin client (for server-side operations) and utilities for auth verification.
"""

from supabase import create_client, Client
from backend.config import settings
from typing import Optional, Dict, Any


# Admin client with service role key (bypasses RLS for server operations)
supabase_admin: Client = create_client(
    settings.supabase_url,
    settings.supabase_service_role_key
)


# Anon client (respects RLS, used for client-like operations)
supabase_anon: Client = create_client(
    settings.supabase_url,
    settings.supabase_anon_key
)


async def verify_user_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify a JWT token with Supabase and return user info.

    Args:
        token: The JWT access token from Authorization header

    Returns:
        User dict with 'id' and 'email' if valid, None if invalid
    """
    try:
        # Use admin client to verify token
        response = supabase_admin.auth.get_user(token)

        if response and response.user:
            return {
                "id": str(response.user.id),
                "email": response.user.email
            }
        return None
    except Exception as e:
        print(f"Token verification error: {e}")
        return None


async def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch user details by ID.

    Args:
        user_id: The user's UUID

    Returns:
        User dict if found, None otherwise
    """
    try:
        response = supabase_admin.auth.admin.get_user_by_id(user_id)
        if response and response.user:
            return {
                "id": str(response.user.id),
                "email": response.user.email
            }
        return None
    except Exception as e:
        print(f"Error fetching user: {e}")
        return None
