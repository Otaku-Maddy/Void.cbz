import unittest
import os
import importlib.util

@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 unavailable')
class UiSmoke(unittest.TestCase):
    def test_form_enums_and_empty_state(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication, QFormLayout, QPushButton
        from tankobon.ui.polish import EmptyState
        app = QApplication.instance() or QApplication([])
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        calls = []
        state = EmptyState('Empty', 'Description', 'Action', lambda: calls.append(True))
        state.findChild(QPushButton).click()
        self.assertEqual(calls, [True])
        state.close()
