import sys
import logging
from pathlib import Path
from PySide6.QtWidgets import QApplication, QSplashScreen, QMessageBox
from PySide6.QtGui import QIcon, QColor
from PySide6.QtCore import Qt, QTimer, QElapsedTimer
from tankobon.branding import brand_pixmap, splash_pixmap
from tankobon.version import APP_NAME, VERSION, STORAGE_NAME


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(STORAGE_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(STORAGE_NAME)
    app.setApplicationVersion(VERSION)
    app.setStyle('Fusion')
    app.setWindowIcon(QIcon(brand_pixmap()))
    splash = QSplashScreen(splash_pixmap())
    splash.showMessage('Starting library…', Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, QColor('#FFFFFF'))
    splash.show()
    timer = QElapsedTimer()
    timer.start()
    app.processEvents()
    try:
        from tankobon.storage import app_data_dir
        from tankobon.logging_setup import setup_logging
        setup_logging(app_data_dir())
        logging.getLogger('tankobon').info('Starting %s %s', APP_NAME, VERSION)
        from tankobon.window import MainWindow
        window = MainWindow()
    except Exception:
        logging.getLogger('tankobon').exception('Startup failed')
        splash.close()
        QMessageBox.critical(None, APP_NAME, f'{APP_NAME} could not start. Check the application data directory for tankobon.log, or run from a terminal for details.')
        return 1
    paths = [str(Path(p).resolve()) for p in sys.argv[1:] if Path(p).is_file() and Path(p).suffix.lower() == '.cbz']
    def reveal():
        window.show()
        splash.finish(window)
        if paths:
            QTimer.singleShot(0, lambda: window.import_paths(paths))
    QTimer.singleShot(max(0, 900 - timer.elapsed()), reveal)
    result = app.exec()
    logging.getLogger('tankobon').info('Application exited (%s)', result)
    return result


if __name__ == '__main__':
    sys.exit(main())
