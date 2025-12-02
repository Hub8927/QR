# reports/reports.py
from pathlib import Path
from fastapi import APIRouter, Query, Request, status, Depends
from fastapi.responses import StreamingResponse, HTMLResponse, JSONResponse
from typing import Optional, List, Tuple, Dict, Any
from io import StringIO, BytesIO
from datetime import datetime
from backend.empleado.database import conectar
import base64, re
from xhtml2pdf import pisa
import os


from fastapi.templating import Jinja2Templates

from backend.empleado.telegramer import send_message, send_document
from backend.empleado.models  import ReportTelegramPayload

# Importar dependencias de autenticación
from backend.auth.dependencies import get_current_active_user
from backend.auth.models import UsuarioResponse

# empleado/reports/reports.py


# ---------------------------------------------------------------------
# Router y templates
# ---------------------------------------------------------------------
router = APIRouter(prefix="/reportes", tags=["Reportes"])

APP_DIR = Path(__file__).resolve().parents[1]         # .../empleado
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


# =====================================================================
# FUNCIÓN PARA CONVERTIR FOTO A DATA URI
# =====================================================================
def _foto_to_data_uri(foto_path: Optional[str]) -> str:
    """Convierte una ruta de foto a data URI base64."""
    if not foto_path or foto_path == "/uploads/placeholder.png":
        return ""
    
    try:
        # Limpiar la ruta
        if foto_path.startswith("/"):
            foto_path = foto_path.lstrip("/")
        
        # ✅ CORREGIDO: Extraer solo el nombre del archivo
        filename = foto_path.split("/")[-1]
        
        # ✅ Ruta correcta donde están los archivos físicos
        foto_file = APP_DIR / "uploads" / "empleados" / filename
        
        print(f"[DEBUG _foto_to_data_uri] foto_path recibido: {foto_path}")
        print(f"[DEBUG _foto_to_data_uri] filename extraído: {filename}")
        print(f"[DEBUG _foto_to_data_uri] Buscando en: {foto_file}")
        print(f"[DEBUG _foto_to_data_uri] ¿Existe?: {foto_file.exists()}")
        
        if not foto_file.exists():
            print(f"[ERROR _foto_to_data_uri] Archivo no encontrado: {foto_file}")
            return ""
        
        # Determinar MIME type
        suffix = foto_file.suffix.lower()
        if suffix in [".jpg", ".jpeg"]:
            mime_type = "image/jpeg"
        elif suffix == ".png":
            mime_type = "image/png"
        else:
            print(f"[ERROR _foto_to_data_uri] Extensión no soportada: {suffix}")
            return ""
        
        # Convertir a base64
        b64 = base64.b64encode(foto_file.read_bytes()).decode("ascii")
        print(f"[SUCCESS _foto_to_data_uri] Foto convertida correctamente. Tamaño base64: {len(b64)} caracteres")
        return f"data:{mime_type};base64,{b64}"
    
    except Exception as e:
        print(f"[ERROR _foto_to_data_uri] Excepción: {str(e)}")
        import traceback
        traceback.print_exc()
        return ""



# ---------------------------------------------------------------------
# Filtros seguros y genéricos
# ---------------------------------------------------------------------
def build_where_clause(
    params: Dict[str, Any],
    allowed_fields: Dict[str, str],
) -> Tuple[str, List[Any]]:
    """
    Construye un WHERE con placeholders %s sólo para campos permitidos.
    Convenciones de operador:
      - campo            → '=' (exacto)
      - campo__ne        → '<>'
      - campo__like      → LIKE %valor%
      - campo__prefix    → LIKE valor%
      - campo__in        → IN (v1, v2, ...)
    """
    clauses: List[str] = []
    values: List[Any] = []

    for key, value in params.items():
        if value in (None, "", [], ()):
            continue

        # Detecta sufijo de operador con '__'
        if "__" in key:
            field, op = key.split("__", 1)
        else:
            field, op = key, "eq"

        if field not in allowed_fields:
            # ignora campos no permitidos (evita inyección)
            continue

        col = allowed_fields[field]

        if op == "eq":
            clauses.append(f"{col} = %s")
            values.append(value)
        elif op == "ne":
            clauses.append(f"{col} <> %s")
            values.append(value)
        elif op == "like":
            clauses.append(f"{col} ILIKE %s")
            values.append(f"%{value}%")
        elif op == "prefix":
            clauses.append(f"{col} ILIKE %s")
            values.append(f"{value}%")
        elif op == "in" and isinstance(value, list) and value:
            placeholders = ",".join(["%s"] * len(value))
            clauses.append(f"{col} IN ({placeholders})")
            values.extend(value)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, values

# ---------------------------------------------------------------------
# Consulta específica de empleado (extensible a otras tablas)
# ---------------------------------------------------------------------
ALLOWED_EMPLEADO_FIELDS = {
    "id_empleado": "id_empleado",
    "codigo": "codigo",
    "nombre": "nombre",
    "apellido_p": "apellido_p",
    "apellido_m": "apellido_m",
    "rfc": "rfc",
    "curp": "curp",
    "telefono": "telefono",
    "celular": "celular",
    "email": "email",
    "direccion": "direccion",
    "colonia": "colonia",
    "ciudad": "ciudad",
    "estado": "estado",
    "cp": "cp",
    "sexo": "sexo",
    "estado_civil": "estado_civil",
    "grado_estudios": "grado_estudios",
    "fecha_nacimiento": "fecha_nacimiento",
    "fecha_alta": "fecha_alta", 
    "foto_path" : "foto_path",
}

def query_empleado(where_sql: str, values: List[Any], limit: Optional[int] = None):
    conn = conectar()
    cur = conn.cursor()
    try:
        base = "WHERE activo = True"
        # Si viene un WHERE dinámico, conviértelo a AND ...
        extra = f" AND {where_sql[6:]}" if where_sql.startswith("WHERE ") else ""
        sql = f"SELECT id_empleado, codigo, nombre, apellido_p, apellido_m, rfc, curp, telefono, celular, email, direccion, colonia, ciudad, estado, cp, sexo, estado_civil, grado_estudios, fecha_nacimiento, fecha_alta FROM mfg.empleado {base}{extra} ORDER BY id_empleado ASC"
        if limit:
            sql += " LIMIT %s"
            values = values + [limit]
        cur.execute(sql, tuple(values))
        rows = cur.fetchall()
        return [{"id_empleado": r[0], "codigo": r[1], "nombre": r[2], "apellido_p": r[3], "apellido_m": r[4], "rfc": r[5], "curp": r[6], "telefono": r[7], "celular": r[8], "email": r[9], "direccion": r[10], "colonia": r[11], "ciudad": r[12], "estado": r[13], "cp": r[14], "sexo":r[15], "estado_civil":r[16], "grado_estudios":r[17], "fecha_nacimiento": r[18], "fecha_alta": r[19]} for r in rows]
    finally:
        cur.close()
        conn.close()


def query_empleado_cedula(id_empleado: Optional[int] = None, codigo: Optional[str] = None):
    """Obtiene UN SOLO empleado con todos sus detalles."""
    conn = conectar()
    cur = conn.cursor()
    try:
        # ✅ CORREGIDO: Sin duplicados, orden correcto
        sql = """
            SELECT 
                id_empleado,      -- 0
                codigo,           -- 1
                nombre,           -- 2
                apellido_p,       -- 3
                apellido_m,       -- 4
                rfc,              -- 5
                curp,             -- 6
                telefono,         -- 7
                celular,          -- 8
                email,            -- 9
                direccion,        -- 10
                colonia,          -- 11
                ciudad,           -- 12
                estado,           -- 13
                cp,               -- 14
                sexo,             -- 15
                estado_civil,     -- 16
                grado_estudios,   -- 17
                fecha_nacimiento, -- 18
                fecha_alta,       -- 19
                foto_path         -- 20
            FROM mfg.empleado
            WHERE activo = true
        """
        
        if id_empleado:
            sql += " AND id_empleado = %s"
            cur.execute(sql, (id_empleado,))
        elif codigo:
            sql += " AND codigo = %s"
            cur.execute(sql, (codigo,))
        else:
            return None
        
        row = cur.fetchone()
        if not row:
            return None
        
        # ✅ CORREGIDO: Índices correctos
        return {
            "id_empleado": row[0],
            "codigo": row[1],
            "nombre": row[2],
            "apellido_p": row[3],
            "apellido_m": row[4],
            "rfc": row[5],
            "curp": row[6],
            "telefono": row[7],
            "celular": row[8],
            "email": row[9],
            "direccion": row[10],
            "colonia": row[11],
            "ciudad": row[12],
            "estado": row[13],
            "cp": row[14],
            "sexo": row[15],
            "estado_civil": row[16],
            "grado_estudios": row[17],
            "fecha_nacimiento": row[18],
            "fecha_alta": row[19],
            "foto_path": row[20]  # ← Ahora sí es la posición correcta
        }
    finally:
        cur.close()
        conn.close()

# ---------------------------------------------------------------------
# Helpers para PDF: reusar el MISMO template/CSS que el HTML
# ---------------------------------------------------------------------
# Mapa de variables CSS -> valores hex (xhtml2pdf no soporta var(--*))
CSS_VARS = {
    "--ink":    "#0b2239",
    "--muted":  "#6b7280",
    "--border": "#e5e7eb",
    "--bg":     "#f5f7fb",
    "--accent": "#0195ff",
    "--dark":   "#111827",
}

def _inline_css_for_pdf() -> str:
    """
    CSS compatible con xhtml2pdf para que el pie se muestre como en el HTML:
    en una sola fila, 4 columnas, aireado y legible.
    """
    return """
    body { font-family: Helvetica, Arial, sans-serif; color: #0b2239; font-size: 11pt; }
    .topbar, .topbar-stripe, .topbar-accent { height: 0; }
    .letterhead { margin-bottom: 8pt; }
    .brand { display: table; width: 100%; }
    .brand .logo { display: table-cell; vertical-align: middle; width: 90pt; }
    .brand .titles { display: table-cell; vertical-align: middle; }
    h1.title { margin: 0; font-size: 20pt; }
    .subtitle, .meta { color: #6b7280; margin: 2pt 0; }
    .content { margin-top: 8pt; }

    table {margin-bottom: 1cm; width: 100%; border-collapse: collapse; border: 1pt solid #e5e7eb; }
    th { background: #f2f4f8; text-align: left; padding: 6pt 8pt; border-bottom: 1pt solid #e5e7eb; }
    td { padding: 6pt 8pt; border-bottom: 1pt solid #e5e7eb; }

    /* --- Footer --- */
    .footer { margin-top: 16pt; border-top: 3pt solid #111827; padding-top: 10pt; color: #6b7280; font-size: 10pt; page-break-inside: avoid;}
    .footer-row { display: table; width: 100%; table-layout: fixed; }
    .footer-row .fcell { display: table-cell; width: 25%; padding: 2pt 8pt 2pt 0; vertical-align: middle; }
    .footer-row .icon { display: inline-block; width: 10pt; text-align: center; margin-right: 4pt; }
    .footer-row .ftext { display: inline-block; line-height: 1.25; white-space: nowrap; }
    .footer-stripe { height: 0; }

    /* Oculta botones de acción en PDF */
    .actions, .no-print { display: none; }
    

    


    """

def _logo_data_uri() -> str:
    """Logo como data URI base64 (evita problemas con file:// en xhtml2pdf)."""
    logo_path = APP_DIR / "static" / "img" / "Logo.jpg"
    if not logo_path.exists():
        return ""
    b64 = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"

def _render_template_pdf_html(items, titulo: str, subtitulo: str) -> str:
    inline_css = _inline_css_for_pdf()
    logo_data_uri = _logo_data_uri()
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")

    context = {
        "request": None,  # el template no lo usa en modo pdf
        "pdf": True,
        "inline_css": inline_css,
        "logo_file_uri": logo_data_uri,
        "titulo": titulo,
        "subtitulo": subtitulo,
        "generado": generado,
        "items": items,
        "total": len(items),
        "org_direccion": "C. la Espinita 22, 56535 Ixtapaluca, Méx.",
        "org_tel": "55 8565 6815",
        "org_mail": "CannonStandardIndustries@mail.com",
        "org_web": "www.CannonStandardIndustries.com",
    }
    tpl = templates.get_template("reports_empleado.html")
    return tpl.render(context)

def _pdf_bytes_from_html(html: str) -> bytes:
    buf = BytesIO()
    pisa.CreatePDF(src=html, dest=buf, encoding="utf-8")
    return buf.getvalue()


# =====================================================================
# ENDPOINTS
# =====================================================================
@router.get("/empleado", response_class=JSONResponse)
def lista_empleado(
    id_empleado: Optional[int] = None,
    codigo: Optional[str] = Query(None),
    nombre__like: Optional[str] = Query(None),
    apellido_p__like: Optional[str] = Query(None),
    rfc: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, ge=1, le=10000),
    current_user: UsuarioResponse = Depends(get_current_active_user)
):
    """Devuelve JSON filtrado. Requiere autenticación."""
    params = {
        "id_empleado": id_empleado,
        "codigo": codigo,
        "nombre__like": nombre__like,
        "apellido_p__like": apellido_p__like,
    }
    where_sql, values = build_where_clause(params, ALLOWED_EMPLEADO_FIELDS)
    data = query_empleado(where_sql, values, limit=limit)
    return {"total": len(data), "items": data}

@router.get("/empleado/html", response_class=HTMLResponse)
def empleado_html(
    request: Request,
    current_user: UsuarioResponse = Depends(get_current_active_user)
):
    """Genera reporte HTML. Requiere autenticación."""
    qp = dict(request.query_params)

    titulo = qp.pop("titulo", "Catálogo de Empleados")
    subtitulo = qp.pop("subtitulo", "Listado con filtros")
    view = qp.pop("view", None)

    limit_str = qp.pop("limit", None)
    limit = int(limit_str) if (limit_str and limit_str.isdigit()) else None

    hoy = datetime.now().strftime("%d/%m/%Y %H:%M")

    if view == "cedula":
        id_empleado = qp.pop("id_empleado", None)
        codigo = qp.pop("codigo", None)

        if id_empleado:
            try:
                id_empleado = int(id_empleado)
            except (ValueError, TypeError):
                id_empleado = None

        if not id_empleado and not codigo:
            return HTMLResponse(
                "<html><body><h1>Error</h1><p>Proporciona id_empleado o codigo</p></body></html>",
                status_code=400
            )

        item = query_empleado_cedula(
            id_empleado=id_empleado,
            codigo=codigo
        )

        if not item:
            return HTMLResponse(
                "<html><body><h1>Error</h1><p>Empleado no encontrado</p></body></html>",
                status_code=404
            )

        context = {
            "request": request,
            "pdf": False,
            "titulo": titulo,
            "subtitulo": subtitulo,
            "generado": hoy,
            "item": item,
            "org_direccion": "C. la Espinita 22, 56535 Ixtapaluca, Méx.",
            "org_tel": "55 8565 6815",
            "org_mail": "CannonStandardIndustries@mail.com",
            "org_web": "www.CannonStandardIndustries.com",
        }
        return templates.TemplateResponse("reports_empleado_cedula.html", context)

    else:
        where_sql, values = build_where_clause(qp, ALLOWED_EMPLEADO_FIELDS)
        items = query_empleado(where_sql, values, limit)

        context = {
            "request": request,
            "pdf": False,
            "titulo": titulo,
            "subtitulo": subtitulo,
            "generado": hoy,
            "items": items,
            "total": len(items),
            "org_direccion": "C. la Espinita 22, 56535 Ixtapaluca, Méx.",
            "org_tel": "55 8565 6815",
            "org_mail": "CannonStandardIndustries@mail.com",
            "org_web": "www.CannonStandardIndustries.com",
        }
        return templates.TemplateResponse("reports_empleado.html", context)

@router.get("/empleado/pdf")
def empleado_pdf(
    request: Request,
    current_user: UsuarioResponse = Depends(get_current_active_user)
):
    """Genera reporte PDF. Requiere autenticación."""
    qp = dict(request.query_params)
    
    titulo = qp.pop("titulo", "Catálogo de Empleados")
    subtitulo = qp.pop("subtitulo", "Listado con filtros")
    view = qp.pop("view", None)
    
    if view == "cedula":
        id_empleado = qp.pop("id_empleado", None)
        codigo = qp.pop("codigo", None)

        if id_empleado:
            try:
                id_empleado = int(id_empleado)
            except (ValueError, TypeError):
                id_empleado = None

        item = query_empleado_cedula(
            id_empleado=id_empleado,
            codigo=codigo
        )

        if not item:
            return JSONResponse(status_code=404, content={"error": "Empleado no encontrado"})

        # Convertir foto a data URI
        foto_data_uri = _foto_to_data_uri(item['foto_path'])
        item['foto_data_uri'] = foto_data_uri

        inline_css = _inline_css_for_pdf()
        logo_data_uri = _logo_data_uri()
        hoy = datetime.now().strftime("%d/%m/%Y %H:%M")

        context = {
            "request": None,
            "pdf": True,
            "inline_css": inline_css,
            "logo_file_uri": logo_data_uri,
            "titulo": titulo,
            "subtitulo": subtitulo,
            "generado": hoy,
            "item": item,
            "org_direccion": "C. la Espinita 22, 56535 Ixtapaluca, Méx.",
            "org_tel": "55 8565 6815",
            "org_mail": "CannonStandardIndustries@mail.com",
            "org_web": "www.CannonStandardIndustries.com",
        }

        tpl = templates.get_template("reports_empleado_cedula.html")
        html = tpl.render(context)
        pdf = _pdf_bytes_from_html(html)

        return StreamingResponse(
            iter([pdf]),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="empleado_cedula.pdf"'},
        )

    else:
        limit = int(qp.pop("limit")) if qp.get("limit", "").isdigit() else None
        where_sql, values = build_where_clause(qp, ALLOWED_EMPLEADO_FIELDS)
        items = query_empleado(where_sql, values, limit)

        html = _render_template_pdf_html(items, titulo, subtitulo)
        pdf = _pdf_bytes_from_html(html)
        
        return StreamingResponse(
            iter([pdf]),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="empleado.pdf"'},
        )

@router.post("/empleado/telegram")
def empleado_telegram(
    payload: ReportTelegramPayload,
    current_user: UsuarioResponse = Depends(get_current_active_user)
):
    """Envía reporte por Telegram. Requiere autenticación."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"ok": False, "error": "TELEGRAM_BOT_TOKEN no está configurado."},
        )

    chat_id = payload.chat_id or os.getenv("TELEGRAM_CHAT_ID", "")
    if not chat_id:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"ok": False, "error": "Falta chat_id."},
        )

    qp = dict(payload.filters or {})
    limit = payload.limit
    if "limit" in qp and limit is None:
        try:
            limit = int(qp.pop("limit"))
        except Exception:
            limit = None

    is_cedula = False
    item = None
    items = []

    if "id_empleado" in qp or "codigo" in qp:
        is_cedula = True
        id_empleado = qp.get("id_empleado")
        codigo = qp.get("codigo")

        if id_empleado:
            try:
                id_empleado = int(id_empleado)
            except (ValueError, TypeError):
                id_empleado = None

        item = query_empleado_cedula(
            id_empleado=id_empleado,
            codigo=codigo
        )

        if not item:
            return JSONResponse(
                status_code=404,
                content={"ok": False, "error": "Empleado no encontrado"}
            )
    else:
        where_sql, values = build_where_clause(qp, ALLOWED_EMPLEADO_FIELDS)
        items = query_empleado(where_sql, values, limit)

    try:
        if is_cedula:
            resumen = f"{payload.message}\Empleado: {item['codigo']} - {item['nombre']}"
            send_message(resumen, chat_id=chat_id)

            if payload.format in ("pdf", "both"):
                foto_data_uri = _foto_to_data_uri(item['foto_path'])
                item['foto_data_uri'] = foto_data_uri

                inline_css = _inline_css_for_pdf()
                logo_data_uri = _logo_data_uri()
                hoy = datetime.now().strftime("%d/%m/%Y %H:%M")

                context = {
                    "request": None,
                    "pdf": True,
                    "inline_css": inline_css,
                    "logo_file_uri": logo_data_uri,
                    "titulo": "Detalle del Empleado",
                    "subtitulo": f"{item['codigo']} - {item['nombre']}",
                    "generado": hoy,
                    "item": item,
                    "org_direccion": "C. la Espinita 22, 56535 Ixtapaluca, Méx.",
                    "org_tel": "55 8565 6815",
                    "org_mail": "CannonStandardIndustries@mail.com",
                    "org_web": "www.CannonStandardIndustries.com",
                }

                tpl = templates.get_template("reports_empleado_cedula.html")
                html = tpl.render(context)
                pdf_bytes = _pdf_bytes_from_html(html)
                send_document(f"cedula_{item['codigo']}.pdf", pdf_bytes, chat_id=chat_id, caption="Cédula de Empleado")

            return {"ok": True, "total_items": 1, "type": "cedula"}

        else:
            resumen = f"{payload.message}\nTotal: {len(items)} registro(s)."
            send_message(resumen, chat_id=chat_id)

            if payload.format in ("pdf", "both"):
                html_pdf = _render_template_pdf_html(items, "Catálogo de Empleados", "Listado con filtros")
                pdf_bytes = _pdf_bytes_from_html(html_pdf)
                send_document("empleado.pdf", pdf_bytes, chat_id=chat_id, caption="PDF")

            return {"ok": True, "total_items": len(items), "type": "listado"}

    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"ok": False, "error": str(e)},
        )