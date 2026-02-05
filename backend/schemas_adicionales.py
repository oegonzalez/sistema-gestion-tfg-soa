"""
ESQUEMAS ADICIONALES - Ignacio
Esquemas Pydantic para calendario, archivos y tareas asíncronas.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


# ============= ESQUEMAS DE CALENDARIO =============
class EventoCreate(BaseModel):
    """Datos para crear un nuevo evento."""
    tipo: str = Field(..., description="DEFENSA, REUNION, ENTREGA, DISPONIBILIDAD")
    titulo: str = Field(..., max_length=200)
    descripcion: Optional[str] = None
    
    fecha_inicio: datetime
    fecha_fin: datetime
    
    ubicacion: Optional[str] = None
    tfg_id: Optional[int] = None
    participantes: List[str] = Field(default_factory=list, description="Lista de IDs de usuarios")
    
    @validator('fecha_fin')
    def validar_fechas(cls, fecha_fin, values):
        if 'fecha_inicio' in values and fecha_fin <= values['fecha_inicio']:
            raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')
        return fecha_fin
    
    @validator('tipo')
    def validar_tipo(cls, tipo):
        tipos_validos = ["DEFENSA", "REUNION", "ENTREGA", "DISPONIBILIDAD"]
        if tipo.upper() not in tipos_validos:
            raise ValueError(f'Tipo debe ser uno de: {tipos_validos}')
        return tipo.upper()


class EventoUpdate(BaseModel):
    """Datos para actualizar un evento existente."""
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    ubicacion: Optional[str] = None
    estado: Optional[str] = None


class EventoResponse(BaseModel):
    """Respuesta con datos completos de un evento."""
    id: int
    tipo: str
    titulo: str
    descripcion: Optional[str]
    
    fecha_inicio: datetime
    fecha_fin: datetime
    
    ubicacion: Optional[str]
    tfg_id: Optional[int]
    participantes: Optional[str]
    estado: str
    
    creado_por: Optional[str]
    fecha_creacion: datetime
    
    class Config:
        from_attributes = True


class VerificarDisponibilidadRequest(BaseModel):
    """Petición para verificar disponibilidad de tribunal."""
    presidente_id: str
    secretario_id: str
    vocal_id: str
    fecha_inicio: datetime
    fecha_fin: datetime


class VerificarDisponibilidadResponse(BaseModel):
    """Respuesta de verificación de disponibilidad."""
    disponible: bool
    conflictos: dict = Field(default_factory=dict)


class SugerenciaFechaRequest(BaseModel):
    """Petición para sugerir fechas disponibles."""
    participantes: List[str]
    fecha_preferida: datetime
    duracion_minutos: int = Field(default=120, ge=30, le=480)
    dias_busqueda: int = Field(default=14, ge=1, le=60)


class SlotDisponible(BaseModel):
    """Slot de tiempo disponible."""
    inicio: datetime
    fin: datetime
    dia: str


# ============= ESQUEMAS DE ARCHIVOS =============
class SubirArchivoRequest(BaseModel):
    """Metadatos para la subida de un archivo."""
    tfg_id: int
    tipo_entrega: str = Field(default="todos", description="documento, codigo, dataset, presentacion")
    comentario: Optional[str] = None


class ValidacionArchivoResponse(BaseModel):
    """Resultado de la validación de un archivo."""
    valido: bool
    errores: List[str] = Field(default_factory=list)
    advertencias: List[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class EntregaResponse(BaseModel):
    """Respuesta con datos de una entrega."""
    id: int
    tfg_id: int
    ruta_archivo: str
    nombre_original: str
    tipo_archivo: str
    version: int
    fecha_entrega: datetime
    
    class Config:
        from_attributes = True


class VersionInfo(BaseModel):
    """Información de una versión de entrega."""
    version: int
    nombre: str
    tipo: str
    fecha: datetime
    ruta: str


class HistorialVersionesResponse(BaseModel):
    """Historial de versiones de un TFG."""
    tfg_id: int
    total_versiones: int
    versiones: List[VersionInfo]


# ============= ESQUEMAS DE TAREAS ASÍNCRONAS =============
class TareaAsyncResponse(BaseModel):
    """Respuesta al lanzar una tarea asíncrona."""
    task_id: str
    mensaje: str
    estado_url: str = Field(description="URL para consultar el estado")


class EstadoTareaResponse(BaseModel):
    """Estado de una tarea asíncrona."""
    task_id: str
    estado: str  # PENDING, STARTED, SUCCESS, FAILURE, RETRY
    info: dict = Field(default_factory=dict)
    completado: bool
    exitoso: Optional[bool] = None


class IniciarValidacionAsyncRequest(BaseModel):
    """Petición para validar archivo de forma asíncrona."""
    archivo_id: int


class GenerarInformeAsyncRequest(BaseModel):
    """Petición para generar informe de forma asíncrona."""
    tfg_id: int
    tipo_informe: str = Field(..., description="preliminar, consolidado, final")
    
    @validator('tipo_informe')
    def validar_tipo_informe(cls, tipo):
        tipos_validos = ["preliminar", "consolidado", "final"]
        if tipo.lower() not in tipos_validos:
            raise ValueError(f'Tipo debe ser uno de: {tipos_validos}')
        return tipo.lower()


# ============= ESQUEMAS DE NOTIFICACIONES =============
class NotificacionCreate(BaseModel):
    """Crear una notificación."""
    destinatario_id: str
    asunto: str = Field(..., max_length=200)
    mensaje: str
    tipo: str = Field(default="INFO", description="INFO, WARNING, ERROR, SUCCESS")
    
    @validator('tipo')
    def validar_tipo_notificacion(cls, tipo):
        tipos_validos = ["INFO", "WARNING", "ERROR", "SUCCESS"]
        if tipo.upper() not in tipos_validos:
            raise ValueError(f'Tipo debe ser uno de: {tipos_validos}')
        return tipo.upper()
