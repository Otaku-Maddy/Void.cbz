from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (QDialog, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QCheckBox, QSpinBox, QListWidget, QStackedWidget, QDialogButtonBox, QFileDialog, QMessageBox, QLineEdit, QScrollArea, QFrame, QButtonGroup)
from .. import storage, backup
from ..preferences import ACCENTS, theme_mode
from .manga_card import COVER_CACHE
from .icons import icon

class SettingsPage(QWidget):
    saved = Signal()
    cancelled = Signal()
    def __init__(self, parent):
        super().__init__(parent)
        self.main = parent
        self.s = parent.settings
        self.fields = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 20, 30, 20)
        outer.setSpacing(16)
        heading = QLabel('Settings'); heading.setObjectName('heading'); outer.addWidget(heading)
        subtitle = QLabel("Manage your Void.cbz preferences."); subtitle.setObjectName("muted"); outer.addWidget(subtitle)
        body = QHBoxLayout(); body.setSpacing(18); outer.addLayout(body, 1)
        nav = QFrame(); nav.setObjectName("settingsNav"); nav.setFixedWidth(190); body.addWidget(nav)
        self.nav_layout = QVBoxLayout(nav); self.nav_layout.setContentsMargins(8, 10, 8, 10); self.nav_layout.setSpacing(4)
        self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True)
        self.stack = QStackedWidget(); body.addWidget(self.stack, 1)
        self.nav_group.idClicked.connect(self.stack.setCurrentIndex)
        self.page(nav, 'General', 'Choose where Void.cbz opens.')
        self.combo('Startup page', 'general/startup', ['Home','All Manga','Continue Reading'], 'Home')
        self.check('Remember window size', 'general/remember_size', True)
        self.page(nav, 'Appearance', 'Customize the library interface.')
        self.combo('Theme', 'appearance/theme', ['Light','Dark','System'], theme_mode(self.s))
        self.combo('Accent color', 'appearance/accent', list(ACCENTS), 'Red')
        self.spin('Text size (px)', 'appearance/font_size', 11, 18, 13)
        self.check('Show NEW cover badges', 'appearance/badges', True)
        self.page(nav, 'Reader', 'These defaults apply when opening a reader.')
        self.combo('Reader theme', 'reader/theme', ['Follow application','Light','Dark'], 'Follow application')
        self.combo('Reading mode', 'reader/mode', ['single','double','vertical'], 'double')
        self.combo('Direction', 'reader/direction', ['rtl','ltr'], 'rtl')
        self.combo('Fit', 'reader/fit', ['page','width','actual'], 'page')
        self.check('Separate cover', 'reader/separate_cover', True)
        self.check('Detect landscape pages', 'reader/auto_landscape', True)
        self.check('Automatically hide toolbars', 'reader/auto_hide', False)
        self.spin('Hide delay (seconds)', 'reader/hide_seconds', 1, 30, 3)
        self.page(nav, 'Library', 'Preferences are also saved when changed in the library.')
        self.spin('Cover width (px)', 'library/cover_width', 130, 230, 165)
        self.check('Use list view', 'library/list_mode', False)
        self.combo('Sort by', 'library/sort_name', ['Title','Recently added','Page count','Reading progress'], 'Title')
        self.check('Reverse sort', 'library/reverse', False)
        self.page(nav, 'Keyboard shortcuts', 'Customize library shortcuts. Reader shortcuts are listed below.')
        for label,key,default in [('Add manga','import','Ctrl+O'),('Search','search','Ctrl+F'),('Home','home','Ctrl+H'),('All manga','library','Ctrl+L')]:
            w=QLineEdit(self.s.value('keys/'+key,default)); self.form.addRow(label,w); self.fields['keys/'+key]=(w,'text')
        self.form.addRow(QLabel('Reader: arrows / Space · F11 fullscreen · Tab controls\n1 / 2 / 3 modes · Ctrl+B bookmark · Ctrl+0 reset zoom'))
        self.page(nav, 'Storage & backup', 'Backups contain library metadata, progress, collections and bookmarks, not CBZ files or preferences.')
        path=QLabel(str(storage.DB_PATH)); path.setWordWrap(True); self.form.addRow('Database',path)
        for label, callback in [('Create database backup',self.save_backup),('Restore database backup',self.restore_backup),('Clear cover cache',self.clear_cache)]:
            b=QPushButton(label); b.setObjectName('toolButton'); b.clicked.connect(callback); self.form.addRow(b)
        self.page(nav, 'About', 'Void.cbz — desktop manga reader')
        from ..diagnostics import report
        from ..branding import brand_pixmap
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        logo = QLabel(); logo.setPixmap(brand_pixmap(64)); self.form.addRow(logo)
        details = QLabel(report())
        details.setWordWrap(True)
        details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.form.addRow(details)
        copy = QPushButton('Copy diagnostics'); copy.setObjectName('toolButton')
        copy.clicked.connect(lambda: QApplication.clipboard().setText(report()))
        self.form.addRow(copy)
        logs = QPushButton('Open application data folder'); logs.setObjectName('toolButton')
        def open_logs():
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(storage.app_data_dir()))):
                QMessageBox.warning(self, 'Open folder', 'Could not open the application data folder.')
        logs.clicked.connect(open_logs); self.form.addRow(logs)
        note = QLabel('Diagnostics exclude manga titles and file paths. Logs may contain local paths; review before sharing.')
        note.setWordWrap(True); self.form.addRow(note)
        self.nav_layout.addStretch()
        self.nav_group.button(0).setChecked(True)
        self.stack.setCurrentIndex(0)
        footer = QHBoxLayout(); footer.addStretch()
        cancel = QPushButton("Cancel"); cancel.setObjectName("toolButton"); cancel.clicked.connect(self.cancelled.emit); footer.addWidget(cancel)
        save = QPushButton("Save changes"); save.setObjectName("primaryButton"); save.clicked.connect(self.save); footer.addWidget(save); outer.addLayout(footer)
    def page(self, nav, name, description):
        index = self.stack.count()
        button = QPushButton(name); button.setObjectName('navButton'); button.setCheckable(True)
        button.setIcon(icon(['settings','sun','book','books','grid','folder','info'][index]))
        self.nav_group.addButton(button, index); self.nav_layout.addWidget(button)
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        w = QWidget(); layout = QVBoxLayout(w); layout.setContentsMargins(0, 0, 8, 0); layout.setSpacing(12)
        title = QLabel(name); title.setObjectName('sectionTitle'); layout.addWidget(title)
        desc = QLabel(description); desc.setObjectName('muted'); desc.setWordWrap(True); layout.addWidget(desc)
        card = QFrame(); card.setObjectName('settingsCard'); self.form = QFormLayout(card)
        self.form.setContentsMargins(18, 18, 18, 18); self.form.setVerticalSpacing(16); self.form.setHorizontalSpacing(20)
        self.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows); self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addWidget(card); layout.addStretch(); scroll.setWidget(w); self.stack.addWidget(scroll)

    def combo(self,label,key,choices,default):
        w=QComboBox(); w.addItems(choices); w.setCurrentText(self.s.value(key,default)); self.form.addRow(label,w); self.fields[key]=(w,'combo')
    def check(self,label,key,default):
        w=QCheckBox(); w.setChecked(self.s.value(key,default,type=bool)); self.form.addRow(label,w); self.fields[key]=(w,'check')
    def spin(self,label,key,lo,hi,default):
        w=QSpinBox(); w.setRange(lo,hi); w.setValue(self.s.value(key,default,type=int)); self.form.addRow(label,w); self.fields[key]=(w,'spin')
    def save(self):
        from PySide6.QtGui import QKeySequence
        keys=[]
        for key,(w,kind) in self.fields.items():
            if kind=='text':
                seq=QKeySequence.fromString(w.text().strip(),QKeySequence.PortableText)
                canonical=seq.toString(QKeySequence.PortableText)
                if not canonical or canonical in keys or any(not part.key() or part.key().value==0x01ffffff for part in (seq[i] for i in range(seq.count()))):
                    QMessageBox.warning(self,'Shortcuts','Enter valid, distinct shortcuts.'); return
                keys.append(canonical)
        for key,(w,kind) in self.fields.items():
            value={'combo':lambda:w.currentText(),'check':lambda:w.isChecked(),'spin':lambda:w.value(),'text':lambda:w.text().strip()}[kind]()
            self.s.setValue(key,value)
        self.s.sync(); self.saved.emit()
    def save_backup(self):
        path,_=QFileDialog.getSaveFileName(self,'Backup database',str(Path.home()/'Void.cbz-backup.sqlite3'),'SQLite (*.sqlite3)')
        if path:
            try:
                backup.copy_database(storage.DB_PATH,path); QMessageBox.information(self,'Backup','Backup saved.')
            except Exception as e: QMessageBox.warning(self,'Backup failed',str(e))
    def restore_backup(self):
        path,_=QFileDialog.getOpenFileName(self,'Restore database','','SQLite (*.sqlite3 *.db);;All files (*)')
        if not path: return
        if QMessageBox.question(self,'Restore database','Replace the current library metadata? A safety backup will be created first.') != QMessageBox.Yes: return
        try:
            safety=storage.DB_PATH.with_name('before-restore-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
            backup.copy_database(storage.DB_PATH,safety); backup.copy_database(path,storage.DB_PATH); storage.init_db(); COVER_CACHE.clear(); self.main.refresh_all(); QMessageBox.information(self,'Restored',f'Library restored. Safety backup: {safety}')
        except Exception as e: QMessageBox.warning(self,'Restore failed',str(e))
    def clear_cache(self):
        COVER_CACHE.clear(); QMessageBox.information(self,'Cache','In-memory cover cache cleared. Displayed covers remain until refreshed.')
