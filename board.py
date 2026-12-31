import os
import sys

from PyQt6.QtCore import QPoint, QPointF, QStandardPaths, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen
from PyQt6.QtWidgets import (QApplication,QFileDialog,QHBoxLayout,QLabel,QMainWindow,QMessageBox,QPushButton,QScrollArea,QSlider,QVBoxLayout,QWidget,)

COLORES = {
    "Negro": QColor(20, 20, 20),
    "Rojo": QColor(210, 35, 35),
    "Azul": QColor(25, 90, 210),
    "Verde": QColor(25, 155, 65),
    "Blanco": QColor(255,255,255)
}


class LienzoMusical(QWidget):
    # Inicializa las capas, herramientas y estado del lienzo.
    def __init__(self, parent=None):
        super().__init__(parent)
        # Mantiene el original aparte de las capas visibles para poder reconstruirlas.
        self.fondoOriginal = QImage()
        self.fondo = QImage()
        self.capaDibujo = QImage()

        # "lapiz", "goma" o "mover"
        self.herramienta = "lapiz"
        self.colorLapiz = COLORES["Negro"]
        self.grosorLapiz = 4
        self.grosorGoma = 25

        # factorZoom: multiplicador visual sobre el tamaño de la imagen
        self.factorZoom = 1.0

        self.dibujando = False
        self.ultimoPuntoImagen = QPointF()
        self.ultimoPuntoPantalla = QPoint()

        '''
        setAttribute le indica a Qt que el contenido del widget permanece fijo y 
        alineado arriba a la izquierda cuando cambia su tamaño al usar zoom 
        '''
        self.setAttribute(Qt.WidgetAttribute.WA_StaticContents)
        self.setMinimumSize(400, 300)

    # Ajusta el tamaño visible del lienzo según la imagen y el zoom.
    def _actualizarTamanoWidget(self):
        if self.fondo.isNull():
            return

        #max() asegura que el ancho y el alto del widget nunca sean menores que 1 píxel
        ancho = max(1, int(round(self.fondo.width() * self.factorZoom)))
        alto = max(1, int(round(self.fondo.height() * self.factorZoom)))
        #redimensiona y actualiza
        self.resize(ancho, alto)
        self.update()

    # Recrea las capas de imagen y conserva los trazos si se solicita.
    def _reconstruirCapas(self, conservarTrazo: bool = True):
        if self.fondoOriginal.isNull():
            return

        nuevoAncho = self.fondoOriginal.width()
        nuevoAlto = self.fondoOriginal.height()

        # Separa el fondo de los trazos para que la goma nunca borre la imagen base.
        self.fondo = self.fondoOriginal.copy()

        # La capa transparente permite dibujar encima sin cubrir el fondo.
        nuevaCapa = QImage(nuevoAncho, nuevoAlto, QImage.Format.Format_ARGB32)
        nuevaCapa.fill(Qt.GlobalColor.transparent)

        if conservarTrazo and not self.capaDibujo.isNull():
            # Reescala los trazos al tamaño original de la imagen al reconstruir capas.
            trazoEscalado = self.capaDibujo.scaled(
                nuevoAncho,
                nuevoAlto,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter = QPainter(nuevaCapa)
            painter.drawImage(0, 0, trazoEscalado)
            painter.end()

        self.capaDibujo = nuevaCapa
        self._actualizarTamanoWidget()

    # Carga la imagen de fondo indicada y prepara las capas del lienzo
    def cargarImagen(self, ruta: str) -> bool:
        imagen = QImage(ruta)
        if imagen.isNull():
            raise ValueError(f"La imagen no es válida, por favor comprueba que la imagen {ruta} exista y tenga permisos")

        # Normaliza el formato para que las capas admitan transparencia y composición
        self.fondoOriginal = imagen.convertToFormat(QImage.Format.Format_ARGB32)
        self.factorZoom = 1.0
        self._reconstruirCapas(conservarTrazo=False)
        return True

    # Combina el fondo y los trazos, y guarda el resultado como PNG.
    def guardarComoPng(self, ruta: str) -> bool:
        if self.fondo.isNull():
            return False

        if not ruta.lower().endswith(".png"):
            ruta += ".png"

        # Compone el archivo final sin incluir el nivel de zoom de la vista.
        resultado = QImage(self.fondo.size(), QImage.Format.Format_ARGB32)
        resultado.fill(Qt.GlobalColor.transparent)

        painter = QPainter(resultado)
        painter.drawImage(0, 0, self.fondo)
        if not self.capaDibujo.isNull():
            painter.drawImage(0, 0, self.capaDibujo)
        painter.end()

        if not resultado.save(ruta, "PNG"):
            QMessageBox.warning(self, "Error", f"No se pudo guardar el archivo:\n{ruta}")
            return False
        return True

    # Actualiza el zoom
    def establecerZoom(self, factor: float):
        self.factorZoom = max(0.5, min(4.0, factor))
        self._actualizarTamanoWidget()

    # Elimina todos los trazos sin modificar la imagen de fondo.
    def limpiarDibujo(self):
        if not self.capaDibujo.isNull():
            self.capaDibujo.fill(Qt.GlobalColor.transparent)
            self.update()

    # Convierte una posición de pantalla a coordenadas de la imagen.
    def _pantallaAImagen(self, posPantalla: QPointF) -> QPointF:
        if self.factorZoom <= 0:
            return posPantalla
        # El dibujo se almacena en píxeles de imagen, así que se revierte el zoom visual.
        return QPointF(posPantalla.x() / self.factorZoom, posPantalla.y() / self.factorZoom)

    # Busca el área de desplazamiento que contiene este lienzo.
    def _scrollAreaPadre(self):
        widget = self.parentWidget()
        while widget is not None:
            if isinstance(widget, QScrollArea):
                return widget
            widget = widget.parentWidget()
        return None

    # Dibuja el fondo y la capa de trazos en el lienzo.
    def paintEvent(self, event):
        painter = QPainter(self)
        if not self.fondo.isNull():
            # Limita la transformación al pintado de las imágenes y no al widget entero.
            painter.save()
            painter.scale(self.factorZoom, self.factorZoom)
            painter.drawImage(0, 0, self.fondo)
            painter.drawImage(0, 0, self.capaDibujo)
            painter.restore()
        else:
            painter.fillRect(self.rect(), Qt.GlobalColor.white)

    # Inicia un trazo o el desplazamiento al pulsar el botón izquierdo.
    def mousePressEvent(self, event):
        #Solo se permite empezar a dibujar o mover la vista con el botón izquierdo y cuando hay una capa de dibujo disponible
        if event.button() != Qt.MouseButton.LeftButton or self.capaDibujo.isNull():
            return

        if self.herramienta == "mover":
            self.dibujando = True
            self.ultimoPuntoPantalla = event.position().toPoint()
            return

        self.dibujando = True
        # El primer segmento de longitud cero deja un punto visible con un clic rápido.
        self.ultimoPuntoImagen = self._pantallaAImagen(event.position())
        self._trazar(self.ultimoPuntoImagen, self.ultimoPuntoImagen)

    # Continúa el trazo o desplaza la vista mientras se arrastra.
    def mouseMoveEvent(self, event):
        if not ((event.buttons() & Qt.MouseButton.LeftButton) and self.dibujando):
            return

        if self.herramienta == "mover":
            scroll = self._scrollAreaPadre()
            actualPantalla = event.position().toPoint()
            delta = actualPantalla - self.ultimoPuntoPantalla
            self.ultimoPuntoPantalla = actualPantalla
            if scroll is not None:
                hBar = scroll.horizontalScrollBar()
                vBar = scroll.verticalScrollBar()
                # La barra avanza al revés del arrastre para que el contenido siga al puntero.
                hBar.setValue(hBar.value() - delta.x())
                vBar.setValue(vBar.value() - delta.y())
            return

        puntoActual = self._pantallaAImagen(event.position())
        self._trazar(self.ultimoPuntoImagen, puntoActual)
        self.ultimoPuntoImagen = puntoActual

    # Finaliza la acción de dibujo o desplazamiento al soltar el botón.
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.dibujando:
            self.dibujando = False

    # Dibuja un segmento con la herramienta, color y grosor actuales.
    def _trazar(self, inicio: QPointF, fin: QPointF):
        painter = QPainter(self.capaDibujo)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.herramienta == "goma":
            # Clear vuelve transparentes los píxeles de los trazos sin tocar el fondo.
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            pen = QPen(
                Qt.GlobalColor.transparent,
                self.grosorGoma,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        else:
            # SourceOver mezcla el trazo con la capa transparente conservando su alfa.
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(
                self.colorLapiz,
                self.grosorLapiz,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )

        painter.setPen(pen)
        painter.drawLine(inicio, fin)
        painter.end()
        self.update()


class VentanaPrincipal(QMainWindow):
    # Construye la ventana y carga la imagen indicada.
    def __init__(self, rutaImagen: str):
        super().__init__(flags=Qt.WindowType.Window)
        # Define el título y el tamaño mínimo de la ventana principal.
        self.setWindowTitle("Pizarra")
        self.setMinimumSize(640, 480)

        # Crea el lienzo y lo coloca en un área desplazable para imágenes grandes.
        self.lienzo = LienzoMusical()

        self.scrollArea = QScrollArea()
        self.scrollArea.setWidget(self.lienzo)
        self.scrollArea.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scrollArea.setWidgetResizable(False)

        # Prepara una barra horizontal donde se agrupan los controles.
        barraWidget = QWidget()
        barra = QHBoxLayout(barraWidget)
        barra.setContentsMargins(4, 4, 4, 4)
        barra.setSpacing(6)

        # Crea los botones para elegir entre dibujar, borrar o desplazar la vista.
        self.btnLapiz = self._crearBotonToggle("Lápiz", self.activarLapiz, activo=True)
        self.btnGoma = self._crearBotonToggle("Goma", self.activarGoma)
        self.btnMover = self._crearBotonToggle("Mover", self.activarMover)

        barra.addWidget(self.btnLapiz)
        barra.addWidget(self.btnGoma)
        barra.addWidget(self.btnMover)
        barra.addSpacing(8)

        # Genera un botón seleccionable por cada color disponible para el lápiz.
        self.botonesColor = {}
        for nombre, qcolor in COLORES.items():
            btn = QPushButton(nombre)
            btn.setCheckable(True)
            btn.setMinimumHeight(42)
            btn.setStyleSheet(
                f"QPushButton {{ padding: 4px 8px; border: 2px solid #888; border-radius: 6px; }}"
                f"QPushButton:checked {{ border: 3px solid #000; font-weight: bold; "
                f"background-color: rgba({qcolor.red()}, {qcolor.green()}, {qcolor.blue()}, 45); }}"
            )
            # Fija el color actual del bucle para que cada botón conserve el suyo al pulsarlo.
            btn.clicked.connect(lambda checked, c=nombre: self.seleccionarColor(c))
            self.botonesColor[nombre] = btn
            barra.addWidget(btn)
        self.botonesColor["Negro"].setChecked(True)

        # Deja un espacio visual entre la selección de color y los controles siguientes.
        barra.addSpacing(8)

        # Permite ajustar el grosor del lápiz o de la goma según la herramienta activa.
        self.lblGrosor = QLabel("Grosor: 4")
        self.sliderGrosor = QSlider(Qt.Orientation.Horizontal)
        self.sliderGrosor.setRange(1, 30)
        self.sliderGrosor.setValue(4)
        self.sliderGrosor.setFixedWidth(200)
        self.sliderGrosor.valueChanged.connect(self.cambiarGrosor)
        barra.addWidget(self.lblGrosor)
        barra.addWidget(self.sliderGrosor)

        # Separa los controles de grosor de los controles de zoom.
        barra.addSpacing(8)

        # Añade controles para reducir, ampliar o restablecer el zoom del lienzo.
        btnZoomMenos = QPushButton("Zoom -")
        btnZoomMenos.setMinimumHeight(42)
        btnZoomMenos.clicked.connect(lambda: self.ajustarZoom(-0.25))

        self.lblZoom = QLabel("Zoom: 100%")

        btnZoomMas = QPushButton("Zoom +")
        btnZoomMas.setMinimumHeight(42)
        btnZoomMas.clicked.connect(lambda: self.ajustarZoom(0.25))

        btnZoomReset = QPushButton("100%")
        btnZoomReset.setMinimumHeight(42)
        btnZoomReset.clicked.connect(self.resetearVista)

        barra.addWidget(btnZoomMenos)
        barra.addWidget(self.lblZoom)
        barra.addWidget(btnZoomMas)
        barra.addWidget(btnZoomReset)

        # Empuja las acciones de archivo hacia el extremo derecho de la barra.
        barra.addStretch()

        # Añade acciones para borrar los trazos o guardar la imagen editada.
        btnLimpiar = QPushButton("Borrar todo")
        btnLimpiar.setMinimumHeight(42)
        btnLimpiar.clicked.connect(self.lienzo.limpiarDibujo)

        btnGuardar = QPushButton("Guardar PNG")
        btnGuardar.setMinimumHeight(42)
        btnGuardar.clicked.connect(self.guardarDialogo)

        barra.addWidget(btnLimpiar)
        barra.addWidget(btnGuardar)

        # Permite desplazar horizontalmente la barra si no cabe en la ventana.
        scrollBarra = QScrollArea()
        scrollBarra.setWidget(barraWidget)
        scrollBarra.setWidgetResizable(True)
        scrollBarra.setFixedHeight(56)
        scrollBarra.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scrollBarra.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scrollBarra.setFrameShape(QScrollArea.Shape.NoFrame)

        # Coloca la barra arriba y el lienzo debajo, y asigna el conjunto a la ventana.
        contenedor = QWidget()
        layoutPrincipal = QVBoxLayout(contenedor)
        layoutPrincipal.setContentsMargins(4, 4, 4, 4)
        layoutPrincipal.setSpacing(4)
        layoutPrincipal.addWidget(scrollBarra)
        layoutPrincipal.addWidget(self.scrollArea)
        self.setCentralWidget(contenedor)

        # Carga como fondo la imagen recibida desde los argumentos del programa.
        self.lienzo.cargarImagen(rutaImagen)

    # Crea un botón seleccionable conectado a la acción indicada.
    def _crearBotonToggle(self, texto: str, slot, activo: bool = False) -> QPushButton:
        btn = QPushButton(texto)
        btn.setCheckable(True)
        btn.setChecked(activo)
        btn.setMinimumHeight(42)
        btn.clicked.connect(slot)
        return btn

    # Activa el lápiz y actualiza los botones y el grosor.
    def activarLapiz(self):
        self.lienzo.herramienta = "lapiz"
        self.btnLapiz.setChecked(True)
        self.btnGoma.setChecked(False)
        self.btnMover.setChecked(False)
        self.sliderGrosor.setValue(self.lienzo.grosorLapiz)

    # Activa la goma y muestra su grosor configurado.
    def activarGoma(self):
        self.lienzo.herramienta = "goma"
        self.btnGoma.setChecked(True)
        self.btnLapiz.setChecked(False)
        self.btnMover.setChecked(False)
        self.sliderGrosor.setValue(self.lienzo.grosorGoma)

    # Activa la herramienta para desplazar la vista.
    def activarMover(self):
        self.lienzo.herramienta = "mover"
        self.btnMover.setChecked(True)
        self.btnLapiz.setChecked(False)
        self.btnGoma.setChecked(False)

    # Recibe el color del lápiz y vuelve a activar esa herramienta.
    def seleccionarColor(self, nombre: str):
        self.lienzo.colorLapiz = COLORES[nombre] #QColor
        #lo establece como seleccionado
        for k, btn in self.botonesColor.items():
            btn.setChecked(k == nombre)
        self.activarLapiz()

    # Actualiza el grosor de la herramienta activa y su etiqueta.
    def cambiarGrosor(self, valor: int):
        self.lblGrosor.setText(f"Grosor: {valor}")
        if self.lienzo.herramienta == "goma":
            self.lienzo.grosorGoma = valor
        else:
            self.lienzo.grosorLapiz = valor

    # Modifica el zoom en el incremento indicado y actualiza su etiqueta.
    def ajustarZoom(self, delta: float):
        nuevoZoom = max(0.5, min(4.0, self.lienzo.factorZoom + delta))
        self.lienzo.establecerZoom(nuevoZoom)
        self.lblZoom.setText(f"Zoom: {int(round(self.lienzo.factorZoom * 100))}%")

    # Restablece el zoom del lienzo al 100 %.
    def resetearVista(self):
        self.lienzo.establecerZoom(1.0)
        self.lblZoom.setText("Zoom: 100%")

    # Solicita una ruta de destino y guarda el lienzo como PNG.
    def guardarDialogo(self):
        if self.lienzo.fondo.isNull():
            QMessageBox.information(
                self, "Sin imagen", "No hay ninguna imagen cargada para guardar."
            )
            return

        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar imagen como PNG",
            os.path.join(os.path.expanduser("~"), "imagen_editado.png"), #lo pone en su directorio de trabajo
            "Imágenes PNG (*.png)",
        )
        if ruta:
            self.lienzo.guardarComoPng(ruta)


if __name__ == "__main__":
    #Comprueba que se le pasa la imagen por parámetro
    if len(sys.argv) < 2:
        raise ValueError(
            "La imagen no es válida, por favor indica una ruta de imagen existente y con permisos"
        )

    app = QApplication(sys.argv)
    ventana = VentanaPrincipal(sys.argv[1]) #le pasa la imagen
    ventana.showMaximized()
    sys.exit(app.exec())