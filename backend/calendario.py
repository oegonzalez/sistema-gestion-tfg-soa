"""
MÓDULO DE CALENDARIO - Ignacio
Sistema de gestión de eventos con validación de conflictos.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, and_, or_
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from database import Base


# ============= MODELO DE EVENTO =============
class Evento(Base):
    """
    Tabla para almacenar eventos del calendario:
    - Defensas de TFG
    - Reuniones con tutores
    - Fechas límite de entregas
    - Disponibilidad de tribunales
    """
    __tablename__ = "eventos"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Tipo de evento
    tipo = Column(String, nullable=False)  # "DEFENSA", "REUNION", "ENTREGA", "DISPONIBILIDAD"
    titulo = Column(String, nullable=False)
    descripcion = Column(Text, nullable=True)
    
    # Fechas
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=False)
    
    # Ubicación (sala, aula, etc.)
    ubicacion = Column(String, nullable=True)
    
    # Relaciones
    tfg_id = Column(Integer, ForeignKey("tfgs.id"), nullable=True)  # Si es defensa/reunión de un TFG
    
    # Participantes (IDs de Keycloak separados por comas)
    participantes = Column(String, nullable=True)  # "user1,user2,user3"
    
    # Estado
    estado = Column(String, default="PROGRAMADO")  # PROGRAMADO, COMPLETADO, CANCELADO
    
    # Metadata
    creado_por = Column(String, nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), server_default='now()')


# ============= VALIDADOR DE CONFLICTOS =============
class ValidadorCalendario:
    """
    Motor de validación de conflictos del calendario.
    Previene solapamientos y valida disponibilidad.
    """
    
    @staticmethod
    def verificar_conflicto_persona(
        db: Session,
        persona_id: str,
        fecha_inicio: datetime,
        fecha_fin: datetime,
        evento_id_excluir: Optional[int] = None
    ) -> List[Evento]:
        """
        Verifica si una persona tiene conflictos en el rango de fechas dado.
        
        Args:
            persona_id: ID del usuario (Keycloak)
            fecha_inicio: Inicio del nuevo evento
            fecha_fin: Fin del nuevo evento
            evento_id_excluir: ID del evento a excluir (útil para actualizaciones)
            
        Returns:
            Lista de eventos en conflicto
        """
        query = db.query(Evento).filter(
            # La persona está en la lista de participantes
            Evento.participantes.like(f"%{persona_id}%"),
            
            # El evento no está cancelado
            Evento.estado != "CANCELADO",
            
            # Conflicto de horarios: los eventos se solapan si:
            # (inicio_nuevo < fin_existente) AND (fin_nuevo > inicio_existente)
            Evento.fecha_inicio < fecha_fin,
            Evento.fecha_fin > fecha_inicio
        )
        
        # Excluir el evento actual si estamos actualizando
        if evento_id_excluir:
            query = query.filter(Evento.id != evento_id_excluir)
            
        return query.all()
    
    
    @staticmethod
    def verificar_conflicto_sala(
        db: Session,
        ubicacion: str,
        fecha_inicio: datetime,
        fecha_fin: datetime,
        evento_id_excluir: Optional[int] = None
    ) -> List[Evento]:
        """
        Verifica si una sala está ocupada en el rango de fechas dado.
        """
        query = db.query(Evento).filter(
            Evento.ubicacion == ubicacion,
            Evento.estado != "CANCELADO",
            Evento.fecha_inicio < fecha_fin,
            Evento.fecha_fin > fecha_inicio
        )
        
        if evento_id_excluir:
            query = query.filter(Evento.id != evento_id_excluir)
            
        return query.all()
    
    
    @staticmethod
    def verificar_disponibilidad_tribunal(
        db: Session,
        presidente_id: str,
        secretario_id: str,
        vocal_id: str,
        fecha_inicio: datetime,
        fecha_fin: datetime
    ) -> dict:
        """
        Verifica si todos los miembros del tribunal están disponibles.
        
        Returns:
            dict con la estructura:
            {
                "disponible": bool,
                "conflictos": {
                    "presidente": [eventos...],
                    "secretario": [eventos...],
                    "vocal": [eventos...]
                }
            }
        """
        conflictos = {
            "presidente": ValidadorCalendario.verificar_conflicto_persona(
                db, presidente_id, fecha_inicio, fecha_fin
            ),
            "secretario": ValidadorCalendario.verificar_conflicto_persona(
                db, secretario_id, fecha_inicio, fecha_fin
            ),
            "vocal": ValidadorCalendario.verificar_conflicto_persona(
                db, vocal_id, fecha_inicio, fecha_fin
            )
        }
        
        # Está disponible si NINGUNO tiene conflictos
        disponible = not any(
            len(conflictos[rol]) > 0 
            for rol in ["presidente", "secretario", "vocal"]
        )
        
        return {
            "disponible": disponible,
            "conflictos": {
                k: [{"id": e.id, "titulo": e.titulo, "inicio": e.fecha_inicio} for e in v]
                for k, v in conflictos.items() if v
            }
        }
    
    
    @staticmethod
    def sugerir_fechas_disponibles(
        db: Session,
        participantes: List[str],
        fecha_preferida: datetime,
        duracion_minutos: int = 120,
        dias_busqueda: int = 14
    ) -> List[dict]:
        """
        Sugiere franjas horarias donde todos los participantes están disponibles.
        
        Args:
            participantes: Lista de IDs de usuarios
            fecha_preferida: Fecha a partir de la cual buscar
            duracion_minutos: Duración del evento en minutos
            dias_busqueda: Cuántos días buscar hacia adelante
            
        Returns:
            Lista de slots disponibles con formato:
            [
                {"inicio": datetime, "fin": datetime, "dia": "Lunes 15"},
                ...
            ]
        """
        sugerencias = []
        duracion = timedelta(minutes=duracion_minutos)
        
        # Horarios de trabajo: 9:00 - 18:00
        hora_inicio_dia = 9
        hora_fin_dia = 18
        
        # Buscar día por día
        fecha_actual = fecha_preferida.replace(hour=hora_inicio_dia, minute=0, second=0)
        fecha_limite = fecha_actual + timedelta(days=dias_busqueda)
        
        while fecha_actual < fecha_limite:
            # Solo días laborables (lunes a viernes)
            if fecha_actual.weekday() < 5:
                # Probar franjas de 30 minutos
                hora_slot = fecha_actual.replace(hour=hora_inicio_dia)
                
                while hora_slot.hour < hora_fin_dia:
                    slot_fin = hora_slot + duracion
                    
                    # Verificar si TODOS los participantes están libres
                    conflictos = [
                        ValidadorCalendario.verificar_conflicto_persona(
                            db, persona_id, hora_slot, slot_fin
                        )
                        for persona_id in participantes
                    ]
                    
                    # Si nadie tiene conflictos, es un slot válido
                    if all(len(c) == 0 for c in conflictos):
                        sugerencias.append({
                            "inicio": hora_slot,
                            "fin": slot_fin,
                            "dia": hora_slot.strftime("%A %d de %B")
                        })
                    
                    # Siguiente slot (cada 30 min)
                    hora_slot += timedelta(minutes=30)
            
            # Siguiente día
            fecha_actual += timedelta(days=1)
        
        return sugerencias[:10]  # Devolver máximo 10 sugerencias


# ============= UTILIDADES =============
def parsear_participantes(participantes_str: str) -> List[str]:
    """Convierte string "user1,user2,user3" en lista."""
    if not participantes_str:
        return []
    return [p.strip() for p in participantes_str.split(",")]


def serializar_participantes(participantes_list: List[str]) -> str:
    """Convierte lista en string "user1,user2,user3"."""
    return ",".join(participantes_list)
