
# 🏋️ IronPulse — Sistema de Gestión Integral de Gimnasio (BDA)

Aplicación web local en **Python (Streamlit)** basada en una **arquitectura de persistencia políglota** que integra **PostgreSQL** (módulo administrativo, financiero, asistencias y clases grupales) y **MongoDB** (módulo deportivo polimórfico de rutinas y evaluaciones físicas), con control de acceso basado en roles (RBAC) espejeado en ambos motores.


## 1. Instrucciones de Clonación
Clona el repositorio en tu equipo local y accede a la carpeta del proyecto:

git clone [https://github.com/asaelvicm13-ai/ProyectoFinal_BDA.git)

## 2. Dependencias y Configuración del Entorno

### Requisitos previos

* **Python 3.10+**
* **PostgreSQL 15+** (servicio local activo en el puerto `5432`)
* **MongoDB 7+** y **MongoDB Shell (`mongosh`)** (servicio local activo en el puerto `27017`)

 Crear y activar el entorno virtual (`venv`)

# Crear entorno virtual
python -m venv venv

# Activar en Windows (CMD)
venv\Scripts\activate

# Activar en Linux / macOS
source venv/bin/activate


### Instalar librerías
Con el entorno `(venv)` activo, instala las dependencias:

pip install -r requirements.txt


*(Librerías principales: `streamlit`, `psycopg2-binary`, `pymongo`, `pandas`, `plotly`, `python-dotenv`).*

### Configurar variables de entorno (`.env`)

Por seguridad, el archivo `.env` no se incluye en el repositorio. Crea un archivo llamado `.env` en la **raíz del proyecto** con el siguiente contenido:

PG_HOST=localhost
PG_PORT=5432
PG_DB=gym_ironpulse

MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=gym_ironpulse

## 3. Configuración de los Motores de Base de Datos

### A. PostgreSQL (`gym_ironpulse`)

1. Crea una base de datos vacía llamada `gym_ironpulse` en pgAdmin o `psql`.
2. Ejecuta los scripts ubicados en la carpeta `scripts/` en el siguiente orden:
* **Esquema DDL:** Creación de tipo compuesto (`nombre_completo_t`), dominios, `ENUM`, 10 tablas con herencia simulada mediante llaves foráneas, 4 vistas y triggers.
* **Roles y privilegios (`GRANT`/`REVOKE`):** Creación de los perfiles `admin_gym`, `recepcionista` y `entrenador`.
* **Datos de prueba:** Carga inicial de planes, personal, socios, clases, pagos y asistencias.

### B. MongoDB (`gym_ironpulse`)

1. Habilita la autenticación en el archivo de configuración de MongoDB (`mongod.cfg`) y reinicia el servicio del sistema:
```yaml
security:
  authorization: enabled

2. Crea los 3 usuarios espejeados sobre la base `gym_ironpulse` (usando las **mismas contraseñas** definidas en PostgreSQL para permitir el inicio de sesión unificado):
* `admin_gym` → rol `dbOwner`
* `recepcionista` → rol `read`
* `entrenador` → rol `readWrite`

3. Ejecuta el script de creación de colecciones y carga de documentos desde `scripts/` o importa los respaldos de `data/` en MongoDB Compass:
```bash
python scripts/cargar_mongo.py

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

### Perfiles de acceso disponibles

| Usuario | Alcance en PostgreSQL | Alcance en MongoDB | Módulos en Streamlit |
| --- | --- | --- | --- |
| `admin_gym` | Control total (`ALL PRIVILEGES`) | `dbOwner` | Todos (incluye Dashboard y Reportes) |
| `recepcionista` | Alta/edición operativa, cobros sin `DELETE` | Solo lectura (`read`) | Inicio, Socios y Pagos, Asistencias y Clases, Rutinas (solo lectura) |
| `entrenador` | Solo `SELECT` en vistas y clases (sin acceso a `pago`) | `readWrite` | Inicio, Asistencias y Clases (consulta), Rutinas y Evaluaciones |

