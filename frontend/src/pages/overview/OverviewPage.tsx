import {
  ArrowRight,
  BarChart3,
  Bot,
  Database,
  FileChartColumn,
  Clock3,
  Rows3,
  Sparkles,
  Upload,
} from "lucide-react";
import { Link } from "react-router-dom";
import { PageHeader } from "../../components/layout/PageHeader";
import { DatasetTable } from "../../components/datasets/DatasetTable";
import { ButtonLink } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { EmptyState } from "../../components/ui/feedback";
import { useDatasets } from "../../contexts/DatasetContext";
import { formatDate, formatNumber } from "../../utils/format";

export function OverviewPage() {
  const { datasets } = useDatasets();
  const records = datasets.reduce((total, dataset) => total + dataset.rows, 0);

  return (
    <>
      <PageHeader
        eyebrow="Your workspace"
        title="Good to see you"
        description="A clear view of your data activity and the next step to explore."
        action={
          <ButtonLink to="/datasets">
            <Upload className="h-4 w-4" />
            Upload dataset
          </ButtonLink>
        }
      />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: "Datasets in this browser",
            value: datasets.length,
            detail: "Successfully registered",
            icon: Database,
            iconColor: "text-blue-600",
            background: "bg-blue-50",
          },
          {
            label: "Records analyzed",
            value: records,
            detail: "From your registered datasets",
            icon: Rows3,
            iconColor: "text-violet-600",
            background: "bg-violet-50",
          },
          {
            label: "Columns indexed",
            value: datasets.reduce((total, dataset) => total + dataset.columns, 0),
            detail: "From successful registrations",
            icon: FileChartColumn,
            iconColor: "text-amber-600",
            background: "bg-amber-50",
          },
        ].map((item) => (
          <Card key={item.label}>
            <CardContent className="flex items-start justify-between">
              <div>
                <p className="text-xs font-medium text-slate-500">{item.label}</p>
                <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                  {formatNumber(item.value)}
                </p>
                <p className="mt-1 text-xs text-slate-400">{item.detail}</p>
              </div>
              <span className={`rounded-xl p-2.5 ${item.background} ${item.iconColor}`}>
                <item.icon className="h-[18px] w-[18px]" />
              </span>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="mb-6 overflow-hidden border-0 bg-gradient-to-r from-[#18264a] via-[#253b70] to-[#433486] text-white shadow-card">
        <CardContent className="flex flex-col items-start justify-between gap-6 p-6 sm:flex-row sm:items-center sm:p-8">
          <div className="max-w-xl">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-[11px] font-medium text-blue-100">
              <Sparkles className="h-3.5 w-3.5 text-violet-200" />
              DataMind AI
            </div>
            <h2 className="text-xl font-semibold tracking-tight sm:text-2xl">
              Your next insight starts with a question.
            </h2>
            <p className="mt-2 max-w-lg text-sm leading-6 text-blue-100/70">
              Explore registered datasets with natural language, or open a BI
              report built from your actual analysis results.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <ButtonLink
              to={datasets.length ? "/assistant" : "/datasets"}
              className="bg-white text-slate-900 hover:bg-blue-50"
            >
              <Bot className="h-4 w-4" />
              Ask the assistant
            </ButtonLink>
            <ButtonLink to="/dashboard" variant="sidebar">
              View dashboard
              <ArrowRight className="h-4 w-4" />
            </ButtonLink>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(270px,0.65fr)]">
        <Card className="overflow-hidden">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <div>
              <CardTitle>Recent datasets</CardTitle>
              <p className="mt-1 text-xs text-slate-500">
                Latest datasets you uploaded from this browser.
              </p>
            </div>
            {datasets.length > 0 && (
              <Link
                to="/datasets"
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700"
              >
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            )}
          </CardHeader>
          {datasets.length ? (
            <DatasetTable datasets={datasets.slice(0, 4)} />
          ) : (
            <CardContent className="pt-0">
              <EmptyState
                icon={<Database className="h-6 w-6" />}
                title="No datasets yet"
                description="Upload your first file to create an AI-assisted profile and explore real analytics."
                action={
                  <ButtonLink to="/datasets">
                    <Upload className="h-4 w-4" />
                    Add your first dataset
                  </ButtonLink>
                }
              />
            </CardContent>
          )}
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Quick actions</CardTitle>
            <p className="mt-1 text-xs text-slate-500">
              Pick up where your analysis begins.
            </p>
          </CardHeader>
          <CardContent className="space-y-2 pt-4">
            {[
              {
                label: "Upload a dataset",
                description: "CSV, Excel, or JSON",
                icon: Upload,
                to: "/datasets",
                color: "text-blue-600 bg-blue-50",
              },
              {
                label: "Ask a data question",
                description: "Chat with your dataset",
                icon: Bot,
                to: "/assistant",
                color: "text-violet-600 bg-violet-50",
              },
              {
                label: "Explore reports",
                description: "Review actual BI results",
                icon: BarChart3,
                to: "/reports",
                color: "text-emerald-600 bg-emerald-50",
              },
            ].map((action) => (
              <Link
                key={action.label}
                to={action.to}
                className="flex items-center gap-3 rounded-xl p-3 transition hover:bg-slate-50"
              >
                <span className={`rounded-lg p-2 ${action.color}`}>
                  <action.icon className="h-4 w-4" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-slate-800">
                    {action.label}
                  </span>
                  <span className="block text-xs text-slate-500">
                    {action.description}
                  </span>
                </span>
                <ArrowRight className="h-4 w-4 text-slate-300" />
              </Link>
            ))}
          </CardContent>
        </Card>
      </div>
      {datasets.length > 0 && (
        <Card className="mt-5">
          <CardHeader>
            <CardTitle>Recent activity</CardTitle>
            <p className="mt-1 text-xs text-slate-500">
              Events recorded in this browser account.
            </p>
          </CardHeader>
          <CardContent className="space-y-3 pt-4">
            {datasets.slice(0, 4).map((dataset) => (
              <div key={dataset.dataset_id} className="flex items-center gap-3">
                <span className="rounded-lg bg-emerald-50 p-2 text-emerald-600">
                  <Clock3 className="h-4 w-4" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-slate-800">
                    {dataset.name} was analyzed and registered
                  </span>
                  <span className="text-xs text-slate-400">
                    {formatDate(dataset.uploaded_at)}
                  </span>
                </span>
                <span className="text-xs text-slate-400">
                  {formatNumber(dataset.rows)} rows
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
      {datasets.length === 0 && (
        <p className="mt-5 text-xs leading-5 text-slate-400">
          Dataset and conversation discovery endpoints are not currently
          available. This overview shows only data registered in this browser
          account; no sample analytics are displayed.
        </p>
      )}
    </>
  );
}
