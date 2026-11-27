export const WEB_BASE_URL = process.env.E2E_WEB_BASE_URL || "http://localhost:5173";
export const API_BASE_URL = process.env.E2E_API_BASE_URL || "http://localhost:8000";

function requiredEnv(name: "E2E_OWNER_EMAIL" | "E2E_OWNER_PASSWORD"): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`${name} must be set before running Playwright tests`);
  }
  return value;
}

export const OWNER_EMAIL = requiredEnv("E2E_OWNER_EMAIL");
export const OWNER_PASSWORD = requiredEnv("E2E_OWNER_PASSWORD");
