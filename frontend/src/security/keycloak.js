import Keycloak from "keycloak-js";

// Configuración exacta según tu Docker y el Client
const keycloakConfig = {
  url: "http://localhost:8080", // La URL de Keycloak
  realm: "gestion-tfg",         
  clientId: "tfg-frontend",     
};

const keycloak = new Keycloak(keycloakConfig);

export default keycloak;