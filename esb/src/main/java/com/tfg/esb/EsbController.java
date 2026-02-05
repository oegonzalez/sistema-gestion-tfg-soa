package com.tfg.esb;

import org.apache.camel.ProducerTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import javax.servlet.http.HttpServletRequest;
import java.io.InputStream;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.Map;
import com.fasterxml.jackson.databind.ObjectMapper;

@RestController
@CrossOrigin(origins = "*", allowedHeaders = "*", methods = {RequestMethod.GET, RequestMethod.POST, RequestMethod.PUT, RequestMethod.DELETE, RequestMethod.OPTIONS, RequestMethod.PATCH})
public class EsbController {

    @Autowired
    private ProducerTemplate producerTemplate;
    @Autowired
    private ObjectMapper mapper;

    @RequestMapping(value = "/**", method = {RequestMethod.GET, RequestMethod.POST, RequestMethod.PUT, RequestMethod.DELETE, RequestMethod.PATCH})
    public ResponseEntity<Object> proxyAll(HttpServletRequest request, HttpMethod method) {
        return handleProxy(request, method);
    }

    private ResponseEntity<Object> handleProxy(HttpServletRequest request, HttpMethod method) {
        try {
            String requestUri = request.getRequestURI();

            // Health Check
            if (requestUri.equals("/") || requestUri.startsWith("/error")) {
                return ResponseEntity.ok("ESB Gateway Operativo");
            }

            // --- ENRUTAMIENTO INTELIGENTE ---
            // Decidimos a qué microservicio llamar según el prefijo de la URL
            
            StringBuilder targetUrl;

            // CASO 1: Servicio de Reporting
            if (requestUri.startsWith("/reporting")) {
                // Quitamos "/reporting" para que coincida con las rutas de api.py
                String pathReal = requestUri.substring("/reporting".length());
                // Apuntamos al contenedor de reporting puerto 8000 (interno)
                targetUrl = new StringBuilder("http://tfg-backend-reporting:8000" + pathReal);
                
                // Debug opcional para ver que redirige bien
                System.out.println("[ESB] Redirigiendo a REPORTING: " + targetUrl);
            } 
            // CASO 2: Servicio Core (Por defecto)
            else {
                // Apuntamos al contenedor core puerto 8000 (interno)
                targetUrl = new StringBuilder("http://tfg-backend-core:8000" + requestUri);
            }
            // 

            String queryString = request.getQueryString();
            if (queryString != null) {
                targetUrl.append("?").append(queryString);
            }

            Map<String, Object> headers = new HashMap<>();
            
            // Cabeceras especiales para Camel
            headers.put("TargetUrl", targetUrl.toString());
            headers.put(org.apache.camel.Exchange.HTTP_METHOD, method.name());

            // --- COPIADO DE CABECERAS (CRÍTICO PARA ARCHIVOS) ---
            Enumeration<String> headerNames = request.getHeaderNames();
            while (headerNames.hasMoreElements()) {
                String name = headerNames.nextElement();
                String value = request.getHeader(name);

                if ("host".equalsIgnoreCase(name)) continue;
                if ("content-length".equalsIgnoreCase(name)) continue;

                headers.put(name, value);
            }

            if (request.getContentType() != null && request.getContentType().contains("multipart")) {
                System.out.println("[ESB] Subida de archivo detectada.");
                System.out.println("   -> Content-Type: " + request.getContentType());
                System.out.println("   -> Target: " + targetUrl);
            }

            // Leemos el stream crudo 
            InputStream bodyStream = request.getInputStream();

            // Enviamos a Camel
            // Mantenemos Object.class 
            //Object response = producerTemplate.requestBodyAndHeaders("direct:forwardToBackend", bodyStream, headers, Object.class);

            // 1. OBTENER RESPUESTA CRUDA (Como String)
            // Pedimos a Camel que nos devuelva el body como texto
            String rawResponse = producerTemplate.requestBodyAndHeaders("direct:forwardToBackend", bodyStream, headers, String.class);

            // 2. LOGICA DE MAPEO 
            try {
                // Intentamos convertir el texto a un Mapa (JSON Object)
                // Esto nos permite tocar los campos uno a uno.
                if (rawResponse != null && rawResponse.trim().startsWith("{")) {
                    
                    Map<String, Object> jsonMap = mapper.readValue(rawResponse, Map.class);

                    // --- ZONA DE TRANSFORMACIÓN SOA ---
                    
                    
                    // Normalizamos asegurando que siempre haya un campo "version_api"
                    if (!jsonMap.containsKey("version_api")) {
                        jsonMap.put("version_api", "v1.0-SOA"); 
                    }

                    /* *
                     * Si el microservicio cambiara 'nombre' por 'full_name', haríamos:
                     * if (jsonMap.containsKey("full_name")) {
                     * jsonMap.put("nombre", jsonMap.get("full_name"));
                     * jsonMap.remove("full_name");
                     * }
                     */
                    // ----------------------------------

                    // Volver a convertir a texto para el Frontend
                    String mappedResponse = mapper.writeValueAsString(jsonMap);
                    
                    return ResponseEntity.ok(mappedResponse);
                }
            } catch (Exception e) {
                // Si no es un JSON o falla algo, devolvemos el original
                // para que el sistema nunca se rompa.
                System.out.println("[ESB WARN] No se pudo mapear la respuesta: " + e.getMessage());
            }

            // Si no hubo transformación (o era un PDF/Archivo), devolvemos el original
            return ResponseEntity.ok(rawResponse);

        } catch (Exception e) {
            e.printStackTrace();
            return ResponseEntity.status(500)
                .body("{\"error\": \"Error interno en Gateway: " + e.getMessage() + "\"}");
        }
    }
}