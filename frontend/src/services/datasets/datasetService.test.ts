import { afterEach, describe, expect, it } from "vitest";
import { AxiosHeaders, type AxiosAdapter } from "axios";
import { aiClient, biClient } from "../api/client";
import { uploadDataset } from "./datasetService";

const originalAIAdapter = aiClient.defaults.adapter;
const originalBIAdapter = biClient.defaults.adapter;

afterEach(() => {
  aiClient.defaults.adapter = originalAIAdapter;
  biClient.defaults.adapter = originalBIAdapter;
});

describe("uploadDataset", () => {
  it("analyzes the upload then registers the prepared Silo object with BI", async () => {
    const calls: Array<{ url: string; data: unknown }> = [];
    aiClient.defaults.adapter = (async (config) => {
      calls.push({ url: config.url ?? "", data: config.data });
      return {
        data: {
          dataset_id: "dataset-123",
          prepared_dataset_rows: 8,
          prepared_dataset_columns: ["revenue", "order_date"],
          storage: {
            provider: "minio",
            bucket: "datamind-datasets",
            object_key: "prepared/dataset-123/prepared_dataset.csv",
          },
        },
        status: 200,
        statusText: "OK",
        headers: new AxiosHeaders(),
        config,
      };
    }) as AxiosAdapter;
    biClient.defaults.adapter = (async (config) => {
      calls.push({ url: config.url ?? "", data: config.data });
      return {
        data: {
          dataset_id: "dataset-123",
          bucket: "datamind-datasets",
          object_key: "prepared/dataset-123/prepared_dataset.csv",
          rows: 8,
          columns: 2,
        },
        status: 201,
        statusText: "Created",
        headers: new AxiosHeaders(),
        config,
      };
    }) as AxiosAdapter;

    const file = new File(["revenue,order_date\n1,2025-01-01"], "orders.csv", {
      type: "text/csv",
    });
    const prepared: Array<{ dataset_id: string; rows: number }> = [];
    const { dataset } = await uploadDataset(
      file,
      "Orders",
      "Analyze orders",
      undefined,
      (item) => prepared.push({ dataset_id: item.dataset_id, rows: item.rows }),
    );

    expect(calls.map((call) => call.url)).toEqual([
      "/api/v1/datasets/analyze",
      "/api/v1/datasets/register",
    ]);
    expect(prepared).toEqual([{ dataset_id: "dataset-123", rows: 8 }]);
    expect(calls[0].data).toBeInstanceOf(FormData);
    expect(JSON.parse(String(calls[1].data))).toMatchObject({
      dataset_id: "dataset-123",
      storage: {
        provider: "minio",
        object_key: "prepared/dataset-123/prepared_dataset.csv",
      },
    });
    expect(dataset).toMatchObject({
      dataset_id: "dataset-123",
      rows: 8,
      columns: 2,
      column_names: ["revenue", "order_date"],
    });
  });
});
