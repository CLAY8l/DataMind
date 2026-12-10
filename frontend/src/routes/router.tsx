import { lazy, Suspense, type ReactNode } from "react";
import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "../components/layout/AppLayout";
import { AuthLayout } from "../components/layout/AuthLayout";
import { LoadingState } from "../components/ui/feedback";
import { GuestRoute, ProtectedRoute } from "./guards";

const AssistantPage = lazy(() =>
  import("../pages/assistant/AssistantPage").then((module) => ({
    default: module.AssistantPage,
  })),
);
const DashboardPage = lazy(() =>
  import("../pages/dashboard/DashboardPage").then((module) => ({
    default: module.DashboardPage,
  })),
);
const DatasetDetailsPage = lazy(() =>
  import("../pages/datasets/DatasetDetailsPage").then((module) => ({
    default: module.DatasetDetailsPage,
  })),
);
const DatasetsPage = lazy(() =>
  import("../pages/datasets/DatasetsPage").then((module) => ({
    default: module.DatasetsPage,
  })),
);
const ForgotPasswordPage = lazy(() =>
  import("../pages/auth/ForgotPasswordPage").then((module) => ({
    default: module.ForgotPasswordPage,
  })),
);
const LoginPage = lazy(() =>
  import("../pages/auth/LoginPage").then((module) => ({
    default: module.LoginPage,
  })),
);
const ResetPasswordPage = lazy(() =>
  import("../pages/auth/ResetPasswordPage").then((module) => ({
    default: module.ResetPasswordPage,
  })),
);
const SignupPage = lazy(() =>
  import("../pages/auth/SignupPage").then((module) => ({
    default: module.SignupPage,
  })),
);
const NotFoundPage = lazy(() =>
  import("../pages/NotFoundPage").then((module) => ({
    default: module.NotFoundPage,
  })),
);
const OverviewPage = lazy(() =>
  import("../pages/overview/OverviewPage").then((module) => ({
    default: module.OverviewPage,
  })),
);
const ReportsPage = lazy(() =>
  import("../pages/reports/ReportsPage").then((module) => ({
    default: module.ReportsPage,
  })),
);
const ETLPipelinesPage = lazy(() =>
  import("../pages/pipelines/ETLPipelinesPage").then((module) => ({
    default: module.ETLPipelinesPage,
  })),
);
const SettingsPage = lazy(() =>
  import("../pages/settings/SettingsPage").then((module) => ({
    default: module.SettingsPage,
  })),
);

function withLoading(element: ReactNode) {
  return (
    <Suspense fallback={<LoadingState label="Loading workspace..." />}>
      {element}
    </Suspense>
  );
}

export const router = createBrowserRouter([
  {
    element: <GuestRoute />,
    children: [
      {
        element: <AuthLayout />,
        children: [
          { path: "/login", element: withLoading(<LoginPage />) },
          { path: "/signup", element: withLoading(<SignupPage />) },
          { path: "/forgot-password", element: withLoading(<ForgotPasswordPage />) },
          { path: "/reset-password", element: withLoading(<ResetPasswordPage />) },
        ],
      },
    ],
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/", element: withLoading(<OverviewPage />) },
          { path: "/datasets", element: withLoading(<DatasetsPage />) },
          { path: "/datasets/:datasetId", element: withLoading(<DatasetDetailsPage />) },
          { path: "/assistant", element: withLoading(<AssistantPage />) },
          { path: "/pipelines", element: withLoading(<ETLPipelinesPage />) },
          { path: "/dashboard", element: withLoading(<DashboardPage />) },
          { path: "/reports", element: withLoading(<ReportsPage />) },
          { path: "/settings", element: withLoading(<SettingsPage />) },
          { path: "*", element: withLoading(<NotFoundPage />) },
        ],
      },
    ],
  },
]);
