import os
import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker

DB_PATH = os.path.join(os.path.dirname(__file__), "simulation.db")
DB_URL = f"sqlite:///{DB_PATH}"

Base = declarative_base()


class SessionData(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    start_time = Column(DateTime, default=datetime.now)
    end_time = Column(DateTime, nullable=True)
    raw_used = Column(Integer, default=0)
    products_made = Column(Integer, default=0)
    transport_capacity = Column(Float, default=0.0)
    transports_sent = Column(Integer, default=0)
    config_data = Column(Text)
    is_last = Column(Boolean, default=False)


class DatabaseManager:
    def __init__(self):
        """Создаёт соединение с SQLite и создаёт таблицы при необходимости."""
        self.engine = create_engine(DB_URL, echo=False, future=True)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)

    def create_session_record(self, config_data: dict) -> int:
        """Создает новую запись о сессии."""
        with self.Session() as session:
            entry = SessionData(config_data=json.dumps(
                config_data, ensure_ascii=False, indent=2))
            session.add(entry)
            session.commit()
            print(f"[DB] Создана новая сессия #{entry.id}")
            return entry.id

    def update_session_record(self, session_id: int, **kwargs):
        """Обновляет данные существующей сессии."""
        with self.Session() as session:
            entry = session.query(SessionData).filter(
                SessionData.id == session_id).first()
            if not entry:
                print(f"[DB] Не найдена сессия #{session_id} для обновления.")
                return
            for k, v in kwargs.items():
                if hasattr(entry, k) and v is not None:
                    setattr(entry, k, json.dumps(v, ensure_ascii=False,
                            indent=2) if isinstance(v, (dict, list)) else v)
            session.commit()
            print(f"[DB] Сессия #{session_id} обновлена.")

    def get_last_session(self):
        """Возвращает последнюю сессию, отмеченную как последнюю."""
        with self.Session() as session:
            last = session.query(SessionData).filter(
                SessionData.is_last == True).order_by(SessionData.id.desc()).first()
            if not last:
                return None
            return {
                "id": last.id,
                "config_data": json.loads(last.config_data) if last.config_data else None,
                "stats": {
                    "raw_used": last.raw_used,
                    "products_made": last.products_made,
                    "transport_capacity": last.transport_capacity,
                    "transports_sent": last.transports_sent
                }
            }

    def save_last_session(self, session_id: int):
        """Помечает текущую сессию как последнюю."""
        with self.Session() as session:
            session.query(SessionData).update({SessionData.is_last: False})
            entry = session.query(SessionData).filter(
                SessionData.id == session_id).first()
            if entry:
                entry.is_last = True
                session.commit()
                print(f"[DB] Сессия #{session_id} отмечена как последняя.")

    def save_session(self, stats: dict, config: dict):
        """Сохраняет простую сессию (используется в некоторых местах)."""
        with self.Session() as session:
            entry = SessionData(
                config_data=json.dumps(config, ensure_ascii=False, indent=2),
                raw_used=stats.get("raw_used", 0),
                products_made=stats.get("products_made", 0),
                transport_capacity=stats.get("transport_capacity", 0.0),
                transports_sent=stats.get("transports_sent", 0)
            )
            session.add(entry)
            session.commit()
            print(f"[DB] Сохранена сессия #{entry.id}")
