# area/routes.py
from fastapi import status, APIRouter, Query, Request, UploadFile, File, Form, File
from typing import Optional
from pathlib import Path
from PIL import Image
from io import BytesIO
import os
import shutil
from datetime import datetime
from fastapi.responses import JSONResponse
from backend.empleado.empleado import crear_empleado, actualizar_empleado, eliminar_empleado, ver_empleado, buscar_empleado_por_codigo
from backend.empleado.validators import validate_or_422, empleadoCreateParams, empleadoUpdateParams, empleadoDeleteParams
from backend.producto_terminado.models import DeleteFotoRequest


router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads" / "empleados"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.get("/empleado", status_code=status.HTTP_200_OK)
def listar(
    orderby: str = Query("id_empleado"),  # parámetro obligatorio con valor por defecto
    orderdir: str = Query("desc")            # parámetro obligatorio con valor por defecto
):
    # Aquí llamas a la función con parámetros
    return ver_empleado(orderby=orderby, orderdir=orderdir)


@router.get("/empleado/codigo/{codigo}", status_code=status.HTTP_200_OK)
def buscar_por_codigo(codigo: str):
    """
    Busca un empleado activo por su código único.
    """
    try:
        return buscar_empleado_por_codigo(codigo)
    except Exception as e:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(e)})


@router.post("/empleado", status_code=status.HTTP_200_OK)
async def insertar(codigo: str, nombre: str, apellido_p: str, apellido_m: Optional[str], rfc: Optional[str], curp: Optional[str],
                    telefono: Optional[str], celular: str, email: Optional[str], direccion: Optional[str], colonia: Optional[str], ciudad: Optional[str],
                    estado: Optional[str], cp: Optional[str], sexo: Optional[str], estado_civil: Optional[str], grado_estudios: Optional[str],
                    fecha_nacimiento: Optional[str], fecha_alta: Optional[str], foto_path: Optional[str]):
    # No usar try-except aquí - dejar que HTTPException se propague
    params = validate_or_422({"codigo":codigo, "nombre": nombre, "apellido_p": apellido_p, "apellido_m": apellido_m, "rfc": rfc, "curp": curp,
                              "telefono": telefono, "celular": celular, "email": email, "direccion": direccion, "colonia": colonia, "ciudad": ciudad,
                              "estado": estado, "cp": cp, "sexo": sexo, "estado_civil": estado_civil, "grado_estudios": grado_estudios,
                              "fecha_nacimiento": fecha_nacimiento, "fecha_alta": fecha_alta, "foto_path":foto_path}, empleadoCreateParams)
    crear_empleado(params.codigo, params.nombre, params.apellido_p, params.apellido_m, params.rfc, params.curp,
                   params.telefono, params.celular, params.email, params.direccion, params.colonia, params.ciudad,
                   params.estado, params.cp, params.sexo, params.estado_civil, params.grado_estudios,
                   params.fecha_nacimiento, params.fecha_alta, params.foto_path)
    return JSONResponse(status_code=status.HTTP_200_OK,
                        content={"mensaje": "Empleado insertado correctamente"})

@router.put("/empleado")
async def actualizar(codigo: str, nombre: str, apellido_p: str, apellido_m: Optional[str], rfc: Optional[str], curp: Optional[str],
                    telefono: Optional[str], celular: str, email: Optional[str], direccion: Optional[str], colonia: Optional[str], ciudad: Optional[str],
                    estado: Optional[str], cp: Optional[str], sexo: Optional[str], estado_civil: Optional[str], grado_estudios: Optional[str],
                    fecha_nacimiento: Optional[str], fecha_alta: Optional[str], foto_path: Optional[str], id_empleado: int):
    # No usar try-except aquí - dejar que HTTPException se propague
    params = validate_or_422({"codigo":codigo, "nombre": nombre, "apellido_p": apellido_p, "apellido_m": apellido_m, "rfc": rfc, "curp": curp,
                              "telefono": telefono, "celular": celular, "email": email, "direccion": direccion, "colonia": colonia, "ciudad": ciudad,
                              "estado": estado, "cp": cp, "sexo": sexo, "estado_civil": estado_civil, "grado_estudios": grado_estudios,
                              "fecha_nacimiento": fecha_nacimiento, "fecha_alta": fecha_alta, "foto_path":foto_path, "id_empleado": id_empleado}, empleadoUpdateParams)
    actualizar_empleado(params.codigo, params.nombre, params.apellido_p, params.apellido_m, params.rfc, params.curp,
                       params.telefono, params.celular, params.email, params.direccion, params.colonia, params.ciudad,
                       params.estado, params.cp, params.sexo, params.estado_civil, params.grado_estudios,
                       params.fecha_nacimiento, params.fecha_alta, params.foto_path, params.id_empleado)
    return "Empleado actualizado correctamente"

@router.put("/eliminar_empleado")
async def eliminar(id_empleado: int):
    params = validate_or_422({"id_empleado": id_empleado}, empleadoDeleteParams)
    eliminar_empleado(params.id_empleado)
    return "Empleado eliminado correctamente"


#@router.delete("/unidad_CAT")
#async def eliminar(id_unidad_cat):
#    respuesta = eliminar_marcaCAT(id_unidad_cat)
#    return "Marca_CAT eliminada correctamente"
#Borrado logico


# ============================================================
# ENDPOINT: SUBIR FOTO
# ============================================================
@router.post("/upload_foto_empleado", tags=["Archivos"])
async def upload_foto_empleado(
    file: UploadFile = File(...),
    id_empleado: Optional[int] = Form(None),  # ← NUEVO: recibir ID del empleado
    old_foto_path: Optional[str] = Form(None)  # ← NUEVO: recibir ruta anterior
):
    """
    Guarda una imagen de EMPLEADO optimizada.
    Si se proporciona old_foto_path, elimina la foto anterior.
    """
    try:
        # ============================================================
        # 1. ELIMINAR FOTO ANTERIOR (si existe)
        # ============================================================
        if old_foto_path:
            old_foto_path = old_foto_path.strip()
            # No eliminar placeholders
            if old_foto_path and old_foto_path != "/uploads/placeholder.png":
                filename_old = old_foto_path.split("/")[-1]
                file_path_old = UPLOAD_DIR / filename_old
                
                if file_path_old.exists():
                    file_path_old.unlink()
                    print(f"[UPLOAD_FOTO_EMPLEADO] ✓ Foto anterior eliminada: {file_path_old}")
                else:
                    print(f"[UPLOAD_FOTO_EMPLEADO] ⚠ Foto anterior no encontrada: {file_path_old}")
        
        # ============================================================
        # 2. VALIDAR Y PROCESAR NUEVA IMAGEN
        # ============================================================
        # Validar extensión
        ext = Path(file.filename).suffix.lower()
        if ext not in [".jpg", ".jpeg", ".png"]:
            return {"error": "Formato no permitido (usa JPG o PNG)"}

        # Leer archivo
        contents = await file.read()
        
        if len(contents) > 5 * 1024 * 1024:
            return {"error": "Archivo demasiado grande (máximo 5MB)"}

        # Abrir y procesar imagen
        try:
            img = Image.open(BytesIO(contents))
        except Exception:
            return {"error": "No es una imagen válida"}

        # Convertir RGBA a RGB si es necesario
        if img.mode in ('RGBA', 'LA', 'P'):
            rgb_img = Image.new('RGB', img.size, (255, 255, 255))
            rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = rgb_img

        # Redimensionar a máximo 800x800
        img.thumbnail((800, 800), Image.Resampling.LANCZOS)

        # Guardar como JPEG con calidad 85
        output = BytesIO()
        img.save(output, format='JPEG', quality=85, optimize=True)
        optimized_data = output.getvalue()

        # Si es muy grande, reducir calidad
        if len(optimized_data) > 500 * 1024:
            output = BytesIO()
            img.save(output, format='JPEG', quality=75, optimize=True)
            optimized_data = output.getvalue()

        # ============================================================
        # 3. GENERAR NOMBRE Y GUARDAR
        # ============================================================
        # Generar nombre único (opcionalmente con ID del empleado)
        if id_empleado:
            filename = f"emp_{id_empleado}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        else:
            filename = f"emp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        
        dest_path = UPLOAD_DIR / filename

        # Guardar archivo
        with dest_path.open("wb") as buffer:
            buffer.write(optimized_data)

        print(f"[UPLOAD_FOTO_EMPLEADO] ✓ Nueva foto guardada: {dest_path}")

        # Retornar ruta que coincide con el mount
        relative_path = f"uploads_empleado/{filename}"
        return {"path": relative_path, "message": "Foto subida correctamente"}

    except Exception as e:
        print(f"[UPLOAD_FOTO_EMPLEADO] ERROR: {str(e)}")
        return {"error": str(e)}

# ============================================================
# ENDPOINT: ELIMINAR FOTO
# ============================================================
@router.post("/delete_foto_empleado", tags=["Archivos"])
async def delete_foto(request: DeleteFotoRequest):
    """
    Elimina una imagen del servidor.
    Recibe la ruta relativa guardada en la BD (ej: uploads/productos/foto_20250115_143022.jpg)
    """
    try:
        foto_path = request.path.strip()
        
        # No eliminar placeholders
        if not foto_path or foto_path == "/uploads/placeholder.png":
            return {"ok": True, "message": "Archivo protegido"}

        # Extraer el nombre del archivo
        if "uploads/empleados/" in foto_path:
            # Ruta relativa: uploads/empleados/foto_XXXXXXX.jpg
            filename = foto_path.replace("uploads/empleados/", "")
            file_path = UPLOAD_DIR / filename
        else:
            # Si viene sin la carpeta, solo usar el nombre
            file_path = UPLOAD_DIR / foto_path.split("/")[-1]

        print(f"[DELETE_FOTO] Intentando eliminar: {file_path}")
        print(f"[DELETE_FOTO] ¿Existe? {file_path.exists()}")

        # Eliminar si existe
        if file_path.exists():
            file_path.unlink()
            print(f"[DELETE_FOTO] ✓ Eliminado correctamente")
            return {"ok": True, "message": "Foto eliminada correctamente"}
        else:
            print(f"[DELETE_FOTO] ✗ Archivo no encontrado")
            return {"ok": True, "message": "Archivo no encontrado"}

    except Exception as e:
        print(f"[DELETE_FOTO] ERROR: {str(e)}")
        return {"error": str(e)}
    

@router.get("/list_fotos_empleado", tags=["Archivos"])  # ← Cambio aquí
async def list_fotos_empleado():
    """
    Lista todas las fotos de EMPLEADOS guardadas.
    """
    try:
        if not UPLOAD_DIR.exists():
            return {"fotos": []}
        
        fotos = [f.name for f in UPLOAD_DIR.iterdir() if f.is_file()]
        return {"fotos": fotos, "total": len(fotos)}
    
    except Exception as e:
        return {"error": str(e)}