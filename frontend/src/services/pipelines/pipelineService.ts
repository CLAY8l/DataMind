import axios from "axios";
import { etlClient } from "../api/client";
import type {
  PipelineExecution,
  PipelineStatusIssue,
} from "../../types/datasets";

export class InvalidPipelineResponseError extends Error {
  constructor() {
    super("The ETL service returned an invalid execution response.");
    this.name = "InvalidPipelineResponseError";
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isStringRecord(value: unknown): value is Record<string, string> {
  return (
    isRecord(value) &&
    Object.values(value).every((item) => typeof item === "string")
  );
}

function isNumberRecord(value: unknown): value is Record<string, number> {
  return (
    isRecord(value) &&
    Object.values(value).every(
      (item) => typeof item === "number" && Number.isFinite(item),
    )
  );
}

function parsePipelineExecution(
  value: unknown,
  expectedDatasetId: string,
): PipelineExecution {
  if (
    !isRecord(value) ||
    value.dataset_id !== expectedDatasetId ||
    (value.status !== "processing" &&
      value.status !== "completed" &&
      value.status !== "failed")
  ) {
    throw new InvalidPipelineResponseError();
  }

  let status: PipelineExecution["status"];
  if (value.status === "processing") status = "processing";
  else if (value.status === "completed") status = "completed";
  else status = "failed";

  const execution: PipelineExecution = {
    dataset_id: expectedDatasetId,
    status,
  };
  const optionalStrings = [
    ["stage", "stage"],
    ["file_name", "file_name"],
    ["event_id", "event_id"],
    ["started_at", "started_at"],
    ["completed_at", "completed_at"],
    ["failed_at", "failed_at"],
    ["error", "error"],
  ] as const;
  for (const [sourceKey, targetKey] of optionalStrings) {
    const item = value[sourceKey];
    if (item !== undefined && typeof item !== "string") {
      throw new InvalidPipelineResponseError();
    }
    if (typeof item === "string") execution[targetKey] = item;
  }

  const preparedRows = value.prepared_rows;
  const preparedColumns = value.prepared_columns;
  if (
    preparedRows !== undefined &&
    (typeof preparedRows !== "number" ||
      !Number.isInteger(preparedRows) ||
      preparedRows < 0)
  ) {
    throw new InvalidPipelineResponseError();
  }
  if (
    preparedColumns !== undefined &&
    (typeof preparedColumns !== "number" ||
      !Number.isInteger(preparedColumns) ||
      preparedColumns < 0)
  ) {
    throw new InvalidPipelineResponseError();
  }
  if (typeof preparedRows === "number") execution.prepared_rows = preparedRows;
  if (typeof preparedColumns === "number") {
    execution.prepared_columns = preparedColumns;
  }

  const quality = value.quality;
  if (quality !== undefined) {
    if (!isRecord(quality)) {
      throw new InvalidPipelineResponseError();
    }
    execution.quality = quality;
  }
  const goldProfile = value.gold_profile;
  if (goldProfile !== undefined) {
    if (!isRecord(goldProfile)) {
      throw new InvalidPipelineResponseError();
    }
    execution.gold_profile = goldProfile;
  }
  const outputs = value.outputs;
  if (outputs !== undefined) {
    if (!isStringRecord(outputs)) {
      throw new InvalidPipelineResponseError();
    }
    execution.outputs = outputs;
  }
  const kpis = value.kpis;
  if (kpis !== undefined) {
    if (kpis !== null && !isNumberRecord(kpis)) {
      throw new InvalidPipelineResponseError();
    }
    execution.kpis = kpis;
  }

  return execution;
}

export async function getPipelineExecution(
  datasetId: string,
): Promise<PipelineExecution> {
  const response = await etlClient.get<unknown>(
    `/api/v1/pipelines/${encodeURIComponent(datasetId)}`,
  );
  return parsePipelineExecution(response.data, datasetId);
}

const statusIssueMessages: Record<
  PipelineStatusIssue["kind"],
  string
> = {
  not_found: "No ETL execution manifest was found for this dataset.",
  unauthorized: "Sign in again to retrieve this dataset's ETL status.",
  forbidden: "You do not have access to this dataset's ETL status.",
  server_error: "The ETL service could not retrieve execution status.",
  invalid_response: "The ETL service returned an invalid execution response.",
  unavailable:
    "The ETL status API cannot be reached. Check the service URL, CORS, and network.",
};

export function getPipelineStatusIssue(error: unknown): PipelineStatusIssue {
  if (error instanceof InvalidPipelineResponseError) {
    return {
      kind: "invalid_response",
      message: statusIssueMessages.invalid_response,
    };
  }

  if (axios.isAxiosError(error)) {
    const responseStatus = error.response?.status;
    if (responseStatus === 401) {
      return {
        kind: "unauthorized",
        message: statusIssueMessages.unauthorized,
      };
    }
    if (responseStatus === 403) {
      return { kind: "forbidden", message: statusIssueMessages.forbidden };
    }
    if (responseStatus === 404) {
      return { kind: "not_found", message: statusIssueMessages.not_found };
    }
    if (responseStatus === 502) {
      return {
        kind: "invalid_response",
        message: statusIssueMessages.invalid_response,
      };
    }
    if (responseStatus !== undefined && responseStatus >= 500) {
      return {
        kind: "server_error",
        message: statusIssueMessages.server_error,
      };
    }
    return {
      kind: "unavailable",
      message: statusIssueMessages.unavailable,
    };
  }

  return {
    kind: "unavailable",
    message:
      error instanceof Error
        ? error.message
        : statusIssueMessages.unavailable,
  };
}
