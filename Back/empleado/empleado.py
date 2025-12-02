from fastapi import HTTPException
from typing import Optional
from backend.empleado.database import conectar
from psycopg2 import OperationalError
from backend.empleado.models import empleadoModel

def crear_empleado(codigo: str, nombre: str, apellido_p: Optional[str], apellido_m: Optional[str], rfc: Optional[str], curp: Optional[str],
                    telefono: Optional[str], celular: Optional[str], email: Optional[str], direccion: Optional[str], colonia: Optional[str], ciudad: Optional[str], 
                    estado: Optional[str], cp: Optional[str], sexo: Optional[str], estado_civil: Optional[str], grado_estudios: Optional[str], 
                    fecha_nacimiento: Optional[str], fecha_alta: Optional[str], foto_path: Optional[str]):
    conn = conectar()
    cursor = None
    try: 
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO mfg.empleado (codigo, nombre, apellido_p, apellido_m, rfc, curp, telefono, celular, email, direccion, colonia, ciudad, estado, cp, sexo, estado_civil, grado_estudios, fecha_nacimiento, fecha_alta, foto_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (codigo, nombre, apellido_p, apellido_m, rfc, curp, telefono, celular, email, direccion, colonia, ciudad, estado, cp, sexo, estado_civil, grado_estudios, fecha_nacimiento, fecha_alta, foto_path))
        conn.commit()
        print("Creando empleado...")
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def actualizar_empleado(codigo: str, nombre: str, apellido_p: Optional[str], apellido_m: Optional[str], rfc: Optional[str], curp: Optional[str],
                    telefono: Optional[str], celular: Optional[str], email: Optional[str], direccion: Optional[str], colonia: Optional[str], ciudad: Optional[str], 
                    estado: Optional[str], cp: Optional[str], sexo: Optional[str], estado_civil: Optional[str], grado_estudios: Optional[str], 
                    fecha_nacimiento: Optional[str], fecha_alta: Optional[str], foto_path: Optional[str],  id_empleado: int):
    conn = conectar()
    cursor = None
    try:
        cursor = conn.cursor()
        # Verificar si el registro existe y está activo
        cursor.execute("""
            SELECT activo FROM mfg.empleado WHERE id_empleado = %s
        """, (id_empleado,))
        resultado = cursor.fetchone()
        if resultado is None:
            raise HTTPException(status_code=404, detail="No se encontró un empleado con ese id.")
        elif resultado[0] is False:
            print("El empleado está inactivo. No se puede actualizar.")
            raise HTTPException(status_code=403, detail="El empleado está inactivo. No se puede actualizar.")         
        # Actualizar solo si está activa
        cursor.execute("""
            UPDATE mfg.empleado 
            SET codigo = %s, nombre = %s, apellido_p = %s, apellido_m = %s, rfc = %s, curp = %s, telefono = %s, celular = %s, email = %s, 
                       direccion = %s, colonia = %s, ciudad = %s, estado = %s, cp = %s, sexo = %s, estado_civil = %s, grado_estudios = %s, fecha_nacimiento = %s, 
                       fecha_alta = %s, foto_path = %s WHERE id_empleado = %s
        """, (codigo, nombre, apellido_p, apellido_m, rfc, curp, telefono, celular, email, direccion, colonia, ciudad, estado, cp,
              sexo, estado_civil, grado_estudios, fecha_nacimiento, fecha_alta, foto_path, id_empleado))
        conn.commit()
        return {"mensaje": "Empleado actualizado correctamente."}
    except OperationalError as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Error al actualizar el empleado: {str(e)}")
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def eliminar_empleado(id_empleado: int):
    conn = conectar()
    activo=False
    cursor = None
    try: 
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE mfg.empleado SET activo = %s WHERE id_empleado = %s
        """, (activo, id_empleado))
        conn.commit()
        print("Eliminando empleado...")
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def buscar_empleado_por_codigo(codigo: str):
    """
    Busca un empleado activo por su código.
    También busca su línea de manufactura activa actual.

    Args:
        codigo: Código único del empleado

    Returns:
        dict con los datos del empleado incluyendo id_linea_manufactura

    Raises:
        HTTPException 404 si no se encuentra el empleado
    """
    conn = conectar()
    cursor = None
    try:
        cursor = conn.cursor()

        # Buscar empleado con su línea de manufactura activa
        cursor.execute("""
            SELECT
                e.id_empleado, e.codigo, e.nombre, e.apellido_p, e.apellido_m,
                e.rfc, e.curp, e.telefono, e.celular, e.email, e.direccion,
                e.colonia, e.ciudad, e.estado, e.cp, e.sexo, e.estado_civil,
                e.grado_estudios, e.fecha_nacimiento, e.fecha_alta, e.foto_path,
                e.activo,
                el.id_linea_manufactura
            FROM mfg.empleado e
            LEFT JOIN mfg.empleado_linea el
                ON e.id_empleado = el.id_empleado
                AND el.activo = TRUE
                AND (el.fecha_fin IS NULL OR el.fecha_fin >= CURRENT_DATE)
            WHERE e.codigo = %s AND e.activo = TRUE
            LIMIT 1
        """, (codigo,))

        fila = cursor.fetchone()

        if fila is None:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontró un empleado activo con código '{codigo}'"
            )

        # Construir el objeto empleado como dict (no usar Model porque agregamos id_linea_manufactura)
        empleado_dict = {
            'id_empleado': fila[0],
            'codigo': fila[1],
            'nombre': fila[2],
            'apellido_p': fila[3],
            'apellido_m': fila[4],
            'rfc': fila[5],
            'curp': fila[6],
            'telefono': fila[7],
            'celular': fila[8],
            'email': fila[9],
            'direccion': fila[10],
            'colonia': fila[11],
            'ciudad': fila[12],
            'estado': fila[13],
            'cp': fila[14],
            'sexo': fila[15],
            'estado_civil': fila[16],
            'grado_estudios': fila[17],
            'fecha_nacimiento': fila[18].strftime('%Y-%m-%d') if fila[18] else None,
            'fecha_alta': fila[19].strftime('%Y-%m-%d') if fila[19] else None,
            'foto_path': fila[20],
            'activo': fila[21],
            'id_linea_manufactura': fila[22]  # Puede ser None si no tiene línea asignada
        }

        return empleado_dict

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def ver_empleado(orderby="id_empleado", orderdir="desc"):
    print(f"Ordenando por {orderby} {orderdir}")
    conn = conectar()
    cursor = None
    activo = True

    # Whitelist
    columnas_validas = {"id_empleado": "id_empleado", "codigo": "codigo", "nombre": "nombre", 
                        "apellido_p": "apellido_p", "apellido_m": "apellido_m", "rfc": "rfc", "curp": "curp", "telefono": "telefono", 
                        "celular": "celular", "email": "email", "direccion": "direccion", "colonia": "colonia", "ciudad": "ciudad", "estado": "estado", 
                        "cp": "cp", "sexo":"sexo", "estado_civil":"estado_civil", "grado_estudios":"grado_estudios", "fecha_nacimiento": "fecha_nacimiento", 
                        "fecha_alta": "fecha_alta", "foto_path":"foto_path", "activo": "activo"}
    direcciones_validas = {"asc", "desc"}

    # --- MOD: normaliza y asegura valores seguros ---
    orderby_norm = (orderby or "").strip().lower()
    orderdir_norm = (orderdir or "").strip().lower()

    col_segura = columnas_validas.get(orderby_norm, "id_empleado")
    dir_segura = orderdir_norm if orderdir_norm in direcciones_validas else "desc"

    # Armar la consulta dinámica usando SOLO las variables seguras
    query = f"""
        SELECT id_empleado, codigo, nombre, apellido_p, apellido_m, rfc, curp, telefono, celular, email, direccion, colonia, ciudad, estado, cp, sexo, estado_civil, 
        grado_estudios, fecha_nacimiento, fecha_alta, foto_path, activo
        FROM mfg.empleado
        WHERE activo = %s
        ORDER BY {col_segura} {dir_segura.upper()}
    """

    try:
        cursor = conn.cursor()
        print("Consulta SQL:", query)  # 👈 Debug
        cursor.execute(query, (activo,))
        empleadoQuery = cursor.fetchall()
        empleado_lista = [
            empleadoModel(
                id_empleado=em[0],
                codigo=em[1],
                nombre=em[2],
                apellido_p=em[3],
                apellido_m=em[4],
                rfc=em[5],
                curp=em[6],
                telefono=em[7],
                celular=em[8],
                email=em[9],
                direccion=em[10],
                colonia=em[11],
                ciudad=em[12],
                estado=em[13],
                cp=em[14],
                sexo=em[15],
                estado_civil=em[16],
                grado_estudios = em[17],
                fecha_nacimiento=em[18].isoformat() if em[18] is not None else None,
                fecha_alta=em[19].isoformat() if em[19] is not None else None,
                foto_path=em[20],
                activo=em[21] 
            )
            for em in empleadoQuery
        ]
        empleado_JSON = [e.model_dump() for e in empleado_lista]
        return empleado_JSON
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
