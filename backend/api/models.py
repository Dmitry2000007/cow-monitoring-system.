python
from pydantic import BaseModel
from typing import Optional

class CowReading(BaseModel):
    cow_id: str
    temperature: float
    heart_rate: float
    activity: float
    timestamp: int

class CowAlert(BaseModel):
    cow_id: str
    alert_type: str
    message: str
    created_at: Optional[str] = None
    resolved: bool = False
backend/api/database.py (добавьте работу с БД):

python
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
import os

class Database:
    def __init__(self):
        self.host = os.getenv('DB_HOST', 'localhost')
        self.port = os.getenv('DB_PORT', '5432')
        self.dbname = os.getenv('DB_NAME', 'cow_farm')
        self.user = os.getenv('DB_USER', 'postgres')
        self.password = os.getenv('DB_PASSWORD', 'password')
    
    @contextmanager
    def get_connection(self):
        conn = psycopg2.connect(
            host=self.host,
            port=self.port,
            dbname=self.dbname,
            user=self.user,
            password=self.password
        )
        try:
            yield conn
        finally:
            conn.close()
    
    def execute_query(self, query, params=None):
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                if query.strip().upper().startswith('SELECT'):
                    return cur.fetchall()
                conn.commit()
                return cur.rowcount

db = Database()
frontend/dashboard/components.py:

python
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

def display_metric(label, value, delta=None, delta_color="normal"):
    """Отображение метрики с цветовым индикатором"""
    col = st.columns([1, 3])
    with col[0]:
        if delta_color == "warning":
            st.warning(f"**{label}**")
        elif delta_color == "danger":
            st.error(f"**{label}**")
        else:
            st.success(f"**{label}**")
    with col[1]:
        st.metric(label="", value=value, delta=delta)

def plot_temperature_history(data):
    """Построение графика температуры"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data['datetime'],
        y=data['temperature'],
        name='Температура',
        line=dict(color='red', width=2)
    ))
    fig.add_hline(y=39.5, line_dash="dash", line_color="red", 
                  annotation_text="Критический верх")
    fig.add_hline(y=37.5, line_dash="dash", line_color="orange",
                  annotation_text="Критический низ")
    fig.update_layout(
        title="Температура тела",
        xaxis_title="Время",
        yaxis_title="°C",
        height=300
    )
    return fig