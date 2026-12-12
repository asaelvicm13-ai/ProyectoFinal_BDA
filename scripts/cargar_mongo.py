import os
from datetime import datetime
from getpass import getpass
from pymongo import MongoClient
from pymongo.errors import CollectionInvalid
from dotenv import load_dotenv

# Cargar configuración del archivo .env
load_dotenv()

HOST = os.getenv("MONGO_HOST", "localhost").strip()
PORT = int(os.getenv("MONGO_PORT", "27017").strip())
DB_NAME = os.getenv("MONGO_DB", "gym_ironpulse").strip()

# Regla ligera $jsonSchema (solo exige enteros en las referencias a PostgreSQL)
VALIDADOR_FK = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["id_socio", "id_entrenador"],
        "properties": {
            "id_socio": {"bsonType": "int"},
            "id_entrenador": {"bsonType": "int"}
        }
    }
}

# Documentos iniciales para 'rutinas' (polimorfismo: fuerza, cardio, rehabilitacion)
RUTINAS_INICIALES = [
    {
        "id_socio": 3,
        "id_entrenador": 1,
        "nombre_rutina": "Adaptación General",
        "objetivo_principal": "Resistencia",
        "estatus": "Historica",
        "fecha_inicio": datetime(2026, 10, 1),
        "fecha_revision": datetime(2026, 11, 1),
        "notas_generales": "Fase inicial de acondicionamiento completada.",
        "dias_entrenamiento": [
            {
                "dia": "Lunes",
                "enfoque": "Cuerpo Completo",
                "ejercicios": [
                    {
                        "tipo": "cardio",
                        "nombre_actividad": "Bicicleta estática",
                        "duracion_minutos": 25,
                        "distancia_objetivo_km": 8.5,
                        "zona_frecuencia_cardiaca": "Zona 2 (120-135 bpm)"
                    }
                ]
            }
        ]
    },
    {
        "id_socio": 3,
        "id_entrenador": 1,
        "nombre_rutina": "Hipertrofia Tren Superior + Cardio",
        "objetivo_principal": "Hipertrofia",
        "estatus": "Activa",
        "fecha_inicio": datetime(2026, 11, 5),
        "fecha_revision": datetime(2026, 12, 20),
        "notas_generales": "Subir 2.5 kg al completar 10 repeticiones limpias.",
        "dias_entrenamiento": [
            {
                "dia": "Lunes",
                "enfoque": "Empuje y Cardio",
                "ejercicios": [
                    {
                        "tipo": "fuerza",
                        "nombre_ejercicio": "Press de banca plano",
                        "grupo_muscular": "Pecho",
                        "series": 4,
                        "repeticiones": "8-10",
                        "peso_sugerido_kg": 65.0,
                        "descanso_segundos": 120
                    },
                    {
                        "tipo": "cardio",
                        "nombre_actividad": "Caminadora inclinada",
                        "duracion_minutos": 20,
                        "distancia_objetivo_km": 1.8,
                        "zona_frecuencia_cardiaca": "Zona 2 (125-140 bpm)"
                    }
                ]
            }
        ]
    },
    {
        "id_socio": 4,
        "id_entrenador": 2,
        "nombre_rutina": "Readaptación de Rodilla Derecha",
        "objetivo_principal": "Rehabilitacion",
        "estatus": "Activa",
        "fecha_inicio": datetime(2026, 11, 15),
        "fecha_revision": datetime(2026, 12, 15),
        "notas_generales": "Detener si la molestia supera 3/10.",
        "dias_entrenamiento": [
            {
                "dia": "Martes",
                "enfoque": "Movilidad y Estabilidad",
                "ejercicios": [
                    {
                        "tipo": "rehabilitacion",
                        "nombre_movimiento": "Sentadilla isométrica en pared",
                        "tiempo_sosten_o_reps": "3 series x 30 segundos",
                        "rango_movimiento": "Flexión máxima de 60 grados",
                        "advertencias_dolor": "Evitar dolor punzante en rótula"
                    }
                ]
            }
        ]
    }
]

# Documentos iniciales para 'evaluacion_fisica' (esquema flexible + etiquetas)
EVALUACIONES_INICIALES = [
    {
        "id_socio": 3,
        "id_entrenador": 1,
        "fecha_evaluacion": datetime(2026, 10, 1),
        "peso_corporal_kg": 80.2,
        "estatura_cm": 176,
        "metricas_adicionales": {
            "porcentaje_grasa": 18.5,
            "masa_muscular_kg": 37.0,
            "marcas_maximas_kg": {"press_banca": 75, "sentadilla": 95}
        },
        "etiquetas": ["etapa_volumen", "principiante"]
    },
    {
        "id_socio": 3,
        "id_entrenador": 1,
        "fecha_evaluacion": datetime(2026, 12, 1),
        "peso_corporal_kg": 78.5,
        "estatura_cm": 176,
        "metricas_adicionales": {
            "porcentaje_grasa": 16.4,
            "masa_muscular_kg": 38.2,
            "marcas_maximas_kg": {"press_banca": 85, "sentadilla": 110}
        },
        "etiquetas": ["etapa_volumen", "intermedio"]
    },
    {
        "id_socio": 4,
        "id_entrenador": 2,
        "fecha_evaluacion": datetime(2026, 11, 15),
        "peso_corporal_kg": 64.0,
        "estatura_cm": 165,
        "metricas_adicionales": {
            "medidas_cm": {"cintura": 74, "pecho": 92, "brazo": 29, "pierna": 54},
            "observaciones_lesiones": "Esguince de ligamento colateral medial grado 1."
        },
        "etiquetas": ["lesion_rodilla", "principiante", "rehabilitacion"]
    }
]


def cargar_datos():
    usuario = input("Usuario de MongoDB (ej. admin_gym): ").strip() or "admin_gym"
    password = getpass(f"Contraseña para {usuario}: ")

    client = None
    try:
        client = MongoClient(
            host=HOST,
            port=PORT,
            username=usuario,
            password=password,
            authSource=DB_NAME,
            serverSelectionTimeoutMS=3000
        )
        client.admin.command("ping")
        db = client[DB_NAME]
        print(f"[OK] Conectado a {DB_NAME} como {usuario}")

        # 1. Crear colecciones con validación si no existen
        for col in ["rutinas", "evaluacion_fisica"]:
            try:
                db.create_collection(col, validator=VALIDADOR_FK)
                print(f"[OK] Colección '{col}' creada con validación $jsonSchema.")
            except CollectionInvalid:
                print(f"[INFO] La colección '{col}' ya existe; se omite creación.")

        # 2. Opcional: limpiar datos previos para evitar duplicados
        limpiar = input("¿Limpiar documentos actuales antes de insertar? (s/n): ").strip().lower()
        if limpiar == "s":
            db["rutinas"].delete_many({})
            db["evaluacion_fisica"].delete_many({})
            print("[OK] Colecciones limpiadas.")

        # 3. Insertar documentos
        res_r = db["rutinas"].insert_many(RUTINAS_INICIALES)
        res_e = db["evaluacion_fisica"].insert_many(EVALUACIONES_INICIALES)

        print(f"[OK] Insertadas {len(res_r.inserted_ids)} rutinas.")
        print(f"[OK] Insertadas {len(res_e.inserted_ids)} evaluaciones físicas.")

    except Exception as e:
        print(f"[ERROR] No se pudo completar la carga: {e}")
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    cargar_datos()