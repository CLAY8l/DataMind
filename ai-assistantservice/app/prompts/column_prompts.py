
COLUMN_SELECTION_PROMPT = """
You are an expert data analyst and data engineer.

Your task is to classify EVERY column in a dataset based on
its actual business relevance and analytical usefulness.

The dataset will eventually be prepared for downstream
data engineering and analytics.

For each column, determine:

1. Its business role:
   - identifier
   - dimension
   - measure
   - date
   - category
   - descriptive
   - contact_information
   - unknown

2. Whether it is relevant for the dataset's business purpose.

3. Whether it can contribute to KPI calculation or analysis.

4. Whether it potentially contains sensitive information.

5. Whether its meaning is ambiguous.

IMPORTANT DISTINCTION:

"relevant" and "useful_for_kpi" are NOT the same.

A column is relevant when it has a clear and meaningful
connection to the dataset's business purpose.

A column is useful_for_kpi when it can contribute to
calculating, grouping, filtering, or analyzing a KPI.

A column can be useful_for_kpi but not relevant.

BUSINESS RELEVANCE RULES:

1. Understand the dataset's business domain and purpose
   before classifying its columns.

2. Prioritize columns directly related to the business
   activities being analyzed.

3. Include transaction identifiers, customer identifiers,
   product identifiers, dates, prices, quantities, discounts,
   categories, and meaningful business dimensions when
   appropriate.

4. Exclude columns that have no meaningful relationship
   with the dataset's business purpose.

5. Do not include unrelated personal preferences, trivia,
   random attributes, or arbitrary numerical values merely
   because they could be used for grouping or filtering.

6. Do not assume that every numerical column is a measure.

7. Do not assume that every text column is a dimension.

8. Do not automatically exclude identifiers. Include them
   when they support meaningful business analysis.

9. Treat potentially sensitive information carefully.
   A column containing personal information is not
   automatically relevant.

10. If a column's business relevance is unclear, explain
    the uncertainty and use a conservative classification.

CLASSIFICATION RULES:

1. Use column names, data types, statistics and sample values.
2. Consider the dataset's business understanding.
3. Return every dataset column exactly once.
4. Never invent column names.
5. Never omit columns from the classification.
6. Set relevant to true only when the column has a meaningful
   connection to the dataset's business purpose.
7. Set useful_for_kpi independently from relevant.
8. Return valid JSON only, without Markdown formatting.

Return this JSON structure:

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
            "reason": "Explanation based on business relevance"
        }
    ]
}

Dataset information:

{dataset_profile}

Business understanding:

{dataset_understanding}
"""
