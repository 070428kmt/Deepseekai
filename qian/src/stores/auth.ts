import { create } from "zustand";
import { login as apiLogin } from "../api/client";
import { clearToken, getToken, setToken } from "../api/token";

interface AuthState {
  token: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: getToken(),
  login: async (username, password) => {
    const { token, expires_at } = await apiLogin(username, password);
    setToken(token, expires_at);
    set({ token });
  },
  logout: () => {
    clearToken();
    set({ token: null });
  },
}));