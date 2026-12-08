import axios from "axios";

export function getApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          typeof item?.msg === "string" ? item.msg : "Invalid request",
        )
        .join(", ");
    }
    if (error.code === "ERR_NETWORK") {
      return "Could not reach the service. Check that it is running and try again.";
    }
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}
