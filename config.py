from pathlib import Path

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
import json
from random import randint

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "expenses.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev"
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_ECHO"] = True

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

raw_json = '{"categories": ["Продукты", "Кафе", "Рестораны", "Фастфуд", ' \
'"Транспорт", "Автомобиль", "ЖКХ", "Связь и интернет", ' \
'"Аптеки и здоровье", "Красота и уход", "Одежда и обувь",' \
' "Развлечения и досуг", "Путешествия и отели",  ' \
'"Дом и ремонт", "Образование", "Переводы и наличные", ' \
'"Разное"],"about_fields": ["fio", "email", "phone"], ' \
'"advice": ["Фиксируйте траты сразу после покупки.", ' \
'"Проверяйте статистику раз в неделю.", ' \
'"Отслеживайте утечки в мелких расходах.", ' \
'"Сравнивайте траты с прошлым месяцем.", ' \
'"Разделяйте обязательные траты и желания.", ' \
'"Сначала откладывайте, затем распределяйте остаток.", ' \
'"Направляйте в резерв 10% дохода.", "Сформируйте резерв на три месяца.", ' \
'"Копите на конкретную измеримую цель."]}'

data = json.loads(raw_json)

def get_common_category():
    return data["categories"]

def get_about_fields():
    return data["about_fields"]

def get_random_advice():
    return data["advice"][randint(0, len(data["advice"]) - 1)]
