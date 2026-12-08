import type { AuthResponse, AuthUser } from "../../types/auth";
import { authClient } from "../api/client";

export const authService = {
  async register(input: {
    full_name: string;
    email: string;
    password: string;
  }): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>(
      "/api/v1/auth/register",
      input,
    );
    return response.data;
  },

  async login(input: { email: string; password: string }): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>(
      "/api/v1/auth/login",
      input,
    );
    return response.data;
  },

  async refresh(): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>("/api/v1/auth/refresh");
    return response.data;
  },

  async logout(): Promise<void> {
    await authClient.post("/api/v1/auth/logout");
  },

  async me(): Promise<AuthUser> {
    const response = await authClient.get<AuthUser>("/api/v1/auth/me");
    return response.data;
  },

  async requestPasswordReset(email: string): Promise<void> {
    await authClient.post("/api/v1/auth/forgot-password", { email });
  },

  async resetPassword(token: string, new_password: string): Promise<void> {
    await authClient.post("/api/v1/auth/reset-password", {
      token,
      new_password,
    });
  },
};
