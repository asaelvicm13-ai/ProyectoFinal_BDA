import streamlit as st
import pandas as pd
import uuid
from datetime import date, timedelta
from db_postgres import conectar_postgres

def mostrar_vista_socios_pagos(user, password):
    st.title("Socios y pago")
    tab_lista, tab_alta, tab_pago =st.tabs(["Consultar socios", "Nuevo socio", "Cobrar/Renovar Membresia"])

    with tab_lista:
        st.subheader("Directorio de socios")
        filter_status = st.selectbox(
            "Filtrar por estatus de membresia",
            ["Todos", "Activo", "Vencido", "Suspendido"]
        )
        try:
            conn = conectar_postgres(user, password)
            query = """
                select 
                    s.id_socio as "ID",
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    p.telefono AS "Telefono",
                    pm.nombre_plan as "Plan Actual",
                    s.estatus_membresia as "Estatus",
                    s.fecha_vencimiento_plan as "Vencimiento"
                    from socio s
                    join persona p on p.id_persona = s.id_socio
                    left join plan_membresia pm on pm.id_plan = s.fk_plan
            """
            if filter_status != "Todos":
                query += "where s.estatus_membresia = %s"
                df_socios = pd.read_sql_query(query + "order by s.id_socio;", conn, params=(filter_status,))
            else:
                df_socios = pd.read_sql_query(query + "order by s.id_socio;", conn)

            st.dataframe(df_socios, use_container_width=True, hide_index=True)

            conn.close()

        except Exception as e:
            st.error(f"Error al consultar socios xd: {e}")
    with tab_alta:
        st.subheader("Alta de nuevo Socio")
        st.caption("Inserta en 'Persona', 'Socio' y 'Contacto_emergencia' dentro de una sola transaccion")
        with st.form("form_alta_socio", clear_on_submit = True):
            col1,col2,col3 = st.columns(3)
            with col1:
                nombre = st.text_input("Nombre *")
            with col2:
                ap_paterno = st.text_input("Apellido Paterno *")
            with col3:
                ap_materno = st.text_input("Apellido Materno ")

            col4, col5, col6 = st.columns(3)
            with col4:
                correo = st.text_input("Correo Electronico *")
            with col5:
                tel = st.text_input("Telefono (10 + digitos)* ")
            with col6:
                fecha_nac = st.date_input(
                    "Fecha de Nacimiento *",
                    value=date(2000, 1, 1),
                    min_value= date(1940,1,1),
                    max_value = date.today() - timedelta(days=1)
                )
            st.markdown("**Contacto de emergencia Opcional**")
            col7, col8, col9 = st.columns(3)
            with col7:
                nombre_contacto = st.text_input("Nombre")
            with col8:
                ap_materno_contacto = st.text_input("Apellido Paterno")
            with col9:
                tel_contacto = st.text_input("Telefono Contacto")
            btn_save = st.form_submit_button("Cargar")

        if btn_save:
            if not nombre.strip() or not ap_paterno.strip() or not correo.strip() or not tel.strip():
                st.warning("Completa todos los campos obligatorios marcados con *")
            else:
                conn = None
                try:
                    conn = conectar_postgres(user, password)
                    cur = conn.cursor()

                    cur.execute(
                        """
                        insert into persona(nombre_com, correo_electronico, telefono, fecha_nacimiento) values
                        (row(%s,%s,%s)::nombre_completo, %s,%s,%s)
                        returning id_persona
                        """,(nombre.strip(), ap_paterno.strip(), ap_materno.strip(), correo.strip(), tel.strip(), fecha_nac)
                    )
                    new_id = cur.fetchone()[0]
                    cur.execute(
                        """
                        insert into socio(id_socio, estatus_membresia) values
                        (%s, 'Vencido')
                        """, (new_id,)
                    )
                    if nombre_contacto.strip() and ap_materno_contacto.strip() and tel_contacto.strip():
                        cur.execute(
                            """
                            insert into contacto_emergencia(nombre_com, telefono, fk_socio) values
                            (row(%s,%s,%s)::nombre_completo, %s,%s)
                            """, (nombre_contacto.strip(), ap_materno_contacto.strip(), "", tel_contacto.strip(), new_id)
                        )
                    conn.commit()
                    st.success("Socio registrado con exito")
                except Exception as e:
                    if conn:
                        conn.rollback()
                    st.error(f"No se pudo registrar el nuevo socio: {e}")
                finally:
                    if conn:
                        conn.close()
    with tab_pago:
        st.subheader("Cobro y Renovacion de Membresia")
        # extraer el socios, los planes de membresia y el personal administrativo
        try:
            conn = conectar_postgres(user, password)
            cur = conn.cursor()
            cur.execute(
                """
                select
                    s.id_socio,
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    s.estatus_membresia as "Estado de la Membresia",
                    s.fecha_vencimiento_plan
                    from socio s
                    join persona p on p.id_persona = s.id_socio
                    order by s.id_socio;
                """
            )
            lista_socios = cur.fetchall();
            cur.execute("""
                select id_plan, nombre_plan, duracion, precio from plan_membresia order by id_plan;
            """)
            lista_plan_membresias = cur.fetchall()
            cur.execute("""
                select
                    pa.id_personal as "ID",
                    CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                    pa.puesto
                    from personal_administrativo pa
                    join persona p on p.id_persona = pa.id_personal
                    where pa.estatus_laboral = 'Activo'
                    order by pa.id_personal;
            """)
            lista_personal = cur.fetchall()
            cur.close
            conn.close()
        except Exception as e:
            st.error(f"Error al cargar el catalogo para cobro {e}")
            return
        if not lista_socios or not lista_plan_membresias or not lista_personal:
            st.warning("No hay socios, ni planes de membresia y personal que esten activos, porfavor llame a TI :D")
            return
        with st.form("form_cobro"):
            socio_selec = st.selectbox(
                "Socio que realiza el pago",
                lista_socios,
                format_func =lambda s:f"ID {s[0]} - {s[1]} ({s[2]}, vence: {s[3] or 'N/A'})"
            )
            plan_selec = st.selectbox(
                "Planes de membresia",
                lista_plan_membresias,
                format_func=lambda p:f"{p[1]} - {p[2]} Dias (${p[3]})"
            )
            personal_selec = st.selectbox(
                "Personal que cobra",
                lista_personal,
                format_func=lambda pa: f"ID{pa[0]} - {pa[1]} ({pa[2]})"
            )
            fecha_actual = date.today().strftime("%Y%m%d")
            codigo_random = str(uuid.uuid4())[:4].upper()
            col_m,col_f = st.columns(2)
            with col_m:
                metodo_pago = st.selectbox(
                    "Metodo de Pago",
                    ["Tarjeta","Efectivo","Transferencia"]
                )
            btn_cobrar = st.form_submit_button("Registrar Pago")

            if(btn_cobrar):
                folio = f"FOL-{fecha_actual}-{codigo_random}"
                if not folio.strip():
                    st.warning("No se pudo generar un folio")
                else: 
                    id_socio, _, estatus_actual, venc_actual = socio_selec
                    id_plan, nombre_plan, duracion_dias, precio_plan = plan_selec
                    id_personal = personal_selec[0]
                    hoy = date.today()
                    if estatus_actual == "Activo" and venc_actual and venc_actual >= hoy:
                        fecha_inicio = venc_actual
                    else:
                        fecha_inicio = hoy
                    fecha_fin=fecha_inicio + timedelta(days=duracion_dias)
                    con = None
                    try:
                        conn =conectar_postgres(user, password)
                        cur = conn.cursor()
                        cur.execute("""
                            insert into pago (folio, monto,metodo_pago, fecha_inicio_periodo, fecha_fin_periodo, fk_plan, fk_socio, fk_personal_adm) values
                            (%s,%s,%s,%s,%s,%s,%s,%s)
                        """,(folio.strip(), precio_plan, metodo_pago, fecha_inicio, fecha_fin, id_plan, id_socio,id_personal)
                        )

                        cur.execute("""
                            update socio set fk_plan = %s, fecha_vencimiento_plan = %s, estatus_membresia = %s
                            where id_socio = %s;
                        """,(id_plan, fecha_fin,"Activo",id_socio)
                        )

                        conn.commit()
                        st.success(f"Pago realizado **{folio}** registrado.")
                    except Exception as e:
                        if conn:
                            conn.rollback()
                        st.error(f"Error en la transaccion (Se realizo un rollback): {e}")
                    finally:
                        if conn:
                            conn.close()
            st.divider()
            st.markdown("**Ultimos pagos registrados**")
            try:
                conn = conectar_postgres(user, password)
                query = """
                    select
                       pg.folio as "Folio",
                        CONCAT_WS(' ',(p.nombre_com).nombre,(p.nombre_com).ap_paterno) as "Nombre",
                        pm.nombre_plan as "Plan",
                        pg.monto,
                        pg.metodo_pago as "Metodo de Pago",
                        pg.fecha_inicio_periodo as "Inicio Plan",
                        pg.fecha_fin_periodo as "Fin Plan"
                        from pago pg
                        join plan_membresia pm on pm.id_plan = pg.fk_plan
                        join persona p on pg.fk_socio = p.id_persona
                        order by pg.fecha_hora desc
                        limit 15;
                """
                df_pagos = pd.read_sql_query(query, conn)
                st.dataframe(df_pagos, use_container_width=True, hide_index=True)
                conn.close()
            except Exception as e:
                st.error(f"No se pudo cargar el historial de pagos: {e}")




                
