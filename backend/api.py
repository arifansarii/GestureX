"""GestureX API. Chalane ke liye: uvicorn api:app"""
import threading
from contextlib import asynccontextmanager
from typing import Literal

import mysql.connector
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import database as db
from gesture.engine import Engine

# React dashboard aur API docs ke address
ALLOWED_ORIGINS = [
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://localhost:3000", "http://127.0.0.1:3000",
    "http://localhost:8000", "http://127.0.0.1:8000",
]

engine = Engine()
lock = threading.Lock()  # ek saath do start/stop na hon


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield
    engine.stop()


app = FastAPI(title="GestureX API", lifespan=lifespan)


@app.middleware("http")
async def block_other_sites(request: Request, call_next):
    # koi aur website aapka mouse engine start na kar sake
    origin = request.headers.get("origin")
    if origin and origin not in ALLOWED_ORIGINS:
        return JSONResponse({"detail": "Origin allowed nahi"}, status_code=403)
    return await call_next(request)


app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(mysql.connector.Error)
def database_error(request, error):
    print("Database error:", error)
    return JSONResponse({"detail": "Database error"}, status_code=500)


def safe_log(event, detail=None):
    """Log fail ho to bhi engine ka kaam na ruke."""
    try:
        db.add_log(event, detail)
    except mysql.connector.Error as error:
        print("Log save nahi hua:", error)


class ModeIn(BaseModel):
    mode: Literal["UNIFIED", "MOUSE", "MEDIA", "PRESENTATION"]


class SettingIn(BaseModel):
    value: str = Field(max_length=100)


@app.get("/status")
def status():
    return engine.status()


@app.post("/start")
def start():
    with lock:
        if engine.status()["running"]:
            return engine.status()
        if not engine.start():
            message = engine.error or "Engine start nahi hua"
            safe_log("error", message)
            raise HTTPException(500, message)
        safe_log("start", engine.mode)
        return engine.status()


@app.post("/stop")
def stop():
    with lock:
        was_running = engine.status()["running"]
        engine.stop()
        if was_running:
            safe_log("stop")
        return engine.status()


@app.post("/mode")
def set_mode(body: ModeIn):
    with lock:
        engine.set_mode(body.mode)
        safe_log("mode", body.mode)
        return engine.status()


@app.get("/gestures")
def gestures():
    return db.fetch_all("SELECT id, name FROM gestures ORDER BY id")


@app.get("/mappings")
def mappings():
    return db.fetch_all(
        "SELECT m.id, m.mode, g.name AS gesture, m.action FROM mappings m "
        "JOIN gestures g ON g.id = m.gesture_id ORDER BY m.id")


@app.get("/settings")
def settings():
    return db.fetch_all("SELECT name, value FROM settings ORDER BY name")


@app.put("/settings/{name}")
def save_setting(name: str, body: SettingIn):
    if len(name) > 50:
        raise HTTPException(422, "Setting ka naam bahut lamba hai")
    db.execute(
        "INSERT INTO settings (name, value) VALUES (%s, %s) "
        "ON DUPLICATE KEY UPDATE value = %s", (name, body.value, body.value))
    return {"name": name, "value": body.value}


@app.get("/logs")
def logs(limit: int = Query(50, ge=1, le=500)):
    return db.fetch_all(
        "SELECT id, event, detail, created_at FROM logs "
        "ORDER BY id DESC LIMIT %s", (limit,))