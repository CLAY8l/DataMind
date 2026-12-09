from app.tools.dataset_loader import DatasetLoader
from app.tools.kpi_calculator import KPICalculator


def main():
    loader = DatasetLoader()
    df = loader.load("data/test_datasets/ecommerce.csv")

    recommended_kpis = [
        {"id": "total_revenue", "name": "Total Revenue", "priority": "high"},
        {"id": "total_orders", "name": "Total Orders", "priority": "high"},
        {
            "id": "average_order_value",
            "name": "Average Order Value",
            "priority": "high",
        },
        {"id": "total_units_sold", "name": "Total Units Sold", "priority": "low"},
        {"id": "unique_customers", "name": "Unique Customers", "priority": "medium"},
        {
            "id": "revenue_by_product",
            "name": "Revenue by Product",
            "priority": "medium",
        },
        {
            "id": "revenue_over_time",
            "name": "Revenue Over Time",
            "priority": "medium",
        },
    ]

    calculator = KPICalculator()
    result = calculator.calculate(df=df, recommended_kpis=recommended_kpis)

    print("\n========== KPI CALCULATION RESULTS ==========")
    for kpi in result["results"]:
        print(f"\nKPI: {kpi['name']}")
        print(f"Value: {kpi['value']}")
        print(f"Formula: {kpi['formula_used']}")

    print(f"\nTotal calculated KPIs: {result['total_calculated']}")


if __name__ == "__main__":
    main()
