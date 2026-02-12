#!/usr/bin/env python3
"""
Test script for payroll calculations
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from calculations import PayrollCalculator, calculate_payroll_single_file
import pandas as pd
import tempfile

def create_sample_data():
    """Create sample data for testing"""
    
    # Sample attendance data
    attendance_data = [
        ["No: 001", "Name: John Smith", "Dept: Production", "", "", "", ""],
        ["Day", "1", "2", "3", "4", "5", "..."],
        ["", "09:00 13:00", "09:00 17:00", "H", "09:00 18:00", "08:00 16:00", "..."],
        ["", "", "", "", "", "", ""],
        ["No: 002", "Name: Sarah Johnson", "Dept: Admin", "", "", "", ""],
        ["Day", "1", "2", "3", "4", "5", "..."],
        ["", "08:30 17:30", "09:00 13:00", "09:00 17:00", "H", "08:00 16:00", "..."]
    ]
    
    # Sample rates data
    rates_data = {
        "Emp No": ["001", "002", "003"],
        "Hourly Rate": [25.0, 30.0, 28.0],
        "Employee Name": ["John Smith", "Sarah Johnson", "Mike Brown"]
    }
    
    return attendance_data, rates_data

def test_calculator():
    """Test the PayrollCalculator class"""
    print("Testing Payroll Calculator...")
    print("=" * 50)
    
    calculator = PayrollCalculator()
    
    # Test time parsing
    test_cases = [
        ("09:00 13:00", 4.0),  # 4 hours
        ("09:00 13:00 14:00 18:00", 8.0),  # 4 + 4 hours
        ("09:00 14:30", 5.0),  # 5.5 - 0.5 break = 5.0
        ("H", "H"),  # Holiday
        ("", 0.0),  # Empty
        ("09:00 18:00", 8.5),  # 9 - 0.5 break = 8.5
    ]
    
    print("Testing time parsing:")
    for test_input, expected in test_cases:
        result = calculator.parse_time_cell(test_input)
        status = "✓" if result == expected else "✗"
        print(f"  {status} '{test_input}' -> {result} (expected: {expected})")
    
    # Test employee header parsing
    test_headers = [
        "No: 001 Name: John Smith Dept: Production",
        "Name: Sarah Johnson No: 002 Dept: Admin",
        "Dept: Finance Name: Mike Brown No: 003",
        "No: 004 Name: Test Employee",
    ]
    
    print("\nTesting employee header parsing:")
    for header in test_headers:
        emp_no, name, dept = calculator.parse_employee_header(pd.Series([header]))
        print(f"  '{header}' -> No:{emp_no}, Name:{name}, Dept:{dept}")
    
    print("\nCalculator ready to use!")
    print("To use in your app:")
    print("  from calculations import PayrollCalculator")
    print("  calculator = PayrollCalculator()")
    print("  results = calculator.process_payroll(attendance_file, rates_file, year, month)")

if __name__ == "__main__":
    test_calculator()