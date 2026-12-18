"""Veb interfeys. İşə salmaq: python web.py, sonra http://localhost:5000

Burada SQL yoxdur: sayt terminal menyusu kimi models.py funksiyalarını çağırır.

İki növ istifadəçi var:
  işçi  - yalnız öz ezamiyyətlərini görür, öz xərclərini yazır
  admin - hər şeyi görür və dəyişir
"""
import secrets
import time
from datetime import datetime
from functools import wraps
from urllib.parse import urlsplit

import oracledb
from flask import (
    Flask, abort, flash, g, redirect, render_template, request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

import models
from database import create_tables

app = Flask(__name__)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

# Hər açılışda yenilənir: sayt yenidən açılanda hamı yenidən daxil olur
# və köhnə dəvət linki işləmir.
app.secret_key = secrets.token_hex(32)
INVITE_CODE = secrets.token_urlsafe(9)

MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 300
failed_logins = {}  # e-poçt -> (səhv cəhdlərin sayı, sonuncunun vaxtı)


# ---------------------------------------------------------------------------
# Köməkçilər
# ---------------------------------------------------------------------------
@app.template_filter("money")
def money(value):
    return f"{float(value):,.2f}".replace(",", " ")


@app.template_filter("dmy")
def dmy(value):
    return value.strftime("%d.%m.%Y")


@app.context_processor
def labels():
    """Bu dəyərlər bütün səhifələrdə əlçatandır."""
    return {
        "STATUSES": models.STATUSES,
        "CATEGORIES": models.CATEGORIES,
        "user": g.get("user"),
    }


def form_text(name):
    return request.form.get(name, "").strip()


def form_date(name):
    try:
        return datetime.strptime(form_text(name), "%Y-%m-%d").date()
    except ValueError:
        return None


def form_amount(name):
    """Düzgün məbləği, səhvdirsə None qaytarır."""
    try:
        value = float(form_text(name).replace(",", "."))
    except ValueError:
        return None
    return value if 0 <= value < 100_000_000 else None


def report(ok, result, success_text):
    """Nəticəni növbəti səhifədə göstərmək üçün saxlayır."""
    flash(success_text if ok else result, "ok" if ok else "error")


# ---------------------------------------------------------------------------
# Giriş və hüquqlar
# ---------------------------------------------------------------------------
PUBLIC_PAGES = {"login", "register", "static"}


@app.before_request
def check_access():
    """Hər sorğudan əvvəl işləyir."""
    # Başqa saytdan göndərilən formaları qəbul etmirik
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
        abort(403)

    g.user = None
    if request.endpoint == "static":
        return None
    if "employee_id" in session:
        account = models.get_account(session["employee_id"])
        if account:
            g.user = {"id": account[0], "name": account[1], "admin": bool(account[2])}
    if g.user is None and request.endpoint not in PUBLIC_PAGES:
        return redirect(url_for("login"))
    return None


def admin_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.user["admin"]:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def get_trip_or_404(trip_id):
    """İşçi başqasının ezamiyyətini aça bilmir: onun üçün belə səhifə yoxdur."""
    trip_row = models.get_trip(trip_id)
    if trip_row is None:
        abort(404)
    if not g.user["admin"] and trip_id not in models.get_employee_trip_ids(g.user["id"]):
        abort(404)
    return trip_row


def start_session(employee_id):
    session.clear()
    session["employee_id"] = employee_id


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = form_text("email").lower()
        count, last = failed_logins.get(email, (0, 0))
        if time.time() - last > LOCK_SECONDS:
            count = 0
        if count >= MAX_FAILED_LOGINS:
            flash("Çox səhv cəhd oldu. 5 dəqiqə sonra yenidən yoxlayın.", "error")
        else:
            account = models.get_login(email)
            if account and check_password_hash(account[1], request.form.get("password", "")):
                failed_logins.pop(email, None)
                start_session(account[0])
                return redirect(url_for("trips"))
            failed_logins[email] = (count + 1, time.time())
            flash("E-poçt və ya parol səhvdir.", "error")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/register/<code>", methods=["GET", "POST"])
def register(code):
    """Yalnız adminin göndərdiyi dəvət linki ilə açılır."""
    if not secrets.compare_digest(code.encode(), INVITE_CODE.encode()):
        abort(404)
    if request.method == "POST":
        full_name, email = form_text("full_name"), form_text("email").lower()
        password = request.form.get("password", "")
        if not full_name:
            flash("Ad və soyadı yazın.", "error")
        elif "@" not in email:
            flash("E-poçtu düzgün yazın.", "error")
        elif len(password) < 8:
            flash("Parol ən azı 8 simvol olmalıdır.", "error")
        elif models.find_employee_by_email(email):
            flash("Bu e-poçt artıq siyahıdadır. Hesabınız varsa, daxil olun.", "error")
        else:
            ok, result = models.add_employee(
                full_name, form_text("job_title"), form_text("department"), email
            )
            if ok:
                employee_id = result
                ok, result = models.add_account(employee_id, generate_password_hash(password))
                if ok:
                    start_session(employee_id)
                    flash("Qeydiyyat tamamlandı. İndi ezamiyyət yarada bilərsiniz.", "ok")
                    return redirect(url_for("trips"))
                models.delete_employee(employee_id)  # yarımçıq qeyd qalmasın
            flash(result, "error")
    return render_template("register.html")


# ---------------------------------------------------------------------------
# Ezamiyyətlər
# ---------------------------------------------------------------------------
@app.get("/")
def trips():
    rows = models.get_trips()
    if not g.user["admin"]:
        own = models.get_employee_trip_ids(g.user["id"])
        rows = [row for row in rows if row[0] in own]
    spent = {row[0]: row[3] for row in models.budget_report()}
    return render_template("trips.html", trips=rows, spent=spent)


@app.route("/trips/new", methods=["GET", "POST"])
def trip_new():
    if request.method == "POST":
        destination = form_text("destination")
        start, end = form_date("start_date"), form_date("end_date")
        budget = form_amount("budget")

        if not destination:
            flash("Təyinat yerini yazın.", "error")
        elif not start or not end:
            flash("Başlanğıc və bitmə tarixini seçin.", "error")
        elif end < start:
            flash("Bitmə tarixi başlanğıcdan əvvəl ola bilməz.", "error")
        elif budget is None:
            flash("Büdcəni düzgün yazın, məsələn 1500.", "error")
        else:
            trip_id = create_trip(destination, start, end, budget)
            if trip_id:
                return redirect(url_for("trip", trip_id=trip_id))

    return render_template(
        "trip_new.html",
        employees=models.get_employees() if g.user["admin"] else [],
        chosen=request.form.getlist("employees", type=int),
    )


def create_trip(destination, start, end, budget):
    """Ezamiyyəti yaradır və işçiləri təyin edir. Alınmasa None qaytarır."""
    ok, result = models.add_trip(destination, form_text("purpose"), start, end, budget)
    if not ok:
        flash(result, "error")
        return None
    trip_id = result

    if g.user["admin"]:
        for employee_id in request.form.getlist("employees", type=int):
            assigned, message = models.assign_employee(trip_id, employee_id)
            if not assigned:
                flash(message, "error")
    else:
        # İşçi ezamiyyəti yalnız özü üçün yaradır
        assigned, message = models.assign_employee(trip_id, g.user["id"])
        if not assigned:
            models.delete_trip(trip_id)
            flash(message, "error")
            return None

    flash("Ezamiyyət yaradıldı.", "ok")
    return trip_id


@app.get("/trips/<int:trip_id>")
def trip(trip_id):
    return trip_page(trip_id)


def trip_page(trip_id):
    details = get_trip_or_404(trip_id)
    members = models.get_trip_employees(trip_id)
    member_ids = {m[0] for m in members}
    expenses = models.get_trip_expenses(trip_id)
    admin = g.user["admin"]
    return render_template(
        "trip.html",
        trip=details,
        members=members,
        payers=members if admin else [m for m in members if m[0] == g.user["id"]],
        others=[e for e in models.get_employees() if e[0] not in member_ids] if admin else [],
        expenses=expenses,
        spent=sum(x[3] for x in expenses),
    )


@app.post("/trips/<int:trip_id>/employees")
@admin_only
def trip_assign(trip_id):
    employee_id = request.form.get("employee_id", type=int)
    if employee_id is None:
        flash("İşçi seçin.", "error")
    else:
        ok, result = models.assign_employee(trip_id, employee_id)
        report(ok, result, "İşçi ezamiyyətə təyin edildi.")
    return redirect(url_for("trip", trip_id=trip_id))


@app.post("/trips/<int:trip_id>/status")
@admin_only
def trip_status(trip_id):
    ok, result = models.update_trip_status(trip_id, form_text("status"))
    report(ok, result, "Status dəyişdirildi.")
    return redirect(url_for("trip", trip_id=trip_id))


@app.post("/trips/<int:trip_id>/delete")
@admin_only
def trip_delete(trip_id):
    ok, result = models.delete_trip(trip_id)
    report(ok, result, "Ezamiyyət silindi.")
    return redirect(url_for("trips"))


# ---------------------------------------------------------------------------
# Xərclər
# ---------------------------------------------------------------------------
@app.post("/trips/<int:trip_id>/expenses")
def expense_add(trip_id):
    get_trip_or_404(trip_id)
    # İşçi xərci yalnız öz adına yazır, formada nə göndərilməsindən asılı olmayaraq
    employee_id = (
        request.form.get("employee_id", type=int) if g.user["admin"] else g.user["id"]
    )
    amount = form_amount("amount")
    expense_date = form_date("expense_date")

    if employee_id is None:
        flash("Xərci kimin etdiyini seçin.", "error")
    elif not amount:
        flash("Məbləğ 0-dan böyük olmalıdır.", "error")
    elif not expense_date:
        flash("Xərcin tarixini seçin.", "error")
    else:
        ok, result = models.add_expense(
            trip_id, employee_id, form_text("category"),
            amount, expense_date, form_text("note"),
        )
        report(ok, result, "Xərc əlavə olundu.")
        if ok:
            return redirect(url_for("trip", trip_id=trip_id))
    return trip_page(trip_id)  # səhv olanda yazılanlar formada qalır


@app.post("/trips/<int:trip_id>/expenses/<int:expense_id>/delete")
def expense_delete(trip_id, expense_id):
    get_trip_or_404(trip_id)
    owners = {x[0]: x[6] for x in models.get_trip_expenses(trip_id)}
    if not g.user["admin"] and owners.get(expense_id) != g.user["id"]:
        abort(403)
    ok, result = models.delete_expense(trip_id, expense_id)
    report(ok, result, "Xərc silindi.")
    return redirect(url_for("trip", trip_id=trip_id))


# ---------------------------------------------------------------------------
# İşçilər və hesabat (yalnız admin)
# ---------------------------------------------------------------------------
@app.route("/employees", methods=["GET", "POST"])
@admin_only
def employees():
    if request.method == "POST":
        full_name = form_text("full_name")
        if not full_name:
            flash("Ad və soyadı yazın.", "error")
        else:
            ok, result = models.add_employee(
                full_name, form_text("job_title"),
                form_text("department"), form_text("email").lower(),
            )
            report(ok, result, f"{full_name} əlavə olundu.")
            if ok:
                return redirect(url_for("employees"))
    return render_template(
        "employees.html",
        employees=models.get_employees(),
        invite=url_for("register", code=INVITE_CODE, _external=True),
        local=request.host.split(":")[0] in ("localhost", "127.0.0.1"),
    )


@app.post("/employees/<int:employee_id>/delete")
@admin_only
def employee_delete(employee_id):
    if employee_id == g.user["id"]:
        flash("Öz hesabınızı silə bilməzsiniz.", "error")
    else:
        ok, result = models.delete_employee(employee_id)
        report(ok, result, "İşçi silindi.")
    return redirect(url_for("employees"))


@app.get("/report")
@admin_only
def report_page():
    return render_template(
        "report.html",
        budgets=models.budget_report(),
        categories=models.expenses_by_category(),
        people=models.employee_summary(),
    )


# ---------------------------------------------------------------------------
# Xətalar
# ---------------------------------------------------------------------------
CONNECTION_HELP = {
    1017: "Oracle istifadəçi adını və ya parolu qəbul etmir. config.py faylını yoxlayın.",
    1109: "ORCLPDB bazası bağlıdır. Onu açmaq qaydası README.md faylındadır.",
    942: "Cədvəllər tapılmadı. Proqramı python web.py ilə yenidən açın.",
}


def connection_help(e):
    (error,) = e.args
    return CONNECTION_HELP.get(getattr(error, "code", None), f"Oracle xətası: {e}")


@app.errorhandler(oracledb.Error)
def database_error(e):
    print(connection_help(e))  # texniki səbəb yalnız sizin terminalda görünür
    return render_template(
        "error.html", title="Sayt müvəqqəti işləmir",
        text="Məlumat bazası ilə əlaqə yoxdur. Bir az sonra yenidən yoxlayın.",
    ), 500


@app.errorhandler(403)
def forbidden(_):
    return render_template(
        "error.html", title="Bu əməliyyata icazəniz yoxdur",
        text="Bunu yalnız admin edə bilər.",
    ), 403


@app.errorhandler(404)
def not_found(_):
    return render_template(
        "error.html", title="Səhifə tapılmadı",
        text="Link köhnəlmiş ola bilər. Dəvət linkidirsə, admindən yenisini istəyin.",
    ), 404


def run(port=5000):
    from waitress import serve

    # Sayt yalnız bu kompüterə baxır. Kənardan giriş tunel (cloudflared) ilə olur.
    serve(
        app, host="127.0.0.1", port=port,
        trusted_proxy="127.0.0.1", trusted_proxy_headers="x-forwarded-proto",
    )


if __name__ == "__main__":
    try:
        create_tables()
        if not models.has_admin():
            raise SystemExit("Hələ admin yoxdur. Əvvəl bunu işlədin: python create_admin.py")
    except oracledb.Error as e:
        raise SystemExit(connection_help(e))
    print("Sayt hazırdır: http://localhost:5000  (dayandırmaq üçün Ctrl+C)")
    run()
