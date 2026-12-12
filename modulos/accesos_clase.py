import streamlit as st
import pandas as pd
from datetime import date
from db_postgres import conectar_postgres

def mostrar_modulo_accesos(user, password):
    st.title("Asistencias y Clases Grupales")

    if user == "entrenador":
        _mostrar_vista_entrenador(user, password)
        return
    
    tab_checkin, tab_clases = st.tabs(["Control de Acceso", "Clases Grupales e Inscripciones"])

    with tab_checkin:
        st.subheader("Validacion en Entrada en tiempo rial")

        try:
            conn = conectar_postgres(user, password)
            cur = conn.cursor()
            #Obtener la lista de socios
            cur.execute("""
                select
                    s.id_socio,
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    s.estatus_membresia as "Membresia",
                    s.fecha_vencimiento_plan
                    from socio s
                    join persona p on p.id_persona = s.id_socio
                    order by s.id_socio;
            """)
            lista_socios = cur.fetchall()

            #Obtener el personal administrativo que esten activo
            cur.execute("""
                select
                    pa.id_personal,
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    pa.puesto
                    from personal_administrativo pa
                    join persona p on p.id_persona = pa.id_personal
                    where pa.estatus_laboral = 'Activo'
                    order by pa.id_personal;
            """)
            lista_personal = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            st.error("Error al cargar el catalogo para check-in")
            return

        if not lista_socios or not lista_personal:
            st.warning("No hay socios o personal administrativo registrados")

        with st.form("form_checkin"):
            socio_selec = st.selectbox(
                "Socio que intenta registrar",
                lista_socios,
                format_func=lambda s:f"ID{s[0]} - {s[1]}, (Estatus {s[2]}) Vencimiento: {s[3]}"
            )
            personal_selec = st.selectbox(
                "Personal que valida el acceso",
                lista_personal,
                format_func=lambda pa: f"ID{pa[0]} - {pa[1]} ({pa[2]})"
            )
            observaciones = st.text_input("Observacion (Opcional)", placeholder="Ej. Pase de cortesía, olvidó credencial...")
            btn_validar_acceso = st.form_submit_button("Validar Entrada")
        if btn_validar_acceso:
            id_socio, nombre_socio, estatus, venc_actual = socio_selec
            id_personal = personal_selec[0]
            hoy = date.today()
            #Validar si la persona puede pasar segun su estatus actual y fecha de vencimiento de su membresia
            if estatus == "Activo" and venc_actual is not None and venc_actual >= hoy:
                resultado = "Permitido"
                nota = f"Acceso permitido. Vegencia hasta {venc_actual}"
            else:
                resultado = "Denegado"
                if estatus == "Activo" and (venc_actual is not None or venc_actual < hoy):
                    nota = f"Membresia  vencida: {venc_actual} --- Estatus: {estatus}"
                else:
                    nota = f"Membresia con estatus: {estatus}"
            if observaciones.strip():
                 nota_final_observacion = observaciones.strip()
            else:
                nota_final_observacion = nota.strip()
            conn = None
            try:
                conn = conectar_postgres(user, password)
                cur = conn.cursor()
                cur.execute("""
                    insert into asistencia(resultado_validacion, observaion, fk_socio, fk_personal_adm) values
                    (%s,%s,%s,%s)
                """, (resultado,nota_final_observacion, id_socio, id_personal))
                conn.commit()
                if resultado == "Permitido":
                    st.success(f"Acceso Permitido para {nombre_socio}")
                else:
                    st.error(f"Acceso denegado para {nombre_socio}")
                
            except Exception as e:
                if conn:
                    conn.rollback()
                st.error(f"Error al registrar la asistencia (Rollback aplicado): {e}")
            finally:
                if conn:
                    conn.close()
        st.divider()
        st.markdown("Ultimos 15 registros de asistencias")
        try:
            conn=conectar_postgres(user, password)
            query = ("""
                select
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    a.resultado_validacion as "Resultado",
                    a.observaion as "Observaciones",
                    a.fecha_hora as "Fecha y Hora de Acceso"
                    from asistencia a
                    join persona p on p.id_persona = a.fk_socio
                    order by a.fecha_hora desc
                    limit 15;
            """)
            df_asistencia = pd.read_sql_query(query, conn)
            st.dataframe(df_asistencia,use_container_width=True, hide_index=True)
            conn.close()
        except Exception as e:
            st.error(f"No se pudo cargar el historial de asistencias: {e}")
    with tab_clases:
        st.subheader("Catalogo de clases Grupales")

        try:
            conn=conectar_postgres(user, password)
            #obtener el catalogo de las clases grupales, jusnto al entrenador que la imparte
            query = """
                select
                c.id_clase as "ID",
                c.nombre_clase "Clase",
                c.disciplina,
                c.hora_inicio,
                c.dia_semana,
                c.duracion_min,
                c.cupo_max,
                CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre"
                from clase_grupal c
                join persona p on p.id_persona = c.fk_entrenador
                order by c.id_clase
            """
            df_clases = pd.read_sql_query(query, conn)
            st.dataframe(df_clases,use_container_width=True, hide_index=True)
            lista_clases = df_clases.values.tolist()
            conn.close()
        except Exception as e:
            st.error(f"Error al consultar clases grupales: {e}")
            return
        if not lista_clases:
            st.info("No hay clases grupales registradas")
            return
        st.divider()
        st.subheader("Incribir a un socio")
        with st.form("form_inscripcion_clase"):
            clase_selec = st.selectbox(
                "Selecciona una clase",
                lista_clases,
                format_func = lambda c:f"ID {c[0]} - {c[1]} Horario: {c[3]} Dia: {c[4]} | (Cupo Max {c[6]})"
            )
            socio_ins = st.selectbox(
                "Socio a Inscribir",
                lista_socios,
                format_func = lambda s:f"ID {s[0]}-{s[1]} | Estatus Membresia: {s[2]}"
            )
            fecha_sesion = st.date_input(
                "Fecha de la sesion",
                value=date.today(),
                min_value=date.today()
            )
            btn_inscribir = st.form_submit_button("Confirmar Inscripcion")
        if btn_inscribir:
            id_clase, nombre_clase, _,_,_,_, cupo_max,_ = clase_selec
            id_socio, nombre_socio,_,_, = socio_ins
            try:
                conn=conectar_postgres(user, password)
                cur = conn.cursor()
                #contar cuantos confirmados hay para cada clase y fecha
                cur.execute(
                    """
                    select count(*)
                        from inscripcion_clase
                        where fk_clase = %s and fecha_sesion = %s and estatus_inscripcion = 'Confirmada'
                    """, (id_clase,fecha_sesion)
                )
                inscritos_actuales = cur.fetchone()[0]
                if inscritos_actuales >= cupo_max:
                    st.error(
                        f"Cupo lleno para **{nombre_clase}** el **{fecha_sesion}** "
                        f"({inscritos_actuales}/{cupo_max} lugares ocupados)."
                    )
                else:
                    cur.execute("""
                        insert into inscripcion_clase(fk_clase, fk_socio, fecha_sesion, estatus_inscripcion) values
                        (%s,%s,%s,'Confirmada')
                    """, (id_clase,id_socio,fecha_sesion)
                    )
                    conn.commit()
                    st.success( 
                        f"{nombre_socio} inscrito en {nombre_clase} para el {fecha_sesion} "
                        f"({inscritos_actuales + 1}/{cupo_max} lugares ocupados).")
            except Exception as e:
                if conn: 
                    conn.rollback()
                st.error(f"No se pudo completar la inscripción (Rollback): {e}")
            finally:
                if conn:
                    conn.close()
        st.divider()
        st.markdown("Disponibilidad de Cupos por Sesion")
        try:
            conn = conectar_postgres(user, password)
            query = """
                select * from cupo_disponible;
            """
            df_cupo_disponible = pd.read_sql_query(query, conn)
            st.dataframe(df_cupo_disponible,use_container_width=True, hide_index=True)
            conn.close()
        except Exception as e:
            st.error(f"Error al consultar las cupos disponibles: {e}")

def _mostrar_vista_entrenador(user, password):
    try:
        conn = conectar_postgres(user, password)

        st.subheader("catalogo de clases grupales")
        query = """select * from  clase_grupal order by id_clase;"""
        df_clases = pd.read_sql_query(query,conn);
        st.dataframe(df_clases, use_container_width=True, hide_index=True)

        st.subheader("Cupos Disponibles")
        query = """select * from  cupo_disponible;"""
        df_cupos = pd.read_sql_query(query,conn);
        st.dataframe(df_cupos, use_container_width=True, hide_index=True)

        st.subheader("Inscripciones recientes")
        query = """select * from inscripcion_clase order by fecha_registro desc;"""
        df_inscripcion = pd.read_sql_query(query,conn);
        st.dataframe(df_inscripcion, use_container_width=True, hide_index=True)
        conn.close()
    except Exception as e:
        st.error(f"Error al consultar las clases: {e}")