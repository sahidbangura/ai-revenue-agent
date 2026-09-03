/** Shared API and domain types for frontend/backend alignment (P1 baseline). */

export type HealthStatus = {
  status: "ok";
  service: string;
};

export type ApiError = {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
    correlation_id: string;
  };
};

export type PublicAppEnv = "development" | "test" | "staging" | "production";
