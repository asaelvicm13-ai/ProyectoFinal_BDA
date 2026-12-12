import streamlit as st
import base64
from db_postgres import conectar_postgres
from db_mongo import conectar_mongo
from modulos.socios_pagos import mostrar_vista_socios_pagos
from modulos.accesos_clase import mostrar_modulo_accesos
from modulos.ejercicios_mongo import mostrar_modulo_deportivo
from modulos.dashboard import mostrar_modulo_dasboard

st.set_page_config(
    page_title="IronPulse Gym",
    page_icon="🦾",
    layout="wide"
)

ROLES = ["admin_gym", "recepcionista", "entrenador"]

def obtener_menu(user):
    if user == "admin_gym":
        return ["Inicio","Socios y Pagos","Asistencias y Clases","Rutinas y Evaluaciones", "Dashboard y Reportes"]
    elif user == "recepcionista":
        return ["Inicio","Asistencias y Clases","Socios y Pagos", "Rutinas y Evaluaciones"]
    elif user == "entrenador":
        return ["Inicio", "Asistencias y Clases", "Rutinas y Evaluaciones"]
    else:
        return ["Inicio"]
    
def guardar_sesion_url(user, password):
    credentials = f"{user}:{password}"
    token = base64.b64encode(credentials.encode()).decode()
    st.query_params["session_token"] = token

def recuperar_sesion_url():
    if "session_token" in st.query_params:
        try:
            token = st.query_params["session_token"]
            credential = base64.b64decode(token.encode()).decode()
            user, password = credential.split(":", 1)
            return user, password
        except Exception:
            return None, None
    return None, None

if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False
    st.session_state["user"] = ""
    st.session_state["password"] = ""

if not st.session_state["autenticado"]:
    user_url, pass_url = recuperar_sesion_url()
    if user_url and pass_url:
        try:
            conn_pg = conectar_postgres(user_url, pass_url)
            conn_pg.close()
            client_mg, _ = conectar_mongo(user_url, pass_url)
            client_mg.close()

            st.session_state["autenticado"] = True
            st.session_state["user"] = user_url
            st.session_state["password"] = pass_url
        except Exception:
            st.query_params.clear()
            
def mostrar_login():
    st.title("Ironnnnnnnnnnn Pulse")
    st.title("Inicio de sesion")
    with st.form("form_login"):
        user = st.text_input (
            "Usuario",
            placeholder="Ejm user_1",
            help="Escribe exactamente el nombre de usuario al creado"
        )
        password = st.text_input(
            "Password",
            type="password"
        )
        btn_login = st.form_submit_button("Iniciar sesion")

    if btn_login:
        if not user.strip():
            st.warning("Por favor ingresa un nombre de usuario")
        elif user not in ROLES:
            st.error("No existe el usuario ingresado. Intente nuevamente")
        else:
            try:
                conn_pg = conectar_postgres(user,password)
                conn_pg.close()

                client_mg, _ = conectar_mongo(user, password)
                client_mg.close()

                st.session_state["autenticado"] = True
                st.session_state["user"] = user
                st.session_state["password"] = password

                guardar_sesion_url(user, password)

                st.rerun()

            except Exception:
                st.error("Credenciales incorrectas o error de conexion :D")

def mostrar_aplicacion():
    user = st.session_state["user"]

    if user not in ROLES:
        st.session_state["autenticado"] = False
        st.session_state["user"] = ""
        st.session_state["password"] = ""
        st.query_params.clear()
        st.rerun()
        return

    #Barra lateral
    st.sidebar.title("Iron Pulse")
    st.sidebar.success(f"Usuario: {user}")

    options = obtener_menu(user)
    section = st.sidebar.radio("Menu de navegacion", options)
    st.sidebar.divider()
    if st.sidebar.button("cerrar sesion"):
        st.session_state["autenticado"] = False
        st.session_state["user"] = ""
        st.session_state["password"] = ""
        st.query_params.clear()
        st.rerun()
    #Contenido principal
    if section == "Inicio":
        st.title(f"Bienvenido a Iron Pulse")
        st.write("Conexion establecida cin PostgreSQl y Mongo mondongo bd")
        col1, col2 = st.columns(2)
        with col1:
            st.info("PostgresSQL: Socios, planes y demas cosas que ya no quiero escribir")
        with col2:
            st.info("Mongo: Rutinas y personalizadas y evaluaciones fisicas y ya ")
    elif section == "Socios y Pagos":
        mostrar_vista_socios_pagos(st.session_state["user"], st.session_state["password"])
    elif section == "Asistencias y Clases": 
        mostrar_modulo_accesos(st.session_state["user"], st.session_state["password"])
    elif section == "Rutinas y Evaluaciones": 
        mostrar_modulo_deportivo(st.session_state["user"], st.session_state["password"])
    elif section == "Dashboard y Reportes": 
        mostrar_modulo_dasboard(st.session_state["user"], st.session_state["password"])

if st.session_state["autenticado"]:
    mostrar_aplicacion()
else:
    mostrar_login()

