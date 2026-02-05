from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


# ---  Tabla para las Carreras (Ej: Ing. Informática, Derecho...) ---
class Carrera(Base):
    __tablename__ = "carreras"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)
    codigo = Column(String, unique=True) # Ej: GEI-01
    

# --- Tabla de TFGs ---
class TFG(Base):
    __tablename__ = "tfgs"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, index=True, nullable=False)
    descripcion = Column(Text, nullable=True)
    
    # Relación con Carrera
    area = Column(String, nullable=False) 
    palabras_clave = Column(String, nullable=True)
    carrera = Column(String, default="Ingeniería Informática")
    
    estado = Column(String, default="PROPUESTA") # PROPUESTA, ASIGNADO, DEFENSA
    
    # Asignaciones de Personas (IDs de Keycloak)
    alumno_id = Column(String, index=True, nullable=True)
    tutor_id = Column(String, index=True, nullable=True)
    
    # ---  Tribunal (Guardamos los IDs de los 3 miembros) ---
    presidente_id = Column(String, nullable=True)
    secretario_id = Column(String, nullable=True)
    vocal_id = Column(String, nullable=True)
    
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now())
    fecha_defensa = Column(DateTime(timezone=True), nullable=True)


# --- EVALUACIÓN Y RÚBRICAS (models.py) Ale ---

class Rubrica(Base):
    __tablename__ = "rubricas"

    id = Column(Integer, primary_key=True, index=True)
    carrera = Column(String, index=True, nullable=False) # Para filtrar por carrera
    criterio = Column(String, nullable=False) # Ej: "Calidad de la Memoria"
    peso = Column(Float, nullable=False)      # Ej: 0.4 (40%)
    descripcion = Column(Text, nullable=True) # Explicación para el juez

class Evaluacion(Base):
    __tablename__ = "evaluaciones"

    id = Column(Integer, primary_key=True, index=True)
    tfg_id = Column(Integer, ForeignKey("tfgs.id"), nullable=False)
    rubrica_id = Column(Integer, ForeignKey("rubricas.id"), nullable=False)
    
    # Quién pone la nota (Miembro del tribunal)
    miembro_id = Column(String, nullable=False) 
    
    nota = Column(Float, nullable=False) # Nota de 0 a 10
    comentario = Column(Text, nullable=True)
    
    fecha_evaluacion = Column(DateTime(timezone=True), server_default=func.now())

class Entrega(Base):
    __tablename__ = "entregas"

    id = Column(Integer, primary_key=True, index=True)
    tfg_id = Column(Integer, ForeignKey("tfgs.id"), nullable=False)
    ruta_archivo = Column(String, nullable=False)
    nombre_original = Column(String, nullable=False)
    tipo_archivo = Column(String) 
    version = Column(Integer, nullable=False)
    fecha_entrega = Column(DateTime(timezone=True), server_default=func.now())