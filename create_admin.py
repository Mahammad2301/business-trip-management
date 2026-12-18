"""Saytın admin hesabını yaradır: python create_admin.py

Parolu unutsanız, eyni e-poçtla yenidən işə salın və yeni parol yazın.
"""
from getpass import getpass

import oracledb
from werkzeug.security import generate_password_hash

import models
from database import create_tables


def main():
    create_tables()
    email = input("Admin e-poçtu: ").strip().lower()
    if "@" not in email:
        raise SystemExit("E-poçt düzgün deyil.")

    password = getpass("Parol (ekranda görünmür, ən azı 8 simvol): ")
    if len(password) < 8:
        raise SystemExit("Parol ən azı 8 simvol olmalıdır.")
    if password != getpass("Parolu təkrar yazın: "):
        raise SystemExit("Parollar eyni deyil.")

    employee_id = models.find_employee_by_email(email)
    if employee_id is None:
        ok, result = models.add_employee(input("Ad və soyad: ").strip(), "Admin", None, email)
        if not ok:
            raise SystemExit(result)
        employee_id = result

    models.delete_account(employee_id)  # köhnə hesab varsa, yenisi ilə əvəz olunur
    ok, result = models.add_account(employee_id, generate_password_hash(password), True)
    print("Admin hesabı hazırdır. İndi: python web.py" if ok else result)


if __name__ == "__main__":
    try:
        main()
    except oracledb.Error as e:
        raise SystemExit(f"Oracle xətası: {e}")
