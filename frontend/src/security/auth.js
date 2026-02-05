// Este archivo nos permite saber quién es el usuario desde cualquier componente
export const getUserInfo = () => {
  const token = localStorage.getItem("token");
  if (!token) return { nombre: "", roles: [], id: null };

  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));
    
    const decoded = JSON.parse(jsonPayload);
    return {
      nombre: decoded.preferred_username || "Usuario",
      roles: decoded.realm_access?.roles || [],
      id: decoded.sub // El ID único del usuario en Keycloak
    };
  } catch (e) {
    console.error("Error decodificando token en auth.js", e);
    return { nombre: "", roles: [], id: null };
  }
};

export const isAdmin = () => {
    const { roles } = getUserInfo();
    return roles.includes("admin_presidente");
};