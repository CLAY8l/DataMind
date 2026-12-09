from app.tools.dataset_loader import DatasetLoader


def main():
    loader = DatasetLoader()
    df = loader.load("data/test_datasets/ecommerce.csv")

    print("\nDataset loaded successfully!")
    print("\nFirst five rows:")
    print(df.head())

    print("\nDataset shape:")
    print(df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())


if __name__ == "__main__":
    main()
