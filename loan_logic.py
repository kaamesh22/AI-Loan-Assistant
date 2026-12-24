"""All decisions and maths live here. The AI never calculates anything."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """The settings found by analysis.py on the training rows."""
    min_cibil: int = 550
    short_term_years: int = 4
    min_loan_to_income: float = 3.0


RULE = Rule()


def decide(cibil, term_years, income, loan, rule=RULE):
    """Return (decision, reason) for one applicant."""
    if income <= 0 or loan <= 0 or term_years <= 0:
        raise ValueError("Income, loan amount and term must be above zero.")
    if not 300 <= cibil <= 900:
        raise ValueError("CIBIL score must be from 300 to 900.")

    if cibil >= rule.min_cibil:
        return "Approved", f"CIBIL score is {rule.min_cibil} or more."
    if term_years <= rule.short_term_years and loan / income >= rule.min_loan_to_income:
        return "Approved", (
            f"CIBIL is below {rule.min_cibil}, but the term is {rule.short_term_years} years "
            f"or less and the loan is at least {rule.min_loan_to_income:g} times income."
        )
    return "Rejected", (
        f"CIBIL is {rule.min_cibil - cibil} points below {rule.min_cibil}, "
        "and the short-loan exception does not apply."
    )


def monthly_emi(loan, yearly_rate_percent, months):
    """EMI for a fixed, reducing-balance loan."""
    r = yearly_rate_percent / 12 / 100
    if r == 0:
        return loan / months
    return loan * r / (1 - (1 + r) ** -months)


def offer_cost(loan, yearly_rate_percent, months, upfront_charges):
    """EMI, interest, total extra cost and real yearly rate of a loan offer."""
    if not 0 <= upfront_charges < loan:
        raise ValueError("Upfront charges must be zero or more, and below the loan amount.")
    emi = monthly_emi(loan, yearly_rate_percent, months)
    interest = emi * months - loan

    # Real rate: the monthly rate at which the EMIs equal the money actually received.
    received, low, high = loan - upfront_charges, 0.0, 1.0
    for _ in range(100):
        mid = (low + high) / 2
        value = emi * months if mid == 0 else emi * (1 - (1 + mid) ** -months) / mid
        low, high = (mid, high) if value > received else (low, mid)

    return {
        "emi": emi,
        "interest": interest,
        "upfront": upfront_charges,
        "extra_cost": interest + upfront_charges,
        "real_rate": low * 12 * 100,
    }


def rupees(amount):
    """Format a number the Indian way: 1234567 -> ₹12,34,567."""
    digits = str(abs(round(amount)))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if round(amount) < 0 else "") + "₹" + ",".join(groups + [tail])
