import os
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from db.database import get_db_connection
from dotenv import load_dotenv

load_dotenv()

#Настройка хеширования
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

#Схема Basic Auth для Swagger и защиты
security_basic = HTTPBasic(auto_error=False)
security_bearer = HTTPBearer(auto_error=False)

#Настройки JWT из окружения
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET не задан в переменных окружения")
JWT_ALGORITHM = "HS256"
JWT_EXPIRES_MINUTES = float(os.getenv("JWT_EXPIRES_MINUTES", "60"))

def get_password_hash(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(user_id: int, username: str):
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRES_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": expire
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен просрочен",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный токен",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_user(
    credentials: HTTPBasicCredentials = Depends(security_basic),
    token: HTTPAuthorizationCredentials = Depends(security_bearer)
):
    # Если передан Bearer токен - проверяем его
    if token:
        payload = decode_token(token.credentials)
        user_id = int(payload["sub"])
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Пользователь не найден",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return {"id": user[0], "username": user[1]}

    # Если передан Basic Auth - проверяем его
    if credentials:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, hashed_password FROM users WHERE username = %s", (credentials.username,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if not user or not verify_password(credentials.password, user[2]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверное имя пользователя или пароль",
                headers={"WWW-Authenticate": "Basic"},
            )
        return {"id": user[0], "username": user[1]}

    # Если ничего не передано
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Требуется авторизация",
        headers={"WWW-Authenticate": "Bearer"},
    )