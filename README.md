# Drawing Board

Aplicación de escritorio escrita en Python con PyQt6 para dibujar anotaciones sobre una imagen.

<img width="1853" height="1039" alt="Captura desde 2026-12-31 16-24-42" src="https://github.com/user-attachments/assets/36b6b3f4-e298-465d-b727-43cd28538416" />

> Si quieres, también tienes el programa en español, mira las ramas.

## Características

- Carga una imagen desde la línea de comandos.
- Herramientas de **lápiz**, **goma** y **desplazamiento**.
- Colores negro, rojo, azul, verde y blanco.
- Ajuste independiente del grosor del lápiz y la goma.
- Zoom entre el 50 % y el 400 %.
- Área de desplazamiento para imágenes grandes.
- Borrado completo de los trazos sin modificar la imagen original.
- Guardado del fondo y los trazos combinados como archivo PNG.

## Requisitos

- Python 3

- PyQt6

## Instalación

Desde la raíz del proyecto:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

Ejecuta la aplicación indicando la ruta de la imagen que quieres utilizar:

```bash
python board.py ruta/a/la/imagen.png
```

También puedes probarla con la imagen incluida:

```bash
python board.py images/image.png
```

## Controles

- **Lápiz:** dibuja sobre el lienzo con el color y grosor seleccionados.
- **Goma:** elimina únicamente los trazos realizados.
- **Mover:** desplaza la vista arrastrando la imagen.
- **Colores:** cambia el color del lápiz.
- **Grosor:** modifica el tamaño del lápiz o de la goma.
- **Zoom +/-:** aumenta o reduce la vista del lienzo.
- **100 %:** restablece el tamaño original.
- **Borrar todo:** elimina todos los trazos.
- **Guardar PNG:** exporta la imagen y sus anotaciones.

## Ejecución de ejemplo

```text
python board.py images/image.png
```

Al guardar, la aplicación combina la imagen original con los trazos y añade la extensión `.png` si no se indicó al elegir el destino.
