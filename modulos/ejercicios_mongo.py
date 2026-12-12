import streamlit as st
import pandas as pd
from datetime import datetime
from bson import ObjectId
from db_postgres import conectar_postgres
from db_mongo import conectar_mongo

def _cargar_personas(user, password):
    #Traer socios y entrenadores de PostgreSql para los selectbox
    conn = conectar_postgres(user, password)
    df_socios = pd.read_sql_query("select * from perfil_socio order by id_socio;", conn)
    df_entrenadores = pd.read_sql_query("select * from perfil_entrenadores order by id_entrenador;", conn)

    # armar un diccionario
    socios = dict(zip(df_socios['texto_opcion'], df_socios['id_socio'].astype(int)))
    entrenadores = dict(zip(df_entrenadores['texto_opcion'], df_entrenadores['id_entrenador'].astype(int)))
    return socios, entrenadores
def mostrar_modulo_deportivo(user,password):
    st.title("Rutinas y Evaluaciones Fisicas")
    puede_editar = (user != "recepcionista")
    if not puede_editar:
        st.info("Solo puede leer. El rol recepsionista solo puede realizar consultas")

    try:
        socios_p, entrenadores_p = _cargar_personas(user, password)
    except Exception as e:
        st.error(f"Error al cargar socios/entrenadores desde postgreSQL; {e}")
        return

    if not socios_p or not entrenadores_p:
        st.warnign("No se encontraron socio y entrenadores")
        return
    
    tab_rutinas, tab_evaluacion = st.tabs(["Rutinas Personalizadas","Evaluaciones Fisicas"])
    with tab_rutinas:
        st.subheader("Consultar rutinas")
        col1, col2 =st.columns(2)
        with col1:
            filtro_socio = st.selectbox("Filtrar por socio", ["Todos"] + list(socios_p.keys()))
        with col2:
            filtro_obj = st.selectbox(
                "Filtrar por objetivo",
                ["Todos", "Hipertrofia", "Pérdida de grasa", "Resistencia", "Rehabilitación"]
            )
        consulta = {}
        if filtro_socio != "Todos":
            consulta["id_socio"] = socios_p[filtro_socio]
        if filtro_obj != "Todos":
            consulta["objetivo_principal"] = filtro_obj
        rutinas=[]
        try:
            client_mg, db_mg = conectar_mongo(user, password)
            rutinas = list(db_mg["rutinas"].find(consulta).sort("fecha_inicio",-1))
            client_mg.close()
        except Exception as e:
            st.error(f"Error al realizar la consulta en Mongobd: {e}")
        if rutinas:
            resumen = []
            for r in rutinas:
                resumen.append({
                    "ID Socio": r.get("id_socio"),
                    "ID Entrenador": r.get("id_entrenador"),
                    "Rutina": r.get("nombre_rutina"),
                    "Objetivo": r.get("objetivo_principal"),
                    "Estatus": r.get("estatus")
                })
            st.dataframe(pd.DataFrame(resumen), use_container_width=True, hide_index=True)
            for r in rutinas:
                title = f"{r.get('nombre_rutina')} | Socio ID {r.get('id_socio')} ({r.get('estatus')})"
                with st.expander(title):
                    st.write(f"**Objetivo:** {r.get('objetivo_principal')} | **Notas:** {r.get('notas_generales', '-')}")
                    for dia in r.get("dias_entrenamiento",[]):
                        st.markdown(f"**{dia.get('dia')} — {dia.get('enfoque', '')}**")
                        st.dataframe(pd.DataFrame(dia.get("ejercicios",[])))
        else:
            st.info("No hay rutinas con esos filtros")

        if puede_editar:
            st.divider()
            st.subheader("Nueva rutina")
            tipo_eje = st.selectbox("Tipo del primer ejercicio", ["fuerza", "cardio", "rehabilitacion"])
            with st.form("form_rutina_nueva"):
                c1,c2 = st.columns(2)
                with c1:
                    socio_txt = st.selectbox("Socio", list(socios_p.keys()))
                    nombre_rutina = st.text_input("Nombre de la rutina*" , placeholder="Ej. Full Body Principiante")
                with c2:
                    entre_txt = st.selectbox("Entrenador", list(entrenadores_p.keys()))
                    objetivo = st.selectbox("Objetivo", ["Hipertrofia", "Pérdida de grasa", "Resistencia", "Rehabilitación"])
                notas = st.text_input("Notas generales", placeholder="Ej. Cuidar tecnicas")
                st.markdown("Primer dia y ejercicios")
                d1,d2 = st.columns(2)
                with d1:
                    dia_nombre = st.selectbox("Dia", ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"])
                with d2:
                    enfoque = st.text_input("Enfoque del dia", placeholder="Ej. Tren superior")
                if tipo_eje == "fuerza":
                    ej_nombre = st.text_input("Ejercicio *", placeholder="Ej. Press de banca")
                    ej_grupo = st.text_input("Grupo muscular", placeholder="Ej. Pecho")
                    e1, e2, e3 = st.columns(3)
                    series = e1.number_input("Series", min_value=1, value=4)
                    reps = e2.number_input("Repeticiones", min_value=1, value=10)
                    peso = e3.number_input("Peso (kg)", min_value=0.0, value=20.0)
                elif tipo_eje == "cardio":
                    ej_nombre = st.text_input("Actividad", placeholder="Estiramiento de biceps")
                    e1, e2 = st.columns(2)
                    duracion = e1.number_input("Duracion (min)", min_value=1, value=45)
                    distancia = e2.number_input("Distancia (km)", min_value=0.0, value=3.0)
                else:
                    ej_nombre = st.text_input("Movimiento *", placeholder="Ej. Estiramiento de rodilla")
                    e1, e2 = st.columns(2)
                    sosten = e1.text_input("Tiempo / reps", value="3x30s")
                    dolor = e2.text_input("Advertencia de dolor", value="Detener si hay molestia")
                btn_guardar_rutina = st.form_submit_button("Guardar Rutina")
            if btn_guardar_rutina:
                if not nombre_rutina.strip() or not ej_nombre.strip():
                    st.warning("Llena el nombre de la rutina o del ejercicio")
                else:
                    #armar el diccionario de los ejercicio segun su tipo
                    if tipo_eje == "fuerza":
                        ejercicio = {
                            "tipo":"fuerza",
                            "nombre_ejercicio":ej_nombre.strip(),
                            "grupo_muscular":ej_grupo.strip(),
                            "series":int(series),
                            "repeticiones":int(reps),
                            "peso_sugerido_kg":float(peso)
                        }
                    elif tipo_eje == "cardio":
                        ejercicio={
                            "tipo":tipo_eje.strip(),
                            "nombre_actividad":ej_nombre.strip(),
                            "duracion_minutos":int(duracion),
                            "distancia_objetivo_km":float(distancia)
                        }
                    else:
                        ejercicio = {
                            "tipo": "rehabilitacion",
                            "nombre_movimiento": ej_nombre.strip(),
                            "tiempo_sosten_o_reps": sosten.strip(),
                            "advertencias_dolor": dolor.strip()
                        }
                    rutina_doc = {
                        "id_socio": socios_p[socio_txt],
                        "id_entrenador": entrenadores_p[entre_txt],
                        "nombre_rutina": nombre_rutina.strip(),
                        "objetivo_principal": objetivo,
                        "estatus": "Activa",
                        "fecha_inicio":datetime.today(),
                        "notas_generales":notas.strip(), 
                        "dias_entrenamiento":[{"dia": dia_nombre, "enfoque": enfoque.strip(), "ejercicios": [ejercicio]}]
                    }
                    try:
                        client_mg, db_mg = conectar_mongo(user, password)
                        db_mg["rutinas"].update_many(
                            {"id_socio": rutina_doc["id_socio"], "estatus": "Activa"},
                            {"$set":{"estatus":"Historica"}}
                        )
                        db_mg["rutinas"].insert_one(rutina_doc)
                        client_mg.close()
                        st.success("Rutina guardada")
                    except Exception as e:
                        st.error(f"Error al guardar la rutina: {e}")
    with tab_evaluacion:
        st.subheader("Historial de Evaluaciones Fisicas")
        col1,col2 = st.columns(2)
        with col1:
            filtro_socio_ev = st.selectbox("Filtrar socio", ["Todos"] + list(socios_p.keys()), key="ev_soc")
        with col2:
            filtro_tag = st.text_input("Filtrar por etiqueta", placeholder="Ej. lesion_rodilla")
        consulta_ev = {}
        if filtro_socio_ev != "Todos":
            consulta_ev["id_socio"] = socios_p[filtro_socio_ev]
        if filtro_tag.strip():
            consulta_ev["etiquetas"] = filtro_tag.strip()
        evaluaciones = [] 
        try:
            client_mg, db_mg = conectar_mongo(user, password)
            evaluaciones = list(db_mg["evaluacion_fisica"].find(consulta_ev).sort("fecha_evaluacion",-1))
            client_mg.close()
        except Exception as e:
            st.error(f"Error al consultar evaluaciones: {e}")      
        if evaluaciones:
            filas_ev = []
            for ev in evaluaciones:
                filas_ev.append({
                    "ID Socio": ev.get("id_socio"),
                    "Fecha": str(ev.get("fecha_evaluacion", ""))[:10],  # corta solo YYYY-MM-DD
                    "Peso (kg)": ev.get("peso_corporal_kg"),
                    "Estatura (cm)": ev.get("estatura_cm"),
                    "Etiquetas": ", ".join(ev.get("etiquetas", []))
                })
            st.dataframe(pd.DataFrame(filas_ev), use_container_width=True, hide_index=True)
            for ev in evaluaciones:
                encabezado = f"Socio ID {ev.get('id_socio')} — Peso: {ev.get('peso_corporal_kg')} kg ({str(ev.get('fecha_evaluacion', ''))[:10]})"
                with st.expander(encabezado):
                    st.write("Etiquetas")
                    st.markdown(f"{', '.join(ev.get('etiquetas', []))}")
        else:
            st.info("Sin evaluaciones")
        
        if puede_editar:
            st.divider()
            st.subheader("Registrar Evaluacion Fisica")

            with st.form("form_eval"):
                c1,c2 = st.columns(2)
                socio_ev = c1.selectbox("Socio*", list(socios_p.keys()),key="new_ev_soc")
                ent_ev = c1.selectbox("Entrenador*", list(entrenadores_p.keys()),key="new_ev_ent")

                m1,m2 = st.columns(2)
                peso_kg = m1.number_input("Peso corporal (kg) *", min_value=20.0, value=70.0)
                estatura_cm = m2.number_input("Estatura (cm) *", min_value=100.0, value=170.0)
                st.markdown("**Métricas adicionales:**")
                o1, o2, o3 = st.columns(3)
                grasa = o1.number_input("% Grasa (0 = omitir)", min_value=0.0, value=0.0)
                musculo = o2.number_input("Masa muscular kg (0 = omitir)", min_value=0.0, value=0.0)
                lesion = o3.text_input("Observaciones / lesiones", placeholder="Ej. Molestia en hombro")
                tags_txt = st.text_input("Etiquetas separadas por una coma", placeholder="Ej. etapa_volumen, principiante")
                btn_guardar_ev = st.form_submit_button("Guardar Evaluación")
            if btn_guardar_ev:
                extras={}
                if grasa > 0:
                    extras["porcentaje_grasa"]=float(grasa)
                if musculo > 0:
                    extras["masa_muscular_kg"] = float(musculo)
                if lesion.strip():
                    extras["observaciones_lesiones"] = lesion.strip()                   
                lista_tags = list(filter(None,(t.strip() for t in tags_txt.split(","))))
                ev_doc = {
                    "id_socio": socios_p["socio_ev"],
                    "id_entrenador": entrenadores_p[ent_ev],
                    "fecha_evaluacion": datetime.today(),
                    "peso_corporal_kg": float(peso_kg),
                    "estatura_cm": float(estatura_cm),
                    "metricas_adicionales": extras,
                    "etiquetas": lista_tags
                } 
                try:
                    client_mg, db_mg = conectar_mongo(user, password)
                    db_mg["evaluacion_fisica"].insert_one(ev_doc)
                    client_mg.close()
                    st.success("Evaluacion fisica registrada")
                except Exception as e:
                    st.error(f"Error al guardar la evaluacion: {e}")
            if evaluaciones:
                st.divider()
                st.subheader("Eliminar Evaluacion")
                opciones_ev = {
                    f"Socio {ev.get('id_socio')} — {ev.get('peso_corporal_kg')} kg |  ({str(ev.get('fecha_evaluacion', ''))[:10]})": str(ev["_id"])
                    for ev in evaluaciones
                }
                ev_selec = st.selectbox("Selecciona evaluacion a borrar", list(opciones_ev.keys()))
                if st.button("Eliminar evaluacion"):
                    client_mg, db_mg = conectar_mongo(user, password)
                    db_mg["evaluacion_fisica"].delete_one({"_id": ObjectId(opciones_ev[ev_selec])})
                    client_mg.close()
                    st.success("Evaluacion Eliminada!")