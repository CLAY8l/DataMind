// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Link, Route, Routes } from "react-router-dom";
import type { DatasetSummary, PipelineExecution } from "../types/datasets";
import { DatasetProvider, useDatasets } from "./DatasetContext";
import { getPipelineExecution } from "../services/pipelines/pipelineService";
import { ETLPipelinesPage } from "../pages/pipelines/ETLPipelinesPage";

vi.mock("./AuthContext", () => ({
  useAuth: () => ({ user: { id: "user-1" } }),
}));

vi.mock("../services/pipelines/pipelineService", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../services/pipelines/pipelineService")>();
  return { ...actual, getPipelineExecution: vi.fn() };
});

const mockedGetPipelineExecution = vi.mocked(getPipelineExecution);

function dataset(id: string): DatasetSummary {
  return {
    dataset_id: id,
    name: `Dataset ${id}`,
    format: "CSV",
    rows: 12,
    columns: 3,
    uploaded_at: "2026-12-09T10:00:00.000Z",
    column_names: ["id", "amount", "date"],
    description: "",
  };
}

function execution(
  datasetId: string,
  status: PipelineExecution["status"],
): PipelineExecution {
  return { dataset_id: datasetId, status, stage: "silver" };
}

function DatasetList() {
  const { datasets, pipelineRecords, addDataset, refreshPipelineStatuses } =
    useDatasets();
  return (
    <div>
      <button onClick={() => addDataset(dataset("new-dataset"))}>Add dataset</button>
      <button onClick={() => void refreshPipelineStatuses()}>Refresh</button>
      <p>Tracked: {datasets.length}</p>
      {datasets.map((item) => (
        <p key={item.dataset_id} data-testid={item.dataset_id}>
          {item.name}:{" "}
          {pipelineRecords[item.dataset_id]?.execution?.status ??
            pipelineRecords[item.dataset_id]?.issue?.message ??
            "Awaiting status"}
        </p>
      ))}
    </div>
  );
}

function NavigationHarness() {
  const { datasets, pipelineRecords, addDataset } = useDatasets();
  return (
    <Routes>
      <Route
        path="/"
        element={
          <div>
            <button onClick={() => addDataset(dataset("route-dataset"))}>
              Add from Datasets
            </button>
            <p>
              Datasets page: {datasets.length}; status:{" "}
              {pipelineRecords["route-dataset"]?.execution?.status ?? "pending"}
            </p>
            <Link to="/bi">Go to BI</Link>
          </div>
        }
      />
      <Route
        path="/bi"
        element={
          <div>
            <p>BI page</p>
            <Link to="/">Return to Datasets</Link>
          </div>
        }
      />
    </Routes>
  );
}

function renderWorkspace(initialEntry = "/") {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <DatasetProvider>
        <DatasetList />
      </DatasetProvider>
    </MemoryRouter>,
  );
}

describe("DatasetProvider processing state", () => {
  beforeEach(() => {
    localStorage.clear();
    mockedGetPipelineExecution.mockReset();
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
  });

  it("reconciles multiple persisted datasets independently and keeps IDs after status failures", async () => {
    localStorage.setItem(
      "datamind.datasets.user-1",
      JSON.stringify([dataset("one"), dataset("two")]),
    );
    mockedGetPipelineExecution.mockImplementation(async (id) => {
      if (id === "one") return execution(id, "processing");
      throw new Error("Temporary ETL network failure");
    });

    renderWorkspace();

    expect(await screen.findByText("Dataset one: processing")).toBeInTheDocument();
    expect(await screen.findByText("Dataset two: Temporary ETL network failure")).toBeInTheDocument();
    expect(screen.getByText("Tracked: 2")).toBeInTheDocument();

    mockedGetPipelineExecution.mockImplementation(async (id) => {
      if (id === "one") return execution(id, "completed");
      throw new Error("Temporary ETL network failure");
    });
    fireEvent.click(screen.getByRole("button", { name: "Refresh" }));

    expect(await screen.findByText("Dataset one: completed")).toBeInTheDocument();
    expect(screen.getByText("Tracked: 2")).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem("datamind.datasets.user-1") ?? "[]")).toHaveLength(2);
  });

  it("retains the dataset through route changes and restores status from the backend after reload", async () => {
    mockedGetPipelineExecution
      .mockResolvedValueOnce(execution("route-dataset", "processing"))
      .mockResolvedValueOnce(execution("route-dataset", "completed"));

    const view = render(
      <MemoryRouter initialEntries={["/"]}>
        <DatasetProvider>
          <NavigationHarness />
        </DatasetProvider>
      </MemoryRouter>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Add from Datasets" }));
    expect(await screen.findByText("Datasets page: 1; status: processing")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Go to BI" }));
    expect(await screen.findByText("BI page")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Return to Datasets" }));
    expect(await screen.findByText("Datasets page: 1; status: processing")).toBeInTheDocument();
    view.unmount();

    renderWorkspace();
    expect(await screen.findByText("Dataset route-dataset: completed")).toBeInTheDocument();
    expect(localStorage.getItem("datamind.datasets.user-1")).toContain("route-dataset");
  });

  it("keeps a missing execution ID and reports the not-found response", async () => {
    localStorage.setItem(
      "datamind.datasets.user-1",
      JSON.stringify([dataset("missing")]),
    );
    const notFound = Object.assign(new Error("not found"), {
      isAxiosError: true,
      response: { status: 404, data: { detail: "Dataset not found." } },
    });
    mockedGetPipelineExecution.mockRejectedValue(notFound);

    renderWorkspace();

    expect(await screen.findByTestId("missing")).toHaveTextContent(
      "No ETL execution manifest was found for this dataset.",
    );
    expect(screen.getByText("Tracked: 1")).toBeInTheDocument();
    expect(localStorage.getItem("datamind.datasets.user-1")).toContain("missing");
  });

  it("shows failed executions and their backend error on the ETL page", async () => {
    localStorage.setItem(
      "datamind.datasets.user-1",
      JSON.stringify([dataset("failed")]),
    );
    mockedGetPipelineExecution.mockResolvedValue({
      ...execution("failed", "failed"),
      failed_at: "2026-12-09T10:01:00.000Z",
      error: "Silver validation rejected the dataset.",
    });

    render(
      <MemoryRouter initialEntries={["/pipelines"]}>
        <DatasetProvider>
          <Routes>
            <Route path="/pipelines" element={<ETLPipelinesPage />} />
          </Routes>
        </DatasetProvider>
      </MemoryRouter>,
    );

    expect(
      await screen.findByText("Silver validation rejected the dataset."),
    ).toBeInTheDocument();
    expect(screen.getByText("The manifest does not identify which stage failed.")).toBeInTheDocument();
  });

  it("stops polling after the backend reports completion", async () => {
    vi.useFakeTimers();
    localStorage.setItem(
      "datamind.datasets.user-1",
      JSON.stringify([dataset("polling")]),
    );
    mockedGetPipelineExecution
      .mockResolvedValueOnce(execution("polling", "processing"))
      .mockResolvedValueOnce(execution("polling", "completed"));

    renderWorkspace();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(mockedGetPipelineExecution).toHaveBeenCalledTimes(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(15_000);
    });
    expect(mockedGetPipelineExecution).toHaveBeenCalledTimes(2);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(30_000);
    });
    expect(mockedGetPipelineExecution).toHaveBeenCalledTimes(2);
  });

  it("stops polling after the backend reports failure", async () => {
    vi.useFakeTimers();
    localStorage.setItem(
      "datamind.datasets.user-1",
      JSON.stringify([dataset("failed-poll")]),
    );
    mockedGetPipelineExecution.mockResolvedValue(
      execution("failed-poll", "failed"),
    );

    renderWorkspace();
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(mockedGetPipelineExecution).toHaveBeenCalledTimes(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(45_000);
    });
    expect(mockedGetPipelineExecution).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem("datamind.datasets.user-1")).toContain(
      "failed-poll",
    );
  });
});
