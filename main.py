#Основной файлик с апи 
import os
import requests
from fastapi import FastAPI, HTTPException, status, Request, Depends, Response, Cookie
import secrets
from typing import List, Optional
from cache import get_cache, set_cache, invalidate_cache, CACHE_KEY_STATS
from models import CourseCreate, CourseUpdate, CourseResponse, EnrollmentCreate, EnrollmentResponse
from models import UserCreate, UserResponse
from auth import (
    get_password_hash, get_current_user, verify_password, create_access_token,
    check_rate_limit, record_failed_attempt, clear_failed_attempts
)

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import time

from db.database import get_db_connection, init_db

import redis
import json

app = FastAPI(title="API Онлайн-курсов")

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

#Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#Заголовки безопасности 
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:;"
    return response

#Инициализация БД
@app.on_event("startup")
def on_startup():
    init_db()
    seed_admin()

def seed_admin():
    import os
    admin_username = os.getenv("ADMIN_USERNAME", "admin")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin-test-pass")
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = %s", (admin_username,))
    if not cur.fetchone():
        hashed = get_password_hash(admin_password)
        cur.execute(
            "INSERT INTO users (username, hashed_password, role) VALUES (%s, %s, 'admin')",
            (admin_username, hashed)
        )
        conn.commit()
    cur.close()
    conn.close()

#Для логов
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
     start_time = time.time()
     response = await call_next(request)
     process_time = (time.time() - start_time) *1000
     print(f"{request.method} {request.url.path} {response.status_code} {process_time:.1f}ms")
     return response

@app.get("/health")
def health_check():
	return{"status": "ok"}

#Авторизация
@app.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate):
    conn = get_db_connection()
    cur = conn.cursor()
    
    #Проверка, нет ли такого пользователя
    cur.execute("SELECT id FROM users WHERE username = %s", (user.username,))
    if cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(status_code=409, detail="Пользователь с таким логином уже существует")
        
    hashed = get_password_hash(user.password)
    cur.execute(
        "INSERT INTO users (username, hashed_password, role) VALUES (%s, %s, 'user') RETURNING id, role",
        (user.username, hashed)
    )
    row = cur.fetchone()
    new_id, role = row[0], row[1]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": new_id, "username": user.username, "role": role}

@app.post("/auth/login")
def login(user: UserCreate):
    check_rate_limit(user.username)
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, hashed_password, role FROM users WHERE username = %s", (user.username,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row or not verify_password(user.password, row[2]):
        record_failed_attempt(user.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Basic"},
        )

    clear_failed_attempts(user.username)
    token = create_access_token(user_id=row[0], username=row[1])
    return {"access_token": token}

@app.post("/auth/session")
def login_session(user: UserCreate, response: Response):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, hashed_password FROM users WHERE username = %s", (user.username,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row or not verify_password(user.password, row[2]):
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")

    #Создаём JWT
    token = create_access_token(user_id=row[0], username=row[1])
    #Генерируем CSRF-токен
    csrf_token = secrets.token_hex(32)

    #Ставим HttpOnly cookie с JWT
    response.set_cookie(
        key="access_token", 
        value=token, 
        httponly=True, 
        samesite="Lax",
        secure=False
    )
    #Ставим НЕ HttpOnly cookie с CSRF-токеном, чтобы фронтенд мог его прочитать
    response.set_cookie(
        key="csrf_token", 
        value=csrf_token, 
        httponly=False, 
        samesite="Lax"
    )

    return {"message": "Успешный вход", "csrf_token": csrf_token}

@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("csrf_token")
    return {"message": "Выход выполнен"}

@app.get("/auth/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

def verify_csrf(request: Request, csrf_token: str = Cookie(None)):
    if request.method not in ["POST", "PUT", "PATCH", "DELETE"]:
        return
    
    if request.url.path in ["/auth/login", "/auth/session", "/auth/register", "/auth/logout"]:
        return

    origin = request.headers.get("origin")
    #Если Origin чужой (не наш фронтенд и не наш бэкенд) — это CSRF-атака
    if origin and origin not in ["http://localhost:5173", "http://localhost:8000", "http://localhost:8080"]:
        header_token = request.headers.get("X-CSRF-Token")
        if not header_token or not csrf_token or header_token != csrf_token:
            raise HTTPException(status_code=403, detail="CSRF-токен недействителен или отсутствует")
    #Если Origin наш или его нет (запросы из requests.http), пропускаем для базы

#Курсы
@app.post("/api/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_course(course: CourseCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO courses (title, teacher, seats, owner_id) VALUES (%s, %s, %s, %s) RETURNING id",
        (course.title, course.teacher, course.seats, current_user["id"])
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    invalidate_cache()
    cur.close()
    conn.close()
    return {"id": new_id, "owner_id": current_user["id"], **course.model_dump()} 

@app.get("/api/courses", response_model=List[CourseResponse])
def get_courses(limit: int = 10, offset: int = 0, q: Optional[str] = None, title: Optional[str] = None,
teacher: Optional[str] = None):
    conn = get_db_connection()
    cur = conn.cursor()

    query = "SELECT id, title, teacher, seats, owner_id FROM courses WHERE 1=1"
    params = []

    if q: 
        query += " AND title ILIKE %s"
        params.append(f"%{q}%")
    
    if title:
        query += " AND title ILIKE %s"
        params.append(f"%{title}%")
    if teacher:
        query += " AND teacher ILIKE %s"
        params.append(f"%{teacher}%")
        
    query += " LIMIT %s OFFSET %s"
    params.extend([limit, offset])
    
    cur.execute(query, tuple(params))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    return [{"id": r[0], "title": r[1], "teacher": r[2], "seats": r[3], "owner_id": r[4]} for r in rows]

@app.get("/api/courses/stats")
def get_course_stats(response: Response):
    #Пробуем взять из кэша
    cached = get_cache(CACHE_KEY_STATS)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return cached
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    #Агрегатный запрос. Считаем количество записей на каждый курс
    cur.execute("""
        SELECT c.id, c.title, c.seats, COUNT(e.id) as enrolled
        FROM courses c
        LEFT JOIN enrollments e ON c.id = e.course_id
        GROUP BY c.id, c.title, c.seats
        ORDER BY c.id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    stats = []
    for r in rows:
        course_id, title, seats, enrolled = r
        percent = round((enrolled / seats * 100), 1) if seats > 0 else 0.0
        stats.append({
            "course_id": course_id,
            "title": title,
            "seats": seats,
            "enrolled": enrolled,
            "fill_percent": percent
        })

    set_cache(CACHE_KEY_STATS, stats)
    response.headers["X-Cache"] = "MISS"
    return stats

@app.get("/api/courses/{course_id}", response_model=CourseResponse)
def get_course(course_id: int):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, title, teacher, seats, owner_id FROM courses WHERE id = %s", (course_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Курс не найден :(")
        
    return {"id": row[0], "title": row[1], "teacher": row[2], "seats": row[3], "owner_id": row[4]}

@app.put("/api/courses/{course_id}", response_model=CourseResponse, dependencies=[Depends(verify_csrf)])
def update_course_put(course_id: int, course_data: CourseCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    
    #Проверка владельца
    cur.execute("SELECT owner_id FROM courses WHERE id = %s", (course_id,))
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Курс не найден")
    if row[0] != current_user["id"] and current_user.get("role") != "admin":
        cur.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Нельзя изменять чужую запись")

    cur.execute(
        "UPDATE courses SET title = %s, teacher = %s, seats = %s WHERE id = %s RETURNING id",
        (course_data.title, course_data.teacher, course_data.seats, course_id)
    )
    updated = cur.fetchone()
    conn.commit()
    invalidate_cache()
    cur.close()
    conn.close()
    
    if not updated:
        raise HTTPException(status_code=404, detail="Курс не найден")
        
    return {"id": course_id, "owner_id": row[0], **course_data.model_dump()}

@app.patch("/api/courses/{course_id}", response_model=CourseResponse, dependencies=[Depends(verify_csrf)])
def update_course_patch(course_id: int, course_update: CourseUpdate, current_user: dict = Depends(get_current_user)):
    update_data = course_update.model_dump(exclude_unset=True)

    if not update_data:
        return get_course(course_id)
        
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT owner_id FROM courses WHERE id = %s", (course_id,))
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Курс не найден")
    if row[0] != current_user["id"] and current_user.get("role") != "admin":
        cur.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Нельзя изменять чужую запись")

    set_clauses = [f"{key} = %s" for key in update_data.keys()]
    values = list(update_data.values())
    values.append(course_id)
    
    query = f"UPDATE courses SET {', '.join(set_clauses)} WHERE id = %s RETURNING id, title, teacher, seats, owner_id"
    
    cur.execute(query, tuple(values))
    updated = cur.fetchone()
    conn.commit()
    invalidate_cache()
    cur.close()
    conn.close()
    
    if not updated:
        raise HTTPException(status_code=404, detail="Курс не найден")
        
    return {"id": updated[0], "title": updated[1], "teacher": updated[2], "seats": updated[3], "owner_id": updated[4]}

@app.delete("/api/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_csrf)])
def delete_course(course_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT owner_id FROM courses WHERE id = %s", (course_id,))
    row = cur.fetchone()
    if not row:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Курс не найден")
    if row[0] != current_user["id"] and current_user.get("role") != "admin":
        cur.close()
        conn.close()
        raise HTTPException(status_code=403, detail="Нельзя изменять чужую запись")

    cur.execute("DELETE FROM courses WHERE id = %s RETURNING id", (course_id,))
    deleted = cur.fetchone()
    conn.commit()
    invalidate_cache()
    cur.close()
    conn.close()
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Курс не найден")
    return


@app.post("/api/courses/{course_id}/enrollments", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_enrollment(course_id: int, enrollment: EnrollmentCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        #Блок строки курса, чтобы никто не изменил seats во время проверки
        cur.execute("SELECT seats FROM courses WHERE id = %s FOR UPDATE", (course_id,))
        course = cur.fetchone()
        
        if not course:
            raise HTTPException(status_code=404, detail="Курс не найден")
        
        seats_total = course[0]
        
        cur.execute("SELECT COUNT(*) FROM enrollments WHERE course_id = %s", (course_id,))
        enrolled_count = cur.fetchone()[0]
        
        if enrolled_count >= seats_total:
            raise HTTPException(
                status_code=409, 
                detail="На курс больше нет свободных мест"
            )
        
        cur.execute(
            "INSERT INTO enrollments (student, email, enrolled_at, course_id) VALUES (%s, %s, %s, %s) RETURNING id",
            (enrollment.student, enrollment.email, enrollment.enrolled_at, course_id)
        )
        new_id = cur.fetchone()[0]
        
        conn.commit()
        invalidate_cache()
        try:
            event = {"course_id": str(course_id), "student": enrollment.student}
            redis_client.xadd("enrollments", event)
            print(f"[backend] Событие отправлено в stream: {event}")
        except Exception as e:
            print(f"[backend] Ошибка отправки события: {e}")

        #Отправляем запрос во второй сервис
        reports_url = os.getenv("REPORTS_URL", "http://localhost:8001")
        try:
            res = requests.post(f"{reports_url}/generate-report", json={"student": enrollment.student, "course_id": course_id}, timeout=3)
            res.raise_for_status()
            print(f"[backend] Отчёт успешно запрошен у reports")
        except requests.RequestException as e:
            print(f"[backend] Ошибка при запросе к reports: {e}")
            raise HTTPException(status_code=503, detail="Второй сервис недоступен")
        
        return {"id": new_id, "course_id": course_id, **enrollment.model_dump()}
    
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка базы данных: {e}")
    finally:
        cur.close()
        conn.close()

@app.get("/api/courses/{course_id}/enrollments", response_model=List[EnrollmentResponse])
def get_enrollments(course_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute(
        "SELECT id, student, email, enrolled_at, course_id FROM enrollments WHERE course_id = %s ORDER BY id",
        (course_id,)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    return [{
        "id": r[0], 
        "student": r[1], 
        "email": r[2], 
        "enrolled_at": str(r[3]),
        "course_id": r[4]
    } for r in rows]


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    field_name = str(error["loc"][-1])
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": error["msg"], "field": field_name}
    )