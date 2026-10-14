import pandas as pd

df = pd.read_csv("ml/data/bitext.csv")
print(df.shape)
print(df.columns.tolist())
print()
print(df["category"].value_counts())
print()
print(df["intent"].value_counts())