import pytest
import sys
from PyQt5.QtWidgets import QApplication

# Make sure we have a QApplication instance for all tests
@pytest.fixture(scope="session", autouse=True)
def qapp():
    """Create QApplication instance once for the entire test session."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app