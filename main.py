from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QColor
from ui.simulation_window import SimulationWindow
import sys

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimulationWindow()
    app.setStyle("Fusion")
    palette = app.palette()
    palette.setColor(palette.ColorRole.Window, QColor(250, 250, 250))
    palette.setColor(palette.ColorRole.WindowText, QColor(0, 0, 0))
    palette.setColor(palette.ColorRole.Base, QColor(255, 255, 255))
    palette.setColor(palette.ColorRole.Button, QColor(240, 240, 240))
    palette.setColor(palette.ColorRole.ButtonText, QColor(0, 0, 0))
    app.setPalette(palette)
    window.show()
    print('window opened')
    sys.exit(app.exec())
