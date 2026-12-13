import { describe, expect, it } from "vitest";
import { normalizeApiBaseUrl } from "../api";

describe("normalizeApiBaseUrl", () => {
  it("falls back to /api when unset or blank", () => {
    expect(normalizeApiBaseUrl(undefined)).toBe("/api");
    expect(normalizeApiBaseUrl(null)).toBe("/api");
    expect(normalizeApiBaseUrl("")).toBe("/api");
    expect(normalizeApiBaseUrl("   ")).toBe("/api");
  });

  it("preserves relative /api path and trims trailing slashes", () => {
    expect(normalizeApiBaseUrl("/api")).toBe("/api");
    expect(normalizeApiBaseUrl("/api/")).toBe("/api");
  });

  it("appends /api to full origin URLs without duplicating /api", () => {
    expect(normalizeApiBaseUrl("https://repomind-api.onrender.com")).toBe(
      "https://repomind-api.onrender.com/api"
    );
    expect(normalizeApiBaseUrl("https://repomind-api.onrender.com/")).toBe(
      "https://repomind-api.onrender.com/api"
    );
    expect(normalizeApiBaseUrl("https://repomind-api.onrender.com/api")).toBe(
      "https://repomind-api.onrender.com/api"
    );
    expect(normalizeApiBaseUrl("https://repomind-api.onrender.com/api/")).toBe(
      "https://repomind-api.onrender.com/api"
    );
  });

  it("supports local HTTP origins and bare hostnames", () => {
    expect(normalizeApiBaseUrl("http://127.0.0.1:8000")).toBe(
      "http://127.0.0.1:8000/api"
    );
    expect(normalizeApiBaseUrl("repomind-api.onrender.com")).toBe(
      "https://repomind-api.onrender.com/api"
    );
    expect(normalizeApiBaseUrl("repomind-api.onrender.com/api")).toBe(
      "https://repomind-api.onrender.com/api"
    );
  });
});
