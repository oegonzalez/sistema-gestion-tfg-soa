from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Optional
import os

# Importamos conexión a BD
from database import get_db, engine
import models 

# Importamos tus generadores
from generador_pdf import (
    crear_informe_preliminar,
    exportar_preliminar_html,
    crear_informe_individual,
    exportar_individual_html,
    crear_acta_consolidada,
    exportar_acta_html,
    crear_justificante_entrega
)

# Aseguramos que las tablas existan en el contexto de Reporting
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Microservicio Reporting (Full)",
    description="API híbrida: Conexión a BD para informes y recepción de datos para justificantes."
)

# --- MODELOS PYDANTIC (Para el Justificante, que sigue usándolos) ---
class DatosJustificante(BaseModel):
    alumno: str
    nombre_archivo_subido: str
    tamano_archivo: str
    hash_verificacion: str

class DatosInforme(BaseModel):
    tfg_id: int
    observaciones: str = ""
    formato: str = "pdf"
    miembro_id: Optional[str] = None

# --- ENDPOINTS ---

@app.get("/")
def home():
    return {"status": "OK", "servicio": "Reporting Service con Acceso a BD 🚀"}

# ==========================================
# 1. INFORMES CONECTADOS A BASE DE DATOS
# ==========================================

# 1.1 INFORME PRELIMINAR (TUTOR)
@app.post("/tutor/informe-preliminar")
def generar_preliminar_db(
    datos: DatosInforme,
    db: Session = Depends(get_db)
):
    # Usamos datos.tfg_id, datos.observaciones, etc.
    tfg = db.query(models.TFG).filter(models.TFG.id == datos.tfg_id).first()
    if not tfg: raise HTTPException(404, "TFG no encontrado en BD")

    info = {
        "alumno": tfg.alumno_id,
        "tutor": tfg.tutor_id,
        "decision": "FAVORABLE",
        "observaciones": datos.observaciones
    }
    nombre_base = f"Preliminar_{tfg.id}"

    if datos.formato == "html":
        ruta = exportar_preliminar_html(f"{nombre_base}.html", info)
        media = "text/html"
    else:
        ruta = crear_informe_preliminar(f"{nombre_base}.pdf", info)
        media = "application/pdf"

    return FileResponse(ruta, media_type=media, filename=os.path.basename(ruta))


@app.post("/tribunal/informe-individual")
def generar_individual_db(
    datos: DatosInforme, 
    db: Session = Depends(get_db)
):
    tfg = db.query(models.TFG).filter(models.TFG.id == datos.tfg_id).first()
    
    notas = db.query(models.Evaluacion).filter(models.Evaluacion.tfg_id == datos.tfg_id, models.Evaluacion.miembro_id == datos.miembro_id).all()
    rubricas = {r.id: r.criterio for r in db.query(models.Rubrica).all()}
    
    lista_eval = [{"criterio": rubricas.get(n.rubrica_id,"?"), "nota": n.nota, "comentario": n.comentario} for n in notas]
    
    info = {
        "alumno": tfg.alumno_id, 
        "miembro_tribunal": datos.miembro_id, 
        "evaluacion": lista_eval,
        "observaciones": datos.observaciones
    }
    nombre = f"Individual_{datos.miembro_id}.{datos.formato}" # Extensión dinámica
    
    if datos.formato == "html":
        ruta = exportar_individual_html(nombre, info)
        media = "text/html"
    else:
        ruta = crear_informe_individual(nombre, info)
        media = "application/pdf"
        
    return FileResponse(ruta, media_type=media, filename=nombre)


#  ENDPOINT DEL ACTA
@app.post("/tribunal/acta-consolidada")
def generar_acta_db(
    datos: DatosInforme, 
    db: Session = Depends(get_db)
):
    tfg = db.query(models.TFG).filter(models.TFG.id == datos.tfg_id).first()
    evaluaciones = db.query(models.Evaluacion).filter(models.Evaluacion.tfg_id == datos.tfg_id).all()
    rubricas = db.query(models.Rubrica).filter(models.Rubrica.carrera == "Ingeniería Informática").all()
    
    mapa_pesos = {r.criterio: r.peso for r in rubricas}
    mapa_ids = {r.id: r.criterio for r in rubricas}
    notas_agrupadas = {}
    for ev in evaluaciones:
        crit = mapa_ids.get(ev.rubrica_id, "X")
        if crit not in notas_agrupadas: notas_agrupadas[crit] = []
        notas_agrupadas[crit].append(ev.nota)
    
    lista_medias = []
    total = sum(mapa_pesos.get(k,0) for k in notas_agrupadas) or 1
    for k, v in notas_agrupadas.items():
        media = sum(v)/len(v)
        lista_medias.append({"criterio": k, "peso": (mapa_pesos.get(k,0)/total)*100, "nota_media": media})

    info = {
        "alumno": tfg.alumno_id, "medias": lista_medias,
        "observaciones": datos.observaciones
    }
    nombre = f"Acta_{tfg.id}.{datos.formato}"
    
    if datos.formato == "html":
        ruta = exportar_acta_html(nombre, info)
        media = "text/html"
    else:
        ruta = crear_acta_consolidada(nombre, info)
        media = "application/pdf"
        
    return FileResponse(ruta, media_type=media, filename=nombre)


# ==========================================
# 2. ENDPOINTS SIN BD (Reciben JSON) 
# ==========================================

# 2.1 JUSTIFICANTE DE ENTREGA 
@app.post("/estudiante/justificante-entrega")
def generar_justificante_pdf(datos: DatosJustificante):
    try:
        nombre_archivo = f"Recibo_{datos.alumno.replace(' ', '_')}.pdf"
        ruta = crear_justificante_entrega(nombre_archivo, datos.dict())
        return FileResponse(path=ruta, filename=nombre_archivo, media_type="application/pdf")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))