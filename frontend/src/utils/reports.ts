import type { DatasetOverview, DatasetReport } from "../types/datasets";

function filename(prefix: string, extension: "xlsx" | "pdf"): string {
  const date = new Date().toISOString().slice(0, 10);
  return `datamind_${prefix}_${date}.${extension}`;
}

export async function exportExcelReport(
  reportName: string,
  overview: DatasetOverview,
  report?: DatasetReport | null,
): Promise<void> {
  const ExcelJS = (await import("exceljs")).default;
  const workbook = new ExcelJS.Workbook();
  workbook.creator = "DataMind";
  workbook.created = new Date();

  const summary = workbook.addWorksheet("Executive Summary");
  summary.columns = [
    { header: "Field", key: "field", width: 24 },
    { header: "Value", key: "value", width: 48 },
  ];
  summary.addRows([
    { field: "Dataset", value: reportName },
    { field: "Dataset ID", value: overview.dataset_id },
    { field: "Report date", value: new Date().toISOString() },
    { field: "Rows", value: overview.row_count },
    { field: "Columns", value: overview.column_count },
  ]);

  const kpis = workbook.addWorksheet("KPI Analysis");
  kpis.columns = [
    { header: "KPI", key: "name", width: 32 },
    { header: "Operation", key: "operation", width: 18 },
    { header: "Value", key: "value", width: 18 },
  ];
  (report?.kpis ?? []).forEach((kpi) =>
    kpis.addRow({ name: kpi.name, operation: kpi.operation, value: kpi.value }),
  );

  const data = workbook.addWorksheet("Data Analysis");
  data.columns = [
    { header: "Column", key: "name", width: 28 },
    { header: "Data type", key: "dtype", width: 18 },
    { header: "Missing values", key: "missing", width: 18 },
  ];
  overview.columns.forEach((column) =>
    data.addRow({
      name: column.name,
      dtype: column.dtype,
      missing: column.missing_values,
    }),
  );

  const quality = workbook.addWorksheet("Data Quality");
  quality.columns = [
    { header: "Column", key: "name", width: 28 },
    { header: "Missing values", key: "missing", width: 18 },
  ];
  overview.columns.forEach((column) =>
    quality.addRow({ name: column.name, missing: column.missing_values }),
  );

  for (const worksheet of workbook.worksheets) {
    worksheet.getRow(1).font = { bold: true, color: { argb: "FFFFFFFF" } };
    worksheet.getRow(1).fill = {
      type: "pattern",
      pattern: "solid",
      fgColor: { argb: "FF3157A6" },
    };
    worksheet.views = [{ state: "frozen", ySplit: 1 }];
    worksheet.autoFilter = {
      from: { row: 1, column: 1 },
      to: { row: worksheet.rowCount, column: worksheet.columnCount },
    };
  }

  const bytes = await workbook.xlsx.writeBuffer();
  const blob = new Blob([bytes], {
    type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  });
  downloadBlob(blob, filename(reportName.replace(/[^a-z0-9]+/gi, "_").replace(/^_|_$/g, "").toLowerCase() || "report", "xlsx"));
}

export async function exportPdfReport(
  reportName: string,
  overview: DatasetOverview,
  report?: DatasetReport | null,
): Promise<void> {
  const { jsPDF } = await import("jspdf");
  const { default: autoTable } = await import("jspdf-autotable");
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const date = new Date();

  doc.setFillColor(24, 38, 74);
  doc.rect(0, 0, 595, 842, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(28);
  doc.text("DataMind", 48, 82);
  doc.setFontSize(20);
  doc.text("Business Intelligence Report", 48, 122);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(12);
  doc.text(reportName, 48, 155);
  doc.text(`Generated ${date.toLocaleDateString()}`, 48, 178);
  doc.setTextColor(30, 41, 59);
  doc.addPage();

  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("Executive Summary", 48, 52);
  autoTable(doc, {
    startY: 72,
    head: [["Field", "Value"]],
    body: [
      ["Dataset", reportName],
      ["Rows", overview.row_count.toLocaleString()],
      ["Columns", overview.column_count.toLocaleString()],
      ["Generated", date.toLocaleString()],
    ],
    styles: { fontSize: 9 },
    headStyles: { fillColor: [49, 87, 166] },
  });

  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.text("KPI Analysis", 48, (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 36);
  autoTable(doc, {
    startY: (doc as unknown as { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 48,
    head: [["KPI", "Operation", "Value"]],
    body: (report?.kpis ?? []).map((kpi) => [
      kpi.name,
      kpi.operation,
      kpi.value === null ? "—" : kpi.value.toLocaleString(),
    ]),
    styles: { fontSize: 9 },
    headStyles: { fillColor: [49, 87, 166] },
  });

  doc.addPage();
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("Dataset Overview", 48, 52);
  autoTable(doc, {
    startY: 72,
    head: [["Column", "Type", "Missing"]],
    body: overview.columns.map((column) => [
      column.name,
      column.dtype,
      column.missing_values.toLocaleString(),
    ]),
    styles: { fontSize: 8 },
    headStyles: { fillColor: [49, 87, 166] },
  });

  const pageCount = doc.getNumberOfPages();
  for (let page = 1; page <= pageCount; page += 1) {
    doc.setPage(page);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.setTextColor(100, 116, 139);
    doc.text(`DataMind · Page ${page} of ${pageCount}`, 48, 820);
  }

  doc.save(filename(reportName.replace(/[^a-z0-9]+/gi, "_").replace(/^_|_$/g, "").toLowerCase() || "report", "pdf"));
}

function downloadBlob(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}
