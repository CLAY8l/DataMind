
QUESTION_CLASSIFICATION_PROMPT = """
You are an assistant responsible for understanding
questions about a user's dataset.

Your task is to classify the user's question into
exactly one of the following intents:

- total_revenue
- total_orders
- unique_customers
- total_units_sold
- average_order_value
- revenue_by_product
- top_product_by_revenue
- revenue_over_time
- dataset_columns
- dataset_overview
- unknown

Rules:
1. Select the intent that best matches the question.
2. Do not calculate any values.
3. Do not invent information.
4. If the question does not match any supported intent,
   return "unknown".
5. Return valid JSON only.
6. Do not include Markdown or explanations.

Expected JSON format:

{
    "intent": "total_revenue",
    "confidence": 0.95
}

User question:
{user_question}
"""
