import axios from "axios";
import router from "../router"; // careful: router file exports default (circular import okay for redirect only)

const api = axios.create({
  baseURL: "/api", // uses Vite proxy
  timeout: 10000,
  headers: { "Content-Type": "application/json" }
});

// attach token from localStorage to every request
api.interceptors.request.use(config => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
}, err => Promise.reject(err));

// global response handler for 401 (unauthorized)
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response && err.response.status === 401) {
      // token invalid or expired — clear and redirect to login
      localStorage.removeItem("access_token");
      try { router.push({ name: "Login" }); } catch (e) { /* ignore if router not available */ }
    }
    return Promise.reject(err);
  }
);

export default api;