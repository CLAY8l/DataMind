
from app.services.dataset_chat_service import DatasetChatService

from app.tools.analytics.kpi_tools import get_kpi

from app.tools.analytics.product_tools import (
    get_revenue_by_product,
    get_top_product_by_revenue
)
from app.tools.analytics.time_series_tools import (
    get_revenue_over_time,
    get_highest_revenue_day
)
from app.tools.analytics.dataset_tools import (
    get_dataset_overview,
    get_dataset_columns
)


service = DatasetChatService()

dataset_info = service.load_dataset(
    "5ce41af9-dd51-4eaa-96b8-87471e221690"
)

analysis_result = dataset_info["analysis_result"]


# Test 1: Total revenue
revenue = get_kpi(
    analysis_result,
    "total_revenue"
)

print("Total Revenue:", revenue["value"])


# Test 2: Revenue by product
products = get_revenue_by_product(analysis_result)

print("\nRevenue by Product:")

for product in products:
    print(product)


# Test 3: Top product
top_product = get_top_product_by_revenue(analysis_result)

print("\nTop Product:", top_product)

# Test 4: Revenue over time
daily_revenue = get_revenue_over_time(analysis_result)

print("\nRevenue Over Time:")

for day in daily_revenue:
    print(day)


# Test 5: Highest revenue day
highest_day = get_highest_revenue_day(analysis_result)

print("\nHighest Revenue Day:", highest_day)

# Test 6: Dataset overview
overview = get_dataset_overview(analysis_result)

print("\nDataset Overview:")
print(overview)


# Test 7: Dataset columns
columns = get_dataset_columns(analysis_result)

print("\nDataset Columns:")
print(columns)