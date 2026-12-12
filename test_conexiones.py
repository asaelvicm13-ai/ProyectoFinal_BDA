from db_postgres import conectar_postgres
from db_mongo import conectar_mongo

USUARIOS_PRUEBA = [
    ("admin_gym", "AdminPassword123"),
    ("recepcionista", "recepPassword123"),
    ("entrenador", "couchPassword123"),
]

for usuario, pwd in USUARIOS_PRUEBA:
    print(f"\n--- Probando rol: {usuario} ---")

    # 1. Prueba PostgreSQL
    try:
        conn = conectar_postgres(usuario, pwd)
        cur = conn.cursor()
        cur.execute("SELECT current_user;")
        print("  [OK] PostgreSQL conectado como:", cur.fetchone()[0])
        cur.close()
        conn.close()
    except Exception as e:
        print("  [ERROR] PostgreSQL:", e)

    # 2. Prueba MongoDB
    try:
        client, db = conectar_mongo(usuario, pwd)
        colecciones = db.list_collection_names()
        print("  [OK] MongoDB conectado. Colecciones:", colecciones)
        client.close()
    except Exception as e:
        print("  [ERROR] MongoDB:", e)