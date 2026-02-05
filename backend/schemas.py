from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# Datos comunes
class TFGBase(BaseModel):
    titulo: str
    descripcion: Optional[str] = None
    area: str
    palabras_clave: Optional[str] = None
    carrera: Optional[str] = None

# Datos necesarios para CREAR (lo que envía el usuario)
class TFGCreate(TFGBase):
    pass

# Datos completos para RESPONDER (lo que devuelve la API)
class TFGResponse(TFGBase):
    id: int
    estado: str
    alumno_id: str
    tutor_id: Optional[str] = None
    fecha_creacion: datetime

    class Config:
        from_attributes = True


# --- Esquema para asignar Tutor ---
class AsignarTutor(BaseModel):
    tutor_id: str

# Opcion de editar
class TFGUpdate(BaseModel):
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    area: Optional[str] = None
    carrera: Optional[str] = None
    palabras_clave: Optional[str] = None
    estado: Optional[str] = None  

# --- Esquema para asignar Tribunal ---
class AsignarTribunal(BaseModel):
    presidente_id: str
    secretario_id: str
    vocal_id: str
    fecha_defensa: Optional[datetime] = None


# --- ESQUEMAS DE EVALUACIÓN ---

# 1. RÚBRICA (Para crear criterios)
class RubricaCreate(BaseModel):
    carrera: str
    criterio: str
    peso: float # Debe ser 0.2, 0.5, etc.
    descripcion: Optional[str] = None

class RubricaResponse(RubricaCreate):
    id: int
    class Config:
        from_attributes = True

# 2. EVALUACIÓN (Lo que envía el tribunal)
class NotaItem(BaseModel):
    rubrica_id: int
    nota: float # Del 0 al 10
    comentario: Optional[str] = ""

class EvaluacionCreate(BaseModel):
    notas: List[NotaItem] # Enviamos todas las notas de golpe

# 3. RESULTADO FINAL (Para ver la media)
class ResultadoTFG(BaseModel):
    tfg_id: int
    nota_final: float
    estado: str
    detalles: List[dict]