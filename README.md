# Phrase hider in images

Small Python script that appends a marker and a UTF-8 phrase to an image file. It provides a simple Tkinter UI and a CLI for hiding/extracting phrases.

Requirements
- Python 3.8+
- Pillow (see requirements.txt)

Usage
- GUI (recommended):
  python "Phrase hider in images.py" --gui

- Hide from CLI:
  python "Phrase hider in images.py" --hide input.png output.png --phrase "secret text"

- Extract from CLI:
  python "Phrase hider in images.py" --extract output.png

- Quick test (will pick the first PNG found under the script folder):
  python "Phrase hider in images.py" --test

Notes
- This method appends data to the file. It is not advanced steganography — anyone opening the file in a hex editor will see the appended bytes. However most image viewers ignore the extra bytes and display the image normally.
