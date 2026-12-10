import axios from "axios";
import type { AuthResponse } from "../../types/auth";

const authBaseURL =
  import.meta.env.VITE_AUTH_API_URL || "http://localhost:8001";

export const authClient = axios.create({
  baseURL: authBaseURL,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

export const aiClient = axios.create({
  baseURL: import.meta.env.VITE_AI_ASSISTANT_API_URL || "http://localhost:8000",
});

export const biClient = axios.create({
  baseURL: import.meta.env.VITE_BI_API_URL || "http://localhost:8002",
});

export const etlClient = axios.create({
  baseURL: import.meta.env.VITE_ETL_API_URL || "http://localhost:8003",
});

let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

for (const client of [authClient, aiClient, biClient, etlClient]) {
  client.interceptors.request.use((config) => {
    if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
    return config;
  });
}

let refreshRequest: Promise<string | null> | null = null;
const retriedRequests = new WeakSet<object>();

for (const client of [aiClient, biClient, etlClient]) {
  client.interceptors.response.use(
    (response) => response,
    async (error: unknown) => {
      if (!axios.isAxiosError(error) || error.response?.status !== 401) {
        return Promise.reject(error);
      }
      const request = error.config;
      if (!request || request.headers.Authorization === undefined) {
        return Promise.reject(error);
      }
      if (retriedRequests.has(request)) return Promise.reject(error);
      retriedRequests.add(request);

      refreshRequest ??= authClient
        .post<AuthResponse>("/api/v1/auth/refresh")
        .then((response) => {
          setAccessToken(response.data.access_token);
          return response.data.access_token;
        })
        .catch(() => {
          setAccessToken(null);
          window.dispatchEvent(new Event("datamind:session-expired"));
          return null;
        })
        .finally(() => {
          refreshRequest = null;
        });

      const token = await refreshRequest;
      if (!token) return Promise.reject(error);
      request.headers.Authorization = `Bearer ${token}`;
      return client(request);
    },
  );
}
