import datetime as dt

import plotly.graph_objects as go
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Theme constants (match .streamlit/config.toml dark background)
# ---------------------------------------------------------------------------
DARK_BG = "#0e1117"
LIGHT_TEXT = "#eaeaea"
GRID_COLOR = "#333333"

st.set_page_config(
    page_title="Retirement Ladder Calculator",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Retirement Ladder Calculator")
st.caption(
    "Singapore-context retirement projection — year-by-year simulation. "
    "CPF is excluded from the investable portfolio; CPF LIFE is shown as a separate income stream."
)

# ---------------------------------------------------------------------------
# Sidebar inputs (realtime — no submit button; reruns on every change)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Inputs")

    st.subheader("Timeline")
    c1, c2 = st.columns(2)
    current_age = c1.number_input("Current age", min_value=20, max_value=70, value=44, step=1)
    target_retirement_age = c2.number_input(
        "Target retirement age",
        min_value=current_age,
        max_value=75,
        value=max(current_age, 45),
        step=1,
    )
    target_end_age = c2.number_input(
        "Target end age",
        min_value=target_retirement_age,
        max_value=105,
        value=max(target_retirement_age, 100),
        step=1,
    )

    st.subheader("Assets & liabilities")
    current_investment_portfolio = st.number_input(
        "Current investment portfolio", value=1_500_000, step=1_000
    )
    current_cash_savings = st.number_input(
        "Current cash / savings", value=0, step=1_000
    )
    outstanding_mortgage = st.number_input(
        "Outstanding mortgage amount", value=250_000, step=1_000
    )
    mortgage_interest_rate = st.number_input(
        "Mortgage interest rate (% p.a.)", value=2.6, step=0.1
    ) / 100.0
    mortgage_end_year = st.number_input(
        "Mortgage end year (calendar year)", value=2038, step=1
    )

    st.subheader("CPF")
    cpf_life_start_age = st.number_input(
        "CPF LIFE start age", min_value=55, max_value=75, value=65, step=1
    )
    cpf_col1, cpf_col2 = st.columns(2)
    current_cpf_oa = cpf_col1.number_input(
        "Current CPF OA", value=52_279, step=1_000,
        disabled=current_age > 55,
        help="Ordinary Account balance. Disabled if above age 55."
    )
    current_cpf_sa = cpf_col2.number_input(
        "Current CPF SA", value=108_189, step=1_000,
        disabled=current_age > 55,
        help="Special Account balance. Disabled if above age 55."
    )
    current_cpf_ra = st.number_input(
        "Current CPF RA", value=0, step=1_000,
        help="Retirement Account balance (typically 0 if below age 55)."
    )
    st.markdown("**EFRS (Enhanced Retirement Sum)**")
    EFRS_GROWTH_RATE = 0.035  # Estimated annual EFRS increment rate
    CURRENT_EFRS = 440_800  # EFRS for 2026
    years_to_55 = max(55 - current_age, 0)
    estimated_efrs_55 = CURRENT_EFRS * ((1 + EFRS_GROWTH_RATE) ** years_to_55)
    st.caption(
        f"Current EFRS (2026): S${CURRENT_EFRS:,.0f}  |  "
        f"Estimated EFRS at age 55 (3.5% p.a. growth): S${estimated_efrs_55:,.0f}"
    )


    st.subheader("Returns & inflation")
    return_pre_retirement = (
        st.number_input("Investment return before retirement (% p.a.)", value=6.0, step=0.1) / 100.0
    )
    return_post_retirement = (
        st.number_input("Investment return after retirement (% p.a.)", value=6.0, step=0.1) / 100.0
    )
    expected_inflation = st.number_input(
        "Expected annual inflation (%)", value=3.5, step=0.1
    ) / 100.0

    st.subheader("Retirement expenses & CPF LIFE")
    annual_living_expenses = st.number_input(
        "Annual living expenses in retirement (today's dollars)", value=60_000, step=1_000
    )

# ---------------------------------------------------------------------------
# Year-by-year simulation
# ---------------------------------------------------------------------------
OA_RATE = 0.026   # CPF Ordinary Account interest rate
SA_RATE = 0.040   # CPF Special Account interest rate
RA_RATE = 0.040   # CPF Retirement Account interest rate (age 55 → CPF LIFE start)

# CPF LIFE payout table — Male (reference data: enrolment amount → monthly payout)
CPF_LIFE_MALE_PAYOUT = [
    (0, 0),
    (80000, 480),
    (85000, 510),
    (90000, 530),
    (100000, 590),
    (105000, 610),
    (110000, 640),
    (115000, 670),
    (120000, 690),
    (125000, 720),
    (130000, 740),
    (135000, 770),
    (140000, 800),
    (145000, 820),
    (150000, 850),
    (155000, 880),
    (160000, 900),
    (165000, 930),
    (170000, 950),
    (175000, 980),
    (180000, 1010),
    (185000, 1030),
    (190000, 1060),
    (195000, 1080),
    (200000, 1110),
    (205000, 1130),
    (210000, 1160),
    (215000, 1190),
    (220000, 1210),
    (225000, 1240),
    (230000, 1260),
    (235000, 1290),
    (240000, 1320),
    (245000, 1340),
    (250000, 1370),
    (255000, 1390),
    (260000, 1420),
    (265000, 1450),
    (270000, 1470),
    (275000, 1500),
    (280000, 1520),
    (285000, 1550),
    (290000, 1580),
    (295000, 1600),
    (300000, 1630),
    (305000, 1650),
    (310000, 1680),
    (315000, 1700),
    (320000, 1730),
    (325000, 1760),
    (330000, 1780),
    (335000, 1810),
    (340000, 1830),
    (345000, 1860),
    (350000, 1890),
    (355000, 1910),
    (360000, 1940),
    (365000, 1960),
    (370000, 1990),
    (375000, 2010),
    (380000, 2040),
    (385000, 2070),
    (390000, 2090),
    (395000, 2120),
    (400000, 2140),
    (405000, 2170),
    (410000, 2200),
    (415000, 2220),
    (420000, 2250),
    (425000, 2270),
    (430000, 2300),
    (435000, 2330),
    (500000, 2680),
    (550000, 2940),
    (600000, 3200),
    (650000, 3470),
    (700000, 3730),
    (750000, 3990),
    (800000, 4250),
    (850000, 4510),
    (900000, 4770),
    (950000, 5030),
    (1000000, 5290),
    (1050000, 5550),
    (1100000, 5810),
    (1150000, 6070),
    (1200000, 6330),
]


def lookup_cpf_life_payout(enrolment_amount: float) -> float:
    """Estimate monthly CPF LIFE payout (male) from enrolment amount via table lookup.

    Returns 0 if enrolment amount <= 0, clamps to the last table entry if above
    the maximum, and linearly interpolates between bracketing entries otherwise.
    """
    if enrolment_amount <= 0:
        return 0.0

    amounts = [row[0] for row in CPF_LIFE_MALE_PAYOUT]
    payouts = [row[1] for row in CPF_LIFE_MALE_PAYOUT]

    if enrolment_amount >= amounts[-1]:
        return float(payouts[-1])

    # Find bracketing entries
    for i in range(len(amounts) - 1):
        if amounts[i] <= enrolment_amount <= amounts[i + 1]:
            a0, a1 = amounts[i], amounts[i + 1]
            p0, p1 = payouts[i], payouts[i + 1]
            if a1 == a0:
                return float(p0)
            t = (enrolment_amount - a0) / (a1 - a0)
            return p0 + t * (p1 - p0)

    return 0.0


def compute_ra_at_cpf_life_start(
    current_age: int,
    cpf_life_start_age: int,
    current_cpf_oa: float,
    current_cpf_sa: float,
    current_cpf_ra: float,
    efrs_amount: float,
) -> float:
    """Pre-compute CPF RA balance at the start of CPF LIFE payout age.

    Mirrors the CPF logic inside simulate() but runs independently of the
    investable portfolio so the RA value can be used to derive the monthly
    CPF LIFE payout before the main loop begins.
    """
    oa_balance = current_cpf_oa
    sa_balance = current_cpf_sa
    ra_balance = current_cpf_ra

    for age in range(current_age, cpf_life_start_age + 1):
        if age < 55:
            oa_balance = oa_balance * (1 + OA_RATE)
            sa_balance = sa_balance * (1 + SA_RATE)
        elif age == 55:
            oa_sa_total = oa_balance + sa_balance
            if oa_sa_total > efrs_amount:
                ra_balance = efrs_amount
                oa_balance = oa_sa_total - efrs_amount
                sa_balance = 0.0
            else:
                ra_balance = oa_sa_total + ra_balance
                oa_balance = 0.0
                sa_balance = 0.0
        elif age <= cpf_life_start_age:
            ra_balance = ra_balance * (1 + RA_RATE)

    return ra_balance


def simulate(
    current_age,
    target_retirement_age,
    target_end_age,
    cpf_life_start_age,
    current_investment_portfolio,
    current_cash_savings,
    outstanding_mortgage,
    mortgage_interest_rate,
    mortgage_end_year,
    return_pre_retirement,
    return_post_retirement,
    expected_inflation,
    annual_living_expenses,
    cpf_life_monthly_payout,
    current_cpf_oa,
    current_cpf_sa,
    current_cpf_ra,
    efrs_amount,
):
    start_year = dt.date.today().year
    ages = list(range(current_age, target_end_age + 1))

    # CPF excluded from investable assets. Mortgage is paid down annually (see loop below).
    portfolio = current_investment_portfolio + current_cash_savings

    # Annual mortgage payment (principal + interest), computed via monthly amortisation.
    # Mortgages typically compound monthly, so we calculate a monthly payment then
    # multiply by 12 to show the annual total.
    years_remaining = max(mortgage_end_year - start_year + 1, 0)
    if outstanding_mortgage > 0 and mortgage_interest_rate > 0 and years_remaining > 0:
        monthly_r = mortgage_interest_rate / 12.0
        total_months = years_remaining * 12
        monthly_payment = (
            outstanding_mortgage * monthly_r / (1 - (1 + monthly_r) ** -total_months)
        )
        annual_mortgage_payment = monthly_payment * 12.0
    else:
        annual_mortgage_payment = 0.0

    rows = []
    total_cpf_income = 0.0
    depleted_age = None

    # CPF account balances (tracked separately from investable portfolio)
    oa_balance = current_cpf_oa
    sa_balance = current_cpf_sa
    ra_balance = current_cpf_ra
    ra_at_cpf_life_start = None

    for age in ages:
        year = start_year + (age - current_age)

        # Pre-retirement: accumulate only. From retirement: post-retirement rate + withdrawals.
        if age < target_retirement_age:
            rate = return_pre_retirement
            net_withdrawal = 0.0
        else:
            rate = return_post_retirement
            cpf_income = cpf_life_monthly_payout * 12 if age >= cpf_life_start_age else 0.0
            living_expenses = annual_living_expenses * ((1 + expected_inflation) ** (age - current_age))
            net_withdrawal = max(living_expenses - cpf_income, 0.0)
        return_amount = portfolio * rate

        # Mortgage payment (principal + interest) until mortgage end year.
        if year <= mortgage_end_year:
            mortgage_payment = annual_mortgage_payment
        else:
            mortgage_payment = 0.0

        # CPF income (separate stream, never added to portfolio) for reporting in all years.
        if age >= cpf_life_start_age:
            cpf_income = cpf_life_monthly_payout * 12
        else:
            cpf_income = 0.0

        # Living expenses only matter from retirement onward (before that they are salary-funded).
        if age < target_retirement_age:
            living_expenses = 0.0

        # --- CPF account interest & RA creation ---
        # Record start-of-year balances for reporting
        oa_start = oa_balance
        sa_start = sa_balance
        ra_start = ra_balance

        if age < 55:
            # OA compounds at 2.5%, SA compounds at 4%
            oa_balance = oa_balance * (1 + OA_RATE)
            sa_balance = sa_balance * (1 + SA_RATE)
        elif age == 55:
            oa_sa_total = oa_balance + sa_balance
            if oa_sa_total > efrs_amount:
                # Overflow stays in OA, RA capped at EFRS
                ra_balance = efrs_amount
                oa_balance = oa_sa_total - efrs_amount
                sa_balance = 0.0
            else:
                # All OA and SA go to RA
                ra_balance = oa_sa_total + ra_balance
                oa_balance = 0.0
                sa_balance = 0.0
        elif age > 55:
            # OA compounds at 2.6% every year regardless of age
            oa_balance = oa_balance * (1 + OA_RATE)
            # RA compounds at 4% from age 56 up to and including CPF LIFE start age (once)
            if age <= cpf_life_start_age:
                ra_balance = ra_balance * (1 + RA_RATE)

        # Capture RA balance at the start of the CPF LIFE payout year
        if age == cpf_life_start_age:
            ra_at_cpf_life_start = ra_balance

        portfolio_end = portfolio + return_amount - net_withdrawal - mortgage_payment

        rows.append(
            {
                "Age": age,
                "Year": year,
                "Portfolio Start": portfolio,
                "Return": return_amount,
                "CPF Life Income": cpf_income,
                "CPF OA": oa_start,
                "CPF SA": sa_start,
                "CPF RA": ra_start,
                "Living Expenses": living_expenses,
                "Net Withdrawal": net_withdrawal,
                "Mortgage Payment": mortgage_payment,
                "Portfolio End": portfolio_end,
            }
        )

        total_cpf_income += cpf_income

        if depleted_age is None and age >= target_retirement_age and portfolio_end <= 0:
            depleted_age = age

        portfolio = portfolio_end

    df = pd.DataFrame(rows)

    retire_row = df[df["Age"] == target_retirement_age]
    portfolio_at_retirement = (
        retire_row["Portfolio Start"].iloc[0] if not retire_row.empty else None
    )

    if depleted_age is not None:
        status = f"Depleted at age {depleted_age}"
    else:
        status = f"Lasts until age {target_end_age}"

    metrics = {
        "portfolio_at_retirement": portfolio_at_retirement,
        "total_cpf_income": total_cpf_income,
        "ra_at_cpf_life_start": ra_at_cpf_life_start,
        "status": status,
        "depleted_age": depleted_age,
    }
    return df, metrics


# Pre-compute CPF RA at start of CPF LIFE payout and derive monthly payout
ra_at_cpf_life_start = compute_ra_at_cpf_life_start(
    current_age=current_age,
    cpf_life_start_age=cpf_life_start_age,
    current_cpf_oa=current_cpf_oa,
    current_cpf_sa=current_cpf_sa,
    current_cpf_ra=current_cpf_ra,
    efrs_amount=estimated_efrs_55,
)
cpf_life_monthly_payout = lookup_cpf_life_payout(ra_at_cpf_life_start)

# Recompute on every input change (realtime).
st.session_state.ladder_df, st.session_state.ladder_metrics = simulate(
    current_age=current_age,
    target_retirement_age=target_retirement_age,
    target_end_age=target_end_age,
    cpf_life_start_age=cpf_life_start_age,
    current_investment_portfolio=current_investment_portfolio,
    current_cash_savings=current_cash_savings,
    outstanding_mortgage=outstanding_mortgage,
    mortgage_interest_rate=mortgage_interest_rate,
    mortgage_end_year=mortgage_end_year,
    return_pre_retirement=return_pre_retirement,
    return_post_retirement=return_post_retirement,
    expected_inflation=expected_inflation,
    annual_living_expenses=annual_living_expenses,
    cpf_life_monthly_payout=cpf_life_monthly_payout,
    current_cpf_oa=current_cpf_oa,
    current_cpf_sa=current_cpf_sa,
    current_cpf_ra=current_cpf_ra,
    efrs_amount=estimated_efrs_55,
)

df = st.session_state.ladder_df
m = st.session_state.ladder_metrics

# ---------------------------------------------------------------------------
# Metric row
# ---------------------------------------------------------------------------
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric(
    "Portfolio at retirement",
    f"S${m['portfolio_at_retirement']:,.0f}",
    f"Age {target_retirement_age}",
)
col2.metric(
    "Total CPF LIFE income received",
    f"S${m['total_cpf_income']:,.0f}",
    f"Age {cpf_life_start_age} → {target_end_age}",
)
col3.metric(
    "CPF RA at start of CPF LIFE payout",
    f"S${m['ra_at_cpf_life_start']:,.0f}" if m["ra_at_cpf_life_start"] is not None else "S$0",
    f"Age {cpf_life_start_age}",
)
col4.metric(
    "CPF LIFE Monthly Payout",
    f"S${cpf_life_monthly_payout:,.0f}",
    "from enrolment amount",
)
col5.metric("Portfolio outcome", m["status"])

# ---------------------------------------------------------------------------
# CPF LIFE Payout Reference Table — Male
# ---------------------------------------------------------------------------
with st.expander("CPF LIFE Payout Table — Male (Reference)"):
    st.caption("Monthly CPF LIFE payout estimate by enrolment amount (male).")
    cpf_life_df = pd.DataFrame(
        CPF_LIFE_MALE_PAYOUT,
        columns=["CPF LIFE Enrolment Amount (S$)", "Monthly Payout (S$)"],
    )
    st.dataframe(
        cpf_life_df,
        width="stretch",
        hide_index=True,
    )

st.markdown("---")

# ---------------------------------------------------------------------------
# Plotly chart: portfolio balance over age (dark theme)
# ---------------------------------------------------------------------------
st.subheader("Portfolio balance over age")

fig = go.Figure()

# --- Find crossover point (first year portfolio goes negative) ---
neg_rows = df[df["Portfolio End"] < 0]
if not neg_rows.empty:
    first_neg_age = neg_rows["Age"].iloc[0]
    first_neg_year = neg_rows["Year"].iloc[0]
    # Last positive row before crossover
    pos_rows = df[df["Portfolio End"] >= 0]
    last_pos_row = pos_rows.iloc[-1]
    last_pos_age = last_pos_row["Age"]
    last_pos_val = last_pos_row["Portfolio End"]
    first_neg_val = neg_rows["Portfolio End"].iloc[0]
    # Linear interpolation: find age where balance = 0 between last_pos and first_neg
    age_span = first_neg_age - last_pos_age
    val_span = first_neg_val - last_pos_val
    if age_span > 0 and val_span != 0:
        crossover_age = last_pos_age + (0 - last_pos_val) * age_span / val_span
    else:
        crossover_age = first_neg_age
else:
    first_neg_age = None
    crossover_age = None

# --- Build continuous traces with shared zero point ---
if crossover_age is not None:
    # Positive trace: all positive rows + interpolated zero point at crossover
    df_pos = df[df["Portfolio End"] >= 0]
    zero_point = pd.DataFrame(
        {
            "Age": [crossover_age],
            "Year": [first_neg_year],
            "Portfolio End": [0.0],
        }
    )
    df_pos_extended = pd.concat([df_pos, zero_point], ignore_index=True).sort_values("Age")

    # Negative trace: interpolated zero point + all negative rows
    df_neg = df[df["Portfolio End"] < 0]
    df_neg_extended = pd.concat([zero_point, df_neg], ignore_index=True).sort_values("Age")
else:
    df_pos_extended = df[df["Portfolio End"] >= 0]
    df_neg_extended = pd.DataFrame(columns=df.columns)

fig.add_trace(
    go.Scatter(
        x=df_pos_extended["Age"],
        y=df_pos_extended["Portfolio End"],
        mode="lines+markers",
        name="Positive balance",
        line=dict(color="#00cc96", width=3),
        marker=dict(size=6, color="#00cc96"),
        hovertemplate="Age: %{x}<br>Year: %{customdata}<br>Portfolio End: S$%{y:,.0f}<extra></extra>",
        customdata=df_pos_extended["Year"],
        showlegend=False,
    )
)

if not df_neg_extended.empty:
    fig.add_trace(
        go.Scatter(
            x=df_neg_extended["Age"],
            y=df_neg_extended["Portfolio End"],
            mode="lines+markers",
            name="Negative balance",
            line=dict(color="#ff6b6b", width=3),
            marker=dict(size=6, color="#ff6b6b"),
            hovertemplate="Age: %{x}<br>Year: %{customdata}<br>Portfolio End: S$%{y:,.0f}<extra></extra>",
            customdata=df_neg_extended["Year"],
            showlegend=False,
        )
    )

# Markers for retirement age and CPF LIFE start age
fig.add_vline(
    x=target_retirement_age,
    line_dash="dash",
    line_color="#ff6b6b",
    annotation_text=f"Retirement ({target_retirement_age})",
    annotation_position="top left",
    annotation_font=dict(color="#ff6b6b"),
)
fig.add_vline(
    x=cpf_life_start_age,
    line_dash="dot",
    line_color="#4dabf7",
    annotation_text=f"CPF LIFE starts ({cpf_life_start_age})",
    annotation_position="top left",
    annotation_font=dict(color="#4dabf7"),
)

# Vertical line at portfolio depletion (crossover to negative)
if crossover_age is not None:
    fig.add_vline(
        x=crossover_age,
        line_dash="dash",
        line_color="#ff6b6b",
        annotation_text=f"Portfolio depleted ({crossover_age:.1f})",
        annotation_position="top right",
        annotation_font=dict(color="#ff6b6b"),
    )

fig.update_layout(
    xaxis_title="Age",
    yaxis_title="Portfolio End (S$)",
    paper_bgcolor=DARK_BG,
    plot_bgcolor=DARK_BG,
    font=dict(color=LIGHT_TEXT),
    xaxis=dict(gridcolor=GRID_COLOR),
    yaxis=dict(gridcolor=GRID_COLOR, tickformat="$,.0f"),
    hovermode="x unified",
    showlegend=False,
    margin=dict(l=10, r=10, t=30, b=10),
)

st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------------------
# Yearly breakdown table
# ---------------------------------------------------------------------------
st.subheader("Yearly breakdown")

currency_cols = [
    "Portfolio Start",
    "Return",
    "CPF Income",
    "Living Expenses",
    "Net Withdrawal",
    "Mortgage Payment",
    "Portfolio End",
]
column_config = {c: st.column_config.NumberColumn(format="S$%,.0f") for c in currency_cols}
column_config["Age"] = st.column_config.NumberColumn(format="%d")
column_config["Year"] = st.column_config.NumberColumn(format="%d")

st.dataframe(
    df,
    width="stretch",
    hide_index=True,
    column_config=column_config,
)

csv = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download projection CSV",
    csv,
    "retirement_projection.csv",
    "text/csv",
    width="stretch",
)

