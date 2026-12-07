from datetime import datetime, timedelta

from flask import abort, redirect, render_template, request, url_for
from flask_login import (current_user, login_required,
                         login_user, logout_user)
from sqlalchemy.exc import IntegrityError
from config import app, db, get_about_fields, get_common_category, get_random_advice
from models import User,Expens

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            return render_template("register.html",
                                   error="Введите логин и пароль")

        about_user = {
            field: (request.form.get(f"about_{field}", "").strip() or None)
            for field in get_about_fields()
        }

        user = User(username=username, about_user=about_user, user_category=[])
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            error = "Такой пользователь уже существует"
            return render_template("register.html", error=error)

        login_user(user)
        return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        query = db.select(User).filter_by(username=username)
        user = db.session.scalar(query)
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("index"))
        error = "Неверный логин или пароль"
        return render_template("login.html", error=error)
    return render_template("login.html")


@app.route("/logout", methods=["POST", "GET"])
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    user_category = current_user.user_category
    all_category = category_list_building(user_category)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        raw_date = request.form.get("expens_date", "")
        raw_count = request.form.get("expens_count", "").replace(",", ".")
        if not category in all_category:
            current_user.user_category.append(category)  
            db.session.commit()

        if raw_date == "":
            expens_date = datetime.now()
        else:
            expens_date = datetime.strptime(raw_date, "%Y-%m-%d")

        try:
            expens_count = round(float(raw_count), 2)
        except ValueError:
            expens_count = None

        if title and expens_count is not None:
            db.session.add(Expens(title=title,
                                  expens_date=expens_date,
                                  category=category,
                                  expens_count=expens_count,
                                  user_id=current_user.id))
            db.session.commit()

        return redirect(url_for("index"))
    query = db.select(Expens).filter_by(user_id=current_user.id)
    expenses = db.session.scalars(query).all()

    return render_template("index.html", expenses=expenses, all_category=all_category, random_advice=get_random_advice())


@app.route("/delete/<int:expens_id>", methods=["POST"])
@login_required
def delete(expens_id):
    expens = db.get_or_404(Expens, expens_id)
    if expens.user_id != current_user.id:
        abort(403)
    db.session.delete(expens)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/edit/<int:expens_id>", methods=["GET", "POST"])
@login_required
def edit(expens_id):
    user_category = current_user.user_category
    all_category = category_list_building(user_category)
    expens = db.get_or_404(Expens, expens_id)
    if expens.user_id != current_user.id:
        abort(403)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        raw_date = request.form.get("expens_date", "")
        raw_count = request.form.get("expens_count", "").replace(",", ".")

        if not category in all_category:
            current_user.user_category.append(category)  
            db.session.commit()

        if raw_date == "":
            expens_date = datetime.now()
        else:
            expens_date = datetime.strptime(raw_date, "%Y-%m-%d")

        try:
            expens_count = round(float(raw_count), 2)
        except ValueError:
            expens_count = None

        expens.expens_count=expens_count
        expens.expens_date=expens_date
        expens.title=title
        expens.category=category
        
        db.session.commit()
        return redirect(url_for("index"))
    return render_template("edit.html", expens=expens, all_category=all_category)

@app.route("/profile")
@login_required
def profile():
    user_category = current_user.user_category
    #return render_template("profile.html", user_category=user_category)
    return render_template("profile.html", user_category=user_category, about_user=current_user.about_user)

@app.route("/delete_category", methods=["POST"])
@login_required
def delete_category():
    name = request.form.get("category", "")
    categories = current_user.user_category
    if categories and name in categories:
        categories.remove(name)
        db.session.commit()
    return redirect(url_for("profile"))

@app.route("/add_category", methods=["POST"])
@login_required
def add_category():
    new_category = request.form.get("new_category", "").strip()
    if new_category:
        if current_user.user_category is None:
            current_user.user_category = []
        if new_category not in current_user.user_category:
            current_user.user_category.append(new_category)
            db.session.commit()
    return redirect(url_for("profile"))

@app.route("/statistic")
@login_required
def statistic():
    # --- 1. Читаем параметры фильтра из URL (форма отправляется методом GET) ---
    # request.args — это query-string (?period=month&date_from=...).
    # GET выбран специально: состояние фильтра сохраняется в URL,
    # ссылку можно закладку/переслать, кнопка «назад» работает ожидаемо.
    period = request.args.get("period", "all")          # тип периода, по умолчанию «всё время»
    date_from_str = request.args.get("date_from", "")   # начало произвольного периода (строка)
    date_to_str = request.args.get("date_to", "")       # конец произвольного периода (строка)

    # --- 2. Достаём все расходы пользователя (фильтрацию по датам делаем в Python) ---
    query = db.select(Expens).filter_by(user_id=current_user.id)
    expenses = db.session.scalars(query).all()

    # --- 3. Вычисляем границы периода ---
    # start_date/end_date = None означает «граница не задана» — фильтр не применяется.
    today = datetime.now().date()   # только дата, без времени — так удобнее сравнивать
    start_date = None
    end_date = None
    period_label = "за всё время"   # человекочитаемая подпись для заголовка «Показано ...»

    if period == "month":
        # Первое число текущего месяца. replace(day=1) не трогает месяц и год.
        start_date = today.replace(day=1)
        end_date = today
        period_label = "за текущий месяц"

    elif period == "30days":
        # Скользящее окно: ровно 30 дней назад от сегодня.
        start_date = today - timedelta(days=30)
        end_date = today
        period_label = "за последние 30 дней"

    elif period == "year":
        # 1 января текущего года.
        start_date = today.replace(month=1, day=1)
        end_date = today
        period_label = "за текущий год"

    elif period == "custom":
        period_label = "за выбранный период"
        # Каждую границу парсим независимо: если пользователь указал только «С»,
        # фильтр будет «от этой даты до сегодня». Если ничего — обе None = «всё время».
        if date_from_str:
            try:
                start_date = datetime.strptime(date_from_str, "%Y-%m-%d").date()
            except ValueError:
                start_date = None   # мусор в поле — молча игнорируем границу
        if date_to_str:
            try:
                end_date = datetime.strptime(date_to_str, "%Y-%m-%d").date()
            except ValueError:
                end_date = None

    # --- 4. Фильтруем расходы по датам ---
    # В БД expens_date хранится строкой, поэтому приводим её к date через хелпер.
    filtered = []
    for expens in expenses:
        exp_date = parse_expens_date(expens.expens_date)

        # Если задана нижняя граница и дата расхода раньше неё — пропускаем.
        # exp_date is None (расход без даты) тоже отбрасываем: мы не знаем,
        # попадает ли он в диапазон, поэтому не рискуем.
        if start_date and (exp_date is None or exp_date < start_date):
            continue

        # То же для верхней границы.
        if end_date and (exp_date is None or exp_date > end_date):
            continue

        filtered.append(expens)

    # --- 5. Агрегация по категориям (для пирога и списка сумм) ---
    # Ключ — категория, значение — сумма. Пустую категорию приводим к "" (как в index.html),
    # чтобы подпись «Без категории» формировалась в одном месте — в шаблоне.
    categorys = {}
    for expens in filtered:
        key = expens.category or ""
        categorys[key] = categorys.get(key, 0) + expens.expens_count

    # --- 6. Агрегация по дням (для столбчатой диаграммы) ---
    # Ключ — дата в формате YYYY-MM-DD, значение — сумма за этот день.
    # Расходы без даты пропускаем: их нельзя отобразить на оси X.
    by_date = {}
    for expens in filtered:
        exp_date = parse_expens_date(expens.expens_date)
        if exp_date is None:
            continue
        key = exp_date.strftime("%Y-%m-%d")
        by_date[key] = by_date.get(key, 0) + expens.expens_count

    # --- 7. Готовим данные для Chart.js ---
    # Chart.js принимает два массива: labels (подписи) и data (значения),
    # а не список объектов. Поэтому раскладываем dict на пары.
    # sorted() — чтобы столбики шли в хронологическом порядке по X.
    sorted_dates = sorted(by_date.items())
    bar_labels = [d for d, _ in sorted_dates]
    bar_values = [round(v, 2) for _, v in sorted_dates]  # round — чтобы не было 123.45600000001

    # Для пирога пустой ключ меняем на читаемую подпись.
    # Сам categorys оставляем как есть, чтобы шаблон списка ниже рендерился
    # так же, как раньше (там уже была проверка name == "").
    pie_labels = ["Без категории" if k == "" else k for k in categorys.keys()]
    pie_values = [round(v, 2) for v in categorys.values()]

    # Общая сумма за период — считаем здесь, чтобы не городить |sum в шаблоне.
    total = round(sum(categorys.values()), 2)

    # --- 8. Передаём всё в шаблон ---
    # period и date_from/date_to возвращаем, чтобы после отправки формы
    # селект остался выбранным, а поля дат — заполненными.
    return render_template(
        "statistic.html",
        categorys=categorys,
        total=total,
        period=period,
        period_label=period_label,
        date_from=date_from_str,
        date_to=date_to_str,
        bar_labels=bar_labels,
        bar_values=bar_values,
        pie_labels=pie_labels,
        pie_values=pie_values,
        records_count=len(filtered),
    )


def parse_expens_date(value):
    """Приводит поле expens_date (хранится как строка) к объекту date.

    В models.py Expens.expens_date объявлен как db.String(20), а не Date.
    При сохранении datetime приводится SQLAlchemy к строке вида
    "2025-11-30 00:00:00". При чтении обратно мы получаем строку,
    а сравнивать в фильтре нужно с объектами date. Отсюда хелпер.
    """
    if not value:
        return None

    # Страховка: если вдруг SQLAlchemy вернёт datetime (зависит от версии/типа),
    # берём у него .date().
    if hasattr(value, "date"):
        return value.date()

    # Берём только первые 10 символов "YYYY-MM-DD", отбрасывая время.
    # Работает, потому что формат хранения ISO-подобный.
    text = str(value)[:10]
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        # Мусор в строке — не падаем, просто считаем, что даты нет.
        return None


def category_list_building(user_category):
    all_category = []
    for i in get_common_category():
        all_category.append(i)
    if user_category:
        for i in user_category:
            all_category.append(i)

    return all_category