import axios from "axios";

const API_BASE = "/api";

// Axios selects JSON for plain objects and multipart/form-data, including the
// browser-generated boundary, for FormData.
const api = axios.create({
  baseURL: API_BASE,
});

// Certificate API
export const listCertificates = () => api.get("/certs/list");
export const createCertificate = (data) => api.post("/certs/create", data);
export const importCertificate = (formData) => api.post("/certs/import", formData);
export const downloadCertificate = (name) => `${API_BASE}/certs/download/${name}`;
export const deleteCertificate = (name) => api.delete(`/certs/${name}`);

// Sign API
export const signFiles = (formData) => api.post("/sign", formData);
export const downloadSignedFile = (name) => `${API_BASE}/sign/download/${name}`;

// Verify API
export const verifyFiles = (formData) => api.post("/verify", formData);