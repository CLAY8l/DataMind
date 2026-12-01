
from app.tools.dataset_loader import DatasetLoader

# Initialize loader
loader = DatasetLoader()

# Load the dataset
df = loader.load("data/test_datasets/ecommerce.csv")

# Display the result
print("\nDataset loaded successfully!")
print("\nFirst five rows:")
print(df.head())

print("\nDataset shape:")
print(df.shape)

print("\nColumn names:")
print(df.columns.tolist())
