# /backend/reporting/Dockerfile

# 1. Base ligera de Python
FROM python:3.9-slim

# 2. Configuración para logs y pyc
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 3. Carpeta de trabajo
WORKDIR /app

# 4. Instalar dependencias del sistema (necesarias para ReportLab Y AHORA POSTGRES)
# AÑADIMOS: libpq-dev gcc (para compilar psycopg2)
RUN apt-get update && apt-get install -y \
    libpango-1.0-0 libpangoft2-1.0-0 \
    libpq-dev gcc \
    && apt-get clean

# 5. Instalar librerías Python
COPY requirements.txt .
# AÑADIMOS: sqlalchemy psycopg2-binary
RUN pip install --no-cache-dir fastapi uvicorn reportlab jinja2 httpx sqlalchemy psycopg2-binary

# 6. Copiar código
COPY . .

# 7. Exponer puerto
EXPOSE 8000

# 8. Arrancar
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]