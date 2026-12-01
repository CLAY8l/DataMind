
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler
from app.tools.column_selector import ColumnSelector
from app.tools.kpi_analyzer import KPIAnalyzer


# 1. Load dataset
loader = DatasetLoader()
df = loader.load("data/test_datasets/ecommerce.csv")

# 2. Profile dataset
profiler = DatasetProfiler()
profile = profiler.profile(df)

# 3. Define business understanding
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

column_result = selector.select_columns(
    dataset_profile=profile,
    dataset_understanding=dataset_understanding
)

# 5. Analyze KPIs
analyzer = KPIAnalyzer()

result = analyzer.analyze(
    dataset_understanding=dataset_understanding,
    selected_columns=column_result["selected_columns"],
    user_objective="Analyze e-commerce sales performance."
)

# 6. Display results
print("\n========== IDENTIFIED KPIs ==========")

for kpi in result["identified_kpis"]:
    print(kpi["name"])

print("\n========== RECOMMENDED KPIs ==========")

for kpi in result["recommended_kpis"]:
    print(f"\nName: {kpi['name']}")
    print(f"Formula: {kpi['formula']}")
    print(f"Priority: {kpi['priority']}")
    print(f"Reason: {kpi['reason']}")
