# windows/main_window.py
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QScrollArea, QFrame, QMessageBox
)
from PyQt6.QtGui import QPixmap, QIcon, QFont
from PyQt6.QtCore import Qt
from windows.partner_card import PartnerCard
from windows.partner_form import PartnerForm
from windows.sales_history import SalesHistoryWindow
from db import SessionLocal
from models import Partner, Sale, Product
from sqlalchemy import func
from pathlib import Path

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Список партнёров")
        self.setWindowIcon(QIcon("resources/logo.png"))
        self.setMinimumSize(900, 600)
        self.selected_partner_id = None

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Логотип
        logo_label = QLabel()
        BASE_DIR = Path(__file__).parent.parent  
        logo_path = BASE_DIR / "resources" / "logo.png"
        pixmap = QPixmap(str(logo_path))
        if not pixmap.isNull():
            scaled = pixmap.scaled(200, 60, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            logo_label.setPixmap(scaled)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(logo_label)

        # === ЗАГОЛОВОК (по центру) ===
        title = QLabel("Список партнёров")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)

        # === ОСНОВНОЙ КОНТЕНТ: кнопки СЛЕВА + список партнёров ===
        content_layout = QHBoxLayout()

        # --- Левый блок: кнопки «Добавить» и «Редактировать» ---
        button_layout = QVBoxLayout()
        button_layout.setSpacing(12)
        button_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_add = QPushButton("Добавить")
        self.btn_edit = QPushButton("Редактировать")

        for btn in [self.btn_add, self.btn_edit]:
            btn.setFixedHeight(40)
            btn.setFixedWidth(140)  # фиксированная ширина для компактности
            btn.setFont(QFont("Segoe UI", 11))

        self.btn_edit.setEnabled(False)

        # Стили кнопок
        button_style = """
            QPushButton {
                background-color: #F4E8D3;
                color: black;
                border-radius: 6px;
                padding: 8px 12px;
            }
            QPushButton:hover {
                background-color: #67BA80;
                color: white;
            }
            QPushButton:disabled {
                background-color: #E0E0E0;
                color: #888888;
            }
        """
        self.btn_add.setStyleSheet(button_style)
        self.btn_edit.setStyleSheet(button_style)

        button_layout.addWidget(self.btn_add)
        button_layout.addWidget(self.btn_edit)
        button_layout.addStretch()  # отталкивает кнопки вверх

        # --- Правая часть: список партнёров ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.content_widget = QWidget()
        self.list_layout = QVBoxLayout(self.content_widget)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.list_layout.setSpacing(12)
        scroll.setWidget(self.content_widget)

        # Собираем горизонтальный layout
        content_layout.addLayout(button_layout)
        content_layout.addSpacing(20)
        content_layout.addWidget(scroll, 1)  # растягивается

        main_layout.addLayout(content_layout)

        # === СИГНАЛЫ ===
        self.btn_add.clicked.connect(self.open_add_form)
        self.btn_edit.clicked.connect(self.open_edit_form)

        # === ЗАГРУЗКА ДАННЫХ ===
        self.load_partners()

    def load_partners(self):
        # Очистка списка
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        session = SessionLocal()
        try:
            partners = session.query(Partner).all()
            for p in partners:
                total = session.query(
                    func.sum(Sale.quantity * Product.min_price)
                ).join(Product, Sale.product_id == Product.id)\
                 .filter(Sale.partner_id == p.id).scalar() or 0

                total = int(total)

                if total < 10000:
                    discount = 0
                elif total < 50000:
                    discount = 5
                elif total < 300000:
                    discount = 10
                else:
                    discount = 15

                partner_data = {
                    'id': p.id,
                    'partner_type': p.partner_type,
                    'name': p.name,
                    'director_fio': p.director_fio,
                    'phone': p.phone or "—",
                    'rating': p.rating,
                    'discount': discount
                }

                card = PartnerCard(partner_data, self)
                card.setCursor(Qt.CursorShape.PointingHandCursor)
                card.mousePressEvent = lambda e, pid=p.id: self.select_partner(pid)
                card.mouseDoubleClickEvent = lambda e, pid=p.id, pname=p.name: self.open_sales_history(pid, pname)
                self.list_layout.addWidget(card)

        finally:
            session.close()

    def select_partner(self, partner_id):
        self.selected_partner_id = partner_id
        self.btn_edit.setEnabled(True)

    def open_sales_history(self, partner_id, partner_name):
        self.sales_window = SalesHistoryWindow(partner_id, partner_name, self)
        self.sales_window.show()

    def open_add_form(self):
        form = PartnerForm()
        if form.exec():
            self.load_partners()

    def open_edit_form(self):
        if self.selected_partner_id:
            form = PartnerForm(partner_id=self.selected_partner_id)
            if form.exec():
                self.load_partners()