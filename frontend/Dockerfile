# frontend/Dockerfile

# 1. Imagen base ligera
FROM node:20-alpine

# 2. Directorio de trabajo
WORKDIR /app

# 3. Copiar dependencias (aprovechando caché)
COPY package*.json ./

# 4. Instalar
RUN npm install

# 5. Copiar código fuente
COPY . .

# 6. Exponer puerto (documentación para Docker)
EXPOSE 5173

# 7. Comando de arranque SIMPLE
# Al haber configurado vite.config.js, esto ya abre el puerto correctamente
CMD ["npm", "run", "dev"]