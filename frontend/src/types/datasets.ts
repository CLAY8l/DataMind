export interface DatasetSummary {
  dataset_id: string;
  name: string;
  format: string;
  rows: number;
  columns: number;
  uploaded_at: string;
  column_names: string[];
  description: string;
}

export interface PipelineExecution {
  dataset_id: string;
  status: "processing" | "completed" | "failed";
  stage?: string;
  file_name?: string;
  event_id?: string;
  started_at?: string;
  completed_at?: string;
  failed_at?: string;
  prepared_rows?: number;
  prepared_columns?: number;
  error?: string;
  quality?: Record<string, unknown>;
  gold_profile?: Record<string, unknown>;
  outputs?: Record<string, string>;
  kpis?: Record<string, number> | null;
}

export interface PipelineStatusIssue {
  kind:
    | "not_found"
    | "unauthorized"
    | "forbidden"
    | "server_error"
    | "invalid_response"
    | "unavailable";
  message: string;
}

export interface DatasetProfileColumn {
  name: string;
  dtype: string;
  missing_values: number;
}

export interface DatasetOverview {
  dataset_id: string;
  row_count: number;
  column_count: number;
  columns: DatasetProfileColumn[];
  missing_values: Record<string, number>;
  numeric_statistics: Record<
    string,
    {
      count: number;
      sum: number | null;
      mean: number | null;
      minimum: number | null;
      maximum: number | null;
      standard_deviation: number | null;
    }
  >;
  metadata: Record<string, unknown>;
}

export interface AIAnalysisResponse {
  dataset_id: string;
  dataset_profile?: Record<string, unknown>;
  dataset_understanding?: Record<string, unknown>;
  selected_columns?: Array<{ name: string; relevant?: boolean }>;
  excluded_columns?: Array<{ name: string; reason?: string }>;
  identified_kpis?: unknown[];
  recommended_kpis?: unknown[];
  kpi_results?: unknown[];
  prepared_dataset_rows: number;
  prepared_dataset_columns: string[];
  storage: {
    provider: "minio";
    bucket: string;
    object_key: string;
  };
}

export interface DatasetAnalysisRecord {
  dataset_id: string;
  dataset_description: string;
  analysis_result: AIAnalysisResponse;
}

export interface BIRegistrationResponse {
  dataset_id: string;
  bucket: string;
  object_key: string;
  rows: number;
  columns: number;
}

export interface DatasetReport extends DatasetOverview {
  kpis: Array<{
    name: string;
    operation: string;
    value: number | null;
  }>;
  aggregations: Array<{
    column: string;
    top_values: Array<{ value: string | number | null; count: number }>;
  }>;
  trends: Array<{
    date_column: string;
    interval: string;
    metric_columns: Record<string, string>;
    results: Array<Record<string, string | number | null>>;
  }>;
}
