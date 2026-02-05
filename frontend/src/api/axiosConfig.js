import axios from "axios";

// 1. Crear una instancia básica apuntando al Backend
const api = axios.create({
  baseURL: "http://localhost:8090", // Puerto del ESB
  headers: {
    "Content-Type": "application/json",
  },
});

// 2. El Interceptor
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

export default api;
