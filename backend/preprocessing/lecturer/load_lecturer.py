from preprocessing.lecturer.loader import load_lecturer_data

data = load_lecturer_data()

for name, df in data.items():
    print(f"\n--- {name} ---")
    print(f"Rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    print(df.head())
