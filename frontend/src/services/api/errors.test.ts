import { describe, expect, it } from "vitest";
import axios from "axios";
import { AxiosHeaders } from "axios";
import { getApiError } from "./errors";

describe("getApiError", () => {
  it("extracts backend validation details", () => {
    const error = axios.AxiosError.from(
      new Error("request failed"),
      undefined,
      undefined,
      undefined,
      {
        status: 422,
        statusText: "Unprocessable Entity",
        headers: {},
        config: { headers: new AxiosHeaders() },
        data: { detail: [{ msg: "Password is too short" }] },
      },
    );
    expect(getApiError(error)).toBe("Password is too short");
  });

  it("provides a useful network error", () => {
    const error = new axios.AxiosError("offline", "ERR_NETWORK");
    expect(getApiError(error)).toMatch(/Could not reach the service/);
  });
});
