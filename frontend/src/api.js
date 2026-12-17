import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const errorMessage = (e) =>
  e.response?.data?.detail && typeof e.response.data.detail === "string"
    ? e.response.data.detail
    : "Une erreur est survenue. Vérifie ta connexion et réessaie.";

export const photoUrl = (path) => (path ? `${API_URL}${path}` : null);

export const money = (l) =>
  l.currency === "USD"
    ? `${l.price.toLocaleString("fr-FR")} $`
    : `${l.price.toLocaleString("fr-FR")} FC`;


export const whatsappLink = (phone, text) => {
  let digits = phone.replace(/\D/g, "");
  if (digits.startsWith("0")) digits = "243" + digits.slice(1);
  return `https://wa.me/${digits}?text=${encodeURIComponent(text)}`;
};

export default api;
