package com.tfg.esb;

import org.apache.camel.Exchange;
import org.apache.camel.builder.RouteBuilder;
import org.springframework.stereotype.Component;

@Component
public class TfgRouter extends RouteBuilder {

    @Override
    public void configure() throws Exception {
        
        // Habilitamos StreamCaching para manejar archivos grandes sin llenar la RAM
        getContext().setStreamCaching(true);
        getContext().getStreamCachingStrategy().setSpoolThreshold(64 * 1024); // 64KB en RAM, resto a disco temporal
        getContext().getStreamCachingStrategy().setBufferSize(16 * 1024);

        // Manejo de excepciones globales
        onException(Exception.class)
            .handled(true)
            .setHeader(Exchange.HTTP_RESPONSE_CODE, constant(500))
            .setBody(simple("{\"error\": \"ESB Error: ${exception.message}\"}"));

        from("direct:forwardToBackend")
            .routeId("BackendProxyRoute")
            // .log("📡 Proxying ${header.CamelHttpMethod} to: ${header.TargetUrl}") // Descomenta si quieres ver logs
            
            .toD("${header.TargetUrl}?bridgeEndpoint=true&throwExceptionOnFailure=false");
    }
}