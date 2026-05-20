import os
import datetime
from pymongo import MongoClient

# ============================================================
# SECTION 1: DATABASE CONNECTION
# ============================================================

def connect_to_database():
    """
    Connect to MongoDB running on your local machine.
    MongoDB must be running before you start this program.
    """
    try:
        # Connect to MongoDB on default port 27017
        client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
        # Test the connection
        client.server_info()
        # Select (or create) a database called 'salary_system'
        db = client["salary_system"]
        print("  ✅  Connected to MongoDB successfully!")
        return db
    except Exception as e:
        print(f"\n  ❌  Could not connect to MongoDB.")
        print(f"      Make sure MongoDB is running on your computer.")
        print(f"      Error details: {e}\n")
        exit()  # Stop the program if DB is not available


# ============================================================
# SECTION 2: ADMIN AUTHENTICATION (SIMPLE LOGIN)
# ============================================================

# Hardcoded admin credentials (simple, beginner-friendly)
ADMIN_USERNAME = "ahmed"
ADMIN_PASSWORD = "ah123"

def admin_login():
    """
    Simple login system.
    User must enter the correct username and password to continue.
    """
    print("\n" + "=" * 50)
    print("         ADMIN LOGIN - Salary Management")
    print("=" * 50)

    # Give 3 attempts
    for attempt in range(1, 4):
        username = input("  Enter Username: ").strip().lower()
        password = input("  Enter Password: ").strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            print("\n  ✅  Login successful! Welcome, Admin.\n")
            return True
        else:
            remaining = 3 - attempt
            if remaining > 0:
                print(f"  ❌  Wrong credentials. {remaining} attempt(s) left.\n")
            else:
                print("  ❌  Too many failed attempts. Exiting.\n")
                exit()

    return False


# ============================================================
# SECTION 3: EMPLOYEE MANAGEMENT CLASS
# ============================================================

class EmployeeManager:
    """
    Handles adding, viewing, updating, and deleting employees.
    All employees are stored in the 'employees' MongoDB collection.
    """

    def __init__(self, db):
        # Get the 'employees' collection from database
        self.collection = db["employees"]

    def get_next_employee_id(self):
        """
        Generate a simple auto-increment employee ID like EMP001, EMP002, etc.
        """
        # Count how many employees exist, then +1
        count = self.collection.count_documents({})
        return f"EMP{str(count + 1).zfill(3)}"  # zfill pads with zeros: 1 → 001

    def add_employee(self):
        """
        Collect details from the user and save a new employee to MongoDB.
        Supports 3 roles: Manager, Worker, Intern
        """
        print("\n--- ADD NEW EMPLOYEE ---")

        # Get employee name
        name = input("  Enter Employee Name: ").strip()
        if not name:
            print("  ⚠️  Name cannot be empty.")
            return

        # Get role (case-insensitive)
        role = input("  Enter Role (Manager / Worker / Intern): ").strip().lower()
        valid_roles = ["manager", "worker", "intern"]
        if role not in valid_roles:
            print("  ⚠️  Invalid role. Choose: Manager, Worker, or Intern.")
            return

        # Get base salary or rate depending on role
        try:
            if role == "manager":
                base_salary = float(input("  Enter Fixed Monthly Salary (e.g. 80000): "))
            elif role == "worker":
                base_salary = float(input("  Enter Daily Rate (e.g. 1500 per day): "))
            elif role == "intern":
                base_salary = float(input("  Enter Monthly Stipend (e.g. 15000): "))
        except ValueError:
            print("  ⚠️  Please enter a valid number for salary.")
            return

        if base_salary < 0:
            print("  ⚠️  Salary cannot be negative.")
            return

        # Build employee document (dictionary = one row in the collection)
        employee_id = self.get_next_employee_id()
        employee = {
            "employee_id": employee_id,
            "name": name,
            "name_lower": name.lower(),   # For case-insensitive search
            "role": role,                 # Always stored in lowercase
            "base_salary": base_salary,
            "created_at": datetime.datetime.now()
        }

        # Insert into MongoDB
        self.collection.insert_one(employee)
        print(f"\n  ✅  Employee '{name}' added successfully with ID: {employee_id}")

    def view_all_employees(self):
        """
        Display all employees in a simple table format.
        """
        print("\n--- ALL EMPLOYEES ---")
        employees = list(self.collection.find())

        if not employees:
            print("  ℹ️  No employees found. Please add employees first.")
            return

        # Print table header
        print(f"\n  {'ID':<10} {'Name':<20} {'Role':<12} {'Base Salary/Rate':>18}")
        print("  " + "-" * 62)

        for emp in employees:
            # Capitalize role for display
            role_display = emp["role"].capitalize()
            print(f"  {emp['employee_id']:<10} {emp['name']:<20} {role_display:<12} {emp['base_salary']:>18,.2f}")

        print(f"\n  Total Employees: {len(employees)}")

    def find_employee(self, identifier):
        """
        Find one employee by ID or name (case-insensitive).
        Returns the employee document, or None if not found.
        """
        identifier = identifier.strip()

        # Try searching by employee ID (case-insensitive)
        employee = self.collection.find_one(
            {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}}
        )

        # If not found by ID, try by name
        if not employee:
            employee = self.collection.find_one(
                {"name_lower": identifier.lower()}
            )

        return employee

    def update_employee(self):
        """
        Update an employee's name or base salary.
        """
        print("\n--- UPDATE EMPLOYEE ---")
        identifier = input("  Enter Employee ID or Name to update: ").strip()

        employee = self.find_employee(identifier)
        if not employee:
            print("  ❌  Employee not found.")
            return

        print(f"\n  Found: {employee['name']} | Role: {employee['role'].capitalize()} | Salary: {employee['base_salary']}")
        print("  What would you like to update?")
        print("  1. Name")
        print("  2. Base Salary / Rate / Stipend")

        choice = input("  Enter choice (1 or 2): ").strip()

        if choice == "1":
            new_name = input("  Enter new name: ").strip()
            if not new_name:
                print("  ⚠️  Name cannot be empty.")
                return
            self.collection.update_one(
                {"employee_id": employee["employee_id"]},
                {"$set": {"name": new_name, "name_lower": new_name.lower()}}
            )
            print(f"  ✅  Name updated to '{new_name}'.")

        elif choice == "2":
            try:
                new_salary = float(input("  Enter new salary/rate: "))
                if new_salary < 0:
                    print("  ⚠️  Salary cannot be negative.")
                    return
                self.collection.update_one(
                    {"employee_id": employee["employee_id"]},
                    {"$set": {"base_salary": new_salary}}
                )
                print(f"  ✅  Salary updated to {new_salary:,.2f}.")
            except ValueError:
                print("  ⚠️  Invalid salary amount.")
        else:
            print("  ⚠️  Invalid choice.")

    def delete_employee(self):
        """
        Delete an employee from the database by ID or name.
        """
        print("\n--- DELETE EMPLOYEE ---")
        identifier = input("  Enter Employee ID or Name to delete: ").strip()

        employee = self.find_employee(identifier)
        if not employee:
            print("  ❌  Employee not found.")
            return

        confirm = input(f"  Are you sure you want to delete '{employee['name']}'? (yes/no): ").strip().lower()
        if confirm == "yes":
            self.collection.delete_one({"employee_id": employee["employee_id"]})
            print(f"  ✅  Employee '{employee['name']}' deleted successfully.")
        else:
            print("  ❌  Deletion cancelled.")

    def search_employee(self):
        """
        Search for an employee by name or ID and display their details.
        """
        print("\n--- SEARCH EMPLOYEE ---")
        identifier = input("  Enter Employee Name or ID: ").strip()

        employee = self.find_employee(identifier)
        if not employee:
            print("  ❌  No employee found with that name or ID.")
            return

        # Display found employee details nicely
        print(f"\n  {'='*40}")
        print(f"   Employee Details")
        print(f"  {'='*40}")
        print(f"   ID       : {employee['employee_id']}")
        print(f"   Name     : {employee['name']}")
        print(f"   Role     : {employee['role'].capitalize()}")
        print(f"   Base Pay : {employee['base_salary']:,.2f}")
        print(f"   Added On : {employee['created_at'].strftime('%Y-%m-%d')}")
        print(f"  {'='*40}")


# ============================================================
# SECTION 4: ATTENDANCE MANAGER CLASS
# ============================================================

class AttendanceManager:
    """
    Marks attendance (present/absent) for employees.
    Tracks working days and overtime hours for each month.
    Stores records in the 'attendance' collection.
    """

    def __init__(self, db):
        self.collection = db["attendance"]
        self.employee_col = db["employees"]

    def mark_attendance(self):
        """
        Mark an employee as present or absent for a specific date.
        Also allows recording overtime hours (only for workers).
        """
        print("\n--- MARK ATTENDANCE ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        # Find the employee first
        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        # Ask for date (default: today)
        date_input = input("  Enter Date (YYYY-MM-DD) or press Enter for today: ").strip()
        if not date_input:
            date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        else:
            # Validate date format
            try:
                datetime.datetime.strptime(date_input, "%Y-%m-%d")
                date_str = date_input
            except ValueError:
                print("  ⚠️  Invalid date format. Use YYYY-MM-DD.")
                return

        # Check if attendance already marked for this date
        existing = self.collection.find_one({
            "employee_id": employee["employee_id"],
            "date": date_str
        })
        if existing:
            print(f"  ⚠️  Attendance already marked for {employee['name']} on {date_str}.")
            return

        # Get attendance status
        status = input("  Status (present / absent): ").strip().lower()
        if status not in ["present", "absent"]:
            print("  ⚠️  Invalid status. Enter 'present' or 'absent'.")
            return

        # Track overtime (only workers, only if present)
        overtime_hours = 0
        if employee["role"] == "worker" and status == "present":
            try:
                overtime_hours = float(input("  Enter Overtime Hours (0 if none): "))
                if overtime_hours < 0:
                    overtime_hours = 0
            except ValueError:
                overtime_hours = 0

        # Build attendance record
        record = {
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "role": employee["role"],
            "date": date_str,
            "month": date_str[:7],    # Extract YYYY-MM (e.g. "2025-06")
            "status": status,
            "overtime_hours": overtime_hours
        }

        self.collection.insert_one(record)
        print(f"  ✅  Attendance marked: {employee['name']} — {status.capitalize()} on {date_str}")

    def get_monthly_summary(self, employee_id, month):
        """
        Calculate total present days and overtime hours for a given month.
        month format: "YYYY-MM" (e.g., "2025-06")
        Returns: (present_days, total_overtime_hours)
        """
        records = list(self.collection.find({
            "employee_id": employee_id,
            "month": month,
            "status": "present"
        }))

        present_days = len(records)
        total_overtime = sum(r.get("overtime_hours", 0) for r in records)

        return present_days, total_overtime

    def view_attendance(self):
        """
        View attendance records for an employee for a specific month.
        """
        print("\n--- VIEW ATTENDANCE ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        month = input("  Enter Month (YYYY-MM, e.g. 2025-06): ").strip()
        if len(month) != 7 or month[4] != "-":
            print("  ⚠️  Invalid month format. Use YYYY-MM.")
            return

        records = list(self.collection.find({
            "employee_id": employee["employee_id"],
            "month": month
        }).sort("date", 1))

        if not records:
            print(f"  ℹ️  No attendance records found for {employee['name']} in {month}.")
            return

        print(f"\n  Attendance for: {employee['name']} | Month: {month}")
        print(f"  {'Date':<15} {'Status':<12} {'Overtime Hrs':>12}")
        print("  " + "-" * 42)

        for r in records:
            print(f"  {r['date']:<15} {r['status'].capitalize():<12} {r.get('overtime_hours', 0):>12.1f}")

        present_days, total_ot = self.get_monthly_summary(employee["employee_id"], month)
        print(f"\n  Total Present Days : {present_days}")
        print(f"  Total Overtime Hrs : {total_ot:.1f}")


# ============================================================
# SECTION 5: BONUS & DEDUCTION MANAGER CLASS
# ============================================================

class BonusDeductionManager:
    """
    Manages bonuses and deductions for employees.
    All transactions stored in 'bonuses_deductions' collection.
    """

    def __init__(self, db):
        self.collection = db["bonuses_deductions"]
        self.employee_col = db["employees"]

    def add_bonus(self):
        """
        Add a bonus (extra payment) to an employee.
        """
        print("\n--- ADD BONUS ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        try:
            amount = float(input("  Enter Bonus Amount: "))
            if amount <= 0:
                print("  ⚠️  Bonus must be greater than 0.")
                return
        except ValueError:
            print("  ⚠️  Invalid amount.")
            return

        reason = input("  Reason for Bonus (e.g. Performance): ").strip()
        month = input("  For which Month? (YYYY-MM): ").strip()

        record = {
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "type": "bonus",
            "amount": amount,
            "reason": reason,
            "month": month,
            "created_at": datetime.datetime.now()
        }

        self.collection.insert_one(record)
        print(f"  ✅  Bonus of {amount:,.2f} added for {employee['name']}.")

    def add_deduction(self):
        """
        Add a deduction (penalty/absence) to an employee.
        """
        print("\n--- ADD DEDUCTION ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        try:
            amount = float(input("  Enter Deduction Amount: "))
            if amount <= 0:
                print("  ⚠️  Deduction must be greater than 0.")
                return
        except ValueError:
            print("  ⚠️  Invalid amount.")
            return

        reason = input("  Reason for Deduction (e.g. Late, Absence): ").strip()
        month = input("  For which Month? (YYYY-MM): ").strip()

        record = {
            "employee_id": employee["employee_id"],
            "name": employee["name"],
            "type": "deduction",
            "amount": amount,
            "reason": reason,
            "month": month,
            "created_at": datetime.datetime.now()
        }

        self.collection.insert_one(record)
        print(f"  ✅  Deduction of {amount:,.2f} applied for {employee['name']}.")

    def get_totals(self, employee_id, month):
        """
        Calculate total bonus and total deduction for an employee in a given month.
        Returns: (total_bonus, total_deduction)
        """
        records = list(self.collection.find({
            "employee_id": employee_id,
            "month": month
        }))

        total_bonus = sum(r["amount"] for r in records if r["type"] == "bonus")
        total_deduction = sum(r["amount"] for r in records if r["type"] == "deduction")

        return total_bonus, total_deduction


# ============================================================
# SECTION 6: SALARY CALCULATOR CLASS
# ============================================================

class SalaryCalculator:
    """
    Calculates salary based on role, attendance, bonuses, and deductions.
    
    Rules:
    - Manager : Fixed salary + bonus - deduction
    - Worker  : daily_rate × present_days + (overtime_hours × overtime_rate) + bonus - deduction
    - Intern  : Fixed stipend + bonus - deduction
    
    Auto-Bonus: If an employee works more than 26 days, +2000 bonus is auto-added.
    Overtime Rate (Worker): 200 per hour extra
    """

    OVERTIME_RATE = 200      # Per hour pay for overtime (workers only)
    AUTO_BONUS_DAYS = 26     # If more than this many days present → auto bonus
    AUTO_BONUS_AMOUNT = 2000 # Amount of auto bonus

    def __init__(self, db):
        self.db = db
        self.employee_col = db["employees"]
        self.salary_records_col = db["salary_records"]
        self.attendance_manager = AttendanceManager(db)
        self.bonus_deduction_manager = BonusDeductionManager(db)

    def calculate_salary(self, employee_id, month):
        """
        Core salary calculation function.
        Works differently for each role.
        Returns a dictionary with full salary breakdown.
        """

        # Step 1: Get employee
        employee = self.employee_col.find_one({"employee_id": employee_id})
        if not employee:
            return None

        role = employee["role"]
        base_salary = employee["base_salary"]

        # Step 2: Get attendance data
        present_days, overtime_hours = self.attendance_manager.get_monthly_summary(employee_id, month)

        # Step 3: Get bonus and deduction totals
        total_bonus, total_deduction = self.bonus_deduction_manager.get_totals(employee_id, month)

        # Step 4: Auto bonus if attendance is excellent (> 26 days)
        auto_bonus = 0
        if present_days > self.AUTO_BONUS_DAYS:
            auto_bonus = self.AUTO_BONUS_AMOUNT

        # Step 5: Calculate salary based on role
        if role == "manager":
            # Manager gets fixed salary + bonuses - deductions
            earned_salary = base_salary
            overtime_pay = 0   # Managers don't have overtime

        elif role == "worker":
            # Worker is paid by day + overtime
            earned_salary = base_salary * present_days
            overtime_pay = overtime_hours * self.OVERTIME_RATE

        elif role == "intern":
            # Intern gets stipend - deductions (no overtime)
            earned_salary = base_salary
            overtime_pay = 0

        else:
            # Unknown role
            return None

        # Step 6: Compute final salary
        total_bonus_all = total_bonus + auto_bonus
        final_salary = earned_salary + overtime_pay + total_bonus_all - total_deduction

        # Salary cannot go below 0 (prevent negative)
        if final_salary < 0:
            final_salary = 0

        # Step 7: Package everything in a result dictionary
        result = {
            "employee_id": employee_id,
            "name": employee["name"],
            "role": role,
            "month": month,
            "base_salary": base_salary,
            "present_days": present_days,
            "overtime_hours": overtime_hours,
            "overtime_pay": overtime_pay,
            "earned_salary": earned_salary,
            "manual_bonus": total_bonus,
            "auto_bonus": auto_bonus,
            "total_bonus": total_bonus_all,
            "total_deduction": total_deduction,
            "final_salary": final_salary,
            "calculated_at": datetime.datetime.now()
        }

        return result


# ============================================================
# SECTION 7: SALARY RECORD MANAGER CLASS
# ============================================================

class SalaryRecordManager:
    """
    Generates monthly salary records and stores them in the database.
    Also handles salary slip printing and history viewing.
    """

    def __init__(self, db):
        self.db = db
        self.employee_col = db["employees"]
        self.salary_records_col = db["salary_records"]
        self.calculator = SalaryCalculator(db)

    def generate_salary_record(self):
        """
        Calculate and save salary for one employee for a given month.
        If record already exists, ask to overwrite.
        """
        print("\n--- GENERATE SALARY RECORD ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        month = input("  Enter Month (YYYY-MM): ").strip()

        # Check if record already exists for this month
        existing = self.salary_records_col.find_one({
            "employee_id": employee["employee_id"],
            "month": month
        })

        if existing:
            overwrite = input(f"  ⚠️  Record already exists for {month}. Overwrite? (yes/no): ").strip().lower()
            if overwrite != "yes":
                print("  ❌  Cancelled.")
                return
            self.salary_records_col.delete_one({
                "employee_id": employee["employee_id"],
                "month": month
            })

        # Calculate the salary
        result = self.calculator.calculate_salary(employee["employee_id"], month)

        if not result:
            print("  ❌  Could not calculate salary.")
            return

        # Save to database
        self.salary_records_col.insert_one(result)
        print(f"\n  ✅  Salary record saved for {employee['name']} — Month: {month}")
        print(f"  💰  Final Salary: {result['final_salary']:,.2f}")

        # Ask to print slip
        show_slip = input("\n  Would you like to see the salary slip? (yes/no): ").strip().lower()
        if show_slip == "yes":
            self.print_salary_slip(result)

    def print_salary_slip(self, record=None):
        """
        Print a formatted salary slip to the console.
        Can also save it to a .txt file.
        """
        if record is None:
            print("\n--- GENERATE SALARY SLIP ---")
            identifier = input("  Enter Employee ID or Name: ").strip()

            employee = self.employee_col.find_one(
                {"$or": [
                    {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                    {"name_lower": identifier.lower()}
                ]}
            )

            if not employee:
                print("  ❌  Employee not found.")
                return

            month = input("  Enter Month (YYYY-MM): ").strip()

            record = self.salary_records_col.find_one({
                "employee_id": employee["employee_id"],
                "month": month
            })

            if not record:
                print(f"  ❌  No salary record found. Please generate the record first.")
                return

        # Format the slip as a string
        slip_lines = []
        slip_lines.append("=" * 55)
        slip_lines.append("         SALARY SLIP — SALARY MANAGEMENT SYSTEM")
        slip_lines.append("=" * 55)
        slip_lines.append(f"  Employee ID   : {record['employee_id']}")
        slip_lines.append(f"  Employee Name : {record['name']}")
        slip_lines.append(f"  Role          : {record['role'].capitalize()}")
        slip_lines.append(f"  Month         : {record['month']}")
        slip_lines.append("-" * 55)
        slip_lines.append(f"  Base Salary   : {record['base_salary']:>15,.2f}")

        if record["role"] == "worker":
            slip_lines.append(f"  Present Days  : {record['present_days']:>15}")
            slip_lines.append(f"  Earned Salary : {record['earned_salary']:>15,.2f}")
            slip_lines.append(f"  Overtime Hrs  : {record['overtime_hours']:>15.1f}")
            slip_lines.append(f"  Overtime Pay  : {record['overtime_pay']:>15,.2f}")
        else:
            slip_lines.append(f"  Present Days  : {record['present_days']:>15}")

        slip_lines.append("-" * 55)
        slip_lines.append(f"  Manual Bonus  : {record['manual_bonus']:>15,.2f}")
        slip_lines.append(f"  Auto Bonus    : {record['auto_bonus']:>15,.2f}")
        slip_lines.append(f"  Total Bonus   : {record['total_bonus']:>15,.2f}")
        slip_lines.append("-" * 55)
        slip_lines.append(f"  Deductions    : -{record['total_deduction']:>14,.2f}")
        slip_lines.append("=" * 55)
        slip_lines.append(f"  FINAL SALARY  : {record['final_salary']:>15,.2f}")
        slip_lines.append("=" * 55)
        generated_at = record.get("calculated_at", datetime.datetime.now())
        if isinstance(generated_at, datetime.datetime):
            slip_lines.append(f"  Generated On  : {generated_at.strftime('%Y-%m-%d %H:%M:%S')}")
        slip_lines.append("=" * 55)

        # Print to screen
        slip_text = "\n".join(slip_lines)
        print("\n" + slip_text)

        # Ask to save to file
        save = input("\n  Save salary slip to a text file? (yes/no): ").strip().lower()
        if save == "yes":
            filename = f"salary_slip_{record['employee_id']}_{record['month']}.txt"
            with open(filename, "w") as f:
                f.write(slip_text)
            print(f"  ✅  Salary slip saved to '{filename}'")

    def view_salary_history(self):
        """
        View all past salary records for an employee.
        """
        print("\n--- SALARY HISTORY ---")
        identifier = input("  Enter Employee ID or Name: ").strip()

        employee = self.employee_col.find_one(
            {"$or": [
                {"employee_id": {"$regex": f"^{identifier}$", "$options": "i"}},
                {"name_lower": identifier.lower()}
            ]}
        )

        if not employee:
            print("  ❌  Employee not found.")
            return

        records = list(self.salary_records_col.find(
            {"employee_id": employee["employee_id"]}
        ).sort("month", -1))  # -1 = newest first

        if not records:
            print(f"  ℹ️  No salary records found for {employee['name']}.")
            return

        print(f"\n  Salary History for: {employee['name']}")
        print(f"\n  {'Month':<12} {'Bonus':>10} {'Deduction':>12} {'Final Salary':>14}")
        print("  " + "-" * 52)

        for r in records:
            print(f"  {r['month']:<12} {r['total_bonus']:>10,.2f} {r['total_deduction']:>12,.2f} {r['final_salary']:>14,.2f}")


# ============================================================
# SECTION 8: REPORTS CLASS
# ============================================================

class ReportManager:
    """
    Generates useful reports:
    - Highest paid employee
    - Total salary paid in a month
    - Role-wise salary breakdown
    """

    def __init__(self, db):
        self.db = db
        self.employee_col = db["employees"]
        self.salary_records_col = db["salary_records"]

    def highest_paid(self):
        """
        Show the employee with the highest final salary in a given month.
        """
        print("\n--- HIGHEST PAID EMPLOYEE ---")
        month = input("  Enter Month (YYYY-MM): ").strip()

        records = list(self.salary_records_col.find({"month": month}))

        if not records:
            print(f"  ℹ️  No salary records found for month: {month}")
            return

        # Sort records by final_salary and pick the highest
        top = max(records, key=lambda r: r["final_salary"])

        print(f"\n  🏆  Highest Paid in {month}:")
        print(f"      Name        : {top['name']}")
        print(f"      Role        : {top['role'].capitalize()}")
        print(f"      Final Salary: {top['final_salary']:,.2f}")

    def total_salary_month(self):
        """
        Show the total amount paid to all employees in a given month.
        """
        print("\n--- TOTAL SALARY PAID IN A MONTH ---")
        month = input("  Enter Month (YYYY-MM): ").strip()

        records = list(self.salary_records_col.find({"month": month}))

        if not records:
            print(f"  ℹ️  No salary records found for month: {month}")
            return

        total = sum(r["final_salary"] for r in records)
        print(f"\n  Total Employees Paid  : {len(records)}")
        print(f"  Total Salary Paid     : {total:,.2f}")

    def role_wise_distribution(self):
        """
        Show salary totals grouped by role for a given month.
        """
        print("\n--- ROLE-WISE SALARY DISTRIBUTION ---")
        month = input("  Enter Month (YYYY-MM): ").strip()

        records = list(self.salary_records_col.find({"month": month}))

        if not records:
            print(f"  ℹ️  No salary records found for month: {month}")
            return

        # Group salaries by role
        role_totals = {}
        role_counts = {}

        for r in records:
            role = r["role"]
            role_totals[role] = role_totals.get(role, 0) + r["final_salary"]
            role_counts[role] = role_counts.get(role, 0) + 1

        print(f"\n  Role-wise Salary Summary — Month: {month}")
        print(f"\n  {'Role':<12} {'Count':>8} {'Total Salary':>16}")
        print("  " + "-" * 40)

        for role, total in role_totals.items():
            count = role_counts[role]
            print(f"  {role.capitalize():<12} {count:>8} {total:>16,.2f}")

    def export_monthly_report(self):
        """
        Export all salary records for a month to a .txt file.
        """
        print("\n--- EXPORT MONTHLY REPORT ---")
        month = input("  Enter Month (YYYY-MM): ").strip()

        records = list(self.salary_records_col.find({"month": month}))

        if not records:
            print(f"  ℹ️  No records found for {month}.")
            return

        filename = f"salary_report_{month}.txt"
        lines = []
        lines.append("=" * 65)
        lines.append(f"    MONTHLY SALARY REPORT — {month}")
        lines.append("=" * 65)
        lines.append(f"  {'Name':<20} {'Role':<10} {'Bonus':>8} {'Deduct':>8} {'Final':>12}")
        lines.append("  " + "-" * 62)

        for r in records:
            lines.append(
                f"  {r['name']:<20} {r['role'].capitalize():<10} "
                f"{r['total_bonus']:>8,.0f} {r['total_deduction']:>8,.0f} {r['final_salary']:>12,.2f}"
            )

        total = sum(r["final_salary"] for r in records)
        lines.append("  " + "-" * 62)
        lines.append(f"  {'TOTAL':<42} {total:>12,.2f}")
        lines.append("=" * 65)

        with open(filename, "w") as f:
            f.write("\n".join(lines))

        print(f"  ✅  Report exported to '{filename}'")


# ============================================================
# SECTION 9: SAMPLE DATA INSERTER
# ============================================================

def insert_sample_data(db):
    """
    Insert sample employees into the database for testing.
    Only runs if no employees exist yet.
    """
    employee_col = db["employees"]

    if employee_col.count_documents({}) > 0:
        print("  ℹ️  Sample data already exists. Skipping insert.")
        return

    print("\n  Inserting sample employees for demo...")

    sample_employees = [
        {
            "employee_id": "EMP001",
            "name": "Ahmed Khan",
            "name_lower": "ahmed khan",
            "role": "manager",
            "base_salary": 85000.0,
            "created_at": datetime.datetime.now()
        },
        {
            "employee_id": "EMP002",
            "name": "Sara Ali",
            "name_lower": "sara ali",
            "role": "worker",
            "base_salary": 1500.0,   # Per day rate
            "created_at": datetime.datetime.now()
        },
        {
            "employee_id": "EMP003",
            "name": "Bilal Raza",
            "name_lower": "bilal raza",
            "role": "intern",
            "base_salary": 18000.0,
            "created_at": datetime.datetime.now()
        }
    ]

    employee_col.insert_many(sample_employees)
    print("  ✅  Sample employees added: Ahmed Khan (Manager), Sara Ali (Worker), Bilal Raza (Intern)")


# ============================================================
# SECTION 10: MAIN MENU (CLI INTERFACE)
# ============================================================

def clear_screen():
    """Clear the terminal screen (works on Windows and Linux/Mac)."""
    os.system("cls" if os.name == "nt" else "clear")


def show_main_menu():
    """Print the main menu options."""
    print("\n" + "=" * 55)
    print("       SMART SALARY MANAGEMENT SYSTEM")
    print("=" * 55)
    print("  👤  EMPLOYEE MANAGEMENT")
    print("  1.  Add Employee")
    print("  2.  View All Employees")
    print("  3.  Update Employee")
    print("  4.  Delete Employee")
    print("  5.  Search Employee")
    print("-" * 55)
    print("  📋  ATTENDANCE")
    print("  6.  Mark Attendance")
    print("  7.  View Attendance")
    print("-" * 55)
    print("  💵  BONUS & DEDUCTIONS")
    print("  8.  Add Bonus")
    print("  9.  Add Deduction")
    print("-" * 55)
    print("  💰  SALARY")
    print("  10. Generate Salary Record")
    print("  11. View Salary Slip")
    print("  12. View Salary History")
    print("-" * 55)
    print("  📊  REPORTS")
    print("  13. Highest Paid Employee")
    print("  14. Total Salary Paid in Month")
    print("  15. Role-wise Salary Distribution")
    print("  16. Export Monthly Report to File")
    print("-" * 55)
    print("  0.  EXIT")
    print("=" * 55)


def main():
    """
    Main function — entry point of the program.
    Handles login, loads all modules, and runs the menu loop.
    """

    # Step 1: Connect to database
    db = connect_to_database()

    # Step 2: Admin login
    admin_login()

    # Step 3: Insert demo data if database is empty
    insert_sample_data(db)

    # Step 4: Initialize all manager classes
    emp_manager = EmployeeManager(db)
    att_manager = AttendanceManager(db)
    bonus_manager = BonusDeductionManager(db)
    salary_manager = SalaryRecordManager(db)
    report_manager = ReportManager(db)

    # Step 5: Menu loop — keep running until user exits
    while True:
        show_main_menu()
        choice = input("\n  Enter your choice: ").strip()

        # Employee Management
        if choice == "1":
            emp_manager.add_employee()

        elif choice == "2":
            emp_manager.view_all_employees()

        elif choice == "3":
            emp_manager.update_employee()

        elif choice == "4":
            emp_manager.delete_employee()

        elif choice == "5":
            emp_manager.search_employee()

        # Attendance
        elif choice == "6":
            att_manager.mark_attendance()

        elif choice == "7":
            att_manager.view_attendance()

        # Bonus & Deduction
        elif choice == "8":
            bonus_manager.add_bonus()

        elif choice == "9":
            bonus_manager.add_deduction()

        # Salary
        elif choice == "10":
            salary_manager.generate_salary_record()

        elif choice == "11":
            salary_manager.print_salary_slip()

        elif choice == "12":
            salary_manager.view_salary_history()

        # Reports
        elif choice == "13":
            report_manager.highest_paid()

        elif choice == "14":
            report_manager.total_salary_month()

        elif choice == "15":
            report_manager.role_wise_distribution()

        elif choice == "16":
            report_manager.export_monthly_report()

        # Exit
        elif choice == "0":
            print("\n  👋  Thank you for using the Salary Management System. Goodbye!\n")
            break

        else:
            print("\n  ⚠️  Invalid option. Please enter a number from the menu.")

        # Pause before showing menu again
        input("\n  Press Enter to continue...")


# ============================================================
# PROGRAM STARTS HERE
# ============================================================

if __name__ == "__main__":
    main()