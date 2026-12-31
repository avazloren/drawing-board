import os
import sys

from PyQt6.QtCore import QPoint, QPointF, QStandardPaths, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import (QApplication,QFileDialog,QHBoxLayout,QLabel,QMainWindow,QMessageBox,QPushButton,QScrollArea,QSlider,QVBoxLayout,QWidget,)

COLORS = {
    "Black": QColor(20, 20, 20),
    "Red": QColor(210, 35, 35),
    "Blue": QColor(25, 90, 210),
    "Green": QColor(25, 155, 65),
    "White": QColor(255,255,255)
}


class DrawingCanvas(QWidget):
    # Initializes the canvas layers, tools, and state.
    def __init__(self, parent=None):
        super().__init__(parent)
        # Keeps the original separate from the visible layers so they can be rebuilt.
        self.originalBackground = QImage()
        self.background = QImage()
        self.drawingLayer = QImage()

        # "pencil", "eraser", or "move"
        self.tool = "pencil"
        self.pencilColor = COLORS["Black"]
        self.pencilWidth = 4
        self.eraserWidth = 25

        # zoomFactor: visual multiplier over the image size
        self.zoomFactor = 1.0

        self.drawing = False
        self.lastImagePoint = QPointF()
        self.lastScreenPoint = QPoint()

        '''
        setAttribute tells Qt that the widget's content remains fixed and
        aligned at the top left when its size changes while using zoom.
        '''
        self.setAttribute(Qt.WidgetAttribute.WA_StaticContents)
        self.setMinimumSize(400, 300)

    # Adjusts the visible canvas size according to the image and zoom.
    def _updateWidgetSize(self):
        if self.background.isNull():
            return

        # max() ensures that the widget width and height are never less than 1 pixel.
        width = max(1, int(round(self.background.width() * self.zoomFactor)))
        height = max(1, int(round(self.background.height() * self.zoomFactor)))
        # Resize and update.
        self.resize(width, height)
        self.update()

    # Recreates the image layers and preserves strokes if requested.
    def _rebuildLayers(self, preserveStroke: bool = True):
        if self.originalBackground.isNull():
            return

        newWidth = self.originalBackground.width()
        newHeight = self.originalBackground.height()

        # Separates the background from the strokes so the eraser never deletes the base image.
        self.background = self.originalBackground.copy()

        # The transparent layer allows drawing on top without covering the background.
        newLayer = QImage(newWidth, newHeight, QImage.Format.Format_ARGB32)
        newLayer.fill(Qt.GlobalColor.transparent)

        if preserveStroke and not self.drawingLayer.isNull():
            # Rescales strokes to the original image size when rebuilding layers.
            scaledStroke = self.drawingLayer.scaled(
                newWidth,
                newHeight,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter = QPainter(newLayer)
            painter.drawImage(0, 0, scaledStroke)
            painter.end()

        self.drawingLayer = newLayer
        self._updateWidgetSize()

    # Loads the specified background image and prepares the layers.
    def loadImage(self, path: str) -> bool:
        image = QImage(path)
        if image.isNull():
            raise ValueError(f"The image is invalid. Please verify that {path} exists and has permissions")

        # Normalizes the format so the layers support transparency and composition.
        self.originalBackground = image.convertToFormat(QImage.Format.Format_ARGB32)
        self.zoomFactor = 1.0
        self._rebuildLayers(preserveStroke=False)
        return True

    # Combines the background and strokes, then saves the result as PNG.
    def saveAsPng(self, path: str) -> bool:
        if self.background.isNull():
            return False

        if not path.lower().endswith(".png"):
            path += ".png"

        # Composes the final image without including the view zoom level.
        result = QImage(self.background.size(), QImage.Format.Format_ARGB32)
        result.fill(Qt.GlobalColor.transparent)

        painter = QPainter(result)
        painter.drawImage(0, 0, self.background)
        if not self.drawingLayer.isNull():
            painter.drawImage(0, 0, self.drawingLayer)
        painter.end()

        if not result.save(path, "PNG"):
            QMessageBox.warning(self, "Error", f"Could not save the file:\n{path}")
            return False
        return True

    # Updates the zoom.
    def setZoom(self, factor: float):
        self.zoomFactor = max(0.5, min(4.0, factor))
        self._updateWidgetSize()

    # Removes all strokes without modifying the background image.
    def clearDrawing(self):
        if not self.drawingLayer.isNull():
            self.drawingLayer.fill(Qt.GlobalColor.transparent)
            self.update()

    # Converts a screen position to image coordinates.
    def _screenToImage(self, screenPosition: QPointF) -> QPointF:
        if self.zoomFactor <= 0:
            return screenPosition
        # Drawing is stored in image pixels, so the visual zoom is reversed.
        return QPointF(screenPosition.x() / self.zoomFactor, screenPosition.y() / self.zoomFactor)

    # Finds the scroll area that contains this canvas.
    def _parentScrollArea(self):
        widget = self.parentWidget()
        while widget is not None:
            if isinstance(widget, QScrollArea):
                return widget
            widget = widget.parentWidget()
        return None

    # Draws the background and stroke layer on the canvas.
    def paintEvent(self, event):
        painter = QPainter(self)
        if not self.background.isNull():
            # Limits the transformation to painting the images, not the entire widget.
            painter.save()
            painter.scale(self.zoomFactor, self.zoomFactor)
            painter.drawImage(0, 0, self.background)
            painter.drawImage(0, 0, self.drawingLayer)
            painter.restore()
        else:
            painter.fillRect(self.rect(), Qt.GlobalColor.white)

    # Starts a stroke or view movement when the left button is pressed.
    def mousePressEvent(self, event):
        # Only allows drawing or moving the view with the left button and an available drawing layer.
        if event.button() != Qt.MouseButton.LeftButton or self.drawingLayer.isNull():
            return

        if self.tool == "move":
            self.drawing = True
            self.lastScreenPoint = event.position().toPoint()
            return

        self.drawing = True
        # The first zero-length segment leaves a visible dot after a quick click.
        self.lastImagePoint = self._screenToImage(event.position())
        self._drawStroke(self.lastImagePoint, self.lastImagePoint)

    # Continues the stroke or moves the view while dragging.
    def mouseMoveEvent(self, event):
        if not ((event.buttons() & Qt.MouseButton.LeftButton) and self.drawing):
            return

        if self.tool == "move":
            scroll = self._parentScrollArea()
            currentScreenPoint = event.position().toPoint()
            delta = currentScreenPoint - self.lastScreenPoint
            self.lastScreenPoint = currentScreenPoint
            if scroll is not None:
                hBar = scroll.horizontalScrollBar()
                vBar = scroll.verticalScrollBar()
                # The bars move opposite to the drag so the content follows the pointer.
                hBar.setValue(hBar.value() - delta.x())
                vBar.setValue(vBar.value() - delta.y())
            return

        currentPoint = self._screenToImage(event.position())
        self._drawStroke(self.lastImagePoint, currentPoint)
        self.lastImagePoint = currentPoint

    # Finishes drawing or moving when the button is released.
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drawing:
            self.drawing = False

    # Draws a segment with the current tool, color, and width.
    def _drawStroke(self, start: QPointF, end: QPointF):
        painter = QPainter(self.drawingLayer)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.tool == "eraser":
            # Clear makes stroke pixels transparent without touching the background.
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            pen = QPen(
                Qt.GlobalColor.transparent,
                self.eraserWidth,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        else:
            # SourceOver blends the stroke into the transparent layer while preserving alpha.
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(
                self.pencilColor,
                self.pencilWidth,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )

        painter.setPen(pen)
        painter.drawLine(start, end)
        painter.end()
        self.update()


class MainWindow(QMainWindow):
    # Builds the window and loads the specified image.
    def __init__(self, imagePath: str):
        super().__init__(flags=Qt.WindowType.Window)
        # Sets the title and minimum size of the main window.
        self.setWindowTitle("Drawing Board")
        self.setMinimumSize(640, 480)

        # Creates the canvas and places it in a scroll area for large images.
        self.canvas = DrawingCanvas()

        self.scrollArea = QScrollArea()
        self.scrollArea.setWidget(self.canvas)
        self.scrollArea.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scrollArea.setWidgetResizable(False)

        # Prepares a horizontal bar that groups the controls.
        toolbarWidget = QWidget()
        toolbar = QHBoxLayout(toolbarWidget)
        toolbar.setContentsMargins(4, 4, 4, 4)
        toolbar.setSpacing(6)

        # Creates buttons for drawing, erasing, or moving the view.
        self.btnPencil = self._createToggleButton("Pencil", self.activatePencil, active=True)
        self.btnEraser = self._createToggleButton("Eraser", self.activateEraser)
        self.btnMove = self._createToggleButton("Move", self.activateMove)

        toolbar.addWidget(self.btnPencil)
        toolbar.addWidget(self.btnEraser)
        toolbar.addWidget(self.btnMove)
        toolbar.addSpacing(8)

        # Generates a selectable button for each pencil color.
        self.colorButtons = {}
        for colorName, qtColor in COLORS.items():
            btn = QPushButton(colorName)
            btn.setCheckable(True)
            btn.setMinimumHeight(42)
            btn.setStyleSheet(
                f"QPushButton {{ padding: 4px 8px; border: 2px solid #888; border-radius: 6px; }}"
                f"QPushButton:checked {{ border: 3px solid #000; font-weight: bold; "
                f"background-color: rgba({qtColor.red()}, {qtColor.green()}, {qtColor.blue()}, 45); }}"
            )
            # Keeps the current loop color so each button retains its own value when clicked.
            btn.clicked.connect(lambda checked, c=colorName: self.selectColor(c))
            self.colorButtons[colorName] = btn
            toolbar.addWidget(btn)
        self.colorButtons["Black"].setChecked(True)

        # Leaves a visual gap between the color selection and the following controls.
        toolbar.addSpacing(8)

        # Allows adjusting pencil or eraser width according to the active tool.
        self.lblWidth = QLabel("Width: 4")
        self.widthSlider = QSlider(Qt.Orientation.Horizontal)
        self.widthSlider.setRange(1, 30)
        self.widthSlider.setValue(4)
        self.widthSlider.setFixedWidth(200)
        self.widthSlider.valueChanged.connect(self.changeWidth)
        toolbar.addWidget(self.lblWidth)
        toolbar.addWidget(self.widthSlider)

        # Separates width controls from zoom controls.
        toolbar.addSpacing(8)

        # Adds controls to reduce, enlarge, or reset the canvas zoom.
        btnZoomOut = QPushButton("Zoom -")
        btnZoomOut.setMinimumHeight(42)
        btnZoomOut.clicked.connect(lambda: self.adjustZoom(-0.25))

        self.lblZoom = QLabel("Zoom: 100%")

        btnZoomIn = QPushButton("Zoom +")
        btnZoomIn.setMinimumHeight(42)
        btnZoomIn.clicked.connect(lambda: self.adjustZoom(0.25))

        btnZoomReset = QPushButton("100%")
        btnZoomReset.setMinimumHeight(42)
        btnZoomReset.clicked.connect(self.resetView)

        toolbar.addWidget(btnZoomOut)
        toolbar.addWidget(self.lblZoom)
        toolbar.addWidget(btnZoomIn)
        toolbar.addWidget(btnZoomReset)

        # Pushes file actions to the right edge of the toolbar.
        toolbar.addStretch()

        # Adds actions to clear strokes or save the edited image.
        btnClear = QPushButton("Clear All")
        btnClear.setMinimumHeight(42)
        btnClear.clicked.connect(self.canvas.clearDrawing)

        btnSave = QPushButton("Save PNG")
        btnSave.setMinimumHeight(42)
        btnSave.clicked.connect(self.saveDialog)

        toolbar.addWidget(btnClear)
        toolbar.addWidget(btnSave)

        # Allows horizontal scrolling of the toolbar when it does not fit in the window.
        toolbarScroll = QScrollArea()
        toolbarScroll.setWidget(toolbarWidget)
        toolbarScroll.setWidgetResizable(True)
        toolbarScroll.setFixedHeight(56)
        toolbarScroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        toolbarScroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        toolbarScroll.setFrameShape(QScrollArea.Shape.NoFrame)

        # Places the toolbar above the canvas and assigns the set to the window.
        container = QWidget()
        mainLayout = QVBoxLayout(container)
        mainLayout.setContentsMargins(4, 4, 4, 4)
        mainLayout.setSpacing(4)
        mainLayout.addWidget(toolbarScroll)
        mainLayout.addWidget(self.scrollArea)
        self.setCentralWidget(container)

        # Loads the image passed through the program arguments as the background.
        self.canvas.loadImage(imagePath)

    # Creates a selectable button connected to the specified action.
    def _createToggleButton(self, text: str, slot, active: bool = False) -> QPushButton:
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setChecked(active)
        btn.setMinimumHeight(42)
        btn.clicked.connect(slot)
        return btn

    # Activates the pencil and updates the buttons and width.
    def activatePencil(self):
        self.canvas.tool = "pencil"
        self.btnPencil.setChecked(True)
        self.btnEraser.setChecked(False)
        self.btnMove.setChecked(False)
        self.widthSlider.setValue(self.canvas.pencilWidth)

    # Activates the eraser and shows its configured width.
    def activateEraser(self):
        self.canvas.tool = "eraser"
        self.btnEraser.setChecked(True)
        self.btnPencil.setChecked(False)
        self.btnMove.setChecked(False)
        self.widthSlider.setValue(self.canvas.eraserWidth)

    # Activates the tool for moving the view.
    def activateMove(self):
        self.canvas.tool = "move"
        self.btnMove.setChecked(True)
        self.btnPencil.setChecked(False)
        self.btnEraser.setChecked(False)

    # Receives the pencil color and reactivates that tool.
    def selectColor(self, colorName: str):
        self.canvas.pencilColor = COLORS[colorName]  # QColor
        # Marks it as selected.
        for key, btn in self.colorButtons.items():
            btn.setChecked(key == colorName)
        self.activatePencil()

    # Updates the active tool width and its label.
    def changeWidth(self, value: int):
        self.lblWidth.setText(f"Width: {value}")
        if self.canvas.tool == "eraser":
            self.canvas.eraserWidth = value
        else:
            self.canvas.pencilWidth = value

    # Changes the zoom by the specified increment and updates its label.
    def adjustZoom(self, delta: float):
        newZoom = max(0.5, min(4.0, self.canvas.zoomFactor + delta))
        self.canvas.setZoom(newZoom)
        self.lblZoom.setText(f"Zoom: {int(round(self.canvas.zoomFactor * 100))}%")

    # Resets the view zoom to 100%.
    def resetView(self):
        self.canvas.setZoom(1.0)
        self.lblZoom.setText("Zoom: 100%")

    # Requests a destination path and saves the canvas as PNG.
    def saveDialog(self):
        if self.canvas.background.isNull():
            QMessageBox.information(
                self, "No Image", "No image is loaded to save."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Image as PNG",
            os.path.join(os.path.expanduser("~"), "edited_image.png"),
            "PNG Images (*.png)",
        )
        if path:
            self.canvas.saveAsPng(path)


if __name__ == "__main__":
    # Checks whether an image was passed as a parameter.
    if len(sys.argv) < 2:
        raise ValueError(
            "The image is invalid. Please specify an existing image path with permissions"
        )

    app = QApplication(sys.argv)
    window = MainWindow(sys.argv[1])  # Passes the image path to it.
    window.showMaximized()
    sys.exit(app.exec())