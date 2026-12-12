import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def conectar_postgres(user, password):
    """abre y devuelve una conexion a postgresql con el rol indicado"""
    conn = psycopg2.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=os.getenv("PG_PORT","5432"),
        dbname=os.getenv("PG_DB", "bd_iron_pulse"),
        user = user,
        password=password
    )
    return conn
