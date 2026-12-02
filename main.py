"""
Beslenme Takip Uygulaması v2.0
Yeni özellikler:
  - Adıma göre dinamik TDEE hesaplama (Harris-Benedict + MET)
  - Plotly ile interaktif 7 günlük trend grafikleri
  - Pandas ile haftalık istatistik analizi
  - Streak sistemi (kaç gün üst üste hedefe ulaşıldı)
  - Beden ölçüsü & kilo geçmişi takibi
  - Öğün planı önerisi (kural motoru)
  - Animasyonlu su takibi
  - Tray bildirimleri
  - BMI hesaplayıcı
  - Detaylı PDF raporu (pandas + tabulate)
"""

import sys, os, sqlite3, math, json, hashlib, hmac, secrets
from datetime import datetime, date, timedelta

# ── Kütüphane kontrolleri ──────────────────────────────────────────────────────
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

try:
    from tabulate import tabulate
    HAS_TABULATE = True
except ImportError:
    HAS_TABULATE = False

import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QProgressBar, QMessageBox, QDialog,
    QListWidget, QListWidgetItem, QStackedWidget, QFileDialog,
    QHeaderView, QTabWidget, QFormLayout, QDateEdit, QFrame,
    QGraphicsDropShadowEffect, QSizePolicy, QInputDialog, QScrollArea,
    QGroupBox, QRadioButton, QButtonGroup, QCheckBox, QSlider, QToolTip,
    QSystemTrayIcon, QMenu, QAction
)
from PyQt5.QtCore import Qt, QDate, QPropertyAnimation, QEasingCurve, QSize, QTimer, QPoint
from PyQt5.QtGui import (
    QFont, QColor, QPdfWriter, QPainter, QPageSize,
    QLinearGradient, QPalette, QPixmap, QPen, QBrush, QIcon
)


# ═══════════════════════════════════════════════════════════════════════════════
#  RENK & STİL SİSTEMİ
# ═══════════════════════════════════════════════════════════════════════════════
class C:
    BG_DEEP    = "#0d0f1a"
    BG_BASE    = "#12151f"
    BG_CARD    = "#1a1e2e"
    BG_RAISED  = "#222740"
    BORDER     = "#2e3354"
    ACCENT     = "#00e5c4"
    ACCENT2    = "#7b5cfa"
    ACCENT3    = "#ff6b9d"
    DANGER     = "#ff4d6d"
    WARNING    = "#ffbe0b"
    SUCCESS    = "#06d6a0"
    INFO       = "#00bbf9"
    TEXT_HI    = "#f0f4ff"
    TEXT_MID   = "#8892b0"
    TEXT_DIM   = "#4a5180"
    SIDEBAR_BG = "#0f1120"
    ORANGE     = "#ff9a3c"
    CHART_COLORS = ["#00e5c4", "#7b5cfa", "#ffbe0b", "#ff4d6d", "#00bbf9", "#06d6a0", "#ff6b9d"]


def mk_font(size, bold=False, italic=False):
    f = QFont("Segoe UI", size)
    if bold: f.setBold(True)
    if italic: f.setItalic(True)
    return f


def shadow(w, r=18, op=70, y=4):
    e = QGraphicsDropShadowEffect(w)
    e.setBlurRadius(r); e.setOffset(0, y); e.setColor(QColor(0, 0, 0, op))
    w.setGraphicsEffect(e)


def hsep():
    ln = QFrame(); ln.setFrameShape(QFrame.HLine)
    ln.setStyleSheet(f"background:{C.BORDER};border:none;max-height:1px;")
    return ln


# ── Stil sabitler ──────────────────────────────────────────────────────────────
S_WINDOW   = f"background-color:{C.BG_BASE};color:{C.TEXT_HI};"
S_CARD     = f"background-color:{C.BG_CARD};border:1px solid {C.BORDER};border-radius:14px;"
S_TAB      = f"""
    QTabWidget::pane {{border:1px solid {C.BORDER};border-radius:10px;background:{C.BG_CARD};padding:6px;}}
    QTabBar::tab {{background:{C.BG_RAISED};color:{C.TEXT_MID};padding:10px 26px;border-radius:8px;margin:2px;}}
    QTabBar::tab:selected {{background:{C.ACCENT};color:{C.BG_DEEP};font-weight:bold;}}
"""
S_INPUT    = f"""
    QLineEdit,QComboBox,QDoubleSpinBox,QSpinBox,QDateEdit {{
        background:{C.BG_RAISED};color:{C.TEXT_HI};border:1.5px solid {C.BORDER};
        border-radius:8px;padding:10px 14px;font-size:13px;
        selection-background-color:{C.ACCENT2};
    }}
    QLineEdit:focus,QComboBox:focus,QDoubleSpinBox:focus,QSpinBox:focus {{
        border-color:{C.ACCENT};background:#1e2238;
    }}
    QComboBox::drop-down {{border:none;}}
    QComboBox QAbstractItemView {{background:{C.BG_CARD};color:{C.TEXT_HI};selection-background-color:{C.ACCENT2};}}
"""
S_TABLE    = f"""
    QTableWidget {{background:{C.BG_CARD};gridline-color:{C.BORDER};color:{C.TEXT_HI};
        border:1px solid {C.BORDER};border-radius:10px;font-size:13px;}}
    QHeaderView::section {{background:{C.BG_RAISED};color:{C.TEXT_MID};padding:10px;border:none;font-weight:bold;}}
    QTableWidget::item:selected {{background:rgba(0,229,196,0.15);}}
"""
S_LIST     = f"""
    QListWidget {{background:{C.BG_CARD};color:{C.TEXT_HI};border:1px solid {C.BORDER};border-radius:10px;}}
    QListWidget::item {{padding:10px 14px;border-radius:7px;margin:2px 4px;}}
    QListWidget::item:selected {{background:rgba(0,229,196,0.15);color:{C.ACCENT};border:1px solid rgba(0,229,196,0.3);}}
"""
S_SCROLL   = f"""
    QScrollArea {{border:none;background:transparent;}}
    QScrollBar:vertical {{background:{C.BG_RAISED};width:8px;border-radius:4px;}}
    QScrollBar::handle:vertical {{background:{C.BORDER};border-radius:4px;min-height:30px;}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
"""


def btn_primary(text, callback=None, height=44):
    b = QPushButton(text)
    b.setFont(mk_font(13, bold=True))
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {C.ACCENT},stop:1 #00c9a7);
            color:{C.BG_DEEP};border:none;border-radius:9px;padding:0 22px;font-size:13px;font-weight:bold;}}
        QPushButton:hover {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #00ffd5,stop:1 {C.ACCENT});}}
        QPushButton:pressed {{background:{C.ACCENT};}}
    """)
    if callback: b.clicked.connect(callback)
    return b


def btn_secondary(text, callback=None, height=44):
    b = QPushButton(text)
    b.setFont(mk_font(13))
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{background:{C.BG_RAISED};color:{C.TEXT_HI};border:1.5px solid {C.BORDER};
            border-radius:9px;padding:0 20px;font-size:13px;}}
        QPushButton:hover {{border-color:{C.ACCENT};color:{C.ACCENT};}}
    """)
    if callback: b.clicked.connect(callback)
    return b


def btn_danger(text, callback=None, height=44):
    b = QPushButton(text)
    b.setFont(mk_font(13))
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{background:rgba(255,77,109,0.12);color:{C.DANGER};
            border:1.5px solid rgba(255,77,109,0.35);border-radius:9px;padding:0 20px;font-size:13px;}}
        QPushButton:hover {{background:rgba(255,77,109,0.22);border-color:{C.DANGER};}}
    """)
    if callback: b.clicked.connect(callback)
    return b


def btn_accent2(text, callback=None, height=44):
    b = QPushButton(text)
    b.setFont(mk_font(13, bold=True))
    b.setFixedHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {C.ACCENT2},stop:1 #9b7aff);
            color:white;border:none;border-radius:9px;padding:0 22px;}}
        QPushButton:hover {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #9b7aff,stop:1 {C.ACCENT2});}}
    """)
    if callback: b.clicked.connect(callback)
    return b


def mk_label(text, size=13, bold=False, color=None, wrap=False):
    lbl = QLabel(text)
    lbl.setFont(mk_font(size, bold=bold))
    col = color or C.TEXT_HI
    lbl.setStyleSheet(f"color:{col};background:transparent;border:none;")
    if wrap: lbl.setWordWrap(True)
    return lbl


def mk_input(placeholder="", password=False, layout=None):
    inp = QLineEdit()
    inp.setPlaceholderText(placeholder)
    inp.setStyleSheet(S_INPUT)
    if password: inp.setEchoMode(QLineEdit.Password)
    if layout: layout.addWidget(inp)
    return inp


def mk_spinbox(min_=0, max_=9999, suffix="", decimals=0, layout=None):
    if decimals:
        w = QDoubleSpinBox()
        w.setDecimals(decimals)
    else:
        w = QSpinBox()
    w.setRange(min_, max_)
    if suffix: w.setSuffix(suffix)
    w.setStyleSheet(S_INPUT)
    if layout: layout.addWidget(w)
    return w


def mk_card(parent=None, radius=14):
    w = QWidget(parent)
    w.setStyleSheet(f"QWidget{{background:{C.BG_CARD};border:1px solid {C.BORDER};border-radius:{radius}px;}}")
    shadow(w, r=20, op=55)
    return w


def form_row(label_text, widget, layout, label_color=None):
    layout.addWidget(mk_label(label_text, size=12, color=label_color or C.TEXT_MID))
    layout.addWidget(widget)
    layout.addSpacing(4)


# ═══════════════════════════════════════════════════════════════════════════════
#  FİZYOLOJİ HESAPLAMA MODÜLLERİ
# ═══════════════════════════════════════════════════════════════════════════════
class PhysioCalc:
    """Harris-Benedict BMR + aktivite düzeyine göre TDEE + adım bazlı kalori."""

    @staticmethod
    def bmr(weight_kg: float, height_cm: float, age: int, sex: str) -> float:
        """Mifflin-St Jeor denklemi (daha güncel Harris-Benedict alternatifi)."""
        if sex.lower() == "erkek":
            return 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
        else:
            return 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    @staticmethod
    def tdee(bmr: float, activity: str) -> float:
        """Aktivite çarpanı ile TDEE hesapla."""
        multipliers = {
            "Hareketsiz":      1.2,
            "Az Aktif":        1.375,
            "Orta Aktif":      1.55,
            "Çok Aktif":       1.725,
            "Ekstra Aktif":    1.9,
        }
        return bmr * multipliers.get(activity, 1.375)

    @staticmethod
    def calories_from_steps(steps: int, weight_kg: float, stride_m: float = 0.78) -> int:
        """
        Adımdan kalori hesabı:
          - MET değeri: yürüyüş için ~3.5
          - Süre tahmini: adım × stride_m / hız (5 km/h varsayım)
          - Kalori = MET × ağırlık × süre(saat)
        """
        distance_km = steps * stride_m / 1000
        speed_kmh = 5.0
        hours = distance_km / speed_kmh
        met = 3.5 if steps < 7000 else (4.0 if steps < 12000 else 5.0)
        return int(met * weight_kg * hours)

    @staticmethod
    def bmi(weight_kg: float, height_cm: float) -> float:
        h_m = height_cm / 100
        return round(weight_kg / (h_m * h_m), 1)

    @staticmethod
    def bmi_category(bmi: float) -> tuple:
        """(kategori, renk) döndürür."""
        if bmi < 18.5: return "Zayıf", C.INFO
        elif bmi < 25: return "Normal", C.SUCCESS
        elif bmi < 30: return "Fazla Kilolu", C.WARNING
        else:          return "Obez", C.DANGER

    @staticmethod
    def ideal_weight_range(height_cm: float) -> tuple:
        h = height_cm / 100
        return round(18.5 * h * h, 1), round(24.9 * h * h, 1)

    @staticmethod
    def macro_split(tdee: float, goal: str) -> dict:
        """Hedefe göre makro dağılımı (g olarak)."""
        splits = {
            "Bulk": {"p": 0.25, "c": 0.50, "f": 0.25},
            "Cut":  {"p": 0.35, "c": 0.40, "f": 0.25},
            "Normal": {"p": 0.30, "c": 0.45, "f": 0.25},
        }
        s = splits.get(goal, splits["Normal"])
        return {
            "protein_g": round(tdee * s["p"] / 4, 1),
            "carb_g":    round(tdee * s["c"] / 4, 1),
            "fat_g":     round(tdee * s["f"] / 9, 1),
            "protein_kcal": round(tdee * s["p"]),
            "carb_kcal":   round(tdee * s["c"]),
            "fat_kcal":    round(tdee * s["f"]),
        }

    @staticmethod
    def net_calories(eaten: int, burned: int) -> int:
        return eaten - burned

    @staticmethod
    def water_goal_ml(weight_kg: float, steps: int) -> int:
        """Günlük su hedefi: 35ml/kg + her 1000 adım için 150ml ekstra."""
        base = weight_kg * 35
        extra = (steps // 1000) * 150
        return int(base + extra)


# ═══════════════════════════════════════════════════════════════════════════════
#  VERİTABANI (genişletilmiş)
# ═══════════════════════════════════════════════════════════════════════════════
PBKDF2_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    """Şifreyi PBKDF2-SHA256 ile rastgele tuz kullanarak hash'ler.

    Saklanan biçim: pbkdf2_sha256$<iterasyon>$<tuz_hex>$<hash_hex>
    """
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def is_hashed(stored: str) -> bool:
    return stored.startswith("pbkdf2_sha256$")


def verify_password(password: str, stored: str) -> bool:
    """Girilen şifreyi saklanan hash ile sabit zamanlı karşılaştırır."""
    if not is_hashed(stored):
        # Eski sürümden kalan düz metin kayıt (giriş sırasında hash'e yükseltilir)
        return hmac.compare_digest(password.encode("utf-8"), stored.encode("utf-8"))
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def default_db_path() -> str:
    """Veritabanını kullanıcının veri klasöründe tutar (exe sürümü için de çalışır)."""
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    folder = os.path.join(base, "BeslenmeTakip")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "beslenme_v2.db")
    legacy = os.path.abspath("beslenme_v2.db")
    if not os.path.exists(path) and os.path.exists(legacy):
        # Eski sürümler veritabanını çalışma klasörüne yazıyordu; verileri koru
        import shutil
        shutil.copy2(legacy, path)
    return path


class DB:
    def __init__(self, path=None):
        self.path = path or default_db_path()
        self._init()
        self._seed_recipes()

    def _conn(self):
        return sqlite3.connect(self.path)

    def _init(self):
        c = self._conn()
        cur = c.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL DEFAULT 170,
                age INTEGER NOT NULL DEFAULT 25,
                sex TEXT NOT NULL DEFAULT 'Erkek',
                activity TEXT NOT NULL DEFAULT 'Orta Aktif',
                goal TEXT NOT NULL DEFAULT 'Normal',
                calorie_goal INTEGER,
                protein_goal REAL,
                water_goal INTEGER DEFAULT 2500,
                created_at DATE DEFAULT CURRENT_DATE
            );
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                category TEXT DEFAULT 'Genel',
                calorie INTEGER,
                protein REAL,
                carb REAL,
                fat REAL,
                fiber REAL DEFAULT 0,
                sugar REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                meal_type TEXT,
                recipe_name TEXT,
                gram REAL DEFAULT 100,
                calorie INTEGER,
                protein REAL,
                carb REAL,
                fat REAL,
                fiber REAL DEFAULT 0,
                created_at DATE DEFAULT CURRENT_DATE,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS daily_stats (
                user_id INTEGER,
                date_str TEXT,
                water_ml INTEGER DEFAULT 0,
                steps INTEGER DEFAULT 0,
                burned_kcal INTEGER DEFAULT 0,
                mood INTEGER DEFAULT 3,
                sleep_h REAL DEFAULT 7.0,
                PRIMARY KEY (user_id, date_str)
            );
            CREATE TABLE IF NOT EXISTS body_measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                date_str TEXT,
                weight REAL,
                chest REAL DEFAULT 0,
                waist REAL DEFAULT 0,
                hip REAL DEFAULT 0,
                arm REAL DEFAULT 0,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS streak_log (
                user_id INTEGER,
                date_str TEXT,
                goal_hit INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, date_str)
            );
        """)
        c.commit(); c.close()

    def _seed_recipes(self):
        foods = [
            ("Tavuk Göğsü",   "Et & Balık",    120, 22.5, 0,    2.5,  0,    0),
            ("Somon",          "Et & Balık",    208, 20.1, 0,   13.4,  0,    0),
            ("Ton Balığı",     "Et & Balık",    132, 29.0, 0,    0.9,  0,    0),
            ("Kırmızı Et",     "Et & Balık",    250, 26.0, 0,   15.0,  0,    0),
            ("Yumurta",        "Kahvaltılık",   155, 13.0, 1.1, 11.0,  0,    0.6),
            ("Yulaf",          "Tahıl",         389, 16.9, 66.3, 6.9, 10.6, 0),
            ("Makarna",        "Tahıl",         157,  5.8, 30.6, 0.9,  1.8,  0.6),
            ("Pirinç",         "Tahıl",         130,  2.7, 28.2, 0.3,  0.4,  0),
            ("Kepekli Ekmek",  "Tahıl",         247,  8.5, 47.0, 3.4,  6.0,  5.0),
            ("Muz",            "Meyve",          89,  1.1, 22.8, 0.3,  2.6, 12.2),
            ("Elma",           "Meyve",          52,  0.3, 13.8, 0.2,  2.4, 10.3),
            ("Avokado",        "Meyve",         160,  2.0,  9.0, 15.0, 6.7,  0.7),
            ("Yoğurt (Tam)",   "Süt Ürünleri",  61,  3.5,  4.7,  3.3, 0,    4.7),
            ("Lor Peyniri",    "Süt Ürünleri",   98, 11.1,  3.4,  4.3, 0,    2.7),
            ("Badem",          "Kuruyemiş",     579, 21.2, 21.6, 49.9, 12.5, 4.4),
            ("Ceviz",          "Kuruyemiş",     654, 15.2, 13.7, 65.2, 6.7,  2.6),
            ("Mercimek",       "Baklagil",      116,  9.0, 20.1, 0.4,  7.9,  1.8),
            ("Nohut",          "Baklagil",      164,  8.9, 27.4, 2.6,  7.6,  4.8),
            ("Brokoli",        "Sebze",          34,  2.8,  6.6, 0.4,  2.6,  1.7),
            ("Ispanak",        "Sebze",          23,  2.9,  3.6, 0.4,  2.2,  0.4),
            ("Tatlı Patates",  "Sebze",          86,  1.6, 20.1, 0.1,  3.0,  4.2),
            ("Zeytinyağı",     "Yağ",           884,  0,    0,  100,   0,    0),
        ]
        c = self._conn(); cur = c.cursor()
        for f in foods:
            try: cur.execute("INSERT INTO recipes (name,category,calorie,protein,carb,fat,fiber,sugar) VALUES (?,?,?,?,?,?,?,?)", f)
            except sqlite3.IntegrityError: pass
        c.commit(); c.close()

    # ── Kullanıcı ──────────────────────────────────────────────────────────────
    def register(self, username, password, weight, height, age, sex, activity, goal):
        bmr  = PhysioCalc.bmr(weight, height, age, sex)
        tdee = PhysioCalc.tdee(bmr, activity)
        if goal == "Cut":
            cal_goal = int(tdee - 500)
        elif goal == "Bulk":
            cal_goal = int(tdee + 300)
        else:
            cal_goal = int(tdee)
        macros = PhysioCalc.macro_split(cal_goal, goal)
        prot_goal = macros["protein_g"]
        water_goal = PhysioCalc.water_goal_ml(weight, 6000)
        c = self._conn(); cur = c.cursor()
        try:
            cur.execute("""INSERT INTO users
                (username,password,weight,height,age,sex,activity,goal,calorie_goal,protein_goal,water_goal)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (username, hash_password(password), weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal))
            c.commit(); return cal_goal, prot_goal
        except sqlite3.IntegrityError: return False
        finally: c.close()

    def login(self, username, password):
        c = self._conn(); cur = c.cursor()
        cur.execute("SELECT id, password FROM users WHERE username=?", (username,))
        r = cur.fetchone()
        if not r or not verify_password(password, r[1]):
            c.close(); return None
        uid, stored = r
        if not is_hashed(stored):
            # Eski düz metin şifreyi ilk başarılı girişte hash'e çevir
            cur.execute("UPDATE users SET password=? WHERE id=?", (hash_password(password), uid))
            c.commit()
        c.close()
        return uid

    def get_profile(self, uid):
        c = self._conn(); cur = c.cursor()
        cur.execute("SELECT username,weight,height,age,sex,activity,goal,calorie_goal,protein_goal,water_goal FROM users WHERE id=?", (uid,))
        r = cur.fetchone(); c.close()
        return r  # (username, weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal)

    def update_profile(self, uid, weight, height, age, sex, activity, goal):
        bmr  = PhysioCalc.bmr(weight, height, age, sex)
        tdee = PhysioCalc.tdee(bmr, activity)
        if goal == "Cut":    cal_goal = int(tdee - 500)
        elif goal == "Bulk": cal_goal = int(tdee + 300)
        else:                cal_goal = int(tdee)
        macros = PhysioCalc.macro_split(cal_goal, goal)
        prot_goal = macros["protein_g"]
        water_goal = PhysioCalc.water_goal_ml(weight, 6000)
        c = self._conn(); cur = c.cursor()
        cur.execute("""UPDATE users SET weight=?,height=?,age=?,sex=?,activity=?,goal=?,
            calorie_goal=?,protein_goal=?,water_goal=? WHERE id=?""",
            (weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal, uid))
        c.commit(); c.close()
        return cal_goal, prot_goal

    # ── Tarifler ──────────────────────────────────────────────────────────────
    def get_recipes(self, category=None):
        c = self._conn(); cur = c.cursor()
        if category and category != "Tümü":
            cur.execute("SELECT id,name,category,calorie,protein,carb,fat,fiber FROM recipes WHERE category=? ORDER BY name", (category,))
        else:
            cur.execute("SELECT id,name,category,calorie,protein,carb,fat,fiber FROM recipes ORDER BY category,name")
        r = cur.fetchall(); c.close(); return r

    def get_categories(self):
        c = self._conn(); cur = c.cursor()
        cur.execute("SELECT DISTINCT category FROM recipes ORDER BY category")
        r = [x[0] for x in cur.fetchall()]; c.close()
        return ["Tümü"] + r

    def add_recipe(self, name, category, cal, prot, carb, fat, fiber=0):
        c = self._conn(); cur = c.cursor()
        try:
            cur.execute("INSERT INTO recipes (name,category,calorie,protein,carb,fat,fiber) VALUES (?,?,?,?,?,?,?)",
                        (name, category, cal, prot, carb, fat, fiber))
            c.commit(); return True
        except sqlite3.IntegrityError: return False
        finally: c.close()

    def delete_recipe(self, rid):
        c = self._conn(); cur = c.cursor()
        cur.execute("DELETE FROM recipes WHERE id=?", (rid,))
        c.commit(); c.close()

    # ── Öğünler ───────────────────────────────────────────────────────────────
    def add_meal(self, uid, meal_type, recipe_name, gram, cal, prot, carb, fat, fiber=0):
        c = self._conn(); cur = c.cursor()
        cur.execute("""INSERT INTO meals (user_id,meal_type,recipe_name,gram,calorie,protein,carb,fat,fiber)
            VALUES (?,?,?,?,?,?,?,?,?)""", (uid, meal_type, recipe_name, gram, cal, prot, carb, fat, fiber))
        c.commit(); c.close()

    def get_meals(self, uid, date_str):
        c = self._conn(); cur = c.cursor()
        cur.execute("""SELECT id,meal_type,recipe_name,gram,calorie,protein,carb,fat,fiber
            FROM meals WHERE user_id=? AND created_at=? ORDER BY id""", (uid, date_str))
        r = cur.fetchall(); c.close(); return r

    def delete_meal(self, mid):
        c = self._conn(); cur = c.cursor()
        cur.execute("DELETE FROM meals WHERE id=?", (mid,))
        c.commit(); c.close()

    def get_meals_today(self, uid):
        return self.get_meals(uid, datetime.now().strftime("%Y-%m-%d"))

    # ── Günlük istatistik ────────────────────────────────────────────────────
    def get_daily(self, uid, date_str=None):
        if not date_str: date_str = datetime.now().strftime("%Y-%m-%d")
        c = self._conn(); cur = c.cursor()
        cur.execute("SELECT water_ml,steps,burned_kcal,mood,sleep_h FROM daily_stats WHERE user_id=? AND date_str=?", (uid, date_str))
        r = cur.fetchone(); c.close()
        return r if r else (0, 0, 0, 3, 7.0)

    def update_daily(self, uid, water_add=0, steps_set=None, mood=None, sleep_h=None, date_str=None):
        if not date_str: date_str = datetime.now().strftime("%Y-%m-%d")
        c = self._conn(); cur = c.cursor()
        cur.execute("INSERT OR IGNORE INTO daily_stats (user_id,date_str) VALUES (?,?)", (uid, date_str))
        if water_add:     cur.execute("UPDATE daily_stats SET water_ml=water_ml+? WHERE user_id=? AND date_str=?", (water_add, uid, date_str))
        if steps_set is not None:
            profile = self.get_profile(uid)
            weight  = profile[1]
            burned  = PhysioCalc.calories_from_steps(steps_set, weight)
            cur.execute("UPDATE daily_stats SET steps=?,burned_kcal=? WHERE user_id=? AND date_str=?", (steps_set, burned, uid, date_str))
        if mood is not None: cur.execute("UPDATE daily_stats SET mood=? WHERE user_id=? AND date_str=?", (mood, uid, date_str))
        if sleep_h is not None: cur.execute("UPDATE daily_stats SET sleep_h=? WHERE user_id=? AND date_str=?", (sleep_h, uid, date_str))
        c.commit(); c.close()

    # ── Beden ölçüleri ───────────────────────────────────────────────────────
    def add_measurement(self, uid, date_str, weight, chest=0, waist=0, hip=0, arm=0):
        c = self._conn(); cur = c.cursor()
        cur.execute("INSERT INTO body_measurements (user_id,date_str,weight,chest,waist,hip,arm) VALUES (?,?,?,?,?,?,?)",
                    (uid, date_str, weight, chest, waist, hip, arm))
        c.commit(); c.close()

    def get_measurements(self, uid, limit=30):
        c = self._conn(); cur = c.cursor()
        cur.execute("SELECT date_str,weight,chest,waist,hip,arm FROM body_measurements WHERE user_id=? ORDER BY date_str DESC LIMIT ?", (uid, limit))
        r = cur.fetchall(); c.close(); return r

    # ── 7 günlük trend ───────────────────────────────────────────────────────
    def get_weekly_trend(self, uid):
        c = self._conn(); cur = c.cursor()
        rows = []
        for i in range(6, -1, -1):
            d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            cur.execute("SELECT COALESCE(SUM(calorie),0),COALESCE(SUM(protein),0),COALESCE(SUM(carb),0),COALESCE(SUM(fat),0) FROM meals WHERE user_id=? AND created_at=?", (uid, d))
            cal_row = cur.fetchone()
            cur.execute("SELECT water_ml,steps,burned_kcal FROM daily_stats WHERE user_id=? AND date_str=?", (uid, d))
            stat_row = cur.fetchone() or (0, 0, 0)
            rows.append({
                "date": d,
                "cal": cal_row[0], "prot": cal_row[1], "carb": cal_row[2], "fat": cal_row[3],
                "water": stat_row[0], "steps": stat_row[1], "burned": stat_row[2],
            })
        c.close(); return rows

    # ── Streak hesabı ─────────────────────────────────────────────────────────
    def get_streak(self, uid):
        profile = self.get_profile(uid)
        cal_goal = profile[7]
        c = self._conn(); cur = c.cursor()
        streak = 0
        for i in range(365):
            d = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            cur.execute("SELECT COALESCE(SUM(calorie),0) FROM meals WHERE user_id=? AND created_at=?", (uid, d))
            eaten = cur.fetchone()[0]
            if eaten > 0 and eaten <= cal_goal * 1.05:
                streak += 1
            else:
                break
        c.close(); return streak


# ═══════════════════════════════════════════════════════════════════════════════
#  MATPLOTLIB CANVAS
# ═══════════════════════════════════════════════════════════════════════════════
class MplCanvas(FigureCanvas):
    def __init__(self, width=5, height=3.5, dpi=100, subplots=None):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.fig.patch.set_facecolor(C.BG_CARD)
        if subplots:
            self.axes_list = self.fig.subplots(*subplots)
            self.axes = self.axes_list[0] if hasattr(self.axes_list, '__len__') else self.axes_list
        else:
            self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setStyleSheet(f"background-color:{C.BG_CARD};border-radius:12px;")

    def clear_all(self):
        self.fig.clear()
        self.axes = self.fig.add_subplot(111)
        self.axes.set_facecolor(C.BG_CARD)


# ═══════════════════════════════════════════════════════════════════════════════
#  YARDIMCI WIDGET'LAR
# ═══════════════════════════════════════════════════════════════════════════════
class StatCard(QWidget):
    def __init__(self, label, icon, color, click_fn=None):
        super().__init__()
        self.color = color
        self.setStyleSheet(f"QWidget{{background:{C.BG_CARD};border:1px solid {C.BORDER};border-radius:14px;}}")
        shadow(self, r=22, op=55)
        if click_fn: self.mousePressEvent = lambda e: click_fn()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel(icon, font=mk_font(18), styleSheet="background:transparent;border:none;"))
        hdr.addWidget(mk_label(label, size=11, color=C.TEXT_MID))
        hdr.addStretch()
        lay.addLayout(hdr)

        self.val_lbl = QLabel("—", font=mk_font(22, bold=True))
        self.val_lbl.setStyleSheet(f"color:{color};background:transparent;border:none;")
        lay.addWidget(self.val_lbl)

        self.bar = QProgressBar()
        self.bar.setFixedHeight(7)
        self.bar.setTextVisible(False)
        lay.addWidget(self.bar)

        self.sub_lbl = mk_label("", size=10, color=C.TEXT_DIM)
        lay.addWidget(self.sub_lbl)

    def update(self, current, goal, unit="", is_limit=True, extra=""):
        self.bar.setMaximum(max(int(goal), 1))
        self.bar.setValue(min(int(current), int(goal)))
        self.val_lbl.setText(f"{current} {unit}".strip())
        diff = goal - current
        if diff >= 0:
            txt = f"Hedef: {goal}{(' ' + unit) if unit else ''}  ·  Kalan: {int(diff)}"
            col = C.TEXT_DIM; bar_col = self.color
        else:
            if is_limit:
                txt = f"+{int(abs(diff))} aşıldı!"; col = C.DANGER; bar_col = C.DANGER
            else:
                txt = f"+{int(abs(diff))} ekstra"; col = C.SUCCESS; bar_col = C.SUCCESS
        if extra: txt += f"  ·  {extra}"
        self.sub_lbl.setText(txt)
        self.sub_lbl.setStyleSheet(f"color:{col};background:transparent;border:none;")
        self.bar.setStyleSheet(f"""
            QProgressBar{{border:none;border-radius:3px;background:{C.BG_RAISED};}}
            QProgressBar::chunk{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {bar_col},stop:1 {bar_col}88);border-radius:3px;}}
        """)


class WaterWave(QWidget):
    """Animasyonlu su dalgası widget'ı."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(110, 110)
        self._pct = 0
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(40)

    def set_percent(self, pct):
        self._pct = min(pct, 100)
        self.update()

    def _tick(self):
        self._phase = (self._phase + 5) % 360
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        r = min(w, h) // 2 - 4
        cx, cy = w // 2, h // 2

        # Dış çember
        p.setPen(QPen(QColor(C.INFO + "55"), 3))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(cx - r, cy - r, 2*r, 2*r)

        # Dalga
        fill_h = int(2 * r * self._pct / 100)
        wave_path = self._wave_path(cx, cy, r, fill_h)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(C.INFO + "99")))
        p.drawPath(wave_path)

        # Yüzde yazı
        p.setPen(QColor(C.TEXT_HI))
        p.setFont(mk_font(14, bold=True))
        p.drawText(0, 0, w, h, Qt.AlignCenter, f"{int(self._pct)}%")

    def _wave_path(self, cx, cy, r, fill_h):
        from PyQt5.QtGui import QPainterPath
        top_y = cy + r - fill_h
        path = QPainterPath()
        steps = 60
        amp = max(4, r * 0.08)
        phase_rad = math.radians(self._phase)
        # Sol sınır → dalga üstü → sağ sınır → alt yarım çember
        start_x = cx - r
        path.moveTo(start_x, top_y)
        for i in range(steps + 1):
            xf = start_x + (2 * r) * i / steps
            angle = phase_rad + (i / steps) * 4 * math.pi
            yf = top_y + amp * math.sin(angle)
            path.lineTo(xf, yf)
        path.lineTo(cx + r, cy + r)
        path.lineTo(cx - r, cy + r)
        path.closeSubpath()
        # Clip to circle
        clip = QPainterPath()
        clip.addEllipse(cx - r, cy - r, 2*r, 2*r)
        return path.intersected(clip)


class SidebarBtn(QPushButton):
    def __init__(self, icon, label):
        super().__init__(f"  {icon}   {label}")
        self.setFont(mk_font(13))
        self.setFixedHeight(52)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.set_active(False)

    def set_active(self, on):
        if on:
            self.setStyleSheet(f"QPushButton{{background:rgba(0,229,196,0.10);color:{C.ACCENT};border:none;border-left:3px solid {C.ACCENT};padding:10px 16px;text-align:left;font-weight:bold;}}")
        else:
            self.setStyleSheet(f"QPushButton{{background:transparent;color:{C.TEXT_MID};border:none;border-left:3px solid transparent;padding:10px 16px;text-align:left;}}QPushButton:hover{{background:rgba(255,255,255,0.05);color:{C.TEXT_HI};}}")


class MoodWidget(QWidget):
    MOODS = ["😞", "😕", "😐", "😊", "🤩"]
    changed = None

    def __init__(self, current=3):
        super().__init__()
        self._val = current
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._btns = []
        for i, m in enumerate(self.MOODS):
            b = QPushButton(m)
            b.setFixedSize(38, 38)
            b.setFont(mk_font(18))
            b.setCursor(Qt.PointingHandCursor)
            idx = i + 1
            b.clicked.connect(lambda _, v=idx: self._select(v))
            lay.addWidget(b)
            self._btns.append(b)
        self._refresh()

    def _select(self, v):
        self._val = v
        self._refresh()
        if self.changed: self.changed(v)

    def _refresh(self):
        for i, b in enumerate(self._btns):
            active = (i + 1) == self._val
            b.setStyleSheet(f"QPushButton{{background:{'rgba(0,229,196,0.2)' if active else C.BG_RAISED};border:{'1.5px solid ' + C.ACCENT if active else 'none'};border-radius:8px;}}")

    def value(self): return self._val


# ═══════════════════════════════════════════════════════════════════════════════
#  GİRİŞ / KAYIT
# ═══════════════════════════════════════════════════════════════════════════════
class LoginWin(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.uid = None
        self.setWindowTitle("Beslenme Takip v2.0 — Giriş")
        self.resize(480, 640)
        self.setStyleSheet(f"QDialog{{background:{C.BG_BASE};}}QLabel{{color:{C.TEXT_HI};}}")
        root = QVBoxLayout(self)
        root.setContentsMargins(44, 36, 44, 44)

        logo = QLabel("⚡", font=mk_font(42))
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(f"color:{C.ACCENT};")
        root.addWidget(logo)

        title = QLabel("Beslenme Takip", font=mk_font(26, bold=True))
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)
        root.addWidget(mk_label("Bilimsel kalori & makro yönetimi", size=12, color=C.TEXT_MID))
        root.addSpacing(16)

        tabs = QTabWidget()
        tabs.setStyleSheet(S_TAB)
        t1, t2 = QWidget(), QWidget()
        tabs.addTab(t1, "Giriş Yap")
        tabs.addTab(t2, "Kayıt Ol")
        self._build_login(t1)
        self._build_register(t2)
        root.addWidget(tabs)

    def _build_login(self, p):
        lay = QVBoxLayout(p)
        lay.setSpacing(10)
        self.l_user = mk_input("👤  Kullanıcı adı")
        self.l_pass = mk_input("🔒  Şifre", password=True)
        lay.addWidget(self.l_user)
        lay.addWidget(self.l_pass)
        lay.addWidget(btn_primary("Giriş Yap →", self._login))

    def _build_register(self, p):
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet(S_SCROLL)
        inner = QWidget(); lay = QVBoxLayout(inner); lay.setSpacing(8)
        scroll.setWidget(inner)

        self.r_user = mk_input("👤  Kullanıcı adı"); lay.addWidget(self.r_user)
        self.r_pass = mk_input("🔒  Şifre", password=True); lay.addWidget(self.r_pass)
        self.r_weight = mk_input("⚖️  Kilo (kg) — örn: 75.5"); lay.addWidget(self.r_weight)
        self.r_height = mk_input("📏  Boy (cm) — örn: 175"); lay.addWidget(self.r_height)
        self.r_age = mk_spinbox(10, 100, " yaş", layout=lay)
        self.r_age.setValue(25)

        self.r_sex = QComboBox(); self.r_sex.addItems(["Erkek", "Kadın"]); self.r_sex.setStyleSheet(S_INPUT); lay.addWidget(self.r_sex)
        self.r_act = QComboBox(); self.r_act.addItems(["Hareketsiz","Az Aktif","Orta Aktif","Çok Aktif","Ekstra Aktif"])
        self.r_act.setCurrentIndex(2); self.r_act.setStyleSheet(S_INPUT); lay.addWidget(self.r_act)
        self.r_goal = QComboBox(); self.r_goal.addItems(["Normal","Bulk","Cut"]); self.r_goal.setStyleSheet(S_INPUT); lay.addWidget(self.r_goal)
        lay.addWidget(btn_primary("Hesap Oluştur →", self._register))

        p_lay = QVBoxLayout(p); p_lay.setContentsMargins(0,0,0,0)
        p_lay.addWidget(scroll)

    def _login(self):
        uid = self.db.login(self.l_user.text().strip(), self.l_pass.text())
        if uid: self.uid = uid; self.accept()
        else: QMessageBox.warning(self, "Hata", "Kullanıcı adı veya şifre yanlış!")

    def _register(self):
        try:
            weight = float(self.r_weight.text().replace(",", "."))
            height = float(self.r_height.text().replace(",", "."))
        except ValueError:
            QMessageBox.warning(self, "Hata", "Kilo ve boy sayı olmalıdır!"); return
        result = self.db.register(
            self.r_user.text().strip(), self.r_pass.text(),
            weight, height, self.r_age.value(),
            self.r_sex.currentText(), self.r_act.currentText(), self.r_goal.currentText()
        )
        if result:
            QMessageBox.information(self, "Başarılı", f"Hesap oluşturuldu!\nKalori hedefi: {result[0]} kcal\nProtein hedefi: {result[1]:.0f} g")
        else:
            QMessageBox.warning(self, "Hata", "Bu kullanıcı adı zaten alınmış!")


# ═══════════════════════════════════════════════════════════════════════════════
#  TARİF EKLEME
# ═══════════════════════════════════════════════════════════════════════════════
class AddRecipeDialog(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Yeni Tarif Ekle")
        self.setFixedSize(440, 520)
        self.setStyleSheet(f"QDialog{{background:{C.BG_BASE};}}QLabel{{color:{C.TEXT_HI};}}")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.addWidget(mk_label("➕  Yeni Tarif Ekle", size=18, bold=True, color=C.ACCENT))
        lay.addWidget(hsep())
        lay.addSpacing(8)

        self.name = mk_input("Yemek adı (ör. Mercimek Çorbası)"); lay.addWidget(self.name)

        self.cat = QComboBox()
        self.cat.addItems(["Et & Balık","Kahvaltılık","Tahıl","Meyve","Sebze","Süt Ürünleri","Baklagil","Kuruyemiş","Yağ","İçecek","Diğer"])
        self.cat.setStyleSheet(S_INPUT); lay.addWidget(self.cat)

        self.cal   = mk_spinbox(0, 9000, " kcal");   lay.addWidget(mk_label("Kalori (100g)", size=11, color=C.TEXT_MID)); lay.addWidget(self.cal)
        self.prot  = mk_spinbox(0, 200, " g", 1);     lay.addWidget(mk_label("Protein (100g)", size=11, color=C.TEXT_MID)); lay.addWidget(self.prot)
        self.carb  = mk_spinbox(0, 200, " g", 1);     lay.addWidget(mk_label("Karbonhidrat (100g)", size=11, color=C.TEXT_MID)); lay.addWidget(self.carb)
        self.fat   = mk_spinbox(0, 200, " g", 1);     lay.addWidget(mk_label("Yağ (100g)", size=11, color=C.TEXT_MID)); lay.addWidget(self.fat)
        self.fiber = mk_spinbox(0, 100, " g", 1);     lay.addWidget(mk_label("Lif (100g)", size=11, color=C.TEXT_MID)); lay.addWidget(self.fiber)

        lay.addWidget(btn_primary("Tarifi Kaydet", self._save))

    def _save(self):
        name = self.name.text().strip()
        if not name: QMessageBox.warning(self, "Uyarı", "İsim boş olamaz!"); return
        if self.db.add_recipe(name, self.cat.currentText(), self.cal.value(), self.prot.value(), self.carb.value(), self.fat.value(), self.fiber.value()):
            QMessageBox.information(self, "Başarılı", f"'{name}' eklendi!")
            self.accept()
        else:
            QMessageBox.warning(self, "Hata", "Bu isimde tarif zaten var!")


# ═══════════════════════════════════════════════════════════════════════════════
#  BEDEN ÖLÇÜSÜ DİYALOĞU
# ═══════════════════════════════════════════════════════════════════════════════
class MeasureDialog(QDialog):
    def __init__(self, db, uid, parent=None):
        super().__init__(parent)
        self.db = db; self.uid = uid
        self.setWindowTitle("Beden Ölçüsü Ekle")
        self.setFixedSize(400, 420)
        self.setStyleSheet(f"QDialog{{background:{C.BG_BASE};}}QLabel{{color:{C.TEXT_HI};}}")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.addWidget(mk_label("📐  Ölçü Ekle", size=18, bold=True, color=C.ACCENT2))
        lay.addWidget(hsep())

        self.date_e = QDateEdit(QDate.currentDate())
        self.date_e.setCalendarPopup(True); self.date_e.setStyleSheet(S_INPUT)
        lay.addWidget(mk_label("Tarih", size=11, color=C.TEXT_MID)); lay.addWidget(self.date_e)

        profile = db.get_profile(uid)
        self.weight = mk_spinbox(30, 300, " kg", 1); self.weight.setValue(profile[1])
        self.chest  = mk_spinbox(0, 200, " cm", 1)
        self.waist  = mk_spinbox(0, 200, " cm", 1)
        self.hip    = mk_spinbox(0, 200, " cm", 1)
        self.arm    = mk_spinbox(0, 100, " cm", 1)

        for lbl, w in [("Kilo (kg)", self.weight), ("Göğüs (cm)", self.chest),
                       ("Bel (cm)", self.waist), ("Kalça (cm)", self.hip), ("Kol (cm)", self.arm)]:
            lay.addWidget(mk_label(lbl, size=11, color=C.TEXT_MID)); lay.addWidget(w)

        lay.addWidget(btn_primary("Kaydet", self._save))

    def _save(self):
        d = self.date_e.date().toString("yyyy-MM-dd")
        self.db.add_measurement(self.uid, d, self.weight.value(), self.chest.value(),
                                self.waist.value(), self.hip.value(), self.arm.value())
        QMessageBox.information(self, "OK", "Ölçü kaydedildi!"); self.accept()


# ═══════════════════════════════════════════════════════════════════════════════
#  ANA PENCERE
# ═══════════════════════════════════════════════════════════════════════════════
class MainWin(QMainWindow):
    PAGE_HOME    = 0
    PAGE_MEAL    = 1
    PAGE_HISTORY = 2
    PAGE_BODY    = 3
    PAGE_PROFILE = 4
    PAGE_STATS   = 5
    PAGE_PDF     = 6

    def __init__(self, db, uid):
        super().__init__()
        self.db = db; self.uid = uid
        self._build_ui()
        self.refresh_home()

    def _build_ui(self):
        self.setWindowTitle("Beslenme Takip v2.0")
        self.setGeometry(60, 50, 1300, 800)
        self.setStyleSheet(S_WINDOW)

        central = QWidget(); self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # ── Sidebar ──────────────────────────────────────────────────────────
        sb = QWidget(); sb.setFixedWidth(240)
        sb.setStyleSheet(f"background:{C.SIDEBAR_BG};")
        sb_lay = QVBoxLayout(sb); sb_lay.setContentsMargins(0, 0, 0, 16); sb_lay.setSpacing(4)

        brand_w = QWidget(); brand_w.setFixedHeight(80)
        bl = QHBoxLayout(brand_w); bl.setContentsMargins(20, 0, 20, 0)
        bl.addWidget(QLabel("⚡", font=mk_font(28), styleSheet=f"color:{C.ACCENT};"))
        bl.addWidget(QLabel("Beslenme\nTakip v2.0", font=mk_font(11, bold=True)))
        sb_lay.addWidget(brand_w)
        sb_lay.addWidget(hsep())
        sb_lay.addSpacing(8)

        nav = [("🏠","Ana Sayfa"),("🍽️","Öğün Ekle"),("📋","Geçmiş"),
               ("📐","Beden Ölçüsü"),("👤","Profil"),("📊","İstatistikler"),("📄","PDF Raporu")]
        self._nav_btns = []
        for icon, lbl in nav:
            b = SidebarBtn(icon, lbl); sb_lay.addWidget(b); self._nav_btns.append(b)

        sb_lay.addSpacing(12)
        add_r = btn_accent2("  ➕  Tarif Ekle", lambda: AddRecipeDialog(self.db, self).exec_(), height=46)
        add_r.setStyleSheet(add_r.styleSheet() + "QPushButton{margin:0 16px;}")
        sb_lay.addWidget(add_r)

        meas_b = btn_secondary("  📐  Ölçü Ekle", lambda: (MeasureDialog(self.db, self.uid, self).exec_(), self._nav(self.PAGE_BODY)), height=42)
        meas_b.setStyleSheet(meas_b.styleSheet() + "QPushButton{margin:0 16px;}")
        sb_lay.addWidget(meas_b)

        sb_lay.addStretch()

        self._streak_lbl = mk_label("🔥 Streak: —", size=11, color=C.WARNING)
        self._streak_lbl.setAlignment(Qt.AlignCenter)
        self._streak_lbl.setStyleSheet(f"color:{C.WARNING};padding:8px;")
        sb_lay.addWidget(self._streak_lbl)

        self._user_lbl = mk_label("...", size=11, color=C.TEXT_MID)
        self._user_lbl.setAlignment(Qt.AlignCenter)
        self._user_lbl.setStyleSheet(f"color:{C.TEXT_MID};padding:8px;")
        sb_lay.addWidget(self._user_lbl)

        root.addWidget(sb)

        # ── Stack ─────────────────────────────────────────────────────────────
        self.stack = QStackedWidget()
        root.addWidget(self.stack)

        pages = [(QWidget, self._setup_home),
                 (QWidget, self._setup_meal),
                 (QWidget, self._setup_history),
                 (QWidget, self._setup_body),
                 (QWidget, self._setup_profile),
                 (QWidget, self._setup_stats),
                 (QWidget, self._setup_pdf)]

        for cls, setup_fn in pages:
            p = cls(); setup_fn(p); self.stack.addWidget(p)

        cbs = [self.refresh_home, self._open_meal, self._open_history,
               self._open_body, self._open_profile, self._open_stats, None]
        for i, (btn, cb) in enumerate(zip(self._nav_btns, cbs)):
            btn.clicked.connect(lambda _, idx=i, fn=cb: self._nav(idx, fn))

        self._nav(self.PAGE_HOME)

    def _nav(self, idx, cb=None):
        self.stack.setCurrentIndex(idx)
        for i, b in enumerate(self._nav_btns): b.set_active(i == idx)
        if cb: cb()

    def _page_header(self, lay, title, subtitle=""):
        lay.setContentsMargins(36, 32, 36, 24)
        lay.addWidget(mk_label(title, size=24, bold=True))
        if subtitle: lay.addWidget(mk_label(subtitle, size=12, color=C.TEXT_MID))
        lay.addWidget(hsep()); lay.addSpacing(16)

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 0: ANA SAYFA
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_home(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "Ana Sayfa", "Bugünkü beslenme, aktivite & sağlık özeti")

        # ── 4 stat kartı ──
        row1 = QHBoxLayout(); row1.setSpacing(14)
        self._card_cal  = StatCard("Kalori (Net)",  "🔥", C.WARNING)
        self._card_prot = StatCard("Protein",        "💪", C.ACCENT)
        self._card_burn = StatCard("Yakılan",        "🏃", C.SUCCESS)
        self._card_net  = StatCard("Net Kalori",     "⚡", C.ACCENT2)
        for c in [self._card_cal, self._card_prot, self._card_burn, self._card_net]: row1.addWidget(c)
        lay.addLayout(row1)
        lay.addSpacing(14)

        # ── Alt satır ──
        row2 = QHBoxLayout(); row2.setSpacing(14)

        # Su kartı animasyonlu
        water_card = mk_card(); wc_lay = QVBoxLayout(water_card)
        wc_lay.addWidget(mk_label("💧  Su Takibi", size=13, bold=True, color=C.INFO))
        wc_inner = QHBoxLayout()
        self._water_wave = WaterWave()
        wc_inner.addWidget(self._water_wave)
        wc_right = QVBoxLayout()
        self._water_lbl = mk_label("0 / 0 ml", size=15, bold=True, color=C.INFO)
        wc_right.addWidget(self._water_lbl)
        w_btns = [("+ 150ml", 150), ("+ 250ml", 250), ("+ 500ml", 500)]
        for txt, amt in w_btns:
            b = btn_secondary(txt, lambda _, a=amt: self._add_water(a), height=34); wc_right.addWidget(b)
        wc_inner.addLayout(wc_right)
        wc_lay.addLayout(wc_inner)
        row2.addWidget(water_card, 2)

        # Makro pasta
        chart_card = mk_card(); chart_lay = QVBoxLayout(chart_card)
        chart_lay.addWidget(mk_label("Makro Dağılımı", size=13, bold=True, color=C.TEXT_MID))
        self._macro_canvas = MplCanvas(width=4.5, height=3, dpi=90)
        chart_lay.addWidget(self._macro_canvas)
        row2.addWidget(chart_card, 3)

        # Hızlı işlemler
        action_card = mk_card(); ac_lay = QVBoxLayout(action_card)
        ac_lay.addWidget(mk_label("⚡  Hızlı İşlemler", size=13, bold=True, color=C.TEXT_MID))
        ac_lay.addWidget(hsep())
        ac_actions = [
            ("🍽️  Öğün Ekle",        lambda: self._nav(self.PAGE_MEAL, self._open_meal)),
            ("👟  Adım Güncelle",    self._update_steps),
            ("😊  Ruh Hali & Uyku", self._update_mood_sleep),
            ("📊  İstatistikler",    lambda: self._nav(self.PAGE_STATS, self._open_stats)),
        ]
        for txt, fn in ac_actions:
            ac_lay.addWidget(btn_secondary(txt, fn, height=40))
        ac_lay.addStretch()

        # BMI mini kutu
        self._bmi_lbl = mk_label("BMI: —", size=12, bold=True, color=C.TEXT_MID)
        self._bmi_lbl.setAlignment(Qt.AlignCenter)
        self._bmi_lbl.setStyleSheet(f"color:{C.TEXT_MID};background:{C.BG_RAISED};border-radius:8px;padding:8px;")
        ac_lay.addWidget(self._bmi_lbl)
        row2.addWidget(action_card, 2)

        lay.addLayout(row2)

        # Öneri bandı
        self._tip_lbl = mk_label("", size=12, color=C.TEXT_MID, wrap=True)
        self._tip_lbl.setStyleSheet(f"color:{C.ACCENT};background:rgba(0,229,196,0.07);border-radius:8px;padding:10px 16px;")
        lay.addWidget(self._tip_lbl)
        lay.addStretch()

    def refresh_home(self):
        profile = self.db.get_profile(self.uid)
        if not profile: return
        username, weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal = profile

        self._user_lbl.setText(f"👤 {username}\n{goal} • {activity}")
        streak = self.db.get_streak(self.uid)
        self._streak_lbl.setText(f"🔥 {streak} günlük seri")

        meals      = self.db.get_meals_today(self.uid)
        water, steps, burned, mood, sleep_h = self.db.get_daily(self.uid)

        eaten_cal  = int(sum(m[4] for m in meals))
        eaten_prot = int(sum(m[5] for m in meals))
        net_cal    = PhysioCalc.net_calories(eaten_cal, burned)
        water_goal_dyn = PhysioCalc.water_goal_ml(weight, steps)

        self._card_cal.update(eaten_cal, cal_goal, "kcal", is_limit=True)
        self._card_prot.update(eaten_prot, int(prot_goal), "g", is_limit=False)
        self._card_burn.update(burned, int(weight * 5), "kcal", is_limit=False,
                               extra=f"{steps:,} adım")
        self._card_net.update(net_cal, cal_goal, "kcal", is_limit=True)

        water_pct = int(water / max(water_goal_dyn, 1) * 100)
        self._water_wave.set_percent(water_pct)
        self._water_lbl.setText(f"{water} / {water_goal_dyn} ml")

        # BMI
        bmi = PhysioCalc.bmi(weight, height)
        cat, bmi_col = PhysioCalc.bmi_category(bmi)
        self._bmi_lbl.setText(f"BMI: {bmi}  —  {cat}")
        self._bmi_lbl.setStyleSheet(f"color:{bmi_col};background:{C.BG_RAISED};border-radius:8px;padding:8px;font-size:12px;font-weight:bold;")

        # Makro pasta
        total_p = sum(m[5] for m in meals)
        total_c = sum(m[6] for m in meals)
        total_f = sum(m[7] for m in meals)
        ax = self._macro_canvas.axes
        ax.clear(); ax.set_facecolor(C.BG_CARD)
        if total_p + total_c + total_f > 0:
            wedges, texts, autotexts = ax.pie(
                [total_p, total_c, total_f],
                labels=["Protein", "Karb", "Yağ"],
                colors=[C.ACCENT, C.ACCENT2, C.WARNING],
                autopct="%1.0f%%", startangle=90,
                textprops={"color": C.TEXT_HI, "fontsize": 11},
                pctdistance=0.78, wedgeprops={"linewidth": 2, "edgecolor": C.BG_CARD}
            )
        else:
            ax.text(0.5, 0.5, "Henüz öğün eklenmedi", ha="center", va="center",
                    color=C.TEXT_DIM, fontsize=12); ax.axis("off")
        self._macro_canvas.draw()

        # Öneri
        self._tip_lbl.setText(self._get_tip(eaten_cal, cal_goal, eaten_prot, prot_goal, water, water_goal_dyn, steps))

    def _get_tip(self, cal, cal_goal, prot, prot_goal, water, water_goal, steps):
        tips = []
        if cal < cal_goal * 0.5: tips.append(f"📌 Bugün yeterince yemediniiz — {cal_goal - cal} kcal daha alabilirsiniz.")
        if prot < prot_goal * 0.6: tips.append(f"💪 Protein hedefine uzaksınız — yüksek proteinli bir öğün ekleyin.")
        if water < water_goal * 0.5: tips.append(f"💧 Su içmeyi unutmayın! Günlük hedefinizin yarısına ulaşmadınız.")
        if steps < 5000: tips.append(f"🚶 Bugün az hareket ettiniz. Kısa bir yürüyüş enerji verir!")
        if steps >= 10000: tips.append(f"🏆 Tebrikler! Bugün {steps:,} adım attınız — mükemmel performans!")
        if not tips: tips.append("✅ Her şey yolunda görünüyor. Böyle devam!")
        return "  •  ".join(tips)

    def _add_water(self, ml):
        self.db.update_daily(self.uid, water_add=ml)
        self.refresh_home()

    def _update_steps(self):
        cur_steps = self.db.get_daily(self.uid)[1]
        steps, ok = QInputDialog.getInt(self, "Adım Güncelle", "Bugünkü adım sayısı:", cur_steps, 0, 150000, 500)
        if ok:
            self.db.update_daily(self.uid, steps_set=steps)
            self.refresh_home()

    def _update_mood_sleep(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Ruh Hali & Uyku")
        dlg.setFixedSize(360, 280)
        dlg.setStyleSheet(f"QDialog{{background:{C.BG_BASE};}}QLabel{{color:{C.TEXT_HI};}}")
        lay = QVBoxLayout(dlg)
        lay.addWidget(mk_label("Bugün nasıl hissediyorsunuz?", size=14, bold=True))
        _, _, _, mood, sleep_h = self.db.get_daily(self.uid)
        mood_w = MoodWidget(mood)
        lay.addWidget(mood_w)
        lay.addSpacing(12)
        lay.addWidget(mk_label("Dün gece kaç saat uyudunuz?", size=13))
        sleep_sp = mk_spinbox(0, 24, " saat", 1)
        sleep_sp.setValue(sleep_h)
        lay.addWidget(sleep_sp)
        lay.addSpacing(8)
        def save():
            self.db.update_daily(self.uid, mood=mood_w.value(), sleep_h=sleep_sp.value())
            dlg.accept(); self.refresh_home()
        lay.addWidget(btn_primary("Kaydet", save))
        dlg.exec_()

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 1: ÖĞÜN EKLE
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_meal(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "Öğün Ekle", "Kategoriye göre filtrele, listeden seç, gram gir")

        top_row = QHBoxLayout()
        self._cat_cb = QComboBox(); self._cat_cb.setStyleSheet(S_INPUT)
        self._cat_cb.currentTextChanged.connect(self._filter_recipes)
        top_row.addWidget(mk_label("Kategori:", size=12)); top_row.addWidget(self._cat_cb)
        self._search_inp = mk_input("🔍  Ara...")
        self._search_inp.textChanged.connect(self._filter_recipes)
        top_row.addWidget(self._search_inp)
        lay.addLayout(top_row)
        lay.addSpacing(10)

        main_row = QHBoxLayout(); main_row.setSpacing(16)

        # Sol: tarif listesi
        left = QWidget(); left_l = QVBoxLayout(left)
        self._recipe_list = QListWidget(); self._recipe_list.setStyleSheet(S_LIST)
        self._recipe_list.currentItemChanged.connect(self._recipe_selected)
        left_l.addWidget(self._recipe_list)

        # Tarif bilgi kutusu
        self._recipe_info = mk_label("", size=11, color=C.TEXT_MID, wrap=True)
        self._recipe_info.setStyleSheet(f"color:{C.TEXT_MID};background:{C.BG_RAISED};border-radius:8px;padding:10px;")
        left_l.addWidget(self._recipe_info)

        left_l.addWidget(btn_danger("🗑️  Seçili Tarifi Sil", self._delete_recipe, height=38))
        main_row.addWidget(left, 3)

        # Sağ: form
        right = mk_card(); right_l = QVBoxLayout(right)
        right_l.addWidget(mk_label("Öğün Detayı", size=14, bold=True))
        right_l.addWidget(hsep())

        self._meal_type = QComboBox()
        self._meal_type.addItems(["Kahvaltı","Öğle Yemeği","Akşam Yemeği","Ara Öğün","Gece Atıştırması"])
        self._meal_type.setStyleSheet(S_INPUT)
        form_row("Öğün Türü", self._meal_type, right_l)

        self._gram_inp = mk_input("Gram (örn: 150)")
        self._gram_inp.textChanged.connect(self._calc_preview)
        form_row("Miktar (gram)", self._gram_inp, right_l)

        self._preview_lbl = mk_label("", size=12, color=C.ACCENT, wrap=True)
        self._preview_lbl.setStyleSheet(f"color:{C.ACCENT};background:rgba(0,229,196,0.07);border-radius:8px;padding:10px;min-height:60px;")
        right_l.addWidget(self._preview_lbl)

        right_l.addSpacing(8)
        right_l.addWidget(btn_primary("✔  Öğünü Kaydet", self._save_meal, height=48))
        right_l.addStretch()
        main_row.addWidget(right, 2)
        lay.addLayout(main_row)

    def _open_meal(self):
        cats = self.db.get_categories()
        self._cat_cb.clear(); self._cat_cb.addItems(cats)
        self._filter_recipes()

    def _filter_recipes(self):
        cat = self._cat_cb.currentText()
        query = self._search_inp.text().lower()
        recipes = self.db.get_recipes(cat)
        self._recipe_list.clear()
        for r in recipes:
            if query and query not in r[1].lower(): continue
            item = QListWidgetItem(f"{r[1]}  ·  {r[3]} kcal  ·  P:{r[4]}g  C:{r[5]}g")
            item.setData(Qt.UserRole, r)
            self._recipe_list.addItem(item)

    def _recipe_selected(self, item):
        if not item: self._recipe_info.setText(""); return
        r = item.data(Qt.UserRole)
        bmi_note = ""
        self._recipe_info.setText(
            f"📦 {r[1]}  ({r[2]})\n"
            f"100g başına → {r[3]} kcal  ·  P:{r[4]}g  C:{r[5]}g  F:{r[6]}g  Lif:{r[7]}g"
        )
        self._calc_preview()

    def _calc_preview(self):
        item = self._recipe_list.currentItem()
        if not item: return
        r = item.data(Qt.UserRole)
        try:
            gram = float(self._gram_inp.text().replace(",", "."))
            cal  = int(r[3] * gram / 100)
            prot = round(r[4] * gram / 100, 1)
            carb = round(r[5] * gram / 100, 1)
            fat  = round(r[6] * gram / 100, 1)
            self._preview_lbl.setText(f"{gram}g {r[1]} → {cal} kcal  |  P:{prot}g  C:{carb}g  F:{fat}g")
        except ValueError:
            self._preview_lbl.setText("Gram değeri giriniz…")

    def _delete_recipe(self):
        item = self._recipe_list.currentItem()
        if not item: QMessageBox.warning(self, "Uyarı", "Tarif seçin!"); return
        r = item.data(Qt.UserRole)
        if QMessageBox.question(self, "Sil", f"'{r[1]}' silinsin mi?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.db.delete_recipe(r[0]); self._filter_recipes()

    def _save_meal(self):
        item = self._recipe_list.currentItem()
        if not item: return
        r = item.data(Qt.UserRole)
        try:
            gram = float(self._gram_inp.text().replace(",", "."))
            self.db.add_meal(self.uid, self._meal_type.currentText(), r[1], gram,
                             int(r[3]*gram/100), round(r[4]*gram/100,1), round(r[5]*gram/100,1),
                             round(r[6]*gram/100,1), round(r[7]*gram/100,1))
            self.refresh_home()
            self._nav(self.PAGE_HOME)
            self._gram_inp.clear(); self._preview_lbl.clear()
        except ValueError:
            QMessageBox.warning(self, "Hata", "Gram sayı olmalıdır!")

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 2: GEÇMİŞ
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_history(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "Öğün Geçmişi", "Tarihe göre filtrele ve yönet")

        ctrl = QHBoxLayout()
        self._hist_date = QDateEdit(QDate.currentDate())
        self._hist_date.setCalendarPopup(True); self._hist_date.setStyleSheet(S_INPUT)
        self._hist_date.dateChanged.connect(self._load_history)
        ctrl.addWidget(mk_label("Tarih:", size=12)); ctrl.addWidget(self._hist_date); ctrl.addStretch()
        self._hist_summary = mk_label("", size=12, color=C.ACCENT)
        ctrl.addWidget(self._hist_summary)
        lay.addLayout(ctrl)

        self._hist_table = QTableWidget()
        self._hist_table.setColumnCount(9)
        self._hist_table.setHorizontalHeaderLabels(["ID","Öğün","Yemek","Gram","Kcal","Protein","Karb","Yağ","Sil"])
        self._hist_table.setColumnHidden(0, True)
        self._hist_table.setStyleSheet(S_TABLE)
        self._hist_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self._hist_table)

    def _open_history(self):
        self._hist_date.setDate(QDate.currentDate())
        self._load_history()

    def _load_history(self):
        d = self._hist_date.date().toString("yyyy-MM-dd")
        meals = self.db.get_meals(self.uid, d)
        self._hist_table.setRowCount(len(meals))
        total_cal = total_prot = 0
        for row, m in enumerate(meals):
            for col in range(8):
                item = QTableWidgetItem(str(m[col]))
                item.setTextAlignment(Qt.AlignCenter)
                self._hist_table.setItem(row, col, item)
            total_cal += m[4]; total_prot += m[5]
            del_btn = btn_danger("🗑️", lambda _, mid=m[0]: self._del_meal(mid), height=32)
            self._hist_table.setCellWidget(row, 8, del_btn)
        self._hist_summary.setText(f"Toplam: {total_cal} kcal  |  {total_prot:.0f}g protein  |  {len(meals)} öğün")

    def _del_meal(self, mid):
        if QMessageBox.question(self, "Sil", "Bu öğün silinsin mi?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            self.db.delete_meal(mid); self._load_history(); self.refresh_home()

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 3: BEDEN ÖLÇÜSÜ
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_body(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "Beden Ölçüleri", "Kilo ve beden takibi, trend grafikleri")

        row = QHBoxLayout(); row.setSpacing(16)

        # Tablo
        self._body_table = QTableWidget()
        self._body_table.setColumnCount(6)
        self._body_table.setHorizontalHeaderLabels(["Tarih","Kilo","Göğüs","Bel","Kalça","Kol"])
        self._body_table.setStyleSheet(S_TABLE)
        self._body_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        row.addWidget(self._body_table, 2)

        # Grafik
        chart_card = mk_card(); chart_l = QVBoxLayout(chart_card)
        chart_l.addWidget(mk_label("📈 Kilo Trendi", size=13, bold=True))
        self._body_canvas = MplCanvas(width=5, height=3.5, dpi=90)
        chart_l.addWidget(self._body_canvas)

        # BMI hesaplayıcı kutu
        chart_l.addWidget(hsep())
        bmi_hdr = mk_label("BMI Hesaplayıcı", size=12, bold=True, color=C.ACCENT2)
        chart_l.addWidget(bmi_hdr)
        bmi_row = QHBoxLayout()
        self._bmi_w_inp = mk_spinbox(30, 300, " kg", 1); self._bmi_w_inp.setValue(75)
        self._bmi_h_inp = mk_spinbox(100, 250, " cm", 1); self._bmi_h_inp.setValue(175)
        bmi_row.addWidget(mk_label("Kilo:", size=11)); bmi_row.addWidget(self._bmi_w_inp)
        bmi_row.addWidget(mk_label("Boy:", size=11)); bmi_row.addWidget(self._bmi_h_inp)
        chart_l.addLayout(bmi_row)
        self._bmi_result = mk_label("", size=13, bold=True, color=C.SUCCESS)
        chart_l.addWidget(self._bmi_result)
        b = btn_secondary("Hesapla", self._calc_bmi, height=36); chart_l.addWidget(b)
        row.addWidget(chart_card, 3)
        lay.addLayout(row)

    def _open_body(self):
        rows = self.db.get_measurements(self.uid)
        self._body_table.setRowCount(len(rows))
        dates, weights = [], []
        for i, r in enumerate(rows):
            for j, v in enumerate(r):
                item = QTableWidgetItem(str(v) if v else "—")
                item.setTextAlignment(Qt.AlignCenter)
                self._body_table.setItem(i, j, item)
            dates.append(r[0]); weights.append(r[1])

        ax = self._body_canvas.axes
        ax.clear(); ax.set_facecolor(C.BG_CARD)
        ax.tick_params(colors=C.TEXT_MID, labelsize=9)
        for spine in ax.spines.values(): spine.set_color(C.BORDER)
        if weights:
            dates_r = list(reversed(dates)); weights_r = list(reversed(weights))
            ax.plot(range(len(dates_r)), weights_r, color=C.ACCENT, linewidth=2.5, marker="o", markersize=5)
            ax.fill_between(range(len(dates_r)), weights_r, alpha=0.15, color=C.ACCENT)
            ticks = range(0, len(dates_r), max(1, len(dates_r)//5))
            ax.set_xticks(list(ticks))
            ax.set_xticklabels([dates_r[i][-5:] for i in ticks], rotation=30, fontsize=8, color=C.TEXT_MID)
            ax.set_ylabel("Kilo (kg)", color=C.TEXT_MID, fontsize=10)
            ax.grid(True, color=C.BORDER, alpha=0.4, linestyle="--")
        else:
            ax.text(0.5, 0.5, "Henüz ölçü eklenmedi", ha="center", va="center", color=C.TEXT_DIM, fontsize=12)
            ax.axis("off")
        self._body_canvas.draw()

    def _calc_bmi(self):
        bmi = PhysioCalc.bmi(self._bmi_w_inp.value(), self._bmi_h_inp.value())
        cat, col = PhysioCalc.bmi_category(bmi)
        lo, hi = PhysioCalc.ideal_weight_range(self._bmi_h_inp.value())
        self._bmi_result.setText(f"BMI: {bmi} — {cat}\nİdeal kilo aralığı: {lo}–{hi} kg")
        self._bmi_result.setStyleSheet(f"color:{col};font-size:13px;font-weight:bold;")

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 4: PROFİL
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_profile(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "Profil & Hedef Güncelle", "Bilgilerinizi girin — kalori hedefi otomatik hesaplanır")

        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet(S_SCROLL)
        inner = QWidget(); inner_l = QVBoxLayout(inner); inner_l.setSpacing(12)
        scroll.setWidget(inner)

        card = mk_card(); card_l = QVBoxLayout(card); card_l.setSpacing(10)

        self._pf_weight = mk_spinbox(30, 300, " kg", 1)
        self._pf_height = mk_spinbox(100, 250, " cm", 1)
        self._pf_age    = mk_spinbox(10, 100, " yaş")
        self._pf_sex    = QComboBox(); self._pf_sex.addItems(["Erkek","Kadın"]); self._pf_sex.setStyleSheet(S_INPUT)
        self._pf_act    = QComboBox(); self._pf_act.addItems(["Hareketsiz","Az Aktif","Orta Aktif","Çok Aktif","Ekstra Aktif"]); self._pf_act.setStyleSheet(S_INPUT)
        self._pf_goal   = QComboBox(); self._pf_goal.addItems(["Normal","Bulk","Cut"]); self._pf_goal.setStyleSheet(S_INPUT)

        fields = [
            ("⚖️  Mevcut Kilo (kg)", self._pf_weight),
            ("📏  Boy (cm)",          self._pf_height),
            ("🎂  Yaş",               self._pf_age),
            ("⚥  Cinsiyet",          self._pf_sex),
            ("🏃  Aktivite Düzeyi",   self._pf_act),
            ("🎯  Hedef",             self._pf_goal),
        ]
        for lbl, w in fields:
            form_row(lbl, w, card_l)

        # TDEE önizleme
        self._tdee_preview = mk_label("", size=12, color=C.ACCENT, wrap=True)
        self._tdee_preview.setStyleSheet(f"color:{C.ACCENT};background:rgba(0,229,196,0.07);border-radius:8px;padding:12px;")
        card_l.addWidget(self._tdee_preview)

        for w in [self._pf_weight, self._pf_height, self._pf_age]:
            w.valueChanged.connect(self._update_tdee_preview)
        for w in [self._pf_sex, self._pf_act, self._pf_goal]:
            w.currentTextChanged.connect(self._update_tdee_preview)

        card_l.addWidget(btn_primary("Profili Güncelle & Kaydet", self._save_profile, height=48))
        inner_l.addWidget(card); inner_l.addStretch()
        lay.addWidget(scroll)

    def _open_profile(self):
        p = self.db.get_profile(self.uid)
        if not p: return
        _, weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal = p
        self._pf_weight.setValue(weight)
        self._pf_height.setValue(height)
        self._pf_age.setValue(age)
        self._pf_sex.setCurrentText(sex)
        self._pf_act.setCurrentText(activity)
        self._pf_goal.setCurrentText(goal)
        self._update_tdee_preview()

    def _update_tdee_preview(self):
        try:
            w = self._pf_weight.value(); h = self._pf_height.value(); a = self._pf_age.value()
            s = self._pf_sex.currentText(); act = self._pf_act.currentText(); g = self._pf_goal.currentText()
            bmr  = PhysioCalc.bmr(w, h, a, s)
            tdee = PhysioCalc.tdee(bmr, act)
            if g == "Cut":    target = int(tdee - 500)
            elif g == "Bulk": target = int(tdee + 300)
            else:             target = int(tdee)
            macros = PhysioCalc.macro_split(target, g)
            bmi = PhysioCalc.bmi(w, h)
            cat, _ = PhysioCalc.bmi_category(bmi)
            self._tdee_preview.setText(
                f"BMR: {int(bmr)} kcal  ·  TDEE: {int(tdee)} kcal\n"
                f"Kalori hedefi: {target} kcal ({g})\n"
                f"Protein: {macros['protein_g']}g  ·  Karb: {macros['carb_g']}g  ·  Yağ: {macros['fat_g']}g\n"
                f"BMI: {bmi} ({cat})"
            )
        except Exception as e:
            self._tdee_preview.setText(str(e))

    def _save_profile(self):
        cal, prot = self.db.update_profile(self.uid,
            self._pf_weight.value(), self._pf_height.value(), self._pf_age.value(),
            self._pf_sex.currentText(), self._pf_act.currentText(), self._pf_goal.currentText())
        QMessageBox.information(self, "Güncellendi", f"Profil güncellendi!\nYeni kalori hedefi: {cal} kcal  |  Protein: {prot:.0f}g")
        self.refresh_home(); self._nav(self.PAGE_HOME)

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 5: İSTATİSTİKLER
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_stats(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "İstatistikler", "7 günlük trend analizi ve haftalık özet")

        tabs = QTabWidget(); tabs.setStyleSheet(S_TAB)

        # Tab 1: Kalori & adım trendi
        t1 = QWidget(); t1_l = QVBoxLayout(t1)
        self._trend_canvas = MplCanvas(width=9, height=4.5, dpi=90)
        t1_l.addWidget(self._trend_canvas)
        tabs.addTab(t1, "📈 Kalori & Adım")

        # Tab 2: Makro trendi
        t2 = QWidget(); t2_l = QVBoxLayout(t2)
        self._macro_trend_canvas = MplCanvas(width=9, height=4.5, dpi=90)
        t2_l.addWidget(self._macro_trend_canvas)
        tabs.addTab(t2, "🍽️ Makro Trendi")

        # Tab 3: Su & uyku
        t3 = QWidget(); t3_l = QVBoxLayout(t3)
        self._hydro_canvas = MplCanvas(width=9, height=4.5, dpi=90)
        t3_l.addWidget(self._hydro_canvas)
        tabs.addTab(t3, "💧 Su & Uyku")

        # Tab 4: Haftalık özet tablo
        t4 = QWidget(); t4_l = QVBoxLayout(t4)
        self._stats_table = QTableWidget()
        self._stats_table.setStyleSheet(S_TABLE)
        self._stats_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t4_l.addWidget(self._stats_table)
        tabs.addTab(t4, "📋 Haftalık Özet")

        lay.addWidget(tabs)

    def _open_stats(self):
        trend = self.db.get_weekly_trend(self.uid)
        labels = [d["date"][-5:] for d in trend]
        cals   = [d["cal"] for d in trend]
        steps  = [d["steps"] for d in trend]
        prots  = [d["prot"] for d in trend]
        carbs  = [d["carb"] for d in trend]
        fats   = [d["fat"] for d in trend]
        waters = [d["water"] for d in trend]
        burned = [d["burned"] for d in trend]

        profile = self.db.get_profile(self.uid)
        cal_goal = profile[7]

        # ── Kalori & Adım ──
        fig = self._trend_canvas.fig; fig.clear()
        ax1 = fig.add_subplot(211); ax2 = fig.add_subplot(212)
        for ax in [ax1, ax2]:
            ax.set_facecolor(C.BG_CARD); ax.tick_params(colors=C.TEXT_MID, labelsize=9)
            for sp in ax.spines.values(): sp.set_color(C.BORDER)
            ax.grid(True, color=C.BORDER, alpha=0.3, linestyle="--")

        x = range(len(labels))
        bars = ax1.bar(x, cals, color=[C.SUCCESS if c <= cal_goal else C.DANGER for c in cals], alpha=0.75, width=0.6)
        ax1.axhline(cal_goal, color=C.WARNING, linestyle="--", linewidth=1.5, label=f"Hedef: {cal_goal}")
        ax1.set_xticks(list(x)); ax1.set_xticklabels(labels, fontsize=9, color=C.TEXT_MID)
        ax1.set_ylabel("Kalori (kcal)", color=C.TEXT_MID, fontsize=10)
        ax1.legend(fontsize=9, facecolor=C.BG_RAISED, edgecolor=C.BORDER, labelcolor=C.TEXT_HI)

        ax2.plot(x, steps, color=C.ACCENT2, linewidth=2, marker="o", markersize=5)
        ax2.fill_between(x, steps, alpha=0.15, color=C.ACCENT2)
        ax2.axhline(10000, color=C.ACCENT, linestyle="--", linewidth=1.5, label="10.000 adım hedefi")
        ax2.set_xticks(list(x)); ax2.set_xticklabels(labels, fontsize=9, color=C.TEXT_MID)
        ax2.set_ylabel("Adım", color=C.TEXT_MID, fontsize=10)
        ax2.legend(fontsize=9, facecolor=C.BG_RAISED, edgecolor=C.BORDER, labelcolor=C.TEXT_HI)
        fig.tight_layout(pad=1.5)
        self._trend_canvas.draw()

        # ── Makro Trendi ──
        fig2 = self._macro_trend_canvas.fig; fig2.clear()
        ax = fig2.add_subplot(111)
        ax.set_facecolor(C.BG_CARD); ax.tick_params(colors=C.TEXT_MID, labelsize=9)
        for sp in ax.spines.values(): sp.set_color(C.BORDER)
        ax.grid(True, color=C.BORDER, alpha=0.3, linestyle="--")
        width = 0.25
        ax.bar([i - width for i in x], prots, width, label="Protein", color=C.ACCENT, alpha=0.8)
        ax.bar(list(x), carbs, width, label="Karbonhidrat", color=C.ACCENT2, alpha=0.8)
        ax.bar([i + width for i in x], fats, width, label="Yağ", color=C.WARNING, alpha=0.8)
        ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=9, color=C.TEXT_MID)
        ax.set_ylabel("Gram", color=C.TEXT_MID, fontsize=10)
        ax.legend(fontsize=9, facecolor=C.BG_RAISED, edgecolor=C.BORDER, labelcolor=C.TEXT_HI)
        fig2.tight_layout(pad=1.5)
        self._macro_trend_canvas.draw()

        # ── Su & Uyku ──
        fig3 = self._hydro_canvas.fig; fig3.clear()
        ax_w = fig3.add_subplot(211); ax_s = fig3.add_subplot(212)
        for ax in [ax_w, ax_s]:
            ax.set_facecolor(C.BG_CARD); ax.tick_params(colors=C.TEXT_MID, labelsize=9)
            for sp in ax.spines.values(): sp.set_color(C.BORDER)
            ax.grid(True, color=C.BORDER, alpha=0.3, linestyle="--")

        ax_w.bar(x, waters, color=C.INFO, alpha=0.7, width=0.6)
        ax_w.axhline(2500, color=C.WARNING, linestyle="--", linewidth=1.5, label="2500ml hedef")
        ax_w.set_xticks(list(x)); ax_w.set_xticklabels(labels, fontsize=9, color=C.TEXT_MID)
        ax_w.set_ylabel("Su (ml)", color=C.TEXT_MID, fontsize=10)
        ax_w.legend(fontsize=9, facecolor=C.BG_RAISED, edgecolor=C.BORDER, labelcolor=C.TEXT_HI)

        sleeps = []
        for d in trend:
            _, _, _, _, sleep_h = self.db.get_daily(self.uid, d["date"])
            sleeps.append(sleep_h)
        ax_s.plot(x, sleeps, color=C.ACCENT3, linewidth=2, marker="s", markersize=5)
        ax_s.axhline(8, color=C.SUCCESS, linestyle="--", linewidth=1.5, label="8 saat hedef")
        ax_s.set_xticks(list(x)); ax_s.set_xticklabels(labels, fontsize=9, color=C.TEXT_MID)
        ax_s.set_ylabel("Uyku (saat)", color=C.TEXT_MID, fontsize=10)
        ax_s.legend(fontsize=9, facecolor=C.BG_RAISED, edgecolor=C.BORDER, labelcolor=C.TEXT_HI)
        fig3.tight_layout(pad=1.5)
        self._hydro_canvas.draw()

        # ── Haftalık özet tablo ──
        cols = ["Tarih", "Kalori", "Protein(g)", "Karb(g)", "Yağ(g)", "Su(ml)", "Adım", "Yakılan", "Durum"]
        self._stats_table.setColumnCount(len(cols))
        self._stats_table.setHorizontalHeaderLabels(cols)
        self._stats_table.setRowCount(len(trend))
        for row, d in enumerate(trend):
            status = "✅ Hedefte" if 0 < d["cal"] <= cal_goal * 1.05 else ("❌ Aşıldı" if d["cal"] > cal_goal else "⚠️ Düşük")
            vals = [d["date"], d["cal"], f"{d['prot']:.0f}", f"{d['carb']:.0f}", f"{d['fat']:.0f}",
                    d["water"], f"{d['steps']:,}", d["burned"], status]
            for col, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignCenter)
                if col == 8:
                    item.setForeground(QColor(C.SUCCESS if "✅" in str(v) else (C.DANGER if "❌" in str(v) else C.WARNING)))
                self._stats_table.setItem(row, col, item)

    # ══════════════════════════════════════════════════════════════════════════
    #  SAYFA 6: PDF RAPORU
    # ══════════════════════════════════════════════════════════════════════════
    def _setup_pdf(self, p):
        lay = QVBoxLayout(p); self._page_header(lay, "PDF Raporu", "Günlük verileri A4 formatında dışa aktar")

        card = mk_card(); card.setMaximumWidth(520)
        c_lay = QVBoxLayout(card)
        c_lay.addWidget(mk_label("📄  Rapor İçeriği", size=14, bold=True))
        c_lay.addWidget(hsep())

        checks_info = [
            ("Günlük öğün listesi (ad, gram, makro)", True),
            ("Toplam kalori & makro özeti", True),
            ("Adım & yakılan kalori bilgisi", True),
            ("Su tüketimi", True),
            ("7 günlük trend özeti (pandas)", HAS_PANDAS),
        ]
        self._pdf_checks = []
        for lbl, enabled in checks_info:
            cb = QCheckBox(lbl); cb.setChecked(enabled); cb.setEnabled(enabled)
            cb.setStyleSheet(f"QCheckBox{{color:{C.TEXT_HI if enabled else C.TEXT_DIM};font-size:12px;}}")
            c_lay.addWidget(cb); self._pdf_checks.append(cb)

        c_lay.addSpacing(12)
        if not HAS_PANDAS:
            c_lay.addWidget(mk_label("⚠️ pandas yüklü değil — haftalık trend PDF'e eklenmez.", size=11, color=C.WARNING))

        c_lay.addWidget(btn_primary("📄  PDF Oluştur & İndir", self._export_pdf, height=50))
        lay.addWidget(card); lay.addStretch()

    def _export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "PDF Kaydet", "Beslenme_Raporu.pdf", "PDF Dosyaları (*.pdf)")
        if not path: return

        meals   = self.db.get_meals_today(self.uid)
        profile = self.db.get_profile(self.uid)
        water, steps, burned, mood, sleep_h = self.db.get_daily(self.uid)
        username, weight, height, age, sex, activity, goal, cal_goal, prot_goal, water_goal = profile

        total_cal  = int(sum(m[4] for m in meals))
        total_prot = round(sum(m[5] for m in meals), 1)
        total_carb = round(sum(m[6] for m in meals), 1)
        total_fat  = round(sum(m[7] for m in meals), 1)
        bmi = PhysioCalc.bmi(weight, height)
        bmi_cat, _ = PhysioCalc.bmi_category(bmi)

        writer = QPdfWriter(path)
        writer.setPageSize(QPageSize(QPageSize.A4))
        writer.setResolution(300)
        painter = QPainter(writer)

        def txt(x, y, s, size=10, bold=False):
            f = QFont("Segoe UI", size)
            if bold: f.setBold(True)
            painter.setFont(f)
            painter.setPen(QColor("#111111"))
            painter.drawText(x, y, s)

        y = 200
        txt(200, y, "GÜNLÜK BESLENME RAPORU", 18, bold=True); y += 160
        txt(200, y, f"Kullanıcı: {username}  ·  Tarih: {datetime.now().strftime('%d.%m.%Y')}", 11); y += 100
        txt(200, y, f"Boy: {height}cm  ·  Kilo: {weight}kg  ·  BMI: {bmi} ({bmi_cat})  ·  Hedef: {goal}", 10); y += 120
        painter.setPen(QColor("#cccccc"))
        painter.drawLine(200, y, 2300, y); y += 60

        txt(200, y, "ÖĞÜN LİSTESİ", 13, bold=True); y += 100
        hdrs = ["Öğün", "Yemek", "Gram", "Kcal", "Protein", "Karb", "Yağ"]
        xs   = [200, 500, 950, 1150, 1380, 1600, 1820]
        for i, h in enumerate(hdrs):
            txt(xs[i], y, h, 9, bold=True)
        y += 80
        painter.drawLine(200, y, 2300, y); y += 60

        for m in meals:
            vals = [m[1], m[2], str(m[3])+"g", str(m[4])+" kcal",
                    str(m[5])+"g", str(m[6])+"g", str(m[7])+"g"]
            for i, v in enumerate(vals):
                txt(xs[i], y, v, 9)
            y += 90
            if y > 3200:
                writer.newPage(); y = 200

        painter.drawLine(200, y, 2300, y); y += 80
        txt(200, y, f"TOPLAM → {total_cal} kcal  |  P:{total_prot}g  C:{total_carb}g  F:{total_fat}g", 10, bold=True); y += 120

        txt(200, y, "AKTİVİTE & HİDRASYON", 13, bold=True); y += 100
        txt(200, y, f"Adım: {steps:,}  ·  Yakılan: {burned} kcal  ·  Su: {water} ml  ·  Uyku: {sleep_h}h", 10); y += 100

        if HAS_PANDAS:
            trend = self.db.get_weekly_trend(self.uid)
            y += 80; txt(200, y, "7 GÜNLÜK TREND", 13, bold=True); y += 100
            for d in trend:
                net = d["cal"] - d["burned"]
                status = "OK" if 0 < d["cal"] <= cal_goal * 1.05 else ("ASIM" if d["cal"] > cal_goal else "DUSUK")
                txt(200, y, f"{d['date']}  →  {d['cal']} kcal  |  {d['steps']:,} adım  |  Net: {net}  [{status}]", 9)
                y += 80

        painter.end()
        QMessageBox.information(self, "Başarılı", f"PDF kaydedildi:\n{path}")


# ═══════════════════════════════════════════════════════════════════════════════
#  BAŞLATICI
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(C.BG_BASE))
    palette.setColor(QPalette.WindowText, QColor(C.TEXT_HI))
    palette.setColor(QPalette.Base, QColor(C.BG_RAISED))
    palette.setColor(QPalette.AlternateBase, QColor(C.BG_CARD))
    palette.setColor(QPalette.ToolTipBase, QColor(C.BG_CARD))
    palette.setColor(QPalette.ToolTipText, QColor(C.TEXT_HI))
    palette.setColor(QPalette.Text, QColor(C.TEXT_HI))
    palette.setColor(QPalette.Button, QColor(C.BG_RAISED))
    palette.setColor(QPalette.ButtonText, QColor(C.TEXT_HI))
    palette.setColor(QPalette.Highlight, QColor(C.ACCENT))
    palette.setColor(QPalette.HighlightedText, QColor(C.BG_DEEP))
    app.setPalette(palette)

    db = DB()
    login = LoginWin(db)
    if login.exec_() == QDialog.Accepted and login.uid:
        win = MainWin(db, login.uid)
        win.show()
        sys.exit(app.exec_())