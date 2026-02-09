import streamlit as st
import numpy as np
import pandas as pd
import datetime
from dateutil.relativedelta import relativedelta
import locale
import utils.calculation_utility as calculation_utility

# Set the locale for currency formatting (e.g., 'en_IN' for Indian format)
locale.setlocale(locale.LC_ALL, 'en_IN.UTF-8')  # Use 'en_IN' for Indian currency format
# Helper function for Indian currency format (₹1,00,000)
def format_inr(amount, decimals=True):
    """Format number in Indian currency format (lakhs, crores)"""
    amount = round(amount, 2) if decimals else round(amount)
    is_negative = amount < 0
    amount = abs(amount)
    
    if decimals:
        int_part = str(int(amount))
        dec_part = f".{int(round((amount % 1) * 100)):02d}"
    else:
        int_part = str(int(amount))
        dec_part = ""
    
    # Format with Indian grouping (first 3 from right, then groups of 2)
    if len(int_part) <= 3:
        formatted = int_part
    else:
        formatted = int_part[-3:]
        remaining = int_part[:-3]
        while remaining:
            formatted = remaining[-2:] + ',' + formatted
            remaining = remaining[:-2]
    
    result = f"₹{formatted}{dec_part}"
    return f"-{result}" if is_negative else result

# Page configuration
st.set_page_config(
    page_title="RnC Automation",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Outfit:wght@300;400;600;700&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
        /* background-color: honeydew */
    }
    
    .main-header {
        font-family: 'Outfit', sans-serif;
        font-size: 3.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00d4ff, #7c3aed, #f472b6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        padding: 1.5rem 0;
        margin-bottom: 0.5rem;
    }
    
    .sub-header {
        font-family: 'Outfit', sans-serif;
        color: #94a3b8;
        text-align: center;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    .result-box {
        background: linear-gradient(145deg, rgba(124, 58, 237, 0.15), rgba(0, 212, 255, 0.1));
        border: 1px solid rgba(124, 58, 237, 0.3);
        border-radius: 16px;
        padding: 2rem;
        margin: 1.5rem 0;
        backdrop-filter: blur(10px);
    }
    
    .result-label {
        font-family: 'Space Mono', monospace;
        color: #00d4ff;
        font-size: 1.0rem;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 0.5rem;
    }
    
    .result-value {
        font-family: 'Space Mono', monospace;
        color: #00d4ff;
        font-size: 1.5rem;
        font-weight: 700;
    }
    
    .stSelectbox > div > div {
        background: rgba(30, 30, 50, 0.8);
        border: 1px solid rgba(124, 58, 237, 0.4);
        border-radius: 10px;
    }
    
    .stNumberInput > div > div > input {
        background: rgba(30, 30, 50, 0.8);
        border: 1px solid rgba(124, 58, 237, 0.4);
        border-radius: 10px;
        color: #e2e8f0;
        font-family: 'Space Mono', monospace;
    }
    
    .stButton > button {
        background: linear-gradient(90deg, #7c3aed, #00d4ff);
        color: white;
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-size: 1rem;
        transition: all 0.3s ease;
        width: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 30px rgba(124, 58, 237, 0.4);
    }
    
    .sidebar .stSelectbox label, .sidebar .stNumberInput label {
        color: #94a3b8;
        font-family: 'Outfit', sans-serif;
    }
    
    .info-card {
        background: rgba(30, 30, 50, 0.6);
        border-left: 4px solid #7c3aed;
        padding: 1rem 1.5rem;
        border-radius: 0 10px 10px 0;
        margin: 1rem 0;
    }
    
    .info-card p {
        color: #cbd5e1;
        font-family: 'Outfit', sans-serif;
        margin: 0;
    }
    
    .metric-container {
        display: flex;
        justify-content: space-around;
        gap: 1rem;
        margin-top: 1rem;
    }
    
    .metric-item {
        background: rgba(0, 212, 255, 0.1);
        border: 1px solid rgba(0, 212, 255, 0.3);
        border-radius: 12px;
        padding: 1.25rem;
        text-align: center;
        flex: 1;
    }
    
    .metric-label {
        font-family: 'Outfit', sans-serif;
        color: #94a3b8;
        font-size: 0.85rem;
        margin-bottom: 0.5rem;
    }
    
    .metric-value {
        font-family: 'Space Mono', monospace;
        color: #00d4ff;
        font-size: 1.0rem;
        font-weight: 700;
    }
    
    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #0f0f1a 100%);
        border-right: 1px solid rgba(124, 58, 237, 0.2);
    }
    
    div[data-testid="stSidebar"] h2 {
        color: #f472b6;
        font-family: 'Outfit', sans-serif;
    }
</style>
""", unsafe_allow_html=True)

# # Header
# st.markdown('<h1 class="main-header">🧮 RnC Automation</h1>', unsafe_allow_html=True)
# st.markdown('<p class="sub-header">Powerful calculations at your fingertips</p>', unsafe_allow_html=True)

# Sidebar for calculator selection
with st.sidebar:
    st.markdown("## ⚡ Select Calculator")
    calculator_type = st.selectbox(
        "Choose calculation type:",
        [
            "🔢 RPS Calculator - PMT Based",
            "🔢 RPS Calculator - Goal Seek Based",
            # "🔢 Basic Calculator",
            # "💰 Compound Interest",
            # "📊 BMI Calculator",
            # "🏠 Loan EMI Calculator",
            # "📈 Percentage Calculator",
            # "🔄 Unit Converter"
        ],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("### 📋 Quick Guide")
    
    # Dynamic guide text based on selected calculator
    guide_text = {
        "🔢 RPS Calculator - PMT Based": "Enter loan amount, interest rate, tenure, and dates to calculate EMI using the PMT formula (30/360 method).",
        "🔢 RPS Calculator - Goal Seek Based": "<ul><li>Enter loan amount, interest rate, tenure, and dates to calculate EMI using the PMT formula (30/360 method).</li><li>Here, cut-off date considered as 20th of month</li></ul>",
        # "🔢 Basic Calculator": "Perform basic arithmetic operations: addition, subtraction, multiplication, division, and more.",
        # "💰 Compound Interest": "Calculate investment growth with different compounding frequencies (monthly, quarterly, annually).",
        # "📊 BMI Calculator": "Enter your height and weight to calculate your Body Mass Index.",
        # "🏠 Loan EMI Calculator": "Calculate monthly EMI payments for home loans, car loans, or personal loans.",
        # "📈 Percentage Calculator": "Calculate percentages, percentage change, or find what percent X is of Y.",
        # "🔄 Unit Converter": "Convert between different units of length, weight, temperature, area, and volume."
    }
    
    # Get guide text for selected calculator, with fallback
    current_guide = guide_text.get(calculator_type, "Select a calculator from above and enter your values to get instant results.")
    
    st.markdown(f"""
    <div class="info-card">
        <p>{current_guide}</p>
    </div>
    """, unsafe_allow_html=True)

# Main content area
col1, col2 = st.columns([1, 1], gap="large")

# RPS Calculator - PMT Based
if calculator_type == "🔢 RPS Calculator - PMT Based":
    with col1:
        st.markdown("### Loan Details | PMT Based")
        loan_amount = st.number_input("Loan Amount INR (₹)", min_value=1000, value=25000, step=5000)
        col_rate, col_tenure = st.columns(2)
        with col_rate:
            interest_rate = st.number_input(
                "Annual Interest Rate (%)", 
                min_value=12.0, max_value=40.0, value=27.0, step=1.0
            )
        with col_tenure:
            loan_tenure = st.number_input(
                "Loan Tenure (Months)", 
                min_value=3, max_value=60, value=6, step=3
            )
        import datetime
        def date_input_ddmmyyyy(label, key, value=None):
            """Date input with DD-MM-YYYY format. Value can be 'DD-MM-YYYY' string or date object."""
            if value is not None:
                if isinstance(value, str):
                    # Parse DD-MM-YYYY string to date
                    day, month, year = map(int, value.split('-'))
                    value = datetime.date(year, month, day)
            result = st.date_input(label, value=value, key=key, format="DD-MM-YYYY")
            return result
        col_disbursal, col_first_emi = st.columns(2)
        with col_disbursal:
            disbursal_date = date_input_ddmmyyyy("Disbursal Date", key="rps_disbursal")
        with col_first_emi:
            # Auto-select next month same date based on disbursal_date
            try:
                # If disbursal_date is last day, set first_emi_date to last day of next month
                day = disbursal_date.day
                month = disbursal_date.month + 1
                year = disbursal_date.year
                if month > 12:
                    month = 1
                    year += 1
                import calendar
                last_day = calendar.monthrange(year, month)[1]
                new_day = min(day, last_day)
                suggested_first_emi_date = datetime.date(year, month, new_day)
            except Exception:
                suggested_first_emi_date = None

            first_emi_date = date_input_ddmmyyyy(
                "First EMI Date",
                key="rps_first_emi"
            ) if not suggested_first_emi_date else st.date_input(
                "First EMI Date", 
                value=suggested_first_emi_date, 
                key="rps_first_emi", 
                format="DD-MM-YYYY"
            )
     # Show the difference in days between Disbursal Date and First EMI Date
        if disbursal_date and first_emi_date:
            day_diff = (first_emi_date - disbursal_date).days - 1
            # Get the date exactly 1 month before the first_emi_date
            
            one_month_before_first_emi = first_emi_date - relativedelta(months=1)
            #print("one_month_before_first_emi", one_month_before_first_emi)

            days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days - 1
            #print("days_for_pre_emi", days_for_pre_emi)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Days between Disbursal and First EMI:</b> <span style="color: #7c3aed; font-weight: 600;">{day_diff} day(s)</span>
            </div>
            """, unsafe_allow_html=True) 
        # Calculate Pre-EMI using the formula: ROUND(LoanAmount*(InterestRate/360*day_diff),0)
            # Compute Pre-EMI amount
            #=ROUND(LoanAmount*(InterestRate/360*days_diff),0)
            pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Pre-EMI: </b> <span style="color: #7c3aed; font-weight: 600;">{format_inr(pre_emi)}</span>
            </div>
            """, unsafe_allow_html=True) 
            # st.markdown(f"""
            # <div class="result-box" style="background: linear-gradient(145deg, rgba(253, 186, 116, 0.12), rgba(124, 58, 237, 0.08));margin-top:0.5rem;">
            #     <div class="result-label">Pre-EMI</div>
            #     <div class="result-value">{format_inr(pre_emi)}</div>
            # </div>
            # """, unsafe_allow_html=True)

        calculate = st.button("Calculate EMI", key="emi_calc")
    # Show the difference in days between Disbursal Date and First EMI Date
    # if disbursal_date and first_emi_date:
    #     day_diff = (first_emi_date - disbursal_date).days
    #     st.markdown(f"""
    #     <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
    #         <b>Days between Disbursal and First EMI:</b> <span style="color: #7c3aed; font-weight: 600;">{day_diff} day(s)</span>
    #     </div>
    #     """, unsafe_allow_html=True)

    with col2:
        st.markdown("### Payment Breakdown")
        if calculate:
            # Call PMT based calculation function
            result = calculation_utility.calculate_pmt_based(
                disbursal_date, first_emi_date, loan_amount, interest_rate, loan_tenure
            )
            
            first_emi = result["first_emi"]
            pre_emi_from_result = result["pre_emi"]
            total_payment = result["total_payment"]
            total_interest = result["total_interest"]
            schedule_df = result["schedule_df"]
            
            st.markdown(f"""
            <div class="result-box" style="background: linear-gradient(145deg, rgba(16, 185, 129, 0.12), rgba(124, 58, 237, 0.08));">
                <div class="result-label">First EMI (30/360 method): <span >{format_inr(first_emi+pre_emi_from_result)} </span> </div>
                <!-- <div class="result-value">{format_inr(first_emi)}</div> -->
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-item">
                    <div class="metric-label">Principal</div>
                    <div class="metric-value">{format_inr(loan_amount, decimals=False)}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Total Interest</div>
                    <div class="metric-value">{format_inr(total_interest, decimals=False)}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Total Payment</div>
                    <div class="metric-value">{format_inr(total_payment, decimals=False)}</div>
                </div>
            </div> <br>
            """, unsafe_allow_html=True)
            # Generate amortization schedule for EMI payments
            if calculate:
                # Display schedule in collapsible section
                with st.expander("Show EMI Amortization Schedule"):
                    st.dataframe(schedule_df.style.format({
                        "Principal Repaid": "₹{:,.2f}".format,
                        "Interest": "₹{:,.2f}".format,
                        "EMI Amount": "₹{:,.2f}".format,
                        "Opening Balance": "₹{:,.2f}".format,
                        "Closing (POS)": "₹{:,.2f}".format,
                        "Days": "{:,.0f}".format,
                    }), use_container_width=True)

# RPS Calculator - Goal Seek Based
elif calculator_type == "🔢 RPS Calculator - Goal Seek Based":
    flag = False
    with col1:
        st.markdown("### Loan Details | Goal Seek Based")
        loan_amount = st.number_input("Loan Amount INR (₹)", min_value=1000, value=25000, step=5000)
        col_rate, col_tenure, col_due_day = st.columns(3)
        with col_rate:
            interest_rate = st.number_input(
                "Annual Interest Rate (%)", 
                min_value=12.0, max_value=40.0, value=27.0, step=1.0
            )
        with col_tenure:
            loan_tenure = st.number_input(
                "Loan Tenure (Months)", 
                min_value=3, max_value=60, value=6, step=3
            )
        with col_due_day:
            due_day = st.radio(
                "Due Day of the Month",
                options=[3, 5],
                format_func=lambda x: f"{x}rd" if x == 3 else f"{x}th",
                horizontal=True
            )    
        import datetime

        def date_input_ddmmyyyy(label, key, value=None):
            """Date input with DD-MM-YYYY format. Value can be 'DD-MM-YYYY' string or date object."""
            if value is not None:
                if isinstance(value, str):
                    # Parse DD-MM-YYYY string to date
                    day, month, year = map(int, value.split('-'))
                    value = datetime.date(year, month, day)
            result = st.date_input(label, value=value, key=key, format="DD-MM-YYYY")
            return result
        col_disbursal, col_first_emi = st.columns(2)
        with col_disbursal:
            disbursal_date = date_input_ddmmyyyy("Disbursal Date", key="gs_disbursal", value="20-05-2025")
        with col_first_emi:
            # Calculate first_emi_date based on disbursal_date and due_day
            # If disbursal_date < 20th: first_emi_date = due_day of NEXT month
            # If disbursal_date >= 20th: first_emi_date = due_day of NEXT TO NEXT month
            try:
                if disbursal_date.day <= 20:
                    # Next month
                    months_to_add = 1
                else:
                    # Next to next month
                    months_to_add = 2
                    flag = True
                
                # Calculate the target month and year
                target_month = disbursal_date.month + months_to_add
                target_year = disbursal_date.year
                
                # Handle year overflow
                while target_month > 12:
                    target_month -= 12
                    target_year += 1
                
                # Set the first EMI date to the selected due_day of the target month
                suggested_first_emi_date = datetime.date(target_year, target_month, due_day)
            except Exception:
                suggested_first_emi_date = None

            first_emi_date = date_input_ddmmyyyy(
                "First EMI Date",
                key="gs_first_emi"
            ) if not suggested_first_emi_date else st.date_input(
                "First EMI Date", 
                value=suggested_first_emi_date, 
                key="gs_first_emi", 
                format="DD-MM-YYYY"
            )

    # Show the difference in days between Disbursal Date and First EMI Date
        if disbursal_date and first_emi_date and not flag:
            # Get the date exactly 1 month before the first_emi_date
            one_month_before_first_emi = first_emi_date - relativedelta(months=1)
            #print("one_month_before_first_emi", one_month_before_first_emi)
            days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days
            #print("days_for_pre_emi", days_for_pre_emi)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Days between Disbursal and First EMI:</b> <span style="color: #7c3aed; font-weight: 600;">{days_for_pre_emi} day(s)</span>
            </div>
            """, unsafe_allow_html=True) 
            # Calculate Pre-EMI using the formula: ROUND(LoanAmount*(InterestRate/360*day_diff),0)
            # Compute Pre-EMI amount
            #=ROUND(LoanAmount*(InterestRate/360*days_diff),0)
            #=ROUND(G15*($B$5/360*DAYS360(B15,B16)),0)
            pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Pre-EMI: </b> <span style="color: #7c3aed; font-weight: 600;">{format_inr(pre_emi)}</span>
            </div>
            """, unsafe_allow_html=True) 

            calculate = st.button("Calculate EMI", key="emi_calc")
            with col2:
                st.markdown('### Payment Breakdown - Disbursal <b>Before</b> 20th',unsafe_allow_html=True,)
                if calculate:
                    # Call Goal Seek based calculation function (disbursal before 20th)
                    result = calculation_utility.calculate_goal_seek_based(
                        disbursal_date, first_emi_date, loan_amount, interest_rate, loan_tenure, 
                        is_disbursal_after_20th=False
                    )
                    
                    optimal_emi = result["optimal_emi"]
                    total_interest_paid = result["total_interest_paid"]
                    total_payment = result["total_payment"]
                    sch_df = result["schedule_df"]

                    # Display summary metrics (above the table)
                    st.markdown(f"""
                    <div class="metric-container">
                        <div class="metric-item">
                            <div class="metric-label">Goal Seek EMI</div>
                            <div class="metric-value">{format_inr(optimal_emi, decimals=False)}</div>
                        </div>
                        <div class="metric-item">
                            <div class="metric-label">Total Interest</div>
                            <div class="metric-value">{format_inr(total_interest_paid, decimals=False)}</div>
                        </div>
                        <div class="metric-item">
                            <div class="metric-label">Total Payment</div>
                            <div class="metric-value">{format_inr(total_payment, decimals=False)}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Display the amortization schedule (tabular)
                    st.markdown("#### EMI Repayment Schedule (Goal Seek - 30/360 Method)")
                    #Instl. #	Due Date	Opening Balance	Installment	Principal	Interest	Effective Rate (%)	Days
                    st.dataframe(sch_df.style.format({
                        "Opening Balance": "₹{:,.0f}",
                        "EMI Amount": "₹{:,.0f}",
                        "Principal Repaid": "₹{:,.0f}",
                        "Interest": "₹{:,.0f}",
                        "Closing (POS)": "₹{:,.0f}",
                        "Days": "{:,.0f}"
                    }), use_container_width=True)
        else:
            # Get the date exactly 1 month before the first_emi_date
            one_month_before_first_emi = first_emi_date - relativedelta(months=1)
            print("one_month_before_first_emi", one_month_before_first_emi)
            days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days - 1
            print("days_for_pre_emi", days_for_pre_emi)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Days between Disbursal and First EMI:</b> <span style="color: #7c3aed; font-weight: 600;">{days_for_pre_emi} day(s)</span>
            </div>
            """, unsafe_allow_html=True) 
            # Calculate Pre-EMI using the formula: ROUND(LoanAmount*(InterestRate/360*days_diff),0)
            # Here days_for_pre_emi is the extra days before the first full EMI period
            pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)
            st.markdown(f"""
            <div class="info-card" style="font-family: 'Outfit', sans-serif; margin-top: 1rem;">
                <b>Pre-EMI: </b> <span style="color: #7c3aed; font-weight: 600;">{format_inr(pre_emi)}</span>
            </div>
            """, unsafe_allow_html=True) 
            calculate = st.button("Calculate EMI", key="emi_calc")
            with col2:
                #st.markdown("### Payment Breakdown - Disbursal **After** 20ᵗʰ")
                st.markdown('### Payment Breakdown - Disbursal <b>After</b> 20th',unsafe_allow_html=True,)
                if calculate:
                    # Call Goal Seek based calculation function (disbursal after 20th)
                    result = calculation_utility.calculate_goal_seek_based(
                        disbursal_date, first_emi_date, loan_amount, interest_rate, loan_tenure, 
                        is_disbursal_after_20th=True
                    )
                    
                    optimal_emi = result["optimal_emi"]
                    total_interest_paid = result["total_interest_paid"]
                    total_payment = result["total_payment"]
                    sch_df = result["schedule_df"]

                    # Display summary metrics (above the table)
                    st.markdown(f"""
                    <div class="metric-container">
                        <div class="metric-item">
                            <div class="metric-label">Goal Seek EMI</div>
                            <div class="metric-value">{format_inr(optimal_emi, decimals=False)}</div>
                        </div>
                        <div class="metric-item">
                            <div class="metric-label">Total Interest</div>
                            <div class="metric-value">{format_inr(total_interest_paid, decimals=False)}</div>
                        </div>
                        <div class="metric-item">
                            <div class="metric-label">Total Payment</div>
                            <div class="metric-value">{format_inr(total_payment, decimals=False)}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Display the amortization schedule (tabular)
                    st.markdown("#### EMI Repayment Schedule (Goal Seek - 30/360 Method)")
                    #Instl. #	Due Date	Opening Balance	Installment	Principal	Interest	Effective Rate (%)	Days
                    st.dataframe(sch_df.style.format({
                        "Opening Balance": "₹{:,.0f}",
                        "EMI Amount": "₹{:,.0f}",
                        "Principal Repaid": "₹{:,.0f}",
                        "Interest": "₹{:,.0f}",
                        "Closing (POS)": "₹{:,.0f}",
                        "Days": "{:,.0f}"
                    }), use_container_width=True)            

           
# Basic Calculator
elif calculator_type == "🔢 Basic Calculator":
    with col1:
        st.markdown("### Enter Values")
        num1 = st.number_input("First Number", value=0.0, format="%.4f", key="basic_num1")
        operation = st.selectbox("Operation", ["+", "-", "×", "÷", "^", "√", "%"])
        
        if operation != "√":
            num2 = st.number_input("Second Number", value=0.0, format="%.4f", key="basic_num2")
        
        calculate = st.button("Calculate", key="basic_calc")
    
    with col2:
        st.markdown("### Result")
        if calculate:
            result = None
            try:
                if operation == "+":
                    result = num1 + num2
                elif operation == "-":
                    result = num1 - num2
                elif operation == "×":
                    result = num1 * num2
                elif operation == "÷":
                    if num2 != 0:
                        result = num1 / num2
                    else:
                        st.error("❌ Cannot divide by zero!")
                elif operation == "^":
                    result = num1 ** num2
                elif operation == "√":
                    if num1 >= 0:
                        result = np.sqrt(num1)
                    else:
                        st.error("❌ Cannot take square root of negative number!")
                elif operation == "%":
                    result = num1 % num2
                
                if result is not None:
                    st.markdown(f"""
                    <div class="result-box">
                        <div class="result-label">Calculation Result</div>
                        <div class="result-value">{result:,.6g}</div>
                    </div>
                    """, unsafe_allow_html=True)
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# Compound Interest Calculator
elif calculator_type == "💰 Compound Interest":
    with col1:
        st.markdown("### Investment Details")
        principal = st.number_input("Principal Amount ($)", min_value=0.0, value=10000.0, step=100.0)
        rate = st.number_input("Annual Interest Rate (%)", min_value=0.0, max_value=100.0, value=8.0, step=0.5)
        time_years = st.number_input("Time Period (Years)", min_value=0, max_value=100, value=5, step=1)
        compound_freq = st.selectbox("Compounding Frequency", ["Annually", "Semi-Annually", "Quarterly", "Monthly", "Daily"])
        
        calculate = st.button("Calculate Returns", key="ci_calc")
    
    with col2:
        st.markdown("### Investment Growth")
        if calculate:
            freq_map = {"Annually": 1, "Semi-Annually": 2, "Quarterly": 4, "Monthly": 12, "Daily": 365}
            n = freq_map[compound_freq]
            r = rate / 100
            
            # Compound Interest Formula: A = P(1 + r/n)^(nt)
            amount = principal * (1 + r/n) ** (n * time_years)
            interest_earned = amount - principal
            
            st.markdown(f"""
            <div class="result-box">
                <div class="result-label">Final Amount</div>
                <div class="result-value">${amount:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-item">
                    <div class="metric-label">Principal</div>
                    <div class="metric-value">${principal:,.2f}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Interest Earned</div>
                    <div class="metric-value">${interest_earned:,.2f}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Growth</div>
                    <div class="metric-value">{((amount/principal - 1) * 100):.1f}%</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Year-by-year breakdown
            st.markdown("#### 📊 Year-by-Year Growth")
            years_data = []
            for year in range(1, time_years + 1):
                year_amount = principal * (1 + r/n) ** (n * year)
                years_data.append({
                    "Year": year,
                    "Balance": f"${year_amount:,.2f}",
                    "Interest": f"${year_amount - principal:,.2f}"
                })
            
            st.dataframe(pd.DataFrame(years_data), use_container_width=True, hide_index=True)

# BMI Calculator
elif calculator_type == "📊 BMI Calculator":
    with col1:
        st.markdown("### Enter Measurements")
        unit_system = st.radio("Unit System", ["Metric (kg/cm)", "Imperial (lb/in)"], horizontal=True)
        
        if unit_system == "Metric (kg/cm)":
            weight = st.number_input("Weight (kg)", min_value=1.0, max_value=500.0, value=70.0, step=0.5)
            height = st.number_input("Height (cm)", min_value=50.0, max_value=300.0, value=170.0, step=1.0)
            height_m = height / 100
        else:
            weight_lb = st.number_input("Weight (lb)", min_value=1.0, max_value=1000.0, value=154.0, step=1.0)
            height_in = st.number_input("Height (inches)", min_value=20.0, max_value=120.0, value=67.0, step=1.0)
            weight = weight_lb * 0.453592
            height_m = height_in * 0.0254
        
        calculate = st.button("Calculate BMI", key="bmi_calc")
    
    with col2:
        st.markdown("### Your Results")
        if calculate:
            bmi = weight / (height_m ** 2)
            
            if bmi < 18.5:
                category = "Underweight"
                color = "#60a5fa"
            elif bmi < 25:
                category = "Normal Weight"
                color = "#34d399"
            elif bmi < 30:
                category = "Overweight"
                color = "#fbbf24"
            else:
                category = "Obese"
                color = "#f87171"
            
            st.markdown(f"""
            <div class="result-box">
                <div class="result-label">Your BMI</div>
                <div class="result-value" style="color: {color}">{bmi:.1f}</div>
                <div style="font-family: 'Outfit', sans-serif; color: {color}; font-size: 1.2rem; margin-top: 0.5rem;">{category}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            #### 📋 BMI Categories
            | Range | Category |
            |-------|----------|
            | < 18.5 | Underweight |
            | 18.5 - 24.9 | Normal Weight |
            | 25 - 29.9 | Overweight |
            | ≥ 30 | Obese |
            """)

# Loan EMI Calculator
elif calculator_type == "🏠 Loan EMI Calculator":
    with col1:
        st.markdown("### Loan Details")
        loan_amount = st.number_input("Loan Amount ($)", min_value=1000.0, value=250000.0, step=1000.0)
        interest_rate = st.number_input("Annual Interest Rate (%)", min_value=0.1, max_value=30.0, value=7.5, step=0.1)
        loan_tenure = st.number_input("Loan Tenure (Years)", min_value=1, max_value=40, value=20, step=1)
        
        calculate = st.button("Calculate EMI", key="emi_calc")
    
    with col2:
        st.markdown("### Payment Breakdown")
        if calculate:
            # EMI Formula: EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)
            r = interest_rate / 12 / 100  # Monthly interest rate
            n = loan_tenure * 12  # Total number of months
            
            emi = loan_amount * r * (1 + r)**n / ((1 + r)**n - 1)
            total_payment = emi * n
            total_interest = total_payment - loan_amount
            
            st.markdown(f"""
            <div class="result-box">
                <div class="result-label">Monthly EMI</div>
                <div class="result-value">${emi:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-item">
                    <div class="metric-label">Principal</div>
                    <div class="metric-value">${loan_amount:,.0f}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Total Interest</div>
                    <div class="metric-value">${total_interest:,.0f}</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">Total Payment</div>
                    <div class="metric-value">${total_payment:,.0f}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

# Percentage Calculator
elif calculator_type == "📈 Percentage Calculator":
    with col1:
        st.markdown("### Calculation Type")
        percent_type = st.radio(
            "What do you want to calculate?",
            [
                "What is X% of Y?",
                "X is what % of Y?",
                "% Change from X to Y"
            ]
        )
        
        if percent_type == "What is X% of Y?":
            percentage = st.number_input("Percentage (X)", value=25.0, step=0.1)
            number = st.number_input("Number (Y)", value=200.0, step=1.0)
        elif percent_type == "X is what % of Y?":
            part = st.number_input("Part (X)", value=50.0, step=1.0)
            whole = st.number_input("Whole (Y)", value=200.0, step=1.0)
        else:
            old_value = st.number_input("Old Value (X)", value=100.0, step=1.0)
            new_value = st.number_input("New Value (Y)", value=150.0, step=1.0)
        
        calculate = st.button("Calculate", key="percent_calc")
    
    with col2:
        st.markdown("### Result")
        if calculate:
            if percent_type == "What is X% of Y?":
                result = (percentage / 100) * number
                st.markdown(f"""
                <div class="result-box">
                    <div class="result-label">{percentage}% of {number} is</div>
                    <div class="result-value">{result:,.4g}</div>
                </div>
                """, unsafe_allow_html=True)
            elif percent_type == "X is what % of Y?":
                if whole != 0:
                    result = (part / whole) * 100
                    st.markdown(f"""
                    <div class="result-box">
                        <div class="result-label">{part} is what % of {whole}</div>
                        <div class="result-value">{result:.2f}%</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.error("❌ Whole value cannot be zero!")
            else:
                if old_value != 0:
                    change = ((new_value - old_value) / old_value) * 100
                    direction = "increase" if change > 0 else "decrease"
                    color = "#34d399" if change > 0 else "#f87171"
                    st.markdown(f"""
                    <div class="result-box">
                        <div class="result-label">Percentage {direction}</div>
                        <div class="result-value" style="color: {color}">{abs(change):.2f}%</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.error("❌ Old value cannot be zero!")

# Unit Converter
elif calculator_type == "🔄 Unit Converter":
    with col1:
        st.markdown("### Select Conversion")
        conversion_type = st.selectbox(
            "Conversion Type",
            ["Length", "Weight", "Temperature", "Area", "Volume"]
        )
        
        if conversion_type == "Length":
            units = ["Meters", "Kilometers", "Miles", "Feet", "Inches", "Centimeters"]
            conversions = {
                "Meters": 1,
                "Kilometers": 0.001,
                "Miles": 0.000621371,
                "Feet": 3.28084,
                "Inches": 39.3701,
                "Centimeters": 100
            }
        elif conversion_type == "Weight":
            units = ["Kilograms", "Grams", "Pounds", "Ounces", "Tonnes"]
            conversions = {
                "Kilograms": 1,
                "Grams": 1000,
                "Pounds": 2.20462,
                "Ounces": 35.274,
                "Tonnes": 0.001
            }
        elif conversion_type == "Temperature":
            units = ["Celsius", "Fahrenheit", "Kelvin"]
        elif conversion_type == "Area":
            units = ["Square Meters", "Square Feet", "Square Kilometers", "Acres", "Hectares"]
            conversions = {
                "Square Meters": 1,
                "Square Feet": 10.7639,
                "Square Kilometers": 0.000001,
                "Acres": 0.000247105,
                "Hectares": 0.0001
            }
        else:  # Volume
            units = ["Liters", "Milliliters", "Gallons", "Cubic Meters", "Cubic Feet"]
            conversions = {
                "Liters": 1,
                "Milliliters": 1000,
                "Gallons": 0.264172,
                "Cubic Meters": 0.001,
                "Cubic Feet": 0.0353147
            }
        
        from_unit = st.selectbox("From", units, key="from_unit")
        to_unit = st.selectbox("To", units, key="to_unit")
        value = st.number_input("Value", value=1.0, format="%.6f")
        
        calculate = st.button("Convert", key="convert_calc")
    
    with col2:
        st.markdown("### Conversion Result")
        if calculate:
            if conversion_type == "Temperature":
                # Special handling for temperature
                if from_unit == "Celsius":
                    if to_unit == "Fahrenheit":
                        result = (value * 9/5) + 32
                    elif to_unit == "Kelvin":
                        result = value + 273.15
                    else:
                        result = value
                elif from_unit == "Fahrenheit":
                    if to_unit == "Celsius":
                        result = (value - 32) * 5/9
                    elif to_unit == "Kelvin":
                        result = (value - 32) * 5/9 + 273.15
                    else:
                        result = value
                else:  # Kelvin
                    if to_unit == "Celsius":
                        result = value - 273.15
                    elif to_unit == "Fahrenheit":
                        result = (value - 273.15) * 9/5 + 32
                    else:
                        result = value
            else:
                # Convert to base unit first, then to target
                base_value = value / conversions[from_unit]
                result = base_value * conversions[to_unit]
            
            st.markdown(f"""
            <div class="result-box">
                <div class="result-label">{value:,.6g} {from_unit} =</div>
                <div class="result-value">{result:,.6g}</div>
                <div style="font-family: 'Outfit', sans-serif; color: #94a3b8; font-size: 1rem; margin-top: 0.5rem;">{to_unit}</div>
            </div>
            """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #64748b; font-family: 'Outfit', sans-serif; padding: 1rem;">
    Built with ❤️ using Streamlit | RnC UI Automation
</div>
""", unsafe_allow_html=True)

