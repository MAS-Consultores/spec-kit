import { randomUUID } from "node:crypto";
import { Catch, HttpException, HttpStatus, Logger, type ArgumentsHost, type ExceptionFilter } from "@nestjs/common";
import type { Request, Response } from "express";

/** The only error body the API sends: no stack, no Prisma or internal message. */
export interface ErrorBody {
  code: string;
  message: string;
  requestId: string;
}

interface ErrorOutcome {
  status: number;
  body: ErrorBody;
}

export const REQUEST_ID_HEADER = "X-Request-Id";
const INBOUND_REQUEST_ID = /^[A-Za-z0-9._-]{8,64}$/;
const ERROR_CODE = /^[A-Z][A-Z0-9_]*$/;
const PRISMA_CODE = /^P\d{4}$/;
const FIRST_SERVER_ERROR = 500;
const INTERNAL: Omit<ErrorBody, "requestId"> = { code: "INTERNAL_ERROR", message: "Internal server error." };

// Known Prisma request errors that are the client's doing. Anything else from
// Prisma (connection, query, panic) is a 500 with the generic message.
const PRISMA_CLIENT_ERRORS: Readonly<Record<string, { status: number; code: string; message: string }>> = {
  P2002: { status: HttpStatus.CONFLICT, code: "CONFLICT", message: "The resource already exists." },
  P2025: { status: HttpStatus.NOT_FOUND, code: "NOT_FOUND", message: "The resource was not found." },
};

function requestIdOf(request: Request): string {
  const inbound = request.headers["x-request-id"];
  return typeof inbound === "string" && INBOUND_REQUEST_ID.test(inbound) ? inbound : randomUUID();
}

function prismaCodeOf(exception: unknown): string | undefined {
  if (!(exception instanceof Error) || !exception.name.startsWith("PrismaClient")) {
    return undefined;
  }
  const code: unknown = Reflect.get(exception, "code");
  return typeof code === "string" && PRISMA_CODE.test(code) ? code : undefined;
}

function httpMessage(exception: HttpException): string {
  const response = exception.getResponse();
  if (typeof response === "string") {
    return response;
  }
  const message: unknown = Reflect.get(response, "message");
  if (Array.isArray(message)) {
    return message.filter((item) => typeof item === "string").join("; ");
  }
  return typeof message === "string" ? message : exception.message;
}

function httpCode(exception: HttpException, status: number): string {
  const response = exception.getResponse();
  const code: unknown = typeof response === "object" ? Reflect.get(response, "code") : undefined;
  if (typeof code === "string" && ERROR_CODE.test(code)) {
    return code;
  }
  const name: unknown = Reflect.get(HttpStatus, status);
  return typeof name === "string" ? name : `HTTP_${String(status)}`;
}

/** Maps any thrown value to the public status and body. 5xx always gets the generic message. */
export function errorOutcome(exception: unknown, requestId: string): ErrorOutcome {
  if (exception instanceof HttpException) {
    const status = exception.getStatus();
    if (status >= FIRST_SERVER_ERROR) {
      return { status, body: { ...INTERNAL, requestId } };
    }
    return { status, body: { code: httpCode(exception, status), message: httpMessage(exception), requestId } };
  }
  const known = PRISMA_CLIENT_ERRORS[prismaCodeOf(exception) ?? ""];
  if (known !== undefined) {
    return { status: known.status, body: { code: known.code, message: known.message, requestId } };
  }
  return { status: HttpStatus.INTERNAL_SERVER_ERROR, body: { ...INTERNAL, requestId } };
}

function fullError(exception: unknown): string {
  if (exception instanceof Error) {
    return exception.stack ?? `${exception.name}: ${exception.message}`;
  }
  return String(exception);
}

/**
 * Global exception filter: every error leaves as { code, message, requestId }.
 * The full error (stack, Prisma message) goes only to the log, with the same
 * requestId the client sees in the body and in the X-Request-Id header.
 */
@Catch()
export class AllExceptionsFilter implements ExceptionFilter {
  private readonly logger = new Logger("Errors");

  catch(exception: unknown, host: ArgumentsHost): void {
    if (host.getType() !== "http") {
      throw exception;
    }
    const http = host.switchToHttp();
    const request = http.getRequest<Request>();
    const response = http.getResponse<Response>();
    const requestId = requestIdOf(request);
    const { status, body } = errorOutcome(exception, requestId);
    const where = `requestId=${requestId} ${request.method} ${request.originalUrl} -> ${String(status)} ${body.code}`;
    if (status >= FIRST_SERVER_ERROR) {
      this.logger.error(where, fullError(exception));
    } else {
      this.logger.warn(`${where}: ${body.message}`);
    }
    if (response.headersSent) {
      return;
    }
    response.setHeader(REQUEST_ID_HEADER, requestId);
    response.status(status).json(body);
  }
}
