
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler
from app.tools.column_selector import ColumnSelector

# 1. Load dataset
loader = DatasetLoader()

df = loader.load(
    "data/test_datasets/ecommerce.csv"
)

# 2. Profile dataset
profiler = DatasetProfiler()

profile = profiler.profile(df)

# 3. Give Ollama some business context
dataset_understanding = {
    "business_domain": "E-commerce",
    "dataset_purpose": "Analyze sales and customer purchases",
    "column_groups": ["Orders", "Customers", "Products"],
    "possible_relationships": [
        "customer_id identifies customers",
        "order_id identifies orders"
    ],
    "uncertainties": []
}

# 4. Select columns
selector = ColumnSelector()

result = selector.select_columns(
    dataset_profile=profile,
    dataset_understanding=dataset_understanding
)

# 5. Display results
print("\n========== SELECTED COLUMNS ==========")

for column in result["selected_columns"]:
    print(column)

print("\n========== EXCLUDED COLUMNS ==========")

for column in result["excluded_columns"]:
    print(column)
