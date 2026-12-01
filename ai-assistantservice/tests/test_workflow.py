
from pathlib import Path

from app.orchestration.graph import build_graph
from app.agents.dataset_agent import DatasetAgent


# Get the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Sample dataset
DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "test_datasets"
    / "ecommerce.csv"
)



def main():

    # 1. Build the LangGraph workflow
    graph = build_graph()

    # 2. Initialize the DatasetAgent
    agent = DatasetAgent(graph)

    # 3. Execute dataset analysis through the agent
    print("\nStarting DataMind AI workflow...\n")

    result = agent.analyze_dataset(
        dataset_id="ecommerce-demo",
        file_path=str(DATASET_PATH),
        dataset_description=(
            "An e-commerce dataset containing customer orders, "
            "products, prices, quantities, discounts and dates."
        ),
        user_message=(
            "Analyze this e-commerce dataset and recommend "
            "the most useful business KPIs."
        )
    )

    # 4. Display the results
    print("\n========== DATASET PROFILE ==========")
    print(result["dataset_profile"]["dataset_overview"])

    print("\n========== DATASET UNDERSTANDING ==========")
    print(result["dataset_understanding"])

    print("\n========== SELECTED COLUMNS ==========")
    for column in result["selected_columns"]:
        print(column["name"], "-", column["reason"])

    print("\n========== RECOMMENDED KPIs ==========")
    for kpi in result["recommended_kpis"]:
        print(
            kpi["id"],
            "| Priority:",
            kpi["priority"],
            "| Reason:",
            kpi["reason"]
        )

    print("\n========== KPI CALCULATION RESULTS ==========")
    print(result["kpi_results"])

    print("\nWorkflow completed successfully!")


if __name__ == "__main__":
    main()
