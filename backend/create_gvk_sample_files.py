# create_gvk_sample_files.py
import pandas as pd
import numpy as np

def create_gvk_attendance_sample():
    """Create a sample GVK format attendance file"""
    
    # Create data in GVK format
    data = []
    
    # Header
    data.append(["List of Logs"] + [""] * 50)
    data.append([""] * 51)
    data.append(["Period :", "", "2025/08/01 ~ 08/31"] + [""] * 48)
    data.append([""] * 51)
    
    # Days header
    days = list(range(1, 32))
    data.append(days + [""] * 20)
    
    # Employee 1: SIVA (no attendance data)
    data.append(["No :", "", "1", "", "", "", "Name :", "", "SIVA", "", "", "", "Dept :", "", "Dept1"] + [""] * 36)
    data.append([""] * 51)
    data.append(days + [""] * 20)
    
    # Employee 2: PINTU (with attendance data)
    data.append(["No :", "", "2", "", "", "", "Name :", "", "PINTU", "", "", "", "Dept :", "", "Dept1"] + [""] * 36)
    
    # PINTU's attendance data (simplified)
    pintu_data = []
    for day in range(1, 32):
        if day == 1:
            pintu_data.append('"07:59\n20:30\n"')
        elif day == 13:
            pintu_data.append('H')  # Holiday
        elif day % 7 == 0:  # Sundays
            pintu_data.append('"08:00\n20:00"')
        elif day % 3 == 0:  # Some days off
            pintu_data.append('')
        else:
            pintu_data.append('"08:00\n17:00"')
    
    data.append(pintu_data + [""] * 20)
    
    # Create DataFrame and save
    df = pd.DataFrame(data)
    
    # Save as Excel
    df.to_excel('gvk_attendance_sample.xlsx', index=False, header=False)
    print("Created: gvk_attendance_sample.xlsx")
    
    # Also save as CSV for testing
    df.to_csv('gvk_attendance_sample.csv', index=False, header=False)
    print("Created: gvk_attendance_sample.csv")
    
    return df

def create_gvk_rates_sample():
    """Create a sample rates file"""
    
    rates_data = {
        'Emp No': ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', 
                   '11', '12', '13', '14', '15', '16', '17', '18'],
        'Employee Name': ['SIVA', 'PINTU', 'RITISH', 'RAJ KUMAR', 'sasi', 'dharmendra',
                         'vikas', 'bittu', 'bolenanth', 'deepak', 'mukqsh', 'manu',
                         'sonu', 'ankit', 'vikas', 'pawan', 'mikki', 'aman'],
        'Hourly Rate': [25.00, 28.00, 26.50, 27.00, 24.00, 29.00, 26.00, 25.50,
                       28.50, 27.50, 26.00, 30.00, 25.00, 28.00, 26.00, 29.50,
                       27.00, 26.50],
        'Department': ['Dept1'] * 18
    }
    
    rates_df = pd.DataFrame(rates_data)
    rates_df.to_excel('gvk_rates_sample.xlsx', index=False)
    print("Created: gvk_rates_sample.xlsx")
    
    rates_df.to_csv('gvk_rates_sample.csv', index=False)
    print("Created: gvk_rates_sample.csv")
    
    return rates_df

def test_gvk_calculations():
    """Test the GVK calculations"""
    from calculations import PayrollCalculator
    
    print("\nTesting GVK Payroll Calculator...")
    print("=" * 50)
    
    calculator = PayrollCalculator()
    
    # Test time parsing
    print("Testing GVK time parsing:")
    test_cases = [
        ('"07:59\n20:30\n"', 12.5 - 0.5),  # 12.5 hours - 0.5 break = 12.0
        ('"08:00\n17:00"', 9.0 - 0.5),     # 9 hours - 0.5 break = 8.5
        ('H', 'H'),
        ('"12:00\n13:00"', 1.0),          # 1 hour, no break
        ('', 0.0),
        ('"08:00\n13:00\n14:00\n18:00"', 9.0 - 0.5)  # 4 + 5 = 9 - 0.5 break
    ]
    
    for test_input, expected in test_cases:
        result = calculator.parse_time_cell_gvk(test_input)
        status = "✓" if result == expected else "✗"
        print(f"  {status} '{test_input[:20]}...' -> {result} (expected: {expected})")
    
    print("\nReady to process GVK files!")
    print("\nTo test with your actual files:")
    print("  1. Place your attendance and rates files in the backend folder")
    print("  2. Run: python app.py")
    print("  3. Open frontend and upload your files")

if __name__ == "__main__":
    print("Creating GVK format sample files...")
    print("=" * 50)
    
    create_gvk_attendance_sample()
    create_gvk_rates_sample()
    test_gvk_calculations()
    
    print("\n" + "=" * 50)
    print("Sample files created successfully!")
    print("You can now upload these to test your payroll system.")
    print("\nTo use with your actual GVK data:")
    print("  1. Your attendance file should be in the format shown above")
    print("  2. Your rates file should have columns: Emp No, Hourly Rate")
    print("  3. Upload both files in the Calculator section")