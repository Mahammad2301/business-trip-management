from database import fetch_all, execute_write, insert_returning_id

# Bazada ingiliscə saxlanılır, istifadəçiyə Azərbaycanca göstərilir.
STATUSES = {
    "PLANNED": "Planlaşdırılıb",
    "ONGOING": "Davam edir",
    "COMPLETED": "Tamamlanıb",
    "CANCELLED": "Ləğv edilib",
}

CATEGORIES = {
    "TRANSPORT": "Nəqliyyat",
    "HOTEL": "Otel",
    "FOOD": "Yemək",
    "OTHER": "Digər",
}


# ---------------------------------------------------------------------------
# İşçilər
# ---------------------------------------------------------------------------
def add_employee(full_name, job_title, department, email):
    return insert_returning_id(
        "INSERT INTO employees (full_name, job_title, department, email) "
        "VALUES (:full_name, :job_title, :department, :email)",
        {
            "full_name": full_name,
            "job_title": job_title or None,
            "department": department or None,
            "email": email or None,
        },
    )


def get_employees():
    return fetch_all(
        "SELECT id, full_name, job_title, department, email "
        "FROM employees ORDER BY id"
    )


def delete_employee(employee_id):
    return execute_write("DELETE FROM employees WHERE id = :id", {"id": employee_id})


# ---------------------------------------------------------------------------
# Saytın giriş hesabları
# ---------------------------------------------------------------------------
def add_account(employee_id, password_hash, is_admin=False):
    return execute_write(
        "INSERT INTO accounts (employee_id, password_hash, is_admin) "
        "VALUES (:employee_id, :password_hash, :is_admin)",
        {
            "employee_id": employee_id,
            "password_hash": password_hash,
            "is_admin": 1 if is_admin else 0,
        },
    )


def delete_account(employee_id):
    return execute_write(
        "DELETE FROM accounts WHERE employee_id = :id", {"id": employee_id}
    )


def get_account(employee_id):
    """(işçi ID, ad, admin?) qaytarır, hesab yoxdursa None."""
    rows = fetch_all(
        """
        SELECT e.id, e.full_name, a.is_admin
        FROM accounts a
        JOIN employees e ON e.id = a.employee_id
        WHERE e.id = :id
        """,
        {"id": employee_id},
    )
    return rows[0] if rows else None


def get_login(email):
    """(işçi ID, parolun hash-i) qaytarır, hesab yoxdursa None."""
    rows = fetch_all(
        """
        SELECT e.id, a.password_hash
        FROM accounts a
        JOIN employees e ON e.id = a.employee_id
        WHERE LOWER(e.email) = :email
        """,
        {"email": email.lower()},
    )
    return rows[0] if rows else None


def find_employee_by_email(email):
    rows = fetch_all(
        "SELECT id FROM employees WHERE LOWER(email) = :email",
        {"email": email.lower()},
    )
    return rows[0][0] if rows else None


def has_admin():
    return fetch_all("SELECT COUNT(*) FROM accounts WHERE is_admin = 1")[0][0] > 0


# ---------------------------------------------------------------------------
# Ezamiyyətlər
# ---------------------------------------------------------------------------
def add_trip(destination, purpose, start_date, end_date, budget):
    return insert_returning_id(
        "INSERT INTO trips (destination, purpose, start_date, end_date, budget) "
        "VALUES (:destination, :purpose, :start_date, :end_date, :budget)",
        {
            "destination": destination,
            "purpose": purpose or None,
            "start_date": start_date,
            "end_date": end_date,
            "budget": budget,
        },
    )


def get_trips():
    return fetch_all(
        """
        SELECT t.id, t.destination, t.purpose, t.start_date, t.end_date,
               t.budget, t.status,
               (SELECT COUNT(*) FROM trip_employees te WHERE te.trip_id = t.id)
        FROM trips t
        ORDER BY t.start_date, t.id
        """
    )


def get_trip(trip_id):
    """Bir ezamiyyəti qaytarır, tapılmasa None."""
    rows = fetch_all(
        "SELECT id, destination, purpose, start_date, end_date, budget, status "
        "FROM trips WHERE id = :id",
        {"id": trip_id},
    )
    return rows[0] if rows else None


def get_employee_trip_ids(employee_id):
    rows = fetch_all(
        "SELECT trip_id FROM trip_employees WHERE employee_id = :id",
        {"id": employee_id},
    )
    return {row[0] for row in rows}


def update_trip_status(trip_id, status):
    ok, result = execute_write(
        "UPDATE trips SET status = :status WHERE id = :id",
        {"status": status, "id": trip_id},
    )
    if ok and result == 0:
        return False, "Bu ID ilə ezamiyyət tapılmadı."
    return ok, result


def delete_trip(trip_id):
    ok, result = execute_write("DELETE FROM trips WHERE id = :id", {"id": trip_id})
    if ok and result == 0:
        return False, "Bu ID ilə ezamiyyət tapılmadı."
    return ok, result


# ---------------------------------------------------------------------------
# İşçilərin ezamiyyətə təyin edilməsi
# ---------------------------------------------------------------------------
def assign_employee(trip_id, employee_id):
    trip = fetch_all("SELECT status FROM trips WHERE id = :id", {"id": trip_id})
    if not trip:
        return False, "Bu ID ilə ezamiyyət tapılmadı."
    if trip[0][0] in ("COMPLETED", "CANCELLED"):
        return False, "Tamamlanmış və ya ləğv edilmiş ezamiyyətə işçi əlavə etmək olmaz."

    # Biznes qaydası: işçi eyni vaxta düşən iki ezamiyyətdə ola bilməz.
    conflict = fetch_all(
        """
        SELECT t2.id, t2.destination
        FROM trip_employees te
        JOIN trips t2 ON t2.id = te.trip_id
        JOIN trips t1 ON t1.id = :trip_id
        WHERE te.employee_id = :employee_id
          AND t2.id <> t1.id
          AND t2.status <> 'CANCELLED'
          AND t2.start_date <= t1.end_date
          AND t2.end_date >= t1.start_date
        """,
        {"trip_id": trip_id, "employee_id": employee_id},
    )
    if conflict:
        return False, (
            f"İşçi həmin tarixlərdə artıq başqa ezamiyyətdədir "
            f"(#{conflict[0][0]} - {conflict[0][1]})."
        )

    return execute_write(
        "INSERT INTO trip_employees (trip_id, employee_id) "
        "VALUES (:trip_id, :employee_id)",
        {"trip_id": trip_id, "employee_id": employee_id},
    )


def get_trip_employees(trip_id):
    return fetch_all(
        """
        SELECT e.id, e.full_name, e.job_title, e.department
        FROM trip_employees te
        JOIN employees e ON e.id = te.employee_id
        WHERE te.trip_id = :trip_id
        ORDER BY e.full_name
        """,
        {"trip_id": trip_id},
    )


# ---------------------------------------------------------------------------
# Xərclər
# ---------------------------------------------------------------------------
def add_expense(trip_id, employee_id, category, amount, expense_date, note):
    trip = fetch_all(
        "SELECT start_date, end_date, status FROM trips WHERE id = :id",
        {"id": trip_id},
    )
    if not trip:
        return False, "Bu ID ilə ezamiyyət tapılmadı."
    start_date, end_date, status = trip[0]
    if status == "CANCELLED":
        return False, "Ləğv edilmiş ezamiyyətə xərc əlavə etmək olmaz."
    if not (start_date.date() <= expense_date <= end_date.date()):
        return False, "Xərcin tarixi ezamiyyətin tarixləri arasında olmalıdır."

    return insert_returning_id(
        "INSERT INTO expenses (trip_id, employee_id, category, amount, expense_date, note) "
        "VALUES (:trip_id, :employee_id, :category, :amount, :expense_date, :note)",
        {
            "trip_id": trip_id,
            "employee_id": employee_id,
            "category": category,
            "amount": amount,
            "expense_date": expense_date,
            "note": note or None,
        },
    )


def delete_expense(trip_id, expense_id):
    return execute_write(
        "DELETE FROM expenses WHERE id = :id AND trip_id = :trip_id",
        {"id": expense_id, "trip_id": trip_id},
    )


def get_trip_expenses(trip_id):
    return fetch_all(
        """
        SELECT x.id, e.full_name, x.category, x.amount, x.expense_date, x.note,
               x.employee_id
        FROM expenses x
        JOIN employees e ON e.id = x.employee_id
        WHERE x.trip_id = :trip_id
        ORDER BY x.expense_date, x.id
        """,
        {"trip_id": trip_id},
    )


# ---------------------------------------------------------------------------
# Hesabatlar (JOIN, GROUP BY, SUM, COUNT)
# ---------------------------------------------------------------------------
def budget_report():
    """Hər ezamiyyət üçün: büdcə, faktiki xərc, qalıq."""
    return fetch_all(
        """
        SELECT t.id, t.destination, t.budget, NVL(SUM(x.amount), 0) AS spent
        FROM trips t
        LEFT JOIN expenses x ON x.trip_id = t.id
        GROUP BY t.id, t.destination, t.budget
        ORDER BY t.id
        """
    )


def expenses_by_category():
    return fetch_all(
        """
        SELECT category, SUM(amount)
        FROM expenses
        GROUP BY category
        ORDER BY SUM(amount) DESC
        """
    )


def trips_by_status():
    return fetch_all(
        "SELECT status, COUNT(*) FROM trips GROUP BY status ORDER BY COUNT(*) DESC"
    )


def employee_summary():
    """Hər işçi üçün: ezamiyyət sayı və ümumi xərc."""
    return fetch_all(
        """
        SELECT e.id, e.full_name,
               (SELECT COUNT(*) FROM trip_employees te
                 WHERE te.employee_id = e.id) AS trip_count,
               (SELECT NVL(SUM(x.amount), 0) FROM expenses x
                 WHERE x.employee_id = e.id) AS total_spent
        FROM employees e
        ORDER BY e.id
        """
    )
