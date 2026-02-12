"""
payroll_calculations.py
Updated to handle PayGrid attendance format with quotes and newlines
"""

import re
import calendar
import datetime as dt
import pandas as pd
from typing import Dict, List, Tuple, Optional
import json


class PayrollCalculator:
    """Main payroll calculation class with all business logic - UPDATED FOR GVK FORMAT"""
    
    def __init__(self):
        self.allowed_extensions = {"xlsx", "xls", "csv"}
    
    def validate_files(self, attendance_file_path: str, rates_file_path: str) -> bool:
        """Validate file extensions"""
        att_ext = attendance_file_path.rsplit(".", 1)[1].lower()
        rates_ext = rates_file_path.rsplit(".", 1)[1].lower()
        
        return (att_ext in self.allowed_extensions and 
                rates_ext in self.allowed_extensions)
    
    def read_file(self, file_path: str, has_headers: bool = False) -> pd.DataFrame:
        """Read Excel/CSV file into DataFrame - HANDLE GVK FORMAT"""
        ext = file_path.rsplit(".", 1)[1].lower()
        
        try:
            if ext in {"xlsx", "xls"}:
                if has_headers:
                    return pd.read_excel(file_path)
                else:
                    return pd.read_excel(file_path, header=None)
            elif ext == "csv":
                if has_headers:
                    return pd.read_csv(file_path, sep=None, engine="python")
                else:
                    # For GVK format with quoted times and multiple lines
                    return pd.read_csv(file_path, header=None, sep=None, 
                                      engine="python", quoting=3)
        except Exception as e:
            raise ValueError(f"Error reading file {file_path}: {str(e)}")
    
    @staticmethod
    def parse_time_cell_gvk(cell) -> float or str:
        """
        Parse a GVK format cell with quotes and newlines.
        Examples: "07:59\n20:30\n" or H or blank
        """
        if pd.isna(cell):
            return 0.0
        
        s = str(cell).strip().replace('\n', ' ').replace('\r', ' ')
        
        # Handle holiday
        if s.upper() == "H":
            return "H"
        
        # Remove quotes if present
        s = s.replace('"', '').strip()
        
        # Handle empty after quote removal
        if not s:
            return 0.0
        
        # Extract time patterns like "07:59 20:30" or "07:59\n20:30"
        time_regex = r'\b\d{1,2}:\d{2}\b'
        times = re.findall(time_regex, s)
        
        worked_hours = 0.0
        
        # Process each in-out pair
        for i in range(0, len(times) - 1, 2):
            try:
                in_time_str = times[i]
                out_time_str = times[i + 1]
                
                # Parse times
                in_time = dt.datetime.strptime(in_time_str, "%H:%M")
                out_time = dt.datetime.strptime(out_time_str, "%H:%M")
                
                # Handle overnight shifts
                if out_time <= in_time:
                    out_time += dt.timedelta(days=1)
                
                session_hours = (out_time - in_time).total_seconds() / 3600
                
                # Break deduction for sessions >5h
                if session_hours > 5:
                    session_hours -= 0.5
                
                worked_hours += max(session_hours, 0)
            except Exception as e:
                print(f"Warning: Could not parse time pair {in_time_str}-{out_time_str}: {e}")
                continue
        
        return worked_hours
    
    @staticmethod
    def find_days_row_and_map_gvk(df: pd.DataFrame) -> Tuple[Optional[int], Dict[int, int]]:
        """Find the row that contains days (1–31) in GVK format"""
        for ridx, row in df.iterrows():
            mapping = {}
            day_count = 0
            
            for c, cell in enumerate(row):
                if pd.isna(cell):
                    continue
                
                cell_str = str(cell).strip()
                
                # Check for day numbers (1-31)
                if re.fullmatch(r'\d{1,2}', cell_str):
                    val = int(cell_str)
                    if 1 <= val <= 31:
                        mapping[val] = c
                        day_count += 1
                
                # Also check for day headers in GVK format (multiple day numbers in one row)
                elif re.search(r'\b(?:1|2|3|4|5|6|7|8|9|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31)\b', cell_str):
                    # Split by tabs or spaces
                    parts = re.split(r'\t|\s+', cell_str)
                    for part in parts:
                        if re.fullmatch(r'\d{1,2}', part):
                            val = int(part)
                            if 1 <= val <= 31 and val not in mapping:
                                mapping[val] = c
                                day_count += 1
            
            # Found at least 15 days (reasonable for a month)
            if day_count >= 15:
                return ridx, mapping
        
        return None, {}
    
    @staticmethod
    def parse_employee_header_gvk(row_series) -> Tuple[str, str, str]:
        """Extract Emp No, Name, Dept from GVK format header"""
        # Combine all cells in the row
        row_text = ""
        for cell in row_series:
            if pd.notna(cell):
                row_text += " " + str(cell)
        
        row_text = re.sub(r'\s+', ' ', row_text.strip())
        
        emp_no, name, dept = "", "", ""
        
        # Extract Employee Number - GVK format "No : 1"
        no_patterns = [
            r'No\s*:\s*(\d+)',  # No : 1
            r'No\s*[:]\s*(\d+)',  # No: 1
            r'\bNo\.?\s*(\d+)\b'  # No 1
        ]
        
        for pattern in no_patterns:
            match = re.search(pattern, row_text, flags=re.I)
            if match:
                emp_no = match.group(1).strip()
                break
        
        # Extract Name - GVK format "Name : SIVA"
        name_patterns = [
            r'Name\s*:\s*([A-Za-z\s]+?)(?:\s+Dept\s*:|$)',  # Name : SIVA
            r'Name\s*[:]\s*([A-Za-z\s]+)',  # Name: SIVA
            r'\bName\s+([A-Za-z\s]+)\b'  # Name SIVA
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, row_text, flags=re.I)
            if match:
                name = match.group(1).strip()
                break
        
        # Extract Department - GVK format "Dept : Dept1"
        dept_patterns = [
            r'Dept\s*:\s*([A-Za-z0-9\s]+)',  # Dept : Dept1
            r'Dept\s*[:]\s*([A-Za-z0-9\s]+)',  # Dept: Dept1
            r'\bDept\s+([A-Za-z0-9\s]+)\b',  # Dept Dept1
            r'\bDepartment\s*:\s*([A-Za-z0-9\s]+)'  # Department: Dept1
        ]
        
        for pattern in dept_patterns:
            match = re.search(pattern, row_text, flags=re.I)
            if match:
                dept = match.group(1).strip()
                break
        
        return emp_no, name, dept
    
    @staticmethod
    def find_employee_blocks_gvk(df: pd.DataFrame) -> List[Dict]:
        """Find all employee blocks in GVK format file"""
        employee_blocks = []
        
        for ridx in range(len(df) - 2):
            row_text = ""
            for cell in df.iloc[ridx]:
                if pd.notna(cell):
                    row_text += " " + str(cell)
            
            row_text = row_text.strip()
            
            # Look for employee header pattern
            if re.search(r'No\s*:\s*\d+', row_text, flags=re.I) and re.search(r'Name\s*:', row_text, flags=re.I):
                emp_no, name, dept = PayrollCalculator.parse_employee_header_gvk(df.iloc[ridx])
                
                if emp_no:
                    # Look for the time row (1-2 rows after header)
                    time_row_idx = None
                    for offset in range(1, 4):
                        if ridx + offset < len(df):
                            next_row = df.iloc[ridx + offset]
                            # Check if this row contains time data (has : or H)
                            for cell in next_row:
                                if pd.notna(cell):
                                    cell_str = str(cell)
                                    if ':' in cell_str or cell_str.upper() == 'H':
                                        time_row_idx = ridx + offset
                                        break
                            if time_row_idx:
                                break
                    
                    if time_row_idx:
                        employee_blocks.append({
                            'header_row': ridx,
                            'time_row': time_row_idx,
                            'emp_no': emp_no,
                            'name': name,
                            'dept': dept
                        })
        
        return employee_blocks
    
    @staticmethod
    def calculate_hours_for_day(worked_hours, year: int, month: int, day: int) -> Tuple[float, float]:
        """Calculate regular and OT hours for a specific day"""
        date_obj = dt.date(year, month, day)
        weekday = date_obj.weekday()  # 0=Monday, 6=Sunday
        
        paid_hours = ot_hours = 0.0
        
        # Handle holiday
        if worked_hours == "H":
            paid_hours = 8.0
            return paid_hours, ot_hours
        
        # Wednesday (index 2 in Python datetime)
        if weekday == 2:  # Wednesday
            paid_hours = min(worked_hours, 7.5)
            ot_hours = max(0.0, worked_hours - 7.5)
        # Sunday
        elif weekday == 6:  # Sunday
            paid_hours = 8.0
            ot_hours = worked_hours if worked_hours > 0 else 0.0
        # Other days
        else:
            paid_hours = min(worked_hours, 8.0)
            ot_hours = max(0.0, worked_hours - 8.0)
        
        return paid_hours, ot_hours
    
    def process_payroll_gvk(self, attendance_file_path: str, rates_file_path: str, 
                          year: int, month: int) -> Dict:
        """
        Process payroll for GVK format files
        """
        try:
            # Read files
            attendance_df = self.read_file(attendance_file_path, has_headers=False)
            rates_df = self.read_file(rates_file_path, has_headers=True)
            
            # Prepare rates dictionary
            rates_dict = {}
            if 'Emp No' in rates_df.columns:
                rates_df["Emp No"] = rates_df["Emp No"].astype(str).str.strip()
                rates_dict = dict(zip(rates_df["Emp No"], rates_df["Hourly Rate"]))
            elif 'EmployeeID' in rates_df.columns:
                rates_df["EmployeeID"] = rates_df["EmployeeID"].astype(str).str.strip()
                rates_dict = dict(zip(rates_df["EmployeeID"], rates_df["Hourly Rate"]))
            
            # Find days row and mapping
            days_row_idx, day_to_col = self.find_days_row_and_map_gvk(attendance_df)
            
            # If no days row found, use default mapping (columns 0-30)
            if not day_to_col:
                print("Warning: Could not detect day headers, using default column mapping")
                month_days = calendar.monthrange(year, month)[1]
                day_to_col = {d: d-1 for d in range(1, month_days + 1)}
            else:
                month_days = max(day_to_col.keys())
            
            # Find employee blocks
            employee_blocks = self.find_employee_blocks_gvk(attendance_df)
            
            summaries = []
            
            # Process each employee block
            for block in employee_blocks:
                emp_no = block['emp_no']
                emp_name = block['name']
                dept = block['dept']
                time_row_idx = block['time_row']
                
                total_paid = total_ot = 0.0
                worked_any_day = False
                
                # Process each day
                for d in range(1, month_days + 1):
                    col = day_to_col.get(d, None)
                    
                    if col is not None and col < attendance_df.shape[1]:
                        cell_val = attendance_df.iat[time_row_idx, col]
                        worked_hours = self.parse_time_cell_gvk(cell_val)
                        
                        if worked_hours != 0 and worked_hours != "H" and worked_hours != 0.0:
                            worked_any_day = True
                        
                        paid_hours, ot_hours = self.calculate_hours_for_day(worked_hours, year, month, d)
                        total_paid += paid_hours
                        total_ot += ot_hours
                
                # If no actual work was done, reset to zero
                if not worked_any_day:
                    total_paid = total_ot = 0.0
                
                # Get hourly rate
                hourly_rate = rates_dict.get(emp_no, 0.0)
                
                # Calculate pay
                regular_pay = total_paid * hourly_rate
                ot_pay = total_ot * hourly_rate
                total_pay = regular_pay + ot_pay
                
                # Add to summaries
                summaries.append({
                    "emp_no": emp_no,
                    "name": emp_name,
                    "department": dept,
                    "month": f"{year}-{month:02d}",
                    "regular_hours": round(total_paid, 2),
                    "ot_hours": round(total_ot, 2),
                    "total_hours": round(total_paid + total_ot, 2),
                    "hourly_rate": hourly_rate,
                    "regular_pay": round(regular_pay, 2),
                    "ot_pay": round(ot_pay, 2),
                    "total_pay": round(total_pay, 2)
                })
            
            # Calculate overall summary
            total_employees = len(summaries)
            total_payroll = sum(emp["total_pay"] for emp in summaries)
            
            return {
                "success": True,
                "summary": {
                    "total_employees": total_employees,
                    "period": f"{year}-{month:02d}",
                    "month_name": dt.datetime(year, month, 1).strftime("%B"),
                    "year": year,
                    "month": month,
                    "total_payroll": round(total_payroll, 2),
                    "avg_pay_per_employee": round(total_payroll / total_employees, 2) if total_employees > 0 else 0
                },
                "employees": summaries,
                "total_employees": total_employees,
                "total_payroll": round(total_payroll, 2)
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e),
                "summary": {},
                "employees": []
            }
    
    def process_payroll(self, attendance_file_path: str, rates_file_path: str, 
                       year: int, month: int) -> Dict:
        """
        Main payroll processing function - tries GVK format first
        """
        # Try GVK format first
        result = self.process_payroll_gvk(attendance_file_path, rates_file_path, year, month)
        
        # If GVK format fails with no employees found, try the original format
        if not result["success"] or len(result["employees"]) == 0:
            print("GVK format failed, trying original format...")
            # You can add fallback to original format here if needed
        
        return result
    
    def generate_excel_report(self, results: Dict, output_path: str) -> str:
        """Generate Excel report from results"""
        if not results["success"]:
            raise ValueError("Cannot generate report from failed results")
        
        df = pd.DataFrame(results["employees"])
        
        # Add summary row
        summary_row = {
            "emp_no": "SUMMARY",
            "name": "",
            "department": "",
            "month": "",
            "regular_hours": sum(emp["regular_hours"] for emp in results["employees"]),
            "ot_hours": sum(emp["ot_hours"] for emp in results["employees"]),
            "total_hours": sum(emp["total_hours"] for emp in results["employees"]),
            "hourly_rate": "",
            "regular_pay": sum(emp["regular_pay"] for emp in results["employees"]),
            "ot_pay": sum(emp["ot_pay"] for emp in results["employees"]),
            "total_pay": sum(emp["total_pay"] for emp in results["employees"])
        }
        
        df = pd.concat([df, pd.DataFrame([summary_row])], ignore_index=True)
        df.to_excel(output_path, index=False)
        return output_path
    
    def generate_json_report(self, results: Dict, output_path: str) -> str:
        """Generate JSON report from results"""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        return output_path


# Helper functions for easy standalone use
def calculate_payroll_single_file(attendance_path: str, rates_path: str, 
                                 year: int, month: int) -> Dict:
    """One-line function to calculate payroll"""
    calculator = PayrollCalculator()
    return calculator.process_payroll(attendance_path, rates_path, year, month)


def save_report(results: Dict, output_format: str = 'excel', 
                output_path: str = None) -> str:
    """Save results in specified format"""
    calculator = PayrollCalculator()
    
    if output_format.lower() == 'excel':
        if not output_path:
            output_path = f"payroll_report_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return calculator.generate_excel_report(results, output_path)
    
    elif output_format.lower() == 'json':
        if not output_path:
            output_path = f"payroll_report_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        return calculator.generate_json_report(results, output_path)
    
    else:
        raise ValueError(f"Unsupported format: {output_format}")


# Example standalone usage
if __name__ == "__main__":
    print("GVK Payroll Calculator Module - Updated for GVK Format")
    print("=" * 50)
    
    calculator = PayrollCalculator()
    
    # Test the new parser
    test_cells = [
        ('"07:59\n20:30\n"', 'PINTU Day 1'),
        ('H', 'Holiday'),
        ('"08:16\n20:27"', 'PINTU Day 4'),
        ('"05:58\n11:48"', 'PINTU Day 3'),
        ('', 'Empty'),
        ('"12:25\n15:32"', 'Short session')
    ]
    
    print("Testing GVK time parsing:")
    for cell, desc in test_cells:
        result = calculator.parse_time_cell_gvk(cell)
        print(f"  {desc}: '{cell}' -> {result}")
    
    print("\nReady to process GVK format files!")