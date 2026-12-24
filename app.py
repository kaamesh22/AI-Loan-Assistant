"""The website. Run:  streamlit run app.py"""
import altair as alt
import streamlit as st

from ai_helper import ask_gemini, build_prompt, check_answer, has_api_key
from analysis import load_data, predict, split
from loan_logic import RULE, decide, monthly_emi, offer_cost, rupees

LANGUAGES = ["English", "Hindi", "Bengali", "Gujarati", "Kannada", "Malayalam",
             "Marathi", "Punjabi", "Tamil", "Telugu"]

st.set_page_config(page_title="Loan decision assistant", layout="wide")
data = st.cache_data(load_data)()


def checker():
    left, right = st.columns([2, 3], gap="large")
    with left:
        loan_id = st.number_input("Load a real application (ID 1 to 4269)", 1, 4269,
                                  value=None, placeholder="Leave blank to type your own")
        row = None if loan_id is None else data[data["loan_id"] == loan_id].iloc[0]

        def start(column, default):
            return default if row is None else int(row[column])

        # The key includes the ID so that the fields refill when another row is loaded.
        k = str(loan_id)
        income = st.number_input("Yearly income (₹)", 1, value=start("income_annum", 900000), step=50000, key="income" + k)
        loan = st.number_input("Loan amount (₹)", 1, value=start("loan_amount", 2500000), step=50000, key="loan" + k)
        term = st.number_input("Term (years)", 1, 40, value=start("loan_term", 10), key="term" + k)
        cibil = st.number_input("CIBIL score", 300, 900, value=start("cibil_score", 640), key="cibil" + k)
        rate = st.number_input("Interest rate (% a year)", 0.0, 60.0, 10.0, step=0.25)
        other = st.number_input("Other EMIs a month (₹)", 0, value=0, step=1000)
        limit = st.number_input("Safe limit: % of monthly income for EMIs", 1, 100, 40)
        st.caption("Rate, other EMIs and the limit are your assumptions. They are not in the dataset.")

    decision, reason = decide(cibil, term, income, loan)
    emi = monthly_emi(loan, rate, term * 12)
    share = (emi + other) / (income / 12) * 100
    with right:
        (st.success if decision == "Approved" else st.error)(f"**Predicted decision: {decision}**\n\n{reason}")
        unchanged = row is not None and (income, loan, term, cibil) == tuple(
            int(row[c]) for c in ("income_annum", "loan_amount", "loan_term", "cibil_score"))
        if unchanged:
            st.write(f"The dataset says: **{row['loan_status']}**")
        a, b, c = st.columns(3)
        a.metric("Monthly EMI", rupees(emi))
        b.metric("Income used for EMIs", f"{share:.1f}%")
        c.metric("Loan ÷ yearly income", f"{loan / income:.2f}x")
        if share > limit:
            st.warning(f"EMIs are above your safe limit of {limit}%.")

        facts = {
            "Predicted decision": decision,
            "Reason": reason,
            "CIBIL score": cibil,
            "Yearly income": rupees(income),
            "Loan amount": rupees(loan),
            "Term": f"{term} years",
            "Estimated EMI": f"{rupees(emi)} a month at an assumed {rate:g}% a year",
            "Income used for all EMIs": f"{share:.1f}%, {'above' if share > limit else 'within'} the chosen limit of {limit}%",
        }
        st.subheader("Explain this result")
        prompt = build_prompt(facts, st.selectbox("Language", LANGUAGES))
        if has_api_key():
            if st.button("Explain with Gemini", type="primary"):
                try:
                    with st.spinner("Asking Gemini..."):
                        answer = ask_gemini(prompt)
                except Exception as error:  # network, key, quota or model problem
                    st.error(f"Gemini did not answer: {error}")
                else:
                    st.text(answer)
                    checks = check_answer(answer, facts)
                    if checks["made_up_numbers"]:
                        st.warning(f"Numbers not in the facts: {checks['made_up_numbers']}")
                    if not checks["within_word_limit"]:
                        st.warning("The answer is over the word limit.")
        else:
            st.info("Set GEMINI_API_KEY to get answers here. Until then, copy this prompt into Gemini.")
        with st.expander("See the prompt", expanded=not has_api_key()):
            st.code(prompt, language=None, wrap_lines=True)


def offers():
    st.write("A lower interest rate can still cost more once fees are added. These lenders are made up.")
    a, b = st.columns(2)
    loan = a.number_input("Loan amount for both offers (₹)", 1, value=1000000, step=50000)
    months = b.number_input("Term for both offers (months)", 1, 480, 60)
    results = {}
    samples = (("Sample Bank A", 10.0, 25000, 15000), ("Sample Bank B", 10.5, 2000, 0))
    for i, (column, sample) in enumerate(zip(st.columns(2, gap="large"), samples)):
        with column:
            name = st.text_input("Lender", sample[0], key=f"n{i}")
            rate = st.number_input("Interest rate (% a year)", 0.0, 60.0, sample[1], step=0.25, key=f"r{i}")
            fee = st.number_input("Processing fee with GST (₹)", 0, value=sample[2], key=f"f{i}")
            extra = st.number_input("Insurance and other upfront charges (₹)", 0, value=sample[3], key=f"x{i}")
            try:
                cost = offer_cost(loan, rate, months, fee + extra)
            except ValueError as error:
                st.error(str(error))
                continue
            results[i] = (name, cost)
            st.metric("Total extra cost", rupees(cost["extra_cost"]))
            st.write(f"EMI {rupees(cost['emi'])}. Interest {rupees(cost['interest'])}. "
                     f"Real yearly rate {cost['real_rate']:.2f}%.")
    if len(results) == 2:
        (name_a, cost_a), (name_b, cost_b) = results[0], results[1]
        gap = cost_a["extra_cost"] - cost_b["extra_cost"]
        if round(gap) == 0:
            st.success("Both offers cost the same.")
        else:
            st.success(f"{name_b if gap > 0 else name_a} costs {rupees(abs(gap))} less in total.")


def data_page():
    _, test = split(data)
    result = predict(test, RULE.min_cibil, RULE.short_term_years, RULE.min_loan_to_income)
    a, b, c = st.columns(3)
    a.metric("Applications", f"{len(data):,}")
    b.metric("Approved", f"{data['approved'].mean():.1%}")
    c.metric("Rule accuracy on test rows", f"{(result == test['approved']).mean():.1%}")

    st.subheader("Approval jumps at a CIBIL score of 550")
    chart = data.assign(band=data["cibil_score"] // 50 * 50).groupby("band", as_index=False)["approved"].mean()
    st.altair_chart(alt.Chart(chart).mark_bar(color="#0b6791").encode(
        x=alt.X("band:O", title="CIBIL score (start of each 50-point band)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("approved:Q", title="Approval rate", axis=alt.Axis(format="%")),
        tooltip=["band", alt.Tooltip("approved", format=".1%")]))

    st.subheader("Below 550, only 2 and 4 year loans were approved")
    low = data[data["cibil_score"] < 550].groupby("loan_term", as_index=False)["approved"].mean()
    st.altair_chart(alt.Chart(low).mark_bar(color="#cf4520").encode(
        x=alt.X("loan_term:O", title="Term (years)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("approved:Q", title="Approval rate", axis=alt.Axis(format="%")),
        tooltip=["loan_term", alt.Tooltip("approved", format=".1%")]))
    st.caption("The cut-offs are unusually clean, so the data may be simulated. 550 is not a real bank policy.")


st.title("Loan decision assistant")
tabs = st.tabs(["Check a loan", "Compare offers", "The data"])
for tab, page in zip(tabs, (checker, offers, data_page)):
    with tab:
        page()
st.caption("Learning project on sample data. Not a lending decision or financial advice.")
