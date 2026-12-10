import axios from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { mockedGet } = vi.hoisted(() => ({ mockedGet: vi.fn() }));

vi.mock("../api/client", () => ({
  etlClient: { get: mockedGet },
}));

import {
  getPipelineExecution,
  getPipelineStatusIssue,
  InvalidPipelineResponseError,
} from "./pipelineService";

function axiosStatusError(status: number) {
  return Object.assign(new Error("request failed"), {
    isAxiosError: true,
    response: { status, data: {} },
  });
}

describe("pipelineService", () => {
  beforeEach(() => {
    mockedGet.mockReset();
  });

  it("retrieves and validates execution data for the requested ID", async () => {
    const execution = {
      dataset_id: "dataset one",
      status: "processing",
      stage: "silver",
      prepared_rows: 15,
      quality: { clean_rows: 12 },
    };
    mockedGet.mockResolvedValue({ data: execution });

    await expect(getPipelineExecution("dataset one")).resolves.toEqual(
      execution,
    );
    expect(mockedGet).toHaveBeenCalledWith(
      "/api/v1/pipelines/dataset%20one",
    );
  });

  it("rejects mismatched IDs and malformed response fields", async () => {
    mockedGet.mockResolvedValueOnce({
      data: { dataset_id: "other", status: "completed" },
    });
    await expect(getPipelineExecution("expected")).rejects.toBeInstanceOf(
      InvalidPipelineResponseError,
    );

    mockedGet.mockResolvedValueOnce({
      data: { dataset_id: "expected", status: "queued" },
    });
    await expect(getPipelineExecution("expected")).rejects.toBeInstanceOf(
      InvalidPipelineResponseError,
    );
  });

  it.each([
    [401, "unauthorized"],
    [403, "forbidden"],
    [404, "not_found"],
    [502, "invalid_response"],
    [500, "server_error"],
  ] as const)("classifies HTTP %s distinctly", (status, kind) => {
    expect(getPipelineStatusIssue(axiosStatusError(status)).kind).toBe(kind);
  });

  it("classifies network and browser CORS failures as unreachable", () => {
    const error = new axios.AxiosError("Network Error", "ERR_NETWORK");
    const issue = getPipelineStatusIssue(error);

    expect(issue.kind).toBe("unavailable");
    expect(issue.message).toMatch(/CORS/);
  });

  it("does not expose backend details for server errors", () => {
    const error = Object.assign(axiosStatusError(500), {
      response: {
        status: 500,
        data: { detail: "internal stack trace and config" },
      },
    });

    expect(getPipelineStatusIssue(error)).toEqual({
      kind: "server_error",
      message: "The ETL service could not retrieve execution status.",
    });
  });
});
