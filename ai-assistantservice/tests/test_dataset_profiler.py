
from app.tools.dataset_loader import DatasetLoader
from app.tools.dataset_profiler import DatasetProfiler

# Step 1: Load the dataset
loader = DatasetLoader()

df = loader.load(
    "data/test_datasets/ecommerce.csv"
)

# Step 2: Profile the dataset
profiler = DatasetProfiler()

profile = profiler.profile(df)

# Step 3: Display the results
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
