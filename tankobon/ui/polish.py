"""Shared, lightweight UI components."""
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QGraphicsOpacityEffect

class EmptyState(QFrame):
    def __init__(self, title, description, action=None, callback=None):
        super().__init__()
        self.setObjectName('emptyState')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName('sectionTitle')
        heading.setWordWrap(True)
        layout.addWidget(heading)
        detail = QLabel(description)
        detail.setObjectName('muted')
        detail.setWordWrap(True)
        layout.addWidget(detail)
        if action and callback:
            button = QPushButton(action)
            button.setObjectName('toolButton')
            button.clicked.connect(callback)
            layout.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)

class PageTransition:
    def __init__(self, stack):
        self.stack = stack
        self.effect = QGraphicsOpacityEffect(stack)
        self.effect.setOpacity(1.0)
        stack.setGraphicsEffect(self.effect)
        self.animation = QPropertyAnimation(self.effect, b'opacity', stack)
        self.animation.setDuration(140)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.finished.connect(self.finish)
        self.effect.setEnabled(False)
        stack.currentChanged.connect(self.start)

    def start(self, index):
        self.animation.stop()
        self.effect.setEnabled(True)
        self.animation.setStartValue(0.82)
        self.animation.setEndValue(1.0)
        self.animation.start()

    def finish(self):
        self.effect.setEnabled(False)
