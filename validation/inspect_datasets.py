import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

print("=" * 70)
print("HCLTECH HACKATHON - DAY 01")
print("MEMBER 4 - DATASET INSPECTION")
print("=" * 70)

for folder in ["raw", "cleaned", "rejected"]:

    print(f"\n{'=' * 70}")
    print(f"{folder.upper()} DATASETS")
    print("=" * 70)

    for file in sorted((DATA_DIR / folder).glob("*.csv")):

        try:
            df = pd.read_csv(file)

            print(f"\nFile: {file.name}")
            print(f"Total Records: {len(df)}")
            print(f"Total Columns: {len(df.columns)}")
            print(f"Columns: {df.columns.tolist()}")
            print(f"Missing Values: {df.isna().sum().sum()}")
            print(f"Duplicate Rows: {df.duplicated().sum()}")

            if folder == "cleaned":
                print("\nData Types:")
                print(df.dtypes)

                print("\nSample Records:")
                print(df.head(2).to_string(index=False))

        except pd.errors.EmptyDataError:
            print(f"\nFile: {file.name}")
            print("Empty file without headers")

        except Exception as e:
            print(f"\nError reading {file.name}: {e}")

print("\n" + "=" * 70)
print("DATASET INSPECTION COMPLETED")
print("=" * 70)