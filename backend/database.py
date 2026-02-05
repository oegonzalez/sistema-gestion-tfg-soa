from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
import os

# Intentamos leer la URL de la variable de entorno (ideal para Docker)
# Si no existe, usamos una por defecto para local (localhost)
# NOTA: En Docker, el host debe ser el nombre del servicio de la BD (ej. 'postgres_db'), no localhost.
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/tfg_db")

# Creamos el motor
engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependencia para inyectar la sesión en los endpoints
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()