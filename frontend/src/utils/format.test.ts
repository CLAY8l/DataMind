import { describe, expect, it } from "vitest";
import { formatDate, formatNumber } from "./format";

describe("format helpers", () => {
  it("formats finite values and renders missing values as an em dash", () => {
    expect(formatNumber(1234.5)).toContain("1,234.5");
    expect(formatNumber(null)).toBe("—");
    expect(formatNumber(Number.NaN)).toBe("—");
  });

  it("handles invalid dates without throwing", () => {
    expect(formatDate("not-a-date")).toBe("Unknown date");
    expect(formatDate("2026-01-03")).toContain("Jan");
  });
});
