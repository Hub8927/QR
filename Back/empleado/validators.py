# empleado/validators.py
from typing import Any, Dict, Optional, List, Literal, Dict as TDict
from pydantic import BaseModel, Field, ValidationError, EmailStr, AnyUrl, conint, confloat, constr
from fastapi import HTTPException
from uuid import UUID
from datetime import date, datetime
import re

# =========================
# REGEX CATÁLOGO (Python re)
# =========================
REGEX = {
    "ALNUM": r"^[A-Za-z0-9]+$",
    "CODE":  r"^[A-Za-z0-9._-]{1,32}$",  # acepta mayúsculas y minúsculas
    "SLUG":  r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    "NAME":  r"^[\w\s\-'.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$",  # Permite acentos y ñ
    "INT":         r"^-?\d+$",
    "UINT":        r"^\d+$",
    "DECIMAL_2":   r"^\d+(?:\.\d{1,2})?$",
    "DECIMAL_ANY": r"^-?(?:\d+)(?:\.\d+)?$",
    "DATE_ISO":     r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$",
    "TIME_24":      r"^(?:[01]\d|2[0-3]):[0-5]\d$",
    "DATETIME_ISO": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])[T ](?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?(?:Z|[+\-](?:[01]\d|2[0-3]):?[0-5]\d)?$",
    "EMAIL_SIMPLE": r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$",
    "URL_HTTP":     r"^https?://[^\s/$.?#].[^\s]*$",
    "UUID_V4":      r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    "IPV4": r"^(?:(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)$",
    "IPV6_FULL": r"^(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}$",
    "HEX_COLOR": r"^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$",
    "BASE64":    r"^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$",
    "MX_CURP": r"^[A-Z]{4}\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])[HM]"
               r"(?:AS|BC|BS|CC|CL|CM|CS|CH|DF|DG|GT|GR|HG|JC|MC|MN|MS|NT|NL|OC|PL|QT|QR|SP|SL|SR|TC|TS|TL|VZ|YN|ZS|NE)"
               r"[A-Z]{3}[A-Z\d]\d$",
    "MX_RFC":  r"^([A-ZÑ&]{3,4})\d{6}([A-Z\d]{3})$",
    "MX_CP":   r"^\d{5}$",
    "MX_PHONE": r"^(?:\+52\s*)?(?:\(?\d{2,3}\)?[\s-]*)?\d{3}[\s-]*\d{4}$",
    "USERNAME": r"^[A-Za-z0-9._-]{3,32}$",
    "PASSWORD_STRONG": r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,}$"
}

# Patrones rápidos internos para codigo/nombre
_RE_CODIGO = re.compile(REGEX["CODE"])
_RE_NOMBRE = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_APELLIDO_P = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_APELLIDO_M = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_RFC = re.compile(REGEX["MX_RFC"], flags=re.UNICODE)
_RE_CURP = re.compile(REGEX["MX_CURP"], flags=re.UNICODE)
_RE_TELEFONO = re.compile(REGEX["MX_PHONE"], flags=re.UNICODE)
_RE_CELULAR = re.compile(REGEX["MX_PHONE"], flags=re.UNICODE)
_RE_EMAIL = re.compile(REGEX["EMAIL_SIMPLE"], flags=re.UNICODE)
_RE_DIRECCION = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_COLONIA = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_CIUDAD = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_ESTADO = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_CP = re.compile(REGEX["MX_CP"], flags=re.UNICODE)
_RE_SEXO = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_ESTADO_CIVIL = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_GRADO_ESTUDIOS = re.compile(REGEX["NAME"], flags=re.UNICODE)
_RE_FECHA_NACIMIENTO = re.compile(REGEX["DATE_ISO"])
_RE_FECHA_ALTA = re.compile(REGEX["DATE_ISO"])
_RE_FOTO_PATH = re.compile(r"^[A-Za-z0-9._\-/]+$", flags=re.UNICODE)  # Permite rutas con /



# ─────────────────────────────────────────────────────────────────────
# MODELOS DEL MÓDULO (mínimo necesario para Áreas) + ejemplos comentados
# ─────────────────────────────────────────────────────────────────────
class empleadoCreateParams(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=20, description="Codigo alfanumérica corta")
    nombre: str = Field(..., min_length=1, max_length=100, description="Nombre")
    apellido_p: str = Field(..., min_length=1, max_length=100, description="Apellido paterno")
    apellido_m: Optional[str] = Field(None, max_length=100, description="Apellido materno (opcional)")
    rfc : Optional[str] = Field(None, max_length=13, description="RFC (opcional)")
    curp : Optional[str] = Field(None, max_length=18, description="CURP (opcional)")
    telefono : Optional[str] = Field(None, max_length=20, description="Teléfono (opcional)")
    celular : str = Field(..., min_length=7, max_length=20, description="Celular")
    email : Optional[str] = Field(None, max_length=100, description="Correo electrónico (opcional)")
    direccion : Optional[str] = Field(None, max_length=200, description="Dirección (opcional)")
    colonia : Optional[str] = Field(None, max_length=100, description="Colonia (opcional)")
    ciudad : Optional[str] = Field(None, max_length=100, description="Ciudad (opcional)")
    estado : Optional[str] = Field(None, max_length=100, description="Estado (opcional)")
    cp : Optional[str] = Field(None, max_length=5, description="Código Postal (opcional)")

    sexo : Optional[str] = Field(None, max_length=13, description="Sexo (opcional)")
    estado_civil: Optional[str] = Field(None, max_length=100, description="Estado Civil (opcional)")
    grado_estudios: Optional[str] = Field(None, max_length=100, description="Grado de Estudios (opcional)")


    fecha_nacimiento : Optional[str] = Field(None, max_length=10, description="Fecha de nacimiento (opcional)")
    fecha_alta : Optional[str] = Field(None, max_length=10, description="Fecha de alta (opcional)")
    foto_path : Optional[str] = Field(None, max_length=200, description="Ubicación de la foto (opcional)")
                                     
    
    # Ejemplos listos para futuro:
    # entero_positivo: conint(ge=1) = 1
    # decimal_rango: confloat(ge=0.0, le=9999.99) | float = 0.0
    # activo: bool = True
    # correo_contacto: Optional[EmailStr] = None
    # sitio_web: Optional[AnyUrl] = None
    # fecha_inicio: Optional[date] = None
    # ultima_revision: Optional[datetime] = None
    # uuid_ref: Optional[UUID] = None
    # prioridad: Optional[Literal["BAJA","MEDIA","ALTA"]] = None
    # tags: Optional[List[str]] = None
    # metadata: Optional[TDict[str, Any]] = None
    # codigo_con_patron: constr(pattern=REGEX["CODE"]) | str

class empleadoUpdateParams(empleadoCreateParams):
    id_empleado: int = Field(..., gt=0, description="Identificador positivo")

class empleadoDeleteParams(BaseModel):
    id_empleado: int = Field(..., gt=0, description="Identificador positivo")

# ─────────────────────────────────────────────────────────────────────
# Normalización + validaciones post-Pydantic
# ─────────────────────────────────────────────────────────────────────
# area/validators.py


def _normalize_and_check(model: BaseModel) -> BaseModel:
    if hasattr(model, "codigo"):
        # antes: .upper()
        codigo = str(getattr(model, "codigo") or "").strip()  # <- preserva el caso original
        setattr(model, "codigo", codigo)
        if not _RE_CODIGO.match(codigo):
            raise HTTPException(status_code=422, detail=["Código: formato inválido. Solo se permiten letras, números, puntos, guiones y guiones bajos"])
    if hasattr(model, "nombre"):
        nombre = str(getattr(model, "nombre") or "").strip()
        setattr(model, "nombre", nombre)
        if not _RE_NOMBRE.match(nombre):
            raise HTTPException(status_code=422, detail=["Nombre: formato inválido. Solo se permiten letras, números, espacios y caracteres comunes"])
    if hasattr(model, "apellido_p") and getattr(model, "apellido_p") is not None:
        apellido_p = str(getattr(model, "apellido_p") or "").strip()
        setattr(model, "apellido_p", apellido_p)
        if apellido_p and not _RE_APELLIDO_P.match(apellido_p):
            raise HTTPException(status_code=422, detail=["Apellido paterno: formato inválido. Solo se permiten letras, espacios y caracteres comunes"])
    if hasattr(model, "apellido_m") and getattr(model, "apellido_m") is not None:
        apellido_m = str(getattr(model, "apellido_m") or "").strip()
        setattr(model, "apellido_m", apellido_m)
        if apellido_m and not _RE_APELLIDO_M.match(apellido_m):
            raise HTTPException(status_code=422, detail=["Apellido materno: formato inválido. Solo se permiten letras, espacios y caracteres comunes"])   

    if hasattr(model, "rfc") and getattr(model, "rfc") is not None:
        rfc = str(getattr(model, "rfc") or "").strip().upper()
        setattr(model, "rfc", rfc)
        if rfc and not _RE_RFC.match(rfc):
            raise HTTPException(status_code=422, detail=["RFC: formato inválido. Debe tener 12 o 13 caracteres (ej. ABCD123456XYZ)"])
    if hasattr(model, "curp") and getattr(model, "curp") is not None:
        curp = str(getattr(model, "curp") or "").strip().upper()
        setattr(model, "curp", curp)
        if curp and not _RE_CURP.match(curp):
            raise HTTPException(status_code=422, detail=["CURP: formato inválido. Debe tener 18 caracteres con el formato oficial"])
    if hasattr(model, "telefono") and getattr(model, "telefono") is not None:
        telefono = str(getattr(model, "telefono") or "").strip()
        setattr(model, "telefono", telefono)
        if telefono and not _RE_TELEFONO.match(telefono):
            raise HTTPException(status_code=422, detail=["Teléfono: formato inválido. Ej. 5512345678 o (55) 1234-5678"])
    if hasattr(model, "celular") and getattr(model, "celular") is not None:
        celular = str(getattr(model, "celular") or "").strip()
        setattr(model, "celular", celular)
        if celular and not _RE_CELULAR.match(celular):
            raise HTTPException(status_code=422, detail=["Celular: formato inválido. Ej. 5512345678 o (55) 1234-5678"])
    if hasattr(model, "email") and getattr(model, "email") is not None:
        email = str(getattr(model, "email") or "").strip()
        setattr(model, "email", email)
        if email and not _RE_EMAIL.match(email):
            raise HTTPException(status_code=422, detail=["Email: formato inválido. Debe ser un correo electrónico válido"])
    if hasattr(model, "direccion") and getattr(model, "direccion") is not None:
        direccion = str(getattr(model, "direccion") or "").strip()
        setattr(model, "direccion", direccion)
        if direccion and not _RE_DIRECCION.match(direccion):
            raise HTTPException(status_code=422, detail=["Dirección: formato inválido. Solo se permiten letras, números, espacios y caracteres comunes"])
    if hasattr(model, "colonia") and getattr(model, "colonia") is not None:
        colonia = str(getattr(model, "colonia") or "").strip()
        setattr(model, "colonia", colonia)
        if colonia and not _RE_COLONIA.match(colonia):
            raise HTTPException(status_code=422, detail=["Colonia: formato inválido. Solo se permiten letras, números y espacios"])
    if hasattr(model, "ciudad") and getattr(model, "ciudad") is not None:
        ciudad = str(getattr(model, "ciudad") or "").strip()
        setattr(model, "ciudad", ciudad)
        if ciudad and not _RE_CIUDAD.match(ciudad):
            raise HTTPException(status_code=422, detail=["Ciudad: formato inválido. Solo se permiten letras, números y espacios"])
    if hasattr(model, "estado") and getattr(model, "estado") is not None:
        estado = str(getattr(model, "estado") or "").strip()
        setattr(model, "estado", estado)
        if estado and not _RE_ESTADO.match(estado):
            raise HTTPException(status_code=422, detail=["Estado: formato inválido. Solo se permiten letras y espacios"])
    if hasattr(model, "cp") and getattr(model, "cp") is not None:
        cp = str(getattr(model, "cp") or "").strip()
        # Auto-completar con ceros a la izquierda si tiene menos de 5 dígitos
        if cp and cp.isdigit() and len(cp) < 5:
            cp = cp.zfill(5)
        setattr(model, "cp", cp)
        if cp and not _RE_CP.match(cp):
            raise HTTPException(status_code=422, detail=["Código Postal: formato inválido. Debe tener 5 dígitos numéricos"])



    if hasattr(model, "sexo") and getattr(model, "sexo") is not None:
        sexo = str(getattr(model, "sexo") or "").strip()
        setattr(model, "sexo", sexo)
        if sexo and not _RE_SEXO.match(sexo):
            raise HTTPException(status_code=422, detail=["Sexo: formato inválido. Ej. Masculino, Femenino"])

    if hasattr(model, "estado_civil") and getattr(model, "estado_civil") is not None:
        estado_civil = str(getattr(model, "estado_civil") or "").strip()
        setattr(model, "estado_civil", estado_civil)
        if estado_civil and not _RE_ESTADO_CIVIL.match(estado_civil):
            raise HTTPException(status_code=422, detail=["Estado civil: formato inválido. Ej. Soltero, Casado, Divorciado"])

    if hasattr(model, "grado_estudios") and getattr(model, "grado_estudios") is not None:
        grado_estudios = str(getattr(model, "grado_estudios") or "").strip()
        setattr(model, "grado_estudios", grado_estudios)
        if grado_estudios and not _RE_GRADO_ESTUDIOS.match(grado_estudios):
            raise HTTPException(status_code=422, detail=["Grado de estudios: formato inválido. Ej. Primaria, Secundaria, Licenciatura"])


    if hasattr(model, "fecha_nacimiento") and getattr(model, "fecha_nacimiento") is not None:
        fecha_nacimiento = str(getattr(model, "fecha_nacimiento") or "").strip()
        setattr(model, "fecha_nacimiento", fecha_nacimiento)
        if fecha_nacimiento and not _RE_FECHA_NACIMIENTO.match(fecha_nacimiento):
            raise HTTPException(status_code=422, detail=["Fecha de nacimiento: formato inválido. Use el formato AAAA-MM-DD (ej. 1990-05-15)"])
    if hasattr(model, "fecha_alta") and getattr(model, "fecha_alta") is not None:
        fecha_alta = str(getattr(model, "fecha_alta") or "").strip()
        setattr(model, "fecha_alta", fecha_alta)
        if fecha_alta and not _RE_FECHA_ALTA.match(fecha_alta):
            raise HTTPException(status_code=422, detail=["Fecha de alta: formato inválido. Use el formato AAAA-MM-DD (ej. 2022-08-30)"])


    if hasattr(model, "foto_path") and getattr(model, "foto_path") is not None:
        foto_path = str(getattr(model, "foto_path") or "").strip()
        setattr(model, "foto_path", foto_path)
        if foto_path and not _RE_FOTO_PATH.match(foto_path):
            raise HTTPException(status_code=422, detail=["Ruta de foto: formato inválido"])
# Ejemplo de validación cruzada futura:
    # if hasattr(model, "fecha_inicio") and hasattr(model, "ultima_revision"):
    #     if model.fecha_inicio and model.ultima_revision:
    #         if model.ultima_revision.date() < model.fecha_inicio:
    #             raise HTTPException(status_code=422, detail=["ultima_revision: debe ser ≥ fecha_inicio"])


    return model

    

# ─────────────────────────────────────────────────────────────────────
# Helper público
# ─────────────────────────────────────────────────────────────────────
def validate_or_422(data: Dict[str, Any], Model: Any):
    """
    1) Valida con Pydantic (tipos/requeridos/rangos).
    2) Normaliza y aplica regex adicionales.
    3) Devuelve el modelo listo (atributos ya normalizados).
    """
    # NEW: limpia strings vacíos -> None (para opcionales), sin tocar tipos no string
    cleaned = {}
    for k, v in (data or {}).items():
        if isinstance(v, str) and v.strip() == "":
            cleaned[k] = None
        else:
            cleaned[k] = v

    try:
        obj = Model(**cleaned)
    except ValidationError as e:
        msgs = []
        for err in e.errors():
            loc = ".".join(str(x) for x in err.get("loc", []))
            msgs.append(f"{loc}: {err.get('msg')}")
        raise HTTPException(status_code=422, detail=msgs)

    return _normalize_and_check(obj)
