from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler


def main():
    loader = DatasetLoader()
    df = loader.load("data/test_datasets/ecommerce.csv")

    profiler = DatasetProfiler()
    profile = profiler.profile(df)

    print("\n========== DATASET OVERVIEW ==========")
    print(profile["dataset_overview"])

    print("\n========== COLUMN DETAILS ==========")
    for column, details in profile["column_details"].items():
        print(f"\nColumn: {column}")
        for key, value in details.items():
            print(f"{key}: {value}")

    print("\n========== DUPLICATES ==========")
    print(profile["duplicate_rows"])

    print("\n========== SAMPLE ROWS ==========")
    print(profile["sample_rows"])


if __name__ == "__main__":
    main()
