"""
Phrase hider in images - simple steganography by appending data to an image file.

This script provides:
- a small Tkinter UI to pick an image and a phrase to hide
- functions that convert the image to a hex text file, append a phrase (as hex),
  then convert back to an image file containing the appended data
- an extraction helper that reads an image file and finds the hidden phrase if present

Note: This uses the simple technique of appending bytes after the image file. Most
image viewers still show the image even if extra data is appended. The appended
data will be visible if someone opens the PNG in a hex editor.

This intentionally mirrors the "append data to file" approach (like early puzzles
and the Cicada 3301 hints) rather than advanced pixel-based steganography.
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Optional

try:
	from PIL import Image, ImageTk
except Exception:
	Image = None

# Marker used to identify the start of the hidden phrase when appended as bytes
MARKER = b"<<PHRASE>>"


def bytes_to_hex_file(image_path: str, hex_path: str) -> None:
	"""Read image bytes and write their hex representation to hex_path."""
	with open(image_path, "rb") as f:
		data = f.read()
	hex_str = data.hex()
	with open(hex_path, "w", encoding="utf-8") as f:
		f.write(hex_str)


def append_phrase_to_hex_file(hex_path: str, phrase: str, marker: bytes = MARKER) -> None:
	"""Append a marker and the phrase (both as hex) to an existing hex file.

	The phrase is encoded as UTF-8 and appended as hex, preceded by the marker.
	"""
	marker_hex = marker.hex()
	phrase_hex = phrase.encode("utf-8").hex()
	with open(hex_path, "a", encoding="utf-8") as f:
		f.write(marker_hex + phrase_hex)


def hex_file_to_image(hex_path: str, output_image_path: str) -> None:
	"""Read a hex file and convert back to binary image bytes.

	Any hex after the original image (including the marker+phrase) will be
	converted back to bytes and written at the end of the image file.
	"""
	with open(hex_path, "r", encoding="utf-8") as f:
		hex_content = f.read()
	# Remove whitespace just in case
	hex_content = "".join(hex_content.split())
	data = bytes.fromhex(hex_content)
	with open(output_image_path, "wb") as f:
		f.write(data)


def hide_phrase_in_image(
	input_image_path: str,
	output_image_path: str,
	phrase: str,
	create_hex: bool = True,
	hex_path: Optional[str] = None,
) -> str:
	"""Hide phrase inside image by converting to hex, appending phrase, and rebuilding.

	Returns the path to the final image file (output_image_path).
	If create_hex is True a .hex.txt file will be created next to the input image
	unless hex_path is explicitly provided.
	"""
	if hex_path is None:
		hex_path = os.path.splitext(input_image_path)[0] + ".hex.txt"

	bytes_to_hex_file(input_image_path, hex_path)
	append_phrase_to_hex_file(hex_path, phrase)
	hex_file_to_image(hex_path, output_image_path)
	return output_image_path


def find_image_eof(data: bytes) -> int:
	"""Return the index (one past the last byte) of the visible image data.

	Supports common formats:
	- PNG: looks for the last 'IEND' chunk and includes its CRC
	- JPEG: looks for the last EOI marker 0xFFD9
	- GIF: looks for the trailer byte 0x3B
	If format unknown or marker not found, returns len(data).
	"""
	# PNG signature
	if data.startswith(b"\x89PNG\r\n\x1a\n"):
		# find last occurrence of the IEND chunk type
		idx = data.rfind(b"IEND")
		if idx != -1:
			# 'IEND' is the chunk type; end of chunk = idx + 4(type) + 4(CRC) = idx + 8
			return idx + 8
		return len(data)

	# JPEG (starts with 0xFFD8) -> EOI is 0xFFD9
	if data.startswith(b"\xff\xd8"):
		idx = data.rfind(b"\xff\xd9")
		if idx != -1:
			return idx + 2
		return len(data)

	# GIF (GIF87a or GIF89a) -> trailer is single byte 0x3B (';')
	if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
		idx = data.rfind(b"\x3B")
		if idx != -1:
			return idx + 1
		return len(data)

	# Unknown format - be conservative
	return len(data)


def extract_phrase_from_image(image_path: str, marker: bytes = MARKER) -> Optional[str]:
	"""Extract a hidden phrase appended after the marker in an image file.

	If marker is found returns the decoded UTF-8 string after it. Otherwise try to
	read any bytes appended after the visible end of the image (format-aware).
	"""
	with open(image_path, "rb") as f:
		data = f.read()

	# First, try the explicit marker
	idx = data.find(marker)
	if idx != -1:
		start = idx + len(marker)
		payload = data[start:]
		try:
			return payload.decode("utf-8")
		except Exception:
			# If decoding fails, return a safe hex representation
			return payload.hex()

	# Marker not found: attempt to detect visible-image EOF and read appended bytes
	eof = find_image_eof(data)
	if eof >= len(data):
		# nothing appended (or unknown format/no marker)
		return None

	payload = data[eof:]
	try:
		return payload.decode("utf-8")
	except Exception:
		return payload.hex()


### Simple Tkinter UI


class PhraseHiderUI(tk.Tk):
	def __init__(self):
		super().__init__()
		self.title("Phrase hider in images")
		self.geometry("680x420")

		self.input_path = None
		self.output_path = None

		# Controls
		frm = tk.Frame(self)
		frm.pack(padx=8, pady=8, fill="x")

		tk.Button(frm, text="Open image...", command=self.open_image).grid(row=0, column=0)
		tk.Button(frm, text="Save as...", command=self.save_as).grid(row=0, column=1)
		tk.Button(frm, text="Hide phrase", command=self.hide_phrase).grid(row=0, column=2)
		tk.Button(frm, text="Extract phrase", command=self.extract_phrase).grid(row=0, column=3)

		tk.Label(frm, text="Phrase to hide:").grid(row=1, column=0, sticky="w", pady=(8, 0))
		self.phrase_entry = tk.Entry(frm, width=70)
		self.phrase_entry.grid(row=1, column=1, columnspan=3, pady=(8, 0), sticky="w")

		self.canvas = tk.Canvas(self, width=640, height=320, bg="#333")
		self.canvas.pack(padx=8, pady=8)
		self.img_tk = None

	def open_image(self):
		p = filedialog.askopenfilename(
			title="Select an image",
			filetypes=[("PNG/JPEG images", "*.png;*.jpg;*.jpeg"), ("All files", "*.*")],
		)
		if not p:
			return
		self.input_path = p
		self.output_path = None
		self._show_image_thumbnail(p)

	def save_as(self):
		if not self.input_path:
			messagebox.showinfo("Info", "Open an image first")
			return
		p = filedialog.asksaveasfilename(
			title="Save output image as",
			defaultextension=".png",
			filetypes=[("PNG image", "*.png"), ("All files", "*.*")],
		)
		if not p:
			return
		self.output_path = p
		messagebox.showinfo("Info", f"Output will be saved to:\n{p}")

	def hide_phrase(self):
		if not self.input_path:
			messagebox.showinfo("Info", "Open an image first")
			return
		phrase = self.phrase_entry.get()
		if not phrase:
			messagebox.showinfo("Info", "Please enter a phrase to hide")
			return
		out = self.output_path or os.path.splitext(self.input_path)[0] + "_hidden.png"
		try:
			hide_phrase_in_image(self.input_path, out, phrase)
		except Exception as e:
			messagebox.showerror("Error", f"Failed to hide phrase: {e}")
			return
		messagebox.showinfo("Done", f"Phrase hidden and saved to:\n{out}")

	def extract_phrase(self):
		p = filedialog.askopenfilename(title="Pick an image to extract a phrase from")
		if not p:
			return
		phrase = extract_phrase_from_image(p)
		if phrase is None:
			messagebox.showinfo("Result", "No hidden phrase (marker not found)")
		else:
			messagebox.showinfo("Result", f"Hidden phrase:\n{phrase}")

	def _show_image_thumbnail(self, path: str) -> None:
		if Image is None:
			return
		try:
			im = Image.open(path)
			im.thumbnail((640, 320))
			self.img_tk = ImageTk.PhotoImage(im)
			self.canvas.delete("all")
			self.canvas.create_image(320, 160, image=self.img_tk)
		except Exception:
			# ignore display failures
			pass


def main_gui():
	app = PhraseHiderUI()
	app.mainloop()


def _cli_help():
	return (
		"Usage:\n"
		"  --gui            Start the graphical UI (default if no args)\n"
		"  --hide in out --phrase 'text'   Hide phrase in file (creates a hex file too)\n"
		"  --extract file    Extract a phrase from file (if marker present)\n"
		"  --test            Run a quick builtin test using an existing workspace PNG (if found)\n"
	)


if __name__ == "__main__":
	# Simple CLI wrapper for quick testing / automation
	args = sys.argv[1:]
	if not args or "--gui" in args:
		main_gui()
		sys.exit(0)

	if "--hide" in args:
		try:
			i = args.index("--hide")
			inp = args[i + 1]
			out = args[i + 2]
		except Exception:
			print(_cli_help())
			sys.exit(1)
		if "--phrase" in args:
			pidx = args.index("--phrase")
			phrase = args[pidx + 1]
		else:
			print("Missing --phrase")
			sys.exit(1)
		hide_phrase_in_image(inp, out, phrase)
		print("Done")
		sys.exit(0)

	if "--extract" in args:
		try:
			i = args.index("--extract")
			inp = args[i + 1]
		except Exception:
			print(_cli_help())
			sys.exit(1)
		phrase = extract_phrase_from_image(inp)
		print("Hidden phrase:", phrase)
		sys.exit(0)

	if "--test" in args:
		# Try to find an existing png in the workspace folder structure near this script
		base_dir = os.path.dirname(os.path.abspath(__file__))
		candidate = None
		for root, _, files in os.walk(base_dir):
			for f in files:
				if f.lower().endswith(".png"):
					candidate = os.path.join(root, f)
					break
			if candidate:
				break
		if not candidate:
			print("No png found in workspace for test")
			sys.exit(1)
		out = os.path.splitext(candidate)[0] + "_test_hidden.png"
		test_phrase = "TEST MESSAGE 12345"
		hide_phrase_in_image(candidate, out, test_phrase)
		extracted = extract_phrase_from_image(out)
		print("Original file:", candidate)
		print("Output file:", out)
		print("Extracted:", extracted)
		sys.exit(0)

	print(_cli_help())
