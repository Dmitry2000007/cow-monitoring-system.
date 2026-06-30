python
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import psycopg2
import asyncio

app = FastAPI(title="Cow Monitoring API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модели данных
class CowData(BaseModel):
    cow_id: str
    temperature: float
    heart_rate: float
    activity: float
    timestamp: int

class CowStatus(BaseModel):
    cow_id: str
    status: str  # "healthy", "warning", "critical"
    temperature: float
    heart_rate: float
    activity: float
    last_update: datetime
    alert_message: Optional[str] = None

# Подключение к БД
def get_db():
    return psycopg2.connect(
        host="localhost",
        database="cow_farm",
        user="postgres",
        password="password"
    )

# Создание таблиц
def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cow_readings (
            id SERIAL PRIMARY KEY,
            cow_id VARCHAR(20),
            temperature FLOAT,
            heart_rate FLOAT,
            activity FLOAT,
            timestamp BIGINT,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cow_alerts (
            id SERIAL PRIMARY KEY,
            cow_id VARCHAR(20),
            alert_type VARCHAR(50),
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved BOOLEAN DEFAULT FALSE
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

init_db()

@app.get("/api/cows/{cow_id}/latest")
def get_latest(cow_id: str):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT cow_id, temperature, heart_rate, activity, timestamp
        FROM cow_readings
        WHERE cow_id = %s
        ORDER BY timestamp DESC
        LIMIT 1
    """, (cow_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Cow not found")
    
    return CowData(
        cow_id=row[0],
        temperature=row[1],
        heart_rate=row[2],
        activity=row[3],
        timestamp=row[4]
    )

@app.get("/api/cows/{cow_id}/history")
def get_history(cow_id: str, hours: int = 24):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT cow_id, temperature, heart_rate, activity, timestamp
        FROM cow_readings
        WHERE cow_id = %s
          AND timestamp > EXTRACT(EPOCH FROM NOW() - INTERVAL '%s hours')
        ORDER BY timestamp ASC
    """, (cow_id, hours))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    
    return [CowData(
        cow_id=r[0],
        temperature=r[1],
        heart_rate=r[2],
        activity=r[3],
        timestamp=r[4]
    ) for r in rows]

@app.post("/api/cows/data")
def save_data(data: CowData, background_tasks: BackgroundTasks):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO cow_readings (cow_id, temperature, heart_rate, activity, timestamp)
        VALUES (%s, %s, %s, %s, %s)
    """, (data.cow_id, data.temperature, data.heart_rate, data.activity, data.timestamp))
    conn.commit()
    cur.close()
    conn.close()
    
    # Фоновое выполнение проверки здоровья
    background_tasks.add_task(check_health, data)
    
    return {"status": "ok"}

def check_health(data: CowData):
    """Проверка здоровья коровы и создание оповещений"""
    alerts = []
    
    # Нормальные значения для коровы
    if data.temperature > 39.5:
        alerts.append(f"Повышенная температура: {data.temperature}°C")
    elif data.temperature < 37.5:
        alerts.append(f"Пониженная температура: {data.temperature}°C")
    
    if data.heart_rate > 100:
        alerts.append(f"Учащённый пульс: {data.heart_rate} bpm")
    
    if data.activity > 2.0:
        alerts.append(f"Аномально высокая активность: {data.activity}")
    
    if alerts:
        conn = get_db()
        cur = conn.cursor()
        for alert in alerts:
            cur.execute("""
                INSERT INTO cow_alerts (cow_id, alert_type, message)
                VALUES (%s, %s, %s)
            """, (data.cow_id, "health_warning", alert))
        conn.commit()
        cur.close()
        conn.close()
