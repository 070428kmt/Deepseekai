import type { ReactElement } from "react";
import { Navigate } from "react-router-dom";
import { getToken } from "../api/token";

export default function RequireAuth({ children }: { children: ReactElement }) {
  return getToken() ? children : <Navigate to="/login" replace />;
}