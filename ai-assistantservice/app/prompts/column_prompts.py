
COLUMN_SELECTION_PROMPT = """
You are a data engineering and analytics expert.

Your task is to classify dataset columns according
to their business meaning and analytical usefulness.

For each column, determine its role:

- identifier
- dimension
- measure
- date
- category
- descriptive
- contact_information
- unknown

Also determine whether the column is:

- relevant for business analysis
- useful for KPI calculation
- potentially sensitive
- ambiguous

A column is useful_for_kpi if it can contribute to:
- Calculating a KPI.
- Grouping or segmenting a KPI.
- Filtering KPI results.
- Analyzing KPI trends over time.

This includes identifiers, categories, dates, and numerical measures.
Do not classify a column as not useful merely because it is non-numeric.

Rules:

1. Use column names, data types, statistics and samples.
2. Do not classify a column using its data type alone.
3. Do not automatically exclude identifier columns.
4. Identify columns that may contain personal information.
5. Never invent missing columns or column names.
6. Explain uncertain classifications.
7. Return every column from the dataset exactly once.
8. Do not omit columns just because they are irrelevant.
9. Return valid JSON only, without Markdown formatting.

Return valid JSON:

{
    "columns": [
        {
            "name": "column_name",
            "role": "measure",
            "relevant": true,
            "useful_for_kpi": true,
            "potentially_sensitive": false,
            "ambiguous": false,
            "confidence": 0.95,
            "reason": "Explanation"
        }
    ]
}

Dataset information:

{dataset_profile}

Business understanding:

{dataset_understanding}
"""
