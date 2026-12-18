"""Nümayiş üçün nümunə məlumatlar. Bir dəfə işə salın: python seed.py"""
from datetime import date

from database import create_tables
from models import (
    add_employee, add_trip, assign_employee, add_expense, update_trip_status,
)


def must(result, what):
    ok, value = result
    if not ok:
        raise SystemExit(f"{what} alınmadı: {value}\n(Nümunə məlumatlar artıq əlavə olunubmu?)")
    return value


def main():
    create_tables()

    emp = {}
    for key, name, title, dep, email in [
        ("aysel", "Aysel Məmmədova", "Mühasib", "Maliyyə", "aysel@company.az"),
        ("elvin", "Elvin Hüseynov", "Menecer", "Satış", "elvin@company.az"),
        ("nigar", "Nigar Əliyeva", "Mühəndis", "İT", "nigar@company.az"),
        ("rauf", "Rauf Quliyev", "Direktor", "İdarə heyəti", "rauf@company.az"),
    ]:
        emp[key] = must(add_employee(name, title, dep, email), "İşçi əlavə etmək")

    trips = {}
    for key, dest, purpose, start, end, budget in [
        ("baki_gence", "Gəncə", "Filial yoxlaması", date(2026, 11, 3), date(2026, 11, 5), 600),
        ("istanbul", "İstanbul", "Tədarükçi ilə görüş", date(2026, 11, 20), date(2026, 11, 24), 2500),
        ("dubai", "Dubay", "Sərgi iştirakı", date(2026, 12, 8), date(2026, 12, 12), 4000),
        ("berlin", "Berlin", "Konfrans", date(2027, 2, 10), date(2027, 2, 14), 3500),
    ]:
        trips[key] = must(add_trip(dest, purpose, start, end, budget), "Ezamiyyət yaratmaq")

    for t, e in [
        ("baki_gence", "aysel"), ("baki_gence", "elvin"),
        ("istanbul", "elvin"), ("istanbul", "rauf"),
        ("dubai", "nigar"), ("dubai", "rauf"), ("dubai", "elvin"),
        ("berlin", "nigar"),
    ]:
        must(assign_employee(trips[t], emp[e]), "Təyinat")

    for t, e, cat, amount, d, note in [
        ("baki_gence", "aysel", "TRANSPORT", 40, date(2026, 11, 3), "Qatar bileti"),
        ("baki_gence", "aysel", "HOTEL", 180, date(2026, 11, 3), "2 gecə"),
        ("baki_gence", "elvin", "FOOD", 95, date(2026, 11, 4), None),
        ("istanbul", "elvin", "TRANSPORT", 620, date(2026, 11, 20), "Aviabilet"),
        ("istanbul", "rauf", "TRANSPORT", 680, date(2026, 11, 20), "Aviabilet"),
        ("istanbul", "elvin", "HOTEL", 900, date(2026, 11, 21), "4 gecə"),
        ("istanbul", "rauf", "FOOD", 260, date(2026, 11, 22), None),
        ("dubai", "nigar", "TRANSPORT", 750, date(2026, 12, 8), "Aviabilet"),
        ("dubai", "rauf", "HOTEL", 1800, date(2026, 12, 9), "Otel"),
        ("dubai", "elvin", "OTHER", 1700, date(2026, 12, 10), "Stend icarəsi"),
        ("dubai", "nigar", "FOOD", 450, date(2026, 12, 11), None),
    ]:
        must(add_expense(trips[t], emp[e], cat, amount, d, note), "Xərc əlavə etmək")

    update_trip_status(trips["baki_gence"], "COMPLETED")
    update_trip_status(trips["istanbul"], "COMPLETED")
    update_trip_status(trips["dubai"], "ONGOING")
    print("Nümunə məlumatlar əlavə olundu.")


if __name__ == "__main__":
    main()
