# ETAPA 1: Construcción (Usamos Maven con Eclipse Temurin 11)
FROM maven:3.9.6-eclipse-temurin-11 AS build
WORKDIR /app

# Copiamos solo el pom.xml primero para cachear dependencias
COPY pom.xml .
RUN mvn dependency:go-offline -B

# Copiamos el código fuente
COPY src ./src

# Compilamos y empaquetamos (.jar)
RUN mvn clean package -DskipTests

# ETAPA 2: Ejecución (Usamos Eclipse Temurin 11 JRE ligero)
FROM eclipse-temurin:11-jre
WORKDIR /app

# Copiamos el .jar generado en la etapa anterior
COPY --from=build /app/target/*.jar app.jar

# Exponemos el puerto del ESB
EXPOSE 8090

# Comando de arranque
ENTRYPOINT ["java", "-jar", "app.jar"]