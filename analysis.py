"""Check the data, find the approval rule, and measure its accuracy.

Run:  python analysis.py
"""
from itertools import product
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from loan_logic import RULE

HERE = Path(__file__).parent
DATA = HERE / "data" / "loan_approval_dataset.csv"


def load_data():
    df = pd.read_csv(DATA)
    df["approved"] = df["loan_status"].eq("Approved")
    df["loan_to_income"] = df["loan_amount"] / df["income_annum"]
    return df


def predict(df, min_cibil, short_term, min_ratio):
    """Apply the rule to every row at once."""
    return (df["cibil_score"] >= min_cibil) | (
        (df["loan_term"] <= short_term) & (df["loan_to_income"] >= min_ratio)
    )


def split(df):
    """Keep 20% of rows aside for testing, with the same approval rate."""
    return train_test_split(df, test_size=0.2, random_state=42, stratify=df["approved"])


def find_rule(train):
    """Try many settings on the training rows and keep the most accurate."""
    best = (0, None)
    ratios = [x / 10 for x in range(20, 40)]
    for settings in product(range(500, 620, 10), (0, 2, 4, 6, 8), ratios):
        accuracy = (predict(train, *settings) == train["approved"]).mean()
        if accuracy > best[0]:
            best = (accuracy, settings)
    return best


def main():
    df = load_data()
    print("1. DATA CHECKS")
    print(f"Rows: {len(df)}")
    print(f"Blank cells: {df.isna().sum().sum()}")
    print(f"Repeated loan IDs: {df['loan_id'].duplicated().sum()}")
    print(f"Negative residential asset values: {(df['residential_assets_value'] < 0).sum()}")

    print("\n2. APPROVAL RATE BY CIBIL SCORE")
    bands = pd.cut(df["cibil_score"], [299, 399, 499, 549, 599, 649, 699, 749, 799, 900])
    by_cibil = df.groupby(bands, observed=True)["approved"].agg(["size", "mean"])
    by_cibil.index = [f"{b.left + 1:.0f}-{b.right:.0f}" for b in by_cibil.index]
    by_cibil.columns = ["applications", "approval_rate"]
    print(by_cibil.round(3))

    print("\n3. APPROVAL RATE BY TERM, CIBIL BELOW 550")
    by_term = df[df["cibil_score"] < 550].groupby("loan_term")["approved"].agg(["size", "mean"])
    by_term.columns = ["applications", "approval_rate"]
    print(by_term.round(3))

    train, test = split(df)
    accuracy, settings = find_rule(train)
    print("\n4. RULE FOUND ON TRAINING ROWS")
    print(f"CIBIL >= {settings[0]}, or term <= {settings[1]} years and loan/income >= {settings[2]}")
    print(f"Training accuracy: {accuracy:.1%}")
    if settings != (RULE.min_cibil, RULE.short_term_years, RULE.min_loan_to_income):
        print("Note: these settings differ from RULE in loan_logic.py. Update that file.")

    actual = test["approved"]
    result = predict(test, *settings)
    print(f"\n5. ACCURACY ON {len(test)} TEST ROWS")
    print(f"Approve everyone: {actual.mean():.1%}")
    print(f"CIBIL only:       {((test['cibil_score'] >= settings[0]) == actual).mean():.1%}")
    print(f"Full rule:        {(result == actual).mean():.1%}")
    print(f"Wrongly approved: {(result & ~actual).sum()}")
    print(f"Wrongly rejected: {(~result & actual).sum()}")

    out = HERE / "results"
    out.mkdir(exist_ok=True)
    by_cibil.to_csv(out / "approval_by_cibil.csv", index_label="cibil_band")
    by_term.to_csv(out / "approval_by_term.csv")
    print("\nTables saved in the results folder.")


if __name__ == "__main__":
    main()
