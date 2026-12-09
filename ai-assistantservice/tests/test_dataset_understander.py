
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler
from app.tools.dataset_understander import DatasetUnderstander


def main():
    loader = DatasetLoader()
    df = loader.load("data/test_datasets/ecommerce.csv")

    profiler = DatasetProfiler()
    profile = profiler.profile(df)

    understander = DatasetUnderstander()
    result = understander.understand(
        dataset_profile=profile,
        user_description="This dataset contains e-commerce sales transactions.",
    )

    print("\n========== DATASET UNDERSTANDING ==========")

    print("\nBusiness Domain:")
    print(result["business_domain"])

    print("\nDataset Purpose:")
    print(result["dataset_purpose"])

    print("\nColumn Groups:")
    for group in result["column_groups"]:
        print("-", group)

    print("\nPossible Relationships:")
    for relationship in result["possible_relationships"]:
        print("-", relationship)

    print("\nUncertainties:")
    for uncertainty in result["uncertainties"]:
        print("-", uncertainty)


if __name__ == "__main__":
    main()
