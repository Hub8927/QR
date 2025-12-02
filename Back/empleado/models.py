from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class empleadoModel(BaseModel):
    codigo: str = Field(..., min_length=1, description="Codigo obligatoria")
    nombre: str = Field(..., min_length=1, description="Nombre obligatorio")
    apellido_p: Optional[str] = Field(None, description="Apellido paterno")
    apellido_m: Optional[str] = Field(None, description="Apellido materno (opcional)")
    rfc: Optional[str] = Field(None, description="RFC (opcional)")
    curp: Optional[str] = Field(None, description="CURP (opcional)")
    telefono: Optional[str] = Field(None, description="Teléfono (opcional)")
    celular: Optional[str] = Field(None, description="Celular")
    email: Optional[str] = Field(None, description="Email (opcional)")
    direccion: Optional[str] = Field(None, description="Dirección (opcional)")
    colonia: Optional[str] = Field(None, description="Colonia (opcional)")
    ciudad: Optional[str] = Field(None, description="Ciudad (opcional)")
    estado: Optional[str] = Field(None, description="Estado (opcional)")
    cp: Optional[str] = Field(None, description="Código Postal (opcional)")
    
    sexo: Optional[str] = Field(None, description="Sexo (opcional)")
    estado_civil: Optional[str] = Field(None, description="Estado civil (opcional)")
    grado_estudios: Optional[str] = Field(None, description="Grado de estudios (opcional)")


    fecha_nacimiento: Optional[str] = Field(None, description="Fecha de nacimiento (opcional)")
    fecha_alta: Optional[str] = Field(None, description="Fecha de alta (opcional)")
    foto_path: Optional[str] = Field(None, description="Ubicación de la imagen (opcional)")
    id_empleado: Optional[int] = None
    activo: Optional[int] = None


class DeleteFotoRequest(BaseModel):
    path: str


class ReportTelegramPayload(BaseModel):
    chat_id: Optional[str] = Field(
        default=None, description="Si se omite, usa TELEGRAM_CHAT_ID del servidor"
    )
    message: str = Field(default="Catalogo de empleados")
    filters: Dict[str, Any] = Field(default_factory=dict)
    format: str = Field(default="pdf")  # "pdf" | "csv" | "both"
    limit: Optional[int] = None
