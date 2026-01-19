# app/presentation/routes/auth.py
"""
Authentication API routes
"""

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime, timedelta

from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_token,
    get_password_hash,
    verify_password,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    TokenData
)
from app.infrastructure.business_tools.client_tool import ClientTool
from app.infrastructure.business_tools.tool_registry import tool_registry
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


class UserRegister(BaseModel):
    """User registration model"""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=8, max_length=100, description="User password")
    full_name: str = Field(..., min_length=1, max_length=100, description="User full name")
    phone: Optional[str] = Field(None, max_length=20, description="User phone number")
    permissions: Optional[List[str]] = Field(default_factory=list, description="User permissions")


class UserLogin(BaseModel):
    """User login model"""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., description="User password")


class Token(BaseModel):
    """Token response model"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    permissions: List[str]


class TokenRefresh(BaseModel):
    """Refresh token request model"""
    refresh_token: str


class PasswordReset(BaseModel):
    """Password reset request model"""
    email: EmailStr = Field(..., description="User email")


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation model"""
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, max_length=100, description="New password")


class PasswordChange(BaseModel):
    """Password change model"""
    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, max_length=100, description="New password")


async def get_client_tool() -> ClientTool:
    """Get client tool instance"""
    return tool_registry.get("client_tool")


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    client_tool: ClientTool = Depends(get_client_tool)
) -> Token:
    """
    Register a new user
    """
    try:
        # Check if user already exists
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        existing_users = await client_tool.adapter.search(doctype, [["email", "=", user_data.email]])
        
        if existing_users:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user data
        user_create_data = {
            "email": user_data.email,
            "password": hashed_password,
            "full_name": user_data.full_name,
            "phone": user_data.phone,
            "permissions": user_data.permissions or ["guest"],
            "is_active": True,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Create user
        result = await client_tool.adapter.create(doctype, user_create_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create user"
            )
        
        # Create tokens
        user_id = result.get("id")
        permissions = result.get("permissions", ["guest"])
        
        access_token = create_access_token(
            data={"sub": user_id, "email": user_data.email, "permissions": permissions}
        )
        
        refresh_token = create_refresh_token(
            data={"sub": user_id, "email": user_data.email}
        )
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            permissions=permissions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=Token)
async def login(
    user_credentials: UserLogin,
    client_tool: ClientTool = Depends(get_client_tool)
) -> Token:
    """
    Authenticate user and return tokens
    """
    try:
        # Find user by email
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        users = await client_tool.adapter.search(doctype, [["email", "=", user_credentials.email]])
        
        if not users:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        user = users[0]
        
        # Verify password
        if not verify_password(user_credentials.password, user.get("password", "")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check if user is active
        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is disabled"
            )
        
        # Create tokens
        user_id = user.get("id")
        email = user.get("email")
        permissions = user.get("permissions", ["guest"])
        
        access_token = create_access_token(
            data={"sub": user_id, "email": email, "permissions": permissions}
        )
        
        refresh_token = create_refresh_token(
            data={"sub": user_id, "email": email}
        )
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            permissions=permissions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token_data: TokenRefresh,
    client_tool: ClientTool = Depends(get_client_tool)
) -> Token:
    """
    Refresh access token using refresh token
    """
    try:
        # Verify refresh token
        payload = verify_token(token_data.refresh_token, "refresh")
        
        user_id = payload.get("sub")
        email = payload.get("email")
        
        # Get updated user data
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        user = await client_tool.adapter.read(doctype, user_id)
        
        if not user or not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        # Create new tokens
        permissions = user.get("permissions", ["guest"])
        
        access_token = create_access_token(
            data={"sub": user_id, "email": email, "permissions": permissions}
        )
        
        refresh_token = create_refresh_token(
            data={"sub": user_id, "email": email}
        )
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            permissions=permissions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    reset_data: PasswordReset,
    client_tool: ClientTool = Depends(get_client_tool)
) -> dict:
    """
    Request password reset
    """
    try:
        # Find user by email
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        users = await client_tool.adapter.search(doctype, [["email", "=", reset_data.email]])
        
        if not users:
            # Don't reveal that user doesn't exist
            return {"message": "Password reset link sent if email exists"}
        
        user = users[0]
        
        # Create password reset token
        from app.core.security import create_password_reset_token
        reset_token = create_password_reset_token(reset_data.email)
        
        # Here you would typically send an email with the reset token
        # For now, we'll just return success
        logger.info(f"Password reset token created for {reset_data.email}: {reset_token}")
        
        return {"message": "Password reset link sent if email exists"}
        
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset failed"
        )


@router.post("/reset-password/confirm", status_code=status.HTTP_200_OK)
async def reset_password_confirm(
    reset_data: PasswordResetConfirm,
    client_tool: ClientTool = Depends(get_client_tool)
) -> dict:
    """
    Confirm password reset with token
    """
    try:
        # Verify reset token
        from app.core.security import verify_password_reset_token
        email = verify_password_reset_token(reset_data.token)
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )
        
        # Find user by email
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        users = await client_tool.adapter.search(doctype, [["email", "=", email]])
        
        if not users:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        user = users[0]
        
        # Update password
        hashed_password = get_password_hash(reset_data.new_password)
        await client_tool.adapter.update(doctype, user.get("id"), {"password": hashed_password})
        
        return {"message": "Password reset successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password reset confirm error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password reset failed"
        )


@router.get("/me", response_model=dict)
async def get_current_user_info(
    current_user: TokenData = Depends(get_current_active_user)
) -> dict:
    """
    Get current authenticated user information
    """
    try:
        client_tool = await get_client_tool()
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        user = await client_tool.adapter.read(doctype, current_user.user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Remove sensitive information
        user_data = user.copy()
        user_data.pop("password", None)
        
        return user_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    password_data: PasswordChange,
    current_user: TokenData = Depends(get_current_active_user),
    client_tool: ClientTool = Depends(get_client_tool)
) -> dict:
    """
    Change current user's password
    """
    try:
        # Get current user
        doctype = "User" if hasattr(client_tool.adapter, "doctype") else "user"
        user = await client_tool.adapter.read(doctype, current_user.user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify current password
        if not verify_password(password_data.current_password, user.get("password", "")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Update password
        hashed_password = get_password_hash(password_data.new_password)
        await client_tool.adapter.update(doctype, current_user.user_id, {"password": hashed_password})
        
        return {"message": "Password changed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Change password error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password"
        )