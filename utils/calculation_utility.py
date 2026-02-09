import datetime
import calendar
import pandas as pd
from dateutil.relativedelta import relativedelta


def add_months(start_date, months):
    """Add months to a date, keeping the same day (or last day if not available)"""
    target_month = start_date.month + months
    target_year = start_date.year + (target_month - 1) // 12
    target_month = ((target_month - 1) % 12) + 1
    # Get last day of target month
    last_day = calendar.monthrange(target_year, target_month)[1]
    target_day = min(start_date.day, last_day)
    return datetime.date(target_year, target_month, target_day)


def calculate_pmt_based(disbursal_date, first_emi_date, loan_amount, interest_rate, loan_tenure):
    """
    Calculate EMI and schedule using PMT based method (30/360).
    
    Args:
        disbursal_date: Date when loan was disbursed
        first_emi_date: Date of first EMI payment
        loan_amount: Principal loan amount
        interest_rate: Annual interest rate (percentage)
        loan_tenure: Loan tenure in months
    
    Returns:
        dict: Contains day_diff, pre_emi, first_emi, total_payment, total_interest, schedule_df
    """
    day_diff = (first_emi_date - disbursal_date).days - 1
    # Get the date exactly 1 month before the first_emi_date
    one_month_before_first_emi = first_emi_date - relativedelta(months=1)
    days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days - 1
    pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)

    r = interest_rate / 12 / 100  # Monthly interest rate
    n = loan_tenure  # Total number of months
    # Calculate "First EMI" as per the given formula:
    # =ROUND(PMT(InterestRate/(360/30), Tenure, -LoanAmount), 0)
    r_first_emi = interest_rate / (360 / 30) / 100  # Monthly interest rate as per 30/360
    n_first_emi = loan_tenure  # Tenure in months (as per formula)
    # PMT formula: payment = P * r * (1 + r)^n / ((1 + r)^n - 1)
    if r_first_emi != 0:
        first_emi = loan_amount * r_first_emi * (1 + r_first_emi) ** n_first_emi / ((1 + r_first_emi) ** n_first_emi - 1)
    else:
        first_emi = loan_amount / n_first_emi
    first_emi = round(first_emi, 0)
    emi = first_emi
    total_payment = emi * loan_tenure
    total_interest = total_payment - loan_amount

    schedule = []
    # Start from first_emi_date for 'Due Date'
    emi_start_date = first_emi_date
    opening_balance = loan_amount

    for inst_no in range(1, n + 1):
        interest_component = opening_balance * r
        principal_repaid = emi - interest_component
        closing_balance = opening_balance - principal_repaid

        # If last payment, adjust rounding errors
        if inst_no == n:
            principal_repaid = opening_balance
            emi_display = principal_repaid + interest_component
            closing_balance = 0.0
        else:
            emi_display = emi

        # Calculate due date - same day each month
        due_date = add_months(emi_start_date, inst_no - 1)
        if inst_no == 1:
            schedule.append({
                "Due Date": due_date.strftime("%d-%m-%Y"),
                "Opening Balance": round(opening_balance, 2),
                "Principal Repaid": round(principal_repaid, 2),
                "Interest": round(interest_component, 2),
                "EMI Amount": round(emi_display + pre_emi, 2),
                "Closing (POS)": round(closing_balance, 2),
                "Days": day_diff,
            })
        else:
            schedule.append({
                "Due Date": due_date.strftime("%d-%m-%Y"),
                "Opening Balance": round(opening_balance, 2),
                "Principal Repaid": round(principal_repaid, 2),
                "Interest": round(interest_component, 2),
                "EMI Amount": round(emi_display, 2),
                "Closing (POS)": round(closing_balance, 2),
                "Days": 30,
            })

        opening_balance = closing_balance

    schedule_df = pd.DataFrame(schedule)
    schedule_df = schedule_df[["Due Date", "Principal Repaid", "Interest", "EMI Amount", "Opening Balance", "Closing (POS)", "Days"]]
    
    # Add EMI No column starting from 1 and set as index
    schedule_df.index = range(1, len(schedule_df) + 1)
    schedule_df.index.name = "EMI No"

    return {
        "day_diff": day_diff,
        "pre_emi": pre_emi,
        "first_emi": first_emi,
        "total_payment": total_payment,
        "total_interest": total_interest,
        "schedule_df": schedule_df
    }


def calculate_goal_seek_based(disbursal_date, first_emi_date, loan_amount, interest_rate, loan_tenure, is_disbursal_after_20th=False):
    """
    Calculate EMI and schedule using Goal Seek based method (30/360).
    
    Args:
        disbursal_date: Date when loan was disbursed
        first_emi_date: Date of first EMI payment
        loan_amount: Principal loan amount
        interest_rate: Annual interest rate (percentage)
        loan_tenure: Loan tenure in months
        is_disbursal_after_20th: Boolean indicating if disbursal date is after 20th of month
    
    Returns:
        dict: Contains day_diff, pre_emi, optimal_emi, total_interest_paid, total_payment, 
              schedule_df, days_for_pre_emi, days_for_first_interest, firstInterest
    """
    
    def calculate_final_outstanding(emi_amount, principal, tenure, rate, first_interest):
        """Calculate final outstanding for a given EMI using 30/360 interest method"""
        outstanding = principal
        for month in range(1, tenure + 1):
            # Interest calculation: first month uses firstInterest, rest use 30/360
            if month == 1:
                interest = first_interest
            else:
                interest = outstanding * (rate / 100 / 360 * 30)
            
            # Principal paid = EMI - Interest
            principal_paid = emi_amount - interest
            outstanding = outstanding - principal_paid
        
        return outstanding
    
    if not is_disbursal_after_20th:
        # Disbursal before 20th
        one_month_before_first_emi = first_emi_date - relativedelta(months=1)
        days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days
        day_diff = days_for_pre_emi
        
        pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)
        
        # DAYS360 calculates days between dates using 30-day months
        days_for_first_interest = 30 - abs(days_for_pre_emi)
        firstInterest = round(loan_amount * (interest_rate / 100 / 360 * days_for_first_interest), 0)
        
        # Binary search to find optimal EMI (Goal Seek)
        emi_low = loan_amount / loan_tenure  # Minimum possible EMI (principal only)
        emi_high = loan_amount / loan_tenure * 3  # Upper bound
        tolerance = 0.01  # Tolerance for final outstanding
        max_iterations = 100
        
        for _ in range(max_iterations):
            emi_mid = (emi_low + emi_high) / 2
            final_outstanding = calculate_final_outstanding(
                emi_mid, loan_amount, loan_tenure, interest_rate, firstInterest
            )
            
            if abs(final_outstanding) < tolerance:
                break
            elif final_outstanding > 0:
                # EMI too low, need higher EMI
                emi_low = emi_mid
            else:
                # EMI too high, need lower EMI
                emi_high = emi_mid
        
        # Round the final EMI
        optimal_emi = round(emi_mid, 0)
        
        # Generate the amortization schedule with the Goal Seek EMI
        schedule = []
        outstanding_principal = loan_amount
        total_interest_paid = 0
        total_principal_paid = 0
        emi_start_date = first_emi_date

        for i in range(1, loan_tenure + 1):
            # Calculate due date - same day each month
            due_date = add_months(emi_start_date, i - 1)
            
            # Opening balance for this month
            opening_balance = outstanding_principal
            
            # Interest calculation: first month uses firstInterest, rest use 30/360 method
            if i == 1:
                interest = firstInterest
                days = days_for_first_interest  # Days for first interest calculation
            else:
                interest = round(outstanding_principal * (interest_rate / 100 / 360 * 30), 0)
                days = 30  # Standard 30 days for subsequent months
            
            # For last EMI, adjust to clear the outstanding completely
            if i == loan_tenure:
                principal_paid = outstanding_principal
                emi_display = principal_paid + interest
            else:
                emi_display = optimal_emi
                principal_paid = emi_display - interest
            
            # Calculate closing balance (POS)
            closing_balance = outstanding_principal - principal_paid
            if closing_balance < 0:
                closing_balance = 0
            
            # Store schedule info with all requested columns
            schedule.append({
                "Due Date": due_date.strftime("%d-%m-%Y"),
                "Principal Repaid": round(principal_paid, 0),
                "Interest": round(interest, 0),
                "EMI Amount": round(emi_display, 0),
                "Opening Balance": round(opening_balance, 0),
                "Closing (POS)": round(closing_balance, 0),
                "Days": days
            })
            
            total_interest_paid += interest
            total_principal_paid += principal_paid

            # Update outstanding principal
            outstanding_principal = closing_balance
        
        total_payment = total_interest_paid + loan_amount
        
    else:
        # Disbursal after 20th
        one_month_before_first_emi = first_emi_date - relativedelta(months=1)
        days_for_pre_emi = (one_month_before_first_emi - disbursal_date).days - 1
        day_diff = days_for_pre_emi
        
        # Calculate Pre-EMI using the formula: ROUND(LoanAmount*(InterestRate/360*days_diff),0)
        pre_emi = round(loan_amount * (interest_rate / 360 * days_for_pre_emi) / 100, 0)
        
        # We treat Pre-EMI days as separate interest that does NOT reduce principal,
        # and first month's EMI interest is for a standard 30-day period.
        days_for_first_interest = 30
        month1_interest = round(loan_amount * (interest_rate / 100 / 360 * days_for_first_interest), 0)
        firstInterest = month1_interest  # used for Goal Seek and principal calculation

        # Binary search to find optimal EMI (Goal Seek)
        emi_low = loan_amount / loan_tenure  # Minimum possible EMI (principal only)
        emi_high = loan_amount / loan_tenure * 3  # Upper bound
        tolerance = 0.01  # Tolerance for final outstanding
        max_iterations = 100
        
        for _ in range(max_iterations):
            emi_mid = (emi_low + emi_high) / 2
            final_outstanding = calculate_final_outstanding(
                emi_mid, loan_amount, loan_tenure, interest_rate, firstInterest
            )
            
            if abs(final_outstanding) < tolerance:
                break
            elif final_outstanding > 0:
                # EMI too low, need higher EMI
                emi_low = emi_mid
            else:
                # EMI too high, need lower EMI
                emi_high = emi_mid
        
        # Round the final EMI
        optimal_emi = round(emi_mid, 0)
        
        # Generate the amortization schedule with the Goal Seek EMI
        schedule = []
        outstanding_principal = loan_amount
        total_interest_paid = 0
        total_principal_paid = 0
        emi_start_date = first_emi_date

        for i in range(1, loan_tenure + 1):
            # Calculate due date - same day each month
            due_date = add_months(emi_start_date, i - 1)
            
            # Opening balance for this month
            opening_balance = outstanding_principal
            
            # Interest calculation:
            # - Month 1: month1_interest (on principal) + Pre-EMI (extra interest, no principal impact)
            # - Month 2+: standard 30/360 interest on outstanding principal
            if i == 1:
                base_interest = firstInterest                    # 30-day interest for first EMI
                interest = base_interest + pre_emi               # displayed interest (includes Pre-EMI)
                days = days_for_pre_emi + days_for_first_interest
            else:
                base_interest = round(
                    outstanding_principal * (interest_rate / 100 / 360 * 30), 0
                )
                interest = base_interest
                days = 30  # Standard 30 days for subsequent months
            
            # Base EMI used for Goal Seek (does NOT include Pre-EMI component)
            if i == loan_tenure:
                base_emi = opening_balance + base_interest   # clear POS in last month
            else:
                base_emi = optimal_emi

            # Displayed EMI and principal:
            # - In month 1, user pays base_emi + Pre-EMI, but principal is base_emi - base_interest
            # - Other months use base_emi normally.
            if i == 1:
                emi_display = base_emi + pre_emi
                principal_paid = base_emi - base_interest
            else:
                emi_display = base_emi
                principal_paid = base_emi - base_interest
            
            # Calculate closing balance (POS)
            closing_balance = outstanding_principal - principal_paid
            if closing_balance < 0:
                closing_balance = 0
            
            # Store schedule info with all requested columns
            schedule.append({
                "Due Date": due_date.strftime("%d-%m-%Y"),
                "Principal Repaid": round(principal_paid, 0),
                "Interest": round(interest, 0),
                "EMI Amount": round(emi_display, 0),
                "Opening Balance": round(opening_balance, 0),
                "Closing (POS)": round(closing_balance, 0),
                "Days": days
            })
            
            total_interest_paid += interest
            total_principal_paid += principal_paid

            # Update outstanding principal
            outstanding_principal = closing_balance
        
        total_payment = total_interest_paid + loan_amount
    
    # Create DataFrame
    sch_df = pd.DataFrame(schedule)
    sch_df = sch_df[["Due Date", "Opening Balance", "EMI Amount", "Principal Repaid", "Interest", "Closing (POS)", "Days"]]
    sch_df.index = range(1, len(sch_df) + 1)
    sch_df.index.name = "EMI No"
    
    return {
        "day_diff": day_diff,
        "pre_emi": pre_emi,
        "optimal_emi": optimal_emi,
        "total_interest_paid": total_interest_paid,
        "total_payment": total_payment,
        "schedule_df": sch_df,
        "days_for_pre_emi": days_for_pre_emi,
        "days_for_first_interest": days_for_first_interest,
        "firstInterest": firstInterest
    }
