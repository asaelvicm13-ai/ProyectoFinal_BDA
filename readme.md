## 📁 Estructura del Repositorio

```text
ProyectoFinal_BDA/
├── src/                # Código fuente (app.py, db_postgres.py, db_mongo.py, test_conexiones.py y modulos/)
├── scripts/            # Scripts de creación, poblado y roles para PostgreSQL (.sql) y MongoDB (.py)
├── data/               # Conjuntos de datos de muestra y respaldos (.json)
├── doc/                # Documento técnico final (.pdf), diagramas y capturas de evidencias
├── requirements.txt    # Dependencias del entorno de Python
├── .gitignore          # Exclusión de .env, venv/ y __pycache__/
└── README.md           # Guía de clonación, configuración, ejecución y evidencias
```

---

## 1. Instrucciones de Clonación

Clona el repositorio en tu equipo local y accede a la carpeta del proyecto:

```bash
git clone [https://github.com/asaelvicm13-ai/ProyectoFinal_BDA.git](https://github.com/asaelvicm13-ai/ProyectoFinal_BDA.git)
cd ProyectoFinal_BDA
```

---

## 2. Dependencias y Configuración del Entorno

### Requisitos previos
* **Python 3.10+**
* **PostgreSQL 15+** (servicio local activo en el puerto `5432`)
* **MongoDB 7+** y **MongoDB Shell (`mongosh`)** (servicio local activo en el puerto `27017`)

### Crear y activar el entorno virtual (`venv`)

```bash
# Crear entorno virtual
python -m venv venv

# Activar en Windows (CMD)
venv\Scripts\activate

# Activar en Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activar en Linux / macOS
source venv/bin/activate
```

### Instalar librerías
Con el entorno `(venv)` activo, instala las dependencias del proyecto:

```bash
pip install -r requirements.txt
```

*(Librerías principales: `streamlit`, `psycopg2-binary`, `pymongo`, `pandas`, `plotly`, `python-dotenv`).*

### Configurar variables de entorno (`.env`)
Por seguridad, el archivo `.env` no se incluye en el repositorio. Crea un archivo llamado `.env` en la **raíz del proyecto** con el siguiente contenido:

```env
PG_HOST=localhost
PG_PORT=5432
PG_DB=gym_ironpulse

MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=gym_ironpulse
```

---

## 3. Configuración de los Motores de Base de Datos

### A. PostgreSQL (`gym_ironpulse`)
1. Crea una base de datos vacía llamada `gym_ironpulse` en pgAdmin o `psql`.
2. Ejecuta el script ubicado en `scripts/` (`ironpulse_postgres.sql`), el cual realiza en orden:
   * **Esquema DDL:** Creación del tipo compuesto (`nombre_completo`), dominios, `ENUM`, 10 tablas con herencia simulada mediante llaves foráneas, 4 vistas (`cupo_disponible`, `perfil_socio`, `perfil_entrenadores`, `perfil_personal`) y triggers de validación.
   * **Datos de prueba:** Carga inicial de personas, planes, entrenadores, personal administrativo, socios, contactos de emergencia, clases, inscripciones, asistencias y pagos.
   * **Roles y privilegios (`GRANT`/`REVOKE`):** Creación de los perfiles `admin_gym`, `recepcionista` y `entrenador`.

### B. MongoDB (`gym_ironpulse`)
1. Habilita la autenticación en el archivo de configuración de MongoDB (`mongod.cfg`) y reinicia el servicio del sistema:

```yaml
security:
  authorization: enabled
```

2. Crea los 3 usuarios espejeados sobre la base `gym_ironpulse` usando las **mismas contraseñas** definidas en PostgreSQL para permitir el inicio de sesión unificado:
   * `admin_gym` → rol `dbOwner`
   * `recepcionista` → rol `read`
   * `entrenador` → rol `readWrite`

3. Ejecuta el script de creación de colecciones (`rutinas` y `evaluacion_fisica` con validación `$jsonSchema`) y carga de documentos desde `scripts/`, o importa los respaldos de `data/` en MongoDB Compass:

```bash
python scripts/cargar_mongo.py
```

---

## 4. Ejecución de la Aplicación

### Paso 1: Verificar conectividad y roles (recomendado)
Ejecuta el script de diagnóstico para confirmar que los tres perfiles autentican correctamente en ambos motores:

```bash
python src/test_conexiones.py
```

Salida esperada: 6 confirmaciones `[OK]` (PostgreSQL y MongoDB para `admin_gym`, `recepcionista` y `entrenador`).

### Paso 2: Iniciar la interfaz en Streamlit

```bash
streamlit run src/app.py
```

La aplicación se abrirá automáticamente en `http://localhost:8501`.


## 5. Evidencias de Ejecución y Pruebas

Durante la validación del sistema se ejecutaron **16 casos de prueba (`CP-01` a `CP-16`)** cubriendo:
* Conectividad políglota simultánea de los 3 perfiles (`test_conexiones.py`).
* Bloqueos RBAC a nivel de motor (`permission denied` para `entrenador` sobre `pago` y modo solo lectura para `recepcionista` en MongoDB).
* Transacciones ACID en Python (`COMMIT` en cobro/renovación y `ROLLBACK` ante duplicidad de inscripciones o folios).
* Validación `$jsonSchema` en MongoDB, consultas SQL con funciones de ventana (`SUM() OVER`) y pipelines de agregación polimórficos (`$unwind` + `$ifNull`).

El informe técnico completo, los diagramas y las capturas comentadas de las pruebas se encuentran en el documento doctoFinalBDA_AVM.PDF
.
