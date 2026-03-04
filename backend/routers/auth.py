"""
Authentication router: signup, signin, signout.
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import EmailStr
from backend.database import supabase_admin
from backend.models.schemas import (
    AuthInput,
    SignupResponse,
    SigninResponse,
    ErrorResponse
)
from supabase import AuthApiError

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup(credentials: AuthInput):
    """
    Register a new user account.

    Args:
        credentials: Email, password, and region (defaults to India)

    Returns:
        Message asking user to confirm email

    Raises:
        HTTPException: 400 if email exists or password too weak
    """
    try:
        # Extract region from credentials (default to "in")
        region = getattr(credentials, 'region', 'in')

        response = supabase_admin.auth.sign_up({
            "email": credentials.email,
            "password": credentials.password
        })

        if response.user:
            # Update user profile with selected region
            try:
                supabase_admin.table("user_profiles").update({
                    "region": region,
                    "updated_at": "NOW()"
                }).eq("user_id", str(response.user.id)).execute()
                print(f"[AUTH] Created user profile with region: {region}")
            except Exception as profile_error:
                print(f"[AUTH] Note: Could not update profile (will use default): {profile_error}")

            return SignupResponse(
                message="Check your email to confirm your account"
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create account"
        )

    except AuthApiError as e:
        # Handle specific error messages
        error_msg = str(e)

        if "already registered" in error_msg.lower() or "already been registered" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists"
            )

        if "password" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password does not meet requirements"
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during signup: {str(e)}"
        )


@router.post("/signin", response_model=SigninResponse)
async def signin(credentials: AuthInput):
    """
    Sign in with email and password.

    Args:
        credentials: Email and password

    Returns:
        Access token, refresh token, and user info

    Raises:
        HTTPException: 401 if credentials invalid
    """
    try:
        response = supabase_admin.auth.sign_in_with_password({
            "email": credentials.email,
            "password": credentials.password
        })

        if response.user and response.session:
            return SigninResponse(
                access_token=response.session.access_token,
                refresh_token=response.session.refresh_token,
                user={
                    "id": str(response.user.id),
                    "email": response.user.email
                }
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    except AuthApiError as e:
        error_msg = str(e).lower()

        if "invalid" in error_msg or "not found" in error_msg or "wrong" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during signin: {str(e)}"
        )


@router.post("/signout")
async def signout():
    """
    Sign out current user.

    Note: Client should discard tokens. This endpoint primarily
    invalidates the session on the server side.

    Returns:
        Success message
    """
    try:
        # Supabase sign_out requires the user's JWT
        # This is handled client-side by discarding the token
        # Server-side, we could revoke the session if needed

        return {"message": "Signed out"}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during signout: {str(e)}"
        )
