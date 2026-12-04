"""Shared persistent application preferences."""
from PySide6.QtCore import QSettings
from PySide6.QtGui import QGuiApplication, QPalette

ACCENTS = {'Red':'#E9433D','Blue':'#347BD0','Green':'#27805E','Purple':'#8259CB','Orange':'#B96620'}

def settings():
    return QSettings('Tankobon', 'Tankobon')

def theme_mode(s):
    return s.value('appearance/theme', 'Dark' if s.value('dark_mode', False, type=bool) else 'Light')

def is_dark(s):
    mode = theme_mode(s)
    return mode == 'Dark' or (mode == 'System' and QGuiApplication.palette().color(QPalette.Window).lightness() < 128)
