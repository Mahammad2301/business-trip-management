# Ezamiyyət İdarəetmə Sistemi (Business Trip Management)

Python və Oracle (oracledb) ilə yazılmış proqram. Eyni backend iki cür istifadə olunur:
brauzerdə sayt kimi (`web.py`) və terminalda menyu kimi (`app.py`).

## Fayllar

| Fayl | Rolu |
|------|------|
| `database.py` | Oracle-a qoşulma, cədvəllərin yaradılması, ümumi SQL köməkçiləri |
| `models.py` | Bütün SQL sorğuları və biznes qaydaları |
| `web.py` | Sayt (Flask): formaları qəbul edir, `models.py` funksiyalarını çağırır |
| `templates/`, `static/` | Saytın HTML səhifələri və görünüşü |
| `create_admin.py` | Saytın admin hesabını yaradır |
| `app.py` | Terminal menyusu |
| `visualize.py` | matplotlib qrafikləri |
| `seed.py` | Nümayiş üçün nümunə məlumatlar (istəyə bağlı) |
| `config_example.py` | Qoşulma məlumatları üçün şablon |

## Məlumatlar harada saxlanılır

Sayta və ya menyuya yazılan hər şey Oracle bazasındakı 5 cədvələ düşür:

```
employees (id, full_name, job_title, department, email)
trips (id, destination, purpose, start_date, end_date, budget, status)
trip_employees (trip_id, employee_id)            -- işçi <-> ezamiyyət (çox-çoxa)
expenses (id, trip_id, employee_id, category, amount, expense_date, note)
accounts (employee_id, password_hash, is_admin)  -- saytın giriş hesabları
```

`trip_employees` işçilərlə ezamiyyətləri bağlayır. `expenses` yalnız həmin ezamiyyətə
təyin olunmuş işçi üçün yazıla bilər. Saytı bağlayanda məlumat itmir, bazada qalır.

## İşə salmaq

1. `config_example.py` faylını `config.py` adı ilə kopyalayın və öz Oracle parolunuzu yazın.
   `config.py` `.gitignore`-dadır, GitHub-a yükləməyin.
2. Paketləri qurun: `pip install -r requirements.txt`
3. Nümunə məlumat istəsəniz, bir dəfə: `python seed.py`
4. Saytın admini, bir dəfə: `python create_admin.py`
5. Sayt: `python web.py`, sonra brauzerdə http://localhost:5000

Windows-da 5-ci addımın əvəzinə `1_sayti_ac.bat` faylına iki dəfə klikləyə bilərsiniz.
İnternet linki üçün sonra `2_internet_linki.bat` faylını açın.

Terminal menyusu: `python app.py`. Yalnız qrafiklər: `python visualize.py`.

## Kim nə edə bilir

| | İşçi | Admin |
|---|---|---|
| Ezamiyyətləri görmək | yalnız özününkü | hamısı |
| Ezamiyyət yaratmaq | özü üçün | istənilən işçi üçün |
| Xərc yazmaq və silmək | yalnız öz xərci | hamısı |
| Status, işçilər, hesabat, ezamiyyəti silmək | xeyr | bəli |

## Linki başqasına göndərmək

Sayt sizin kompüterdə işləyir. Cloudflare Tunnel ona müvəqqəti internet ünvanı verir.

1. Bir dəfə qurun: `winget install Cloudflare.cloudflared`, sonra yeni terminal açın.
2. Birinci terminalda: `python web.py`
3. İkinci terminalda: `cloudflared tunnel --url http://localhost:5000`
   Terminalda `https://....trycloudflare.com` ünvanı görünəcək. Ünvan dərhal açılmaya bilər,
   5-10 dəqiqə gözləyin, tuneli bağlamayın.
4. Həmin ünvanı brauzerdə açın, admin kimi daxil olun, **İşçilər** səhifəsindən
   **Dəvət linki**ni kopyalayıb göndərin.

Kompüter, baza və iki terminal açıq olduqca link işləyir. Tunel yenidən açılanda ünvan,
`web.py` yenidən açılanda dəvət linki dəyişir. Göndərməyi bitirəndə tuneli Ctrl+C ilə bağlayın.

Əllə siyahıya əlavə etdiyiniz işçi eyni e-poçtla qeydiyyatdan keçə bilmir. Sayta özü
girəcək adamı əllə yazmayın, ona dəvət linki göndərin.

## Xətalar

### ORA-01109: database not open

`ORCLPDB` bazası bağlıdır. Terminalda `sqlplus / as sysdba` yazın, sonra:

```sql
ALTER PLUGGABLE DATABASE ORCLPDB OPEN;
ALTER PLUGGABLE DATABASE ORCLPDB SAVE STATE;
EXIT
```

`SAVE STATE` bazanın kompüter yenidən açılanda da açıq qalmasını təmin edir.

### ORA-01017: invalid username/password

`config.py`-dakı parol Oracle-ı quranda qoyduğunuz parolla eyni deyil.

## Qaydalar

- Bitmə tarixi başlanğıcdan əvvəl ola bilməz.
- İşçi eyni vaxta düşən iki ezamiyyətdə ola bilməz.
- Tamamlanmış və ya ləğv edilmiş ezamiyyətə işçi əlavə etmək olmaz.
- Xərcin tarixi ezamiyyətin tarixləri arasında olmalıdır, məbləğ 0-dan böyük olmalıdır.
- Statuslar: `PLANNED`, `ONGOING`, `COMPLETED`, `CANCELLED`.
- Xərc kateqoriyaları: `TRANSPORT`, `HOTEL`, `FOOD`, `OTHER`.
