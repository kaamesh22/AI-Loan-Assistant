# Loan decision assistant

Predicts a loan decision with a clear rule, compares the true cost of loan offers, and uses Gemini to explain results in 10 Indian languages.

**Result:** the rule matches 99.5% of 854 test applications. Approving everyone would match 62.2%.

## Run it

You need Python 3.10 or newer. Open a terminal in this folder.

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Mac or Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The site opens at http://localhost:8501.

## Turn on Gemini (optional)

Get an API key from Google AI Studio, set it in the same terminal, then start the app.

- Windows Command Prompt: `set GEMINI_API_KEY=your_key`
- Windows PowerShell: `$env:GEMINI_API_KEY="your_key"`
- Mac or Linux: `export GEMINI_API_KEY="your_key"`

Without a key, the app shows a prompt to copy into Gemini. If the model name changes, set `GEMINI_MODEL` in the same way. Never put your key in the code or on GitHub.

## Other commands

- `python analysis.py` checks the data and finds the rule
- `pytest` runs the tests

## Files

| File | What it does |
| --- | --- |
| `analysis.py` | Checks data, finds the rule on 80% of rows, tests it on 20% |
| `loan_logic.py` | Decision rule, EMI and true cost of offers |
| `ai_helper.py` | AI prompt, Gemini call and answer checks |
| `app.py` | Streamlit website |
| `tests/` | Automatic tests |
| `data/` | 4,269 loan applications |
| `website/` | The HTML, CSS and JavaScript version |

To open the `website` version, run `python -m http.server 8000 -d website` and visit http://localhost:8000. Its built-in AI buttons work only inside Claude, but the copy-prompt buttons work anywhere.

## The rule

Approve if CIBIL is 550 or more, or if the term is 4 years or less and the loan is at least 3 times yearly income. Reject otherwise.

## Limits

- The cut-offs are unusually clean, so the data may be simulated. 550 is not a bank policy.
- The full dataset was explored before the split, so the idea for the rule had seen all rows. Its settings used training rows only.
- The data has no interest rates, lender names or dates.
- This is a learning project, not a lending decision or financial advice.

## Data

[Loan-Approval-Prediction-Dataset](https://www.kaggle.com/datasets/architsharma01/loan-approval-prediction-dataset) by Archit Sharma on Kaggle, taken from the copy in the R package `liver` 1.33. Check the dataset's licence before you share it publicly.

Built with AI assistance.
