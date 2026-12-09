
from langgraph.graph import StateGraph, START, END

from app.agents.state import DatasetAgentState

from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler
from app.tools.dataset_understander import DatasetUnderstander
from app.tools.column_selector import ColumnSelector
from app.tools.kpi_analyzer import KPIAnalyzer
from app.tools.kpi_calculator import KPICalculator


def build_graph():

    # Initialize components
    loader = DatasetLoader()
    profiler = DatasetProfiler()
    understander = DatasetUnderstander()
    selector = ColumnSelector()
    analyzer = KPIAnalyzer()
    calculator = KPICalculator()

    # Node 1: Load dataset
    def load_dataset(state: DatasetAgentState):
        if state.get("dataset") is not None:
            return {}

        df = loader.load(state["file_path"])

        return {
            "dataset": df
        }

    # Node 2: Profile dataset
    def profile_dataset(state: DatasetAgentState):
        profile = profiler.profile(state["dataset"])

        return {
            "dataset_profile": profile
        }

    # Node 3: Understand dataset
    def understand_dataset(state: DatasetAgentState):
        understanding = understander.understand(
            dataset_profile=state["dataset_profile"],
            user_description=state.get("dataset_description", "")
        )

        return {
            "dataset_understanding": understanding
        }

    # Node 4: Select relevant columns
    def select_columns(state: DatasetAgentState):
        result = selector.select_columns(
            dataset_profile=state["dataset_profile"],
            dataset_understanding=state["dataset_understanding"]
        )

        return {
            "selected_columns": result["selected_columns"],
            "excluded_columns": result["excluded_columns"]
        }

    # Node 5: Analyze and recommend KPIs
    def analyze_kpis(state: DatasetAgentState):
        result = analyzer.analyze(
            dataset_understanding=state["dataset_understanding"],
            selected_columns=state["selected_columns"],
            user_objective=state.get(
                "user_message",
                "Identify the most useful business KPIs."
            )
        )

        return {
            "identified_kpis": result["identified_kpis"],
            "recommended_kpis": result["recommended_kpis"]
        }

    # Node 6: Calculate KPI values
    def calculate_kpis(state: DatasetAgentState):
        results = calculator.calculate(
            df=state["dataset"],
            recommended_kpis=state["recommended_kpis"]
        )

        return {
            "kpi_results": results
        }

    # Build LangGraph
    workflow = StateGraph(DatasetAgentState)

    workflow.add_node("load_dataset", load_dataset)
    workflow.add_node("profile_dataset", profile_dataset)
    workflow.add_node("understand_dataset", understand_dataset)
    workflow.add_node("select_columns", select_columns)
    workflow.add_node("analyze_kpis", analyze_kpis)
    workflow.add_node("calculate_kpis", calculate_kpis)

    # Define execution order
    workflow.add_edge(START, "load_dataset")
    workflow.add_edge("load_dataset", "profile_dataset")
    workflow.add_edge("profile_dataset", "understand_dataset")
    workflow.add_edge("understand_dataset", "select_columns")
    workflow.add_edge("select_columns", "analyze_kpis")
    workflow.add_edge("analyze_kpis", "calculate_kpis")
    workflow.add_edge("calculate_kpis", END)

    return workflow.compile()
