import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useAuth } from "./AuthContext";
import type { DatasetSummary } from "../types/datasets";

interface DatasetContextValue {
  datasets: DatasetSummary[];
  addDataset: (dataset: DatasetSummary) => void;
  findDataset: (id: string) => DatasetSummary | undefined;
}

const DatasetContext = createContext<DatasetContextValue | null>(null);

function readDatasets(userId: string): DatasetSummary[] {
  try {
    const saved = localStorage.getItem(`datamind.datasets.${userId}`);
    return saved ? (JSON.parse(saved) as DatasetSummary[]) : [];
  } catch {
    return [];
  }
}

export function DatasetProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [datasetsByUser, setDatasetsByUser] = useState<
    Record<string, DatasetSummary[]>
  >({});
  const datasets = useMemo(
    () =>
      user ? (datasetsByUser[user.id] ?? readDatasets(user.id)) : [],
    [datasetsByUser, user],
  );

  const addDataset = useCallback(
    (dataset: DatasetSummary) => {
      if (!user) return;
      setDatasetsByUser((current) => {
        const next = [
          dataset,
          ...(current[user.id] ?? readDatasets(user.id)).filter(
            (item) => item.dataset_id !== dataset.dataset_id,
          ),
        ];
        localStorage.setItem(
          `datamind.datasets.${user.id}`,
          JSON.stringify(next),
        );
        return { ...current, [user.id]: next };
      });
    },
    [user],
  );

  const findDataset = useCallback(
    (id: string) => datasets.find((dataset) => dataset.dataset_id === id),
    [datasets],
  );

  const value = useMemo(
    () => ({ datasets, addDataset, findDataset }),
    [datasets, addDataset, findDataset],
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
