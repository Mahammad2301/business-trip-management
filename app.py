from datetime import datetime

from database import create_tables
from models import (
    STATUSES, CATEGORIES,
    add_employee, get_employees, delete_employee,
    add_trip, get_trips, update_trip_status, delete_trip,
    assign_employee, get_trip_employees,
    add_expense, get_trip_expenses,
    budget_report, employee_summary,
)

DATE_FORMAT = "%d.%m.%Y"


# ---------------------------------------------------------------------------
# Giriş / çıxış köməkçiləri
# ---------------------------------------------------------------------------
def ask_text(prompt, required=True):
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value
        print("Bu sahə boş ola bilməz!")


def ask_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Yalnız rəqəm daxil edin!")


def ask_number(prompt):
    while True:
        try:
            value = float(input(prompt).replace(",", "."))
            if value < 0:
                print("Məbləğ mənfi ola bilməz!")
                continue
            return value
        except ValueError:
            print("Düzgün ədəd daxil edin! (məs: 250.50)")


def ask_date(prompt):
    while True:
        try:
            return datetime.strptime(input(prompt).strip(), DATE_FORMAT).date()
        except ValueError:
            print("Tarix formatı GG.AA.İİİİ olmalıdır! (məs: 25.12.2026)")


def ask_choice(prompt, options):
    """options: {kod: göstərilən ad}. Seçilən kodu qaytarır."""
    keys = list(options)
    for i, key in enumerate(keys, start=1):
        print(f"  {i}. {options[key]}")
    while True:
        n = ask_int(prompt)
        if 1 <= n <= len(keys):
            return keys[n - 1]
        print("Yanlış seçim!")


def fmt_date(value):
    return value.strftime(DATE_FORMAT) if value else "-"


def fmt_money(value):
    return f"{float(value):.2f}"


def print_table(headers, rows):
    if not rows:
        print("Məlumat tapılmadı.")
        return
    table = [[("-" if cell is None else str(cell)) for cell in row] for row in rows]
    widths = [
        max(len(headers[i]), *(len(row[i]) for row in table))
        for i in range(len(headers))
    ]
    line = "-+-".join("-" * w for w in widths)
    print(" | ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print(line)
    for row in table:
        print(" | ".join(cell.ljust(w) for cell, w in zip(row, widths)))


def show_result(ok, result, success_text):
    if ok:
        print(success_text)
    else:
        print(f"Əməliyyat alınmadı: {result}")


# ---------------------------------------------------------------------------
# Menyu əməliyyatları
# ---------------------------------------------------------------------------
def menu_add_employee():
    full_name = ask_text("Ad Soyad: ")
    job_title = ask_text("Vəzifə: ", required=False)
    department = ask_text("Şöbə: ", required=False)
    email = ask_text("E-poçt: ", required=False)
    ok, result = add_employee(full_name, job_title, department, email)
    show_result(ok, result, f"İşçi əlavə olundu! (ID: {result})")


def menu_list_employees():
    print_table(
        ["ID", "Ad Soyad", "Vəzifə", "Şöbə", "E-poçt"],
        get_employees(),
    )


def menu_delete_employee():
    employee_id = ask_int("Silinəcək işçinin ID-si: ")
    ok, result = delete_employee(employee_id)
    if ok and result == 0:
        ok, result = False, "Bu ID ilə işçi tapılmadı."
    show_result(ok, result, "İşçi silindi!")


def menu_add_trip():
    destination = ask_text("Təyinat yeri (şəhər/ölkə): ")
    purpose = ask_text("Məqsəd: ", required=False)
    start_date = ask_date("Başlanğıc tarixi (GG.AA.İİİİ): ")
    end_date = ask_date("Bitmə tarixi (GG.AA.İİİİ): ")
    if end_date < start_date:
        print("Bitmə tarixi başlanğıc tarixindən əvvəl ola bilməz!")
        return
    budget = ask_number("Büdcə (AZN): ")
    ok, result = add_trip(destination, purpose, start_date, end_date, budget)
    show_result(ok, result, f"Ezamiyyət yaradıldı! (ID: {result})")


def menu_list_trips():
    rows = [
        (r[0], r[1], r[2], fmt_date(r[3]), fmt_date(r[4]),
         fmt_money(r[5]), STATUSES.get(r[6], r[6]), r[7])
        for r in get_trips()
    ]
    print_table(
        ["ID", "Təyinat", "Məqsəd", "Başlanğıc", "Bitmə",
         "Büdcə", "Status", "İşçi sayı"],
        rows,
    )


def menu_assign_employee():
    trip_id = ask_int("Ezamiyyət ID: ")
    employee_id = ask_int("İşçi ID: ")
    ok, result = assign_employee(trip_id, employee_id)
    show_result(ok, result, "İşçi ezamiyyətə təyin edildi!")


def menu_trip_employees():
    trip_id = ask_int("Ezamiyyət ID: ")
    print_table(
        ["ID", "Ad Soyad", "Vəzifə", "Şöbə"],
        get_trip_employees(trip_id),
    )


def menu_change_status():
    trip_id = ask_int("Ezamiyyət ID: ")
    print("Yeni status:")
    status = ask_choice("Seçim: ", STATUSES)
    ok, result = update_trip_status(trip_id, status)
    show_result(ok, result, "Status dəyişdirildi!")


def menu_delete_trip():
    trip_id = ask_int("Silinəcək ezamiyyətin ID-si: ")
    confirm = input("Ezamiyyət, işçi təyinatları və xərcləri silinəcək. Əminsiniz? (b/x): ")
    if confirm.strip().lower() not in ("b", "bəli", "beli", "y", "yes"):
        print("Ləğv edildi.")
        return
    ok, result = delete_trip(trip_id)
    show_result(ok, result, "Ezamiyyət silindi!")


def menu_add_expense():
    trip_id = ask_int("Ezamiyyət ID: ")
    employee_id = ask_int("İşçi ID: ")
    print("Xərc kateqoriyası:")
    category = ask_choice("Seçim: ", CATEGORIES)
    amount = ask_number("Məbləğ (AZN): ")
    if amount <= 0:
        print("Məbləğ 0-dan böyük olmalıdır!")
        return
    expense_date = ask_date("Xərcin tarixi (GG.AA.İİİİ): ")
    note = ask_text("Qeyd: ", required=False)
    ok, result = add_expense(trip_id, employee_id, category, amount, expense_date, note)
    show_result(ok, result, f"Xərc əlavə olundu! (ID: {result})")


def menu_trip_expenses():
    trip_id = ask_int("Ezamiyyət ID: ")
    rows = [
        (r[0], r[1], CATEGORIES.get(r[2], r[2]), fmt_money(r[3]), fmt_date(r[4]), r[5])
        for r in get_trip_expenses(trip_id)
    ]
    print_table(["ID", "İşçi", "Kateqoriya", "Məbləğ", "Tarix", "Qeyd"], rows)


def menu_budget_report():
    rows = []
    for trip_id, destination, budget, spent in budget_report():
        left = float(budget) - float(spent)
        state = "Büdcə aşılıb!" if left < 0 else "Normal"
        rows.append((trip_id, destination, fmt_money(budget), fmt_money(spent),
                     fmt_money(left), state))
    print_table(["ID", "Təyinat", "Büdcə", "Xərc", "Qalıq", "Vəziyyət"], rows)


def menu_employee_report():
    rows = [(r[0], r[1], r[2], fmt_money(r[3])) for r in employee_summary()]
    print_table(["ID", "Ad Soyad", "Ezamiyyət sayı", "Ümumi xərc"], rows)


def menu_charts():
    # matplotlib yalnız lazım olanda yüklənir
    import visualize
    print("1. Büdcə və faktiki xərc")
    print("2. Kateqoriyalar üzrə xərc")
    print("3. Statuslar üzrə ezamiyyət sayı")
    print("4. Hamısı")
    choice = input("Seçim: ").strip()
    if choice == "1":
        visualize.budget_vs_spent()
    elif choice == "2":
        visualize.expenses_by_category_chart()
    elif choice == "3":
        visualize.trips_by_status_chart()
    elif choice == "4":
        visualize.show_all()
    else:
        print("Yanlış seçim!")


# ---------------------------------------------------------------------------
# Əsas menyu
# ---------------------------------------------------------------------------
MENU = """
--- Ezamiyyət İdarəetmə Sistemi ---
 İşçilər
   1. İşçi əlavə et
   2. İşçilərin siyahısı
   3. İşçi sil
 Ezamiyyətlər
   4. Ezamiyyət yarat
   5. Ezamiyyətlərin siyahısı
   6. İşçini ezamiyyətə təyin et
   7. Ezamiyyətin işçiləri
   8. Ezamiyyətin statusunu dəyiş
   9. Ezamiyyəti sil
 Xərclər
  10. Xərc əlavə et
  11. Ezamiyyətin xərcləri
 Hesabatlar
  12. Büdcə hesabatı
  13. İşçi hesabatı
  14. Qrafiklər
   0. Çıxış"""

ACTIONS = {
    "1": menu_add_employee,
    "2": menu_list_employees,
    "3": menu_delete_employee,
    "4": menu_add_trip,
    "5": menu_list_trips,
    "6": menu_assign_employee,
    "7": menu_trip_employees,
    "8": menu_change_status,
    "9": menu_delete_trip,
    "10": menu_add_expense,
    "11": menu_trip_expenses,
    "12": menu_budget_report,
    "13": menu_employee_report,
    "14": menu_charts,
}


def main():
    create_tables()
    while True:
        print(MENU)
        choice = input("Seçim: ").strip()
        if choice == "0":
            print("Çıxılır...")
            break
        action = ACTIONS.get(choice)
        if action is None:
            print("Yanlış seçim!")
            continue
        print()
        action()


if __name__ == "__main__":
    main()
