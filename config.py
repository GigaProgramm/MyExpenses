from pathlib import Path

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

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

common_category = ("Продукты", "Кафе", "Рестораны", 
                 "Фастфуд", "Транспорт", "Автомобиль", "ЖКХ", 
                 "Связь и интернет", "Аптеки и здоровье", "Красота и уход", 
                 "Одежда и обувь", "Развлечения и досуг", "Путешествия и отели", 
                 "Дом и ремонт", "Образование", "Переводы и наличные", "Разное")

ABOUT_FIELDS = ["fio", "email", "phone"]