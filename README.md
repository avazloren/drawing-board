# Drawing Board

Desktop application written in Python with PyQt6 for drawing annotations over an image.

<img width="1853" height="1039" alt="Captura desde 2026-12-31 16-24-42" src="https://github.com/user-attachments/assets/0c5ff1fa-0166-4175-9eeb-3c0a4585f9f2" />

> Also, if you prefer, the program is available in Spanish, check the branches.

## Features

- Loads an image from the command line.
- **Pencil**, **eraser**, and **move** tools.
- Black, red, blue, green, and white colors.
- Independent pencil and eraser width adjustment.
- Zoom from 50% to 400%.
- Scrollable canvas for large images.
- Clears all strokes without modifying the original image.
- Saves the combined background and strokes as a PNG file.

## Requirements

- Python 3
- PyQt6

## Installation

From the project root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the application and provide the path to the image:

```bash
python board.py path/to/image.png
```

You can also try it with the included image:

```bash
python board.py images/image.png
```

## Controls

- **Pencil:** Draws on the canvas using the selected color and width.
- **Eraser:** Removes only the strokes that have been drawn.
- **Move:** Moves the view by dragging the image.
- **Colors:** Changes the pencil color.
- **Width:** Changes the pencil or eraser size.
- **Zoom +/-:** Enlarges or reduces the canvas view.
- **100%:** Restores the original size.
- **Clear All:** Removes all strokes.
- **Save PNG:** Exports the image and its annotations.

## Example

```text
python board.py images/image.png
```

When saving, the application combines the original image with the strokes and automatically adds the `.png` extension if none was specified in the destination dialog.
