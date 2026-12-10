import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAuth } from "./AuthContext";
import type {
  DatasetSummary,
  PipelineExecution,
  PipelineStatusIssue,
} from "../types/datasets";
import {
  getPipelineExecution,
  getPipelineStatusIssue,
} from "../services/pipelines/pipelineService";

const STATUS_POLL_INTERVAL_MS = 15_000;
const EMPTY_PIPELINE_RECORDS: Record<string, DatasetPipelineRecord> = {};

export interface DatasetPipelineRecord {
  execution?: PipelineExecution;
  issue?: PipelineStatusIssue;
}

interface DatasetContextValue {
  datasets: DatasetSummary[];
  pipelineRecords: Record<string, DatasetPipelineRecord>;
  storageError: string;
  addDataset: (dataset: DatasetSummary) => void;
  findDataset: (id: string) => DatasetSummary | undefined;
  refreshPipelineStatuses: () => Promise<void>;
}

const DatasetContext = createContext<DatasetContextValue | null>(null);

function readDatasets(userId: string): DatasetSummary[] {
  try {
    const saved = localStorage.getItem(`datamind.datasets.${userId}`);
    if (!saved) return [];
    const parsed: unknown = JSON.parse(saved);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item): item is DatasetSummary =>
        typeof item === "object" &&
        item !== null &&
        typeof item.dataset_id === "string" &&
        typeof item.name === "string",
    );
  } catch {
    return [];
  }
}

export function DatasetProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [datasetsByUser, setDatasetsByUser] = useState<
    Record<string, DatasetSummary[]>
  >({});
  const datasetsByUserRef = useRef(datasetsByUser);
  const [pipelineRecordsByUser, setPipelineRecordsByUser] = useState<
    Record<string, Record<string, DatasetPipelineRecord>>
  >({});
  const [storageError, setStorageError] = useState("");
  const refreshInFlight = useRef<{
    key: string;
    promise: Promise<void>;
  } | null>(null);
  const datasets = useMemo(
    () => (user ? (datasetsByUser[user.id] ?? readDatasets(user.id)) : []),
    [datasetsByUser, user],
  );
  const datasetIds = useMemo(
    () => datasets.map((dataset) => dataset.dataset_id),
    [datasets],
  );
  const datasetIdsKey = datasetIds.join("\u0000");
  const pipelineRecords =
    pipelineRecordsByUser[user?.id ?? ""] ?? EMPTY_PIPELINE_RECORDS;

  const addDataset = useCallback(
    (dataset: DatasetSummary) => {
      if (!user) return;
      const current =
        datasetsByUserRef.current[user.id] ?? readDatasets(user.id);
      const next = [
        dataset,
        ...current.filter((item) => item.dataset_id !== dataset.dataset_id),
      ];
      const nextByUser = { ...datasetsByUserRef.current, [user.id]: next };
      datasetsByUserRef.current = nextByUser;
      setDatasetsByUser(nextByUser);
      try {
        localStorage.setItem(
          `datamind.datasets.${user.id}`,
          JSON.stringify(next),
        );
        setStorageError("");
      } catch {
        setStorageError(
          "This browser could not save the dataset list. It may not be available after refresh.",
        );
      }
    },
    [user],
  );

  const refreshPipelineStatuses = useCallback(async () => {
    const userId = user?.id;
    if (!userId || !datasetIdsKey) return;
    const requestKey = `${userId}\u0000${datasetIdsKey}`;
    if (refreshInFlight.current?.key === requestKey) {
      return refreshInFlight.current.promise;
    }
    const datasetIdList = datasetIdsKey.split("\u0000");

    const request = Promise.all(
      datasetIdList.map(async (datasetId) => {
        try {
          const execution = await getPipelineExecution(datasetId);
          return { datasetId, execution };
        } catch (error) {
          return { datasetId, issue: getPipelineStatusIssue(error) };
        }
      }),
    )
      .then((results) => {
        setPipelineRecordsByUser((previous) => {
          const nextForUser = { ...(previous[userId] ?? {}) };
          for (const result of results) {
            if ("execution" in result) {
              nextForUser[result.datasetId] = { execution: result.execution };
            } else if (result.issue.kind === "not_found") {
              nextForUser[result.datasetId] = { issue: result.issue };
            } else {
              nextForUser[result.datasetId] = {
                ...nextForUser[result.datasetId],
                issue: result.issue,
              };
            }
          }
          return { ...previous, [userId]: nextForUser };
        });
      })
      .finally(() => {
        if (refreshInFlight.current?.promise === request) {
          refreshInFlight.current = null;
        }
      });

    refreshInFlight.current = { key: requestKey, promise: request };
    return request;
  }, [datasetIdsKey, user?.id]);

  useEffect(() => {
    void refreshPipelineStatuses();
  }, [refreshPipelineStatuses]);

  const hasActiveExecutions = Object.values(pipelineRecords).some(
    (record) => record.execution?.status === "processing",
  );

  useEffect(() => {
    if (!hasActiveExecutions) return;
    const refreshWhenVisible = () => {
      if (!document.hidden) void refreshPipelineStatuses();
    };
    const interval = window.setInterval(
      refreshWhenVisible,
      STATUS_POLL_INTERVAL_MS,
    );
    window.addEventListener("focus", refreshWhenVisible);
    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener("focus", refreshWhenVisible);
      document.removeEventListener("visibilitychange", refreshWhenVisible);
    };
  }, [hasActiveExecutions, refreshPipelineStatuses]);

  const findDataset = useCallback(
    (id: string) => datasets.find((dataset) => dataset.dataset_id === id),
    [datasets],
  );

  const value = useMemo(
    () => ({
      datasets,
      pipelineRecords,
      storageError,
      addDataset,
      findDataset,
      refreshPipelineStatuses,
    }),
    [
      datasets,
      pipelineRecords,
      storageError,
      addDataset,
      findDataset,
      refreshPipelineStatuses,
    ],
  );

  return (
    <DatasetContext.Provider value={value}>{children}</DatasetContext.Provider>
  );
}

export function useDatasets(): DatasetContextValue {
  const value = useContext(DatasetContext);
  if (!value) throw new Error("useDatasets must be used within DatasetProvider");
  return value;
}
