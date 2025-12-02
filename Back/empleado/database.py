import psycopg2
from psycopg2 import OperationalError
from BD.config import DB_CONFIG

def conectar():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except OperationalError as e:
        raise RuntimeError(f"Error al conectar a PostgreSQL: {e}")
