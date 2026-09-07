"""
api/routes_auth.py
Signup and login endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr, Field

from database.db_manager import create_user, get_user_by_email
from core.auth import hash_password, verify_password, create_access_token

router = APIRouter()


class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = ""


class LoginIn(BaseModel):
    email: EmailStr
    password: str


@router.post("/signup", status_code=201)
async def signup(data: SignupIn):
    if get_user_by_email(data.email): 
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user_id = create_user(data.email, hash_password(data.password), data.full_name)
    token = create_access_token(user_id, data.email)
    return {"access_token": token, "token_type": "bearer", "user_id": user_id} 


@router.post("/login")
async def login(data: LoginIn):
    user = get_user_by_email(data.email)
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(user["id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user_id": user["id"]}
