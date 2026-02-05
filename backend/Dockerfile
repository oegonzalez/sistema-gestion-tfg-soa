# Dockerfile para el Backend (API Python)

# 1. Usamos una imagen ligera de Python
FROM python:3.9-slim

# 2. Evitamos que Python genere archivos .pyc y bufferee la salida (bueno para logs)
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 3. Directorio de trabajo dentro del contenedor
WORKDIR /app

# 4. Instalamos las dependencias del sistema necesarias para psycopg2 (Postgres)
RUN apt-get update \
    && apt-get install -y gcc python3-dev libpq-dev libmagic1 libmagic-dev \
    && apt-get clean

# 5. Copiamos los requisitos e instalamos
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copiamos el resto del código
COPY . .

# 7. Exponemos el puerto
EXPOSE 8000

# 8. Comando para arrancar la app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]