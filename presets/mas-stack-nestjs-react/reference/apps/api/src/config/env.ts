import { z } from "zod";

/** Días de archivos rotados que se conservan si LOG_FILE_RETENTION_DAYS viene vacío. */
export const DEFAULT_LOG_FILE_RETENTION_DAYS = 14;

const DEFAULT_LOGIN_THROTTLE_LIMIT = 1000;
/** Requests per minute and client IP on credential routes (`SensitiveThrottle("credentials")`, the login). */
const DEFAULT_LOGIN_IP_THROTTLE_LIMIT = 10;
/** Failed logins per account inside the window that lock the account for the cooldown. */
const DEFAULT_LOGIN_LOCKOUT_THRESHOLD = 5;
const DEFAULT_LOGIN_LOCKOUT_WINDOW_SECONDS = 900;
const DEFAULT_LOGIN_LOCKOUT_COOLDOWN_SECONDS = 900;

export type AppEnv = {
  DATABASE_URL: string;
  JWT_ACCESS_SECRET: string;
  JWT_REFRESH_SECRET: string;
  CSRF_SECRET: string;
  isCookieSecure: boolean;
  LOGIN_THROTTLE_LIMIT: number;
  LOGIN_IP_THROTTLE_LIMIT: number;
  LOGIN_LOCKOUT_THRESHOLD: number;
  LOGIN_LOCKOUT_WINDOW_SECONDS: number;
  LOGIN_LOCKOUT_COOLDOWN_SECONDS: number;
  PORT: number;
  CORS_ORIGIN: string;
  TRUST_PROXY: string;
  LOG_LEVEL: string;
  NODE_ENV: string;
  LOG_FILE: string;
  LOG_FILE_RETENTION_DAYS: number;
};

/** MCP HTTP stays off unless the process opts in. Projects without tools leave it unset. */
export function mcpEnabled(source: NodeJS.ProcessEnv = process.env): boolean {
  const value = source["MCP_ENABLED"];
  return value === "true" || value === "1";
}

function requiredText(value: string | undefined, name: string): string {
  if (typeof value !== "string" || value.length === 0) {
    throw new Error(
      `Missing ${name}. Add the variable to the config module and .env.example.`,
    );
  }
  return value;
}

function optionalNumber(value: string | undefined, fallback: number, name: string): number {
  if (value === undefined || value.trim() === "") return fallback;
  const parsed = z.number().int().nonnegative().safeParse(Number(value));
  if (!parsed.success) {
    throw new Error(
      `Invalid ${name}. Add the variable to the config module and .env.example.`,
    );
  }
  return parsed.data;
}

/** Like optionalNumber, but 0 is rejected: a lockout or a credential limit of 0 would turn the control off. */
function optionalPositive(value: string | undefined, fallback: number, name: string): number {
  const parsed = optionalNumber(value, fallback, name);
  if (parsed < 1) {
    throw new Error(`Invalid ${name}. Use a positive integer in the config module and .env.example.`);
  }
  return parsed;
}

/** Cookies are Secure (with the __Host- prefix) unless local HTTP development turns them off. */
function optionalFlag(value: string | undefined, isOnByDefault: boolean, name: string): boolean {
  if (value === undefined || value.trim() === "") return isOnByDefault;
  if (value === "true" || value === "1") return true;
  if (value === "false" || value === "0") return false;
  throw new Error(
    `Invalid ${name}. Use true or false in the config module and .env.example.`,
  );
}

/** The only product helper that reads the environment. Callers use ConfigService. */
export function readAppEnv(source: NodeJS.ProcessEnv = process.env): AppEnv {
  const databaseUrl = source["DATABASE_URL"];
  const accessSecret = source["JWT_ACCESS_SECRET"];
  const refreshSecret = source["JWT_REFRESH_SECRET"];
  const csrfSecret = source["CSRF_SECRET"];
  const cookieSecure = source["COOKIE_SECURE"];
  const throttle = source["LOGIN_THROTTLE_LIMIT"];
  const ipThrottle = source["LOGIN_IP_THROTTLE_LIMIT"];
  const lockoutThreshold = source["LOGIN_LOCKOUT_THRESHOLD"];
  const lockoutWindow = source["LOGIN_LOCKOUT_WINDOW_SECONDS"];
  const lockoutCooldown = source["LOGIN_LOCKOUT_COOLDOWN_SECONDS"];
  const port = source["PORT"];
  const corsOrigin = source["CORS_ORIGIN"];
  const trustProxy = source["TRUST_PROXY"];
  const logLevel = source["LOG_LEVEL"];
  const nodeEnv = source["NODE_ENV"];
  const logFile = source["LOG_FILE"];
  const logRetention = source["LOG_FILE_RETENTION_DAYS"];
  return {
    DATABASE_URL: requiredText(databaseUrl, "DATABASE_URL"),
    JWT_ACCESS_SECRET: requiredText(accessSecret, "JWT_ACCESS_SECRET"),
    JWT_REFRESH_SECRET: requiredText(refreshSecret, "JWT_REFRESH_SECRET"),
    CSRF_SECRET: requiredText(csrfSecret, "CSRF_SECRET"),
    isCookieSecure: optionalFlag(cookieSecure, true, "COOKIE_SECURE"),
    LOGIN_THROTTLE_LIMIT: optionalNumber(throttle, DEFAULT_LOGIN_THROTTLE_LIMIT, "LOGIN_THROTTLE_LIMIT"),
    LOGIN_IP_THROTTLE_LIMIT: optionalPositive(ipThrottle, DEFAULT_LOGIN_IP_THROTTLE_LIMIT, "LOGIN_IP_THROTTLE_LIMIT"),
    LOGIN_LOCKOUT_THRESHOLD: optionalPositive(lockoutThreshold, DEFAULT_LOGIN_LOCKOUT_THRESHOLD, "LOGIN_LOCKOUT_THRESHOLD"),
    LOGIN_LOCKOUT_WINDOW_SECONDS: optionalPositive(lockoutWindow, DEFAULT_LOGIN_LOCKOUT_WINDOW_SECONDS, "LOGIN_LOCKOUT_WINDOW_SECONDS"),
    LOGIN_LOCKOUT_COOLDOWN_SECONDS: optionalPositive(lockoutCooldown, DEFAULT_LOGIN_LOCKOUT_COOLDOWN_SECONDS, "LOGIN_LOCKOUT_COOLDOWN_SECONDS"),
    PORT: optionalNumber(port, 0, "PORT"),
    CORS_ORIGIN: typeof corsOrigin === "string" ? corsOrigin : "",
    TRUST_PROXY: typeof trustProxy === "string" ? trustProxy : "",
    LOG_LEVEL: typeof logLevel === "string" && logLevel.length > 0 ? logLevel : "info",
    NODE_ENV: typeof nodeEnv === "string" && nodeEnv.length > 0 ? nodeEnv : "development",
    LOG_FILE: typeof logFile === "string" ? logFile.trim() : "",
    LOG_FILE_RETENTION_DAYS: optionalNumber(logRetention, DEFAULT_LOG_FILE_RETENTION_DAYS, "LOG_FILE_RETENTION_DAYS"),
  };
}
