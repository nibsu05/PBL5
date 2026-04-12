import sqlite3
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.core.security import get_password_hash, get_username_from_token
from app.storage.database import get_db_connection

router = APIRouter(prefix="/users", tags=["Users"])

class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "teacher"

class UserUpdate(BaseModel):
    password: Optional[str] = None
    role: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    username: str
    role: str

def check_auth(token: str):
    username = get_username_from_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username

@router.get("", response_model=List[UserResponse])
async def get_users(token: str):
    check_auth(token)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, role FROM users')
    users = cursor.fetchall()
    conn.close()
    return [{"id": u['id'], "username": u['username'], "role": u['role']} for u in users]

@router.post("", response_model=UserResponse)
async def create_user(user: UserCreate, token: str):
    check_auth(token)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check duplicate
    cursor.execute('SELECT id FROM users WHERE username = ?', (user.username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_pw = get_password_hash(user.password)
    try:
        cursor.execute(
            'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
            (user.username, hashed_pw, user.role)
        )
        conn.commit()
        new_id = cursor.lastrowid
    except sqlite3.Error as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
        
    conn.close()
    return {"id": new_id, "username": user.username, "role": user.role}

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user: UserUpdate, token: str):
    check_auth(token)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.password:
        hashed_pw = get_password_hash(user.password)
        cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?', (hashed_pw, user_id))
    if user.role:
        cursor.execute('UPDATE users SET role = ? WHERE id = ?', (user.role, user_id))
        
    conn.commit()
    cursor.execute('SELECT id, username, role FROM users WHERE id = ?', (user_id,))
    updated = cursor.fetchone()
    conn.close()
    
    return {"id": updated['id'], "username": updated['username'], "role": updated['role']}

@router.delete("/{user_id}")
async def delete_user(user_id: int, token: str):
    check_auth(token)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
        
    # Prevent deleting the last teacher or user 1
    cursor.execute('SELECT COUNT(*) as cnt FROM users')
    count = cursor.fetchone()['cnt']
    if count <= 1:
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot delete the last remaining user")

    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return {"message": "User deleted successfully"}
