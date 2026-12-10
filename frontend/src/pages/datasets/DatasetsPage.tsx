import { Database, Search, Upload, UploadCloud } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { DatasetTable } from "../../components/datasets/DatasetTable";
import { UploadDataset } from "../../components/datasets/UploadDataset";
import { PageHeader } from "../../components/layout/PageHeader";
import { Button } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { EmptyState } from "../../components/ui/feedback";
import { Input } from "../../components/ui/input";
import { useDatasets } from "../../contexts/DatasetContext";

export function DatasetsPage() {
  const { datasets, addDataset, storageError } = useDatasets();
  const [search, setSearch] = useState("");
  const [uploadOpen, setUploadOpen] = useState(datasets.length === 0);
  const filtered = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return datasets.filter(
      (dataset) =>
        !needle ||
        dataset.name.toLowerCase().includes(needle) ||
        dataset.format.toLowerCase().includes(needle) ||
        dataset.dataset_id.toLowerCase().includes(needle),
    );
  }, [datasets, search]);

  return (
    <>
      <PageHeader
        eyebrow="Data workspace"
        title="Datasets"
        description="Bring your data in, prepare it with AI, and explore it through business analytics."
        action={
          datasets.length > 0 ? (
            <Button onClick={() => setUploadOpen((open) => !open)}>
              <Upload className="h-4 w-4" />
              Upload dataset
            </Button>
          ) : undefined
        }
      />
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(320px,0.8fr)]">
        {storageError && (
          <div role="alert" className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800 xl:col-span-2">
            {storageError}
          </div>
        )}
        <Card className="overflow-hidden">
          <CardHeader className="flex flex-row items-center justify-between pb-4">
            <div>
              <CardTitle>Your datasets</CardTitle>
              <p className="mt-1 text-xs text-slate-500">
                {datasets.length} {datasets.length === 1 ? "dataset" : "datasets"} available in this browser
              </p>
            </div>
            <div className="relative w-44 sm:w-56">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                aria-label="Search datasets"
                placeholder="Search datasets..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                className="h-9 pl-9 text-xs"
              />
            </div>
          </CardHeader>
          {datasets.length === 0 ? (
            <CardContent className="pt-0">
              <EmptyState
                icon={<Database className="h-6 w-6" />}
                title="Your workspace is ready"
                description="Upload a dataset to get your first AI-assisted analysis and start exploring its metrics."
                action={
                  <Button onClick={() => setUploadOpen(true)}>
                    <Upload className="h-4 w-4" />
                    Upload a dataset
                  </Button>
                }
              />
            </CardContent>
          ) : (
            <DatasetTable datasets={filtered} />
          )}
          <div className="border-t border-slate-100 px-5 py-3 text-[11px] leading-5 text-slate-400">
            Dataset discovery is not available in the current services. This
            list is stored in this browser; pipeline status is fetched from the
            ETL service when available.
          </div>
        </Card>
        {uploadOpen ? (
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Upload a dataset</CardTitle>
                <p className="mt-1 text-xs text-slate-500">
                  Get an AI-generated data profile and KPI recommendations.
                </p>
              </div>
              {datasets.length > 0 && (
                <button
                  onClick={() => setUploadOpen(false)}
                  aria-label="Close upload panel"
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100"
                >
                  <span className="text-lg leading-none">×</span>
                </button>
              )}
            </CardHeader>
            <CardContent>
              <UploadDataset
                onPrepared={addDataset}
                onUploaded={(dataset) => {
                  addDataset(dataset);
                }}
              />
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardContent className="pt-8">
              <EmptyState
                icon={<UploadCloud className="h-6 w-6" />}
                title="Ready for more data?"
                description="Upload a CSV, Excel, or JSON file to analyze and add it to your workspace."
                action={
                  <Button onClick={() => setUploadOpen(true)} variant="outline">
                    <Upload className="h-4 w-4" />
                    Add dataset
                  </Button>
                }
              />
            </CardContent>
          </Card>
        )}
      </div>
      {datasets.length > 0 && (
        <div className="mt-6 flex items-center gap-2 text-xs text-slate-500">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          Explore insights with the{" "}
          <Link to="/dashboard" className="font-semibold text-brand-600">
            BI Dashboard
          </Link>
          .
        </div>
      )}
    </>
  );
}
