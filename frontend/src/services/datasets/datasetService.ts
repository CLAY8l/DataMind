import { aiClient, biClient } from "../api/client";
import { getApiError } from "../api/errors";
import type {
  AIAnalysisResponse,
  BIRegistrationResponse,
  DatasetAnalysisRecord,
  DatasetOverview,
  DatasetReport,
  DatasetSummary,
} from "../../types/datasets";

export async function uploadDataset(
  file: File,
  description: string,
  userMessage: string,
  onProgress?: (percent: number) => void,
  onPrepared?: (dataset: DatasetSummary) => void,
): Promise<{ dataset: DatasetSummary; analysis: AIAnalysisResponse }> {
  const form = new FormData();
  form.append("file", file);
  form.append("dataset_description", description);
  form.append("user_message", userMessage);

  const analysisResponse = await aiClient.post<AIAnalysisResponse>(
    "/api/v1/datasets/analyze",
    form,
    {
      onUploadProgress: (event) => {
        if (event.total) onProgress?.(Math.round((event.loaded / event.total) * 100));
      },
    },
  );
  const analysis = analysisResponse.data;
  const uploadedAt = new Date().toISOString();
  const preparedDataset: DatasetSummary = {
    dataset_id: analysis.dataset_id,
    name: file.name.replace(/\.[^.]+$/, ""),
    format: file.name.split(".").pop()?.toUpperCase() ?? "FILE",
    rows: analysis.prepared_dataset_rows,
    columns: analysis.prepared_dataset_columns.length,
    uploaded_at: uploadedAt,
    column_names: analysis.prepared_dataset_columns,
    description,
  };
  onPrepared?.(preparedDataset);

  let registration: { data: BIRegistrationResponse };
  try {
    registration = await biClient.post<BIRegistrationResponse>(
      "/api/v1/datasets/register",
      {
        dataset_id: analysis.dataset_id,
        storage: {
          provider: analysis.storage.provider,
          bucket: analysis.storage.bucket,
          object_key: analysis.storage.object_key,
        },
        metadata: {
          original_filename: file.name,
          dataset_description: description,
          source: "ai-assistant-service",
        },
      },
    );
  } catch (error) {
    throw new Error(
      `AI preparation succeeded, but BI registration failed: ${getApiError(error)}`,
      { cause: error },
    );
  }

  const dataset: DatasetSummary = {
    dataset_id: registration.data.dataset_id,
    name: preparedDataset.name,
    format: preparedDataset.format,
    rows: registration.data.rows,
    columns: registration.data.columns,
    uploaded_at: uploadedAt,
    column_names: analysis.prepared_dataset_columns,
    description,
  };
  onProgress?.(100);
  return { dataset, analysis };
}

export async function getDatasetOverview(
  datasetId: string,
): Promise<DatasetOverview> {
  const response = await biClient.get<DatasetOverview>(
    `/api/v1/datasets/${encodeURIComponent(datasetId)}/overview`,
  );
  return response.data;
}

export async function getDatasetAnalysis(
  datasetId: string,
): Promise<DatasetAnalysisRecord> {
  const response = await aiClient.get<DatasetAnalysisRecord>(
    `/api/v1/datasets/${encodeURIComponent(datasetId)}`,
  );
  return response.data;
}

export async function getDatasetReport(datasetId: string): Promise<DatasetReport> {
  const response = await biClient.get<DatasetReport>(
    `/api/v1/datasets/${encodeURIComponent(datasetId)}/report`,
  );
  return response.data;
}

export async function getDatasetTrends(
  datasetId: string,
  dateColumn: string,
  interval: "daily" | "weekly" | "monthly" | "yearly",
  metricColumns: string[],
): Promise<{ results: Array<Record<string, string | number | null>> }> {
  const response = await biClient.post(
    `/api/v1/datasets/${encodeURIComponent(datasetId)}/trends`,
    {
      date_column: dateColumn,
      interval,
      metrics: metricColumns.map((column, index) => ({
        name: `metric_${index + 1}`,
        operation: "sum",
        column,
      })),
    },
  );
  return response.data;
}
