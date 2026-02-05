import axios from "axios"; // <--- Importa axios directamente

export const fileService = {
  uploadFile: async (tfgId, archivo, tipoEntrega = "todos", comentario = "") => {
    
    // 1. Preparamos el FormData
    const formData = new FormData();
    formData.append("archivo", archivo);
    formData.append("tipo_entrega", tipoEntrega);
    if (comentario) formData.append("comentario", comentario);

    // 2. Recuperamos el token (ajusta la clave si no se llama 'token' en tu localStorage)
    const token = localStorage.getItem("token") || localStorage.getItem("access_token");

    console.log("🚀 Intentando subida DIRECTA al Backend (Puerto 8000)...");

    // 3. Petición Directa (Saltando ESB y Saltando axiosConfig)
    const response = await axios.post(`http://localhost:8000/tfgs/${tfgId}/subir-archivo`, formData, {
      headers: {
        "Authorization": `Bearer ${token}`, // Necesario porque main.py tiene seguridad
        "Content-Type": "multipart/form-data" // Al usar axios limpio, esto suele funcionar mejor explícito o undefined
      }
    });
    
    return response.data;
  },

  // Ver historial de versiones
  getVersions: async (tfgId) => {
    const response = await api.get(`/tfgs/${tfgId}/versiones`);
    return response.data;
  },

  // Descargar una versión específica
  downloadVersion: async (tfgId, version, nombreArchivo) => {
    const response = await api.get(`/tfgs/${tfgId}/versiones/${version}/descargar`, {
      responseType: 'blob',
    });
    
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', nombreArchivo || `entrega_v${version}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  }
};