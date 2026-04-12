from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.core.security import verify_password, create_access_token
from app.storage.database import get_db_connection

router = APIRouter()

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    token: str
    role: str

@router.post("/auth/login", tags=["Auth"], response_model=LoginResponse)
async def login(credentials: LoginRequest):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE username = ?', (credentials.username,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
        
    if not verify_password(credentials.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid username or password")
        
    token = create_access_token(user['username'])
    return LoginResponse(token=token, role=user['role'])
