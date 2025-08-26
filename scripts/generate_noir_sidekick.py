#!/usr/bin/env python3
import argparse
import math
import random
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops


def parse_size(size_str: str) -> Tuple[int, int]:
	if "x" not in size_str:
		raise ValueError("Size must be like WIDTHxHEIGHT, e.g., 2048x1536")
	w_str, h_str = size_str.split("x", 1)
	return int(w_str), int(h_str)


def load_font(size: int) -> ImageFont.FreeTypeFont:
	# Try to load a common system font; fall back to default
	for name in [
		"DejaVuSans.ttf",
		"DejaVuSansCondensed.ttf",
		"Arial.ttf",
		"LiberationSans-Regular.ttf",
	]:
		try:
			return ImageFont.truetype(name, size)
		except Exception:
			continue
	return ImageFont.load_default()


def draw_text_centered(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int], text: str, font: ImageFont.ImageFont, fill: int = 255):
	left, top, right, bottom = box
	bbox = draw.textbbox((0, 0), text, font=font)
	w = bbox[2] - bbox[0]
	h = bbox[3] - bbox[1]
	x = left + (right - left - w) // 2
	y = top + (bottom - top - h) // 2
	draw.text((x, y), text, font=font, fill=fill)


def draw_vignette(img: Image.Image, strength: float = 0.8) -> Image.Image:
	w, h = img.size
	mask = Image.new("L", (w, h), 0)
	mask_draw = ImageDraw.Draw(mask)
	# Radial gradient approximation with concentric ellipses
	cx, cy = w / 2.0, h / 2.0
	max_r = math.hypot(cx, cy)
	steps = 512
	for i in range(steps):
		r = max_r * (i / steps)
		alpha = int(255 * (i / steps) ** 2)
		mask_draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=alpha)
	mask = mask.filter(ImageFilter.GaussianBlur(radius=max(w, h) * 0.04))
	# Invert so center is bright and edges are dark, then blend
	inv = ImageOps.invert(mask)
	# Normalize vignette strength by mixing with a mid-gray
	vignette_layer = ImageOps.colorize(inv, black=0, white=255).convert("L")
	vignette_layer = ImageChops.multiply(vignette_layer, Image.new("L", (w, h), int(255 * (1 - strength))))
	return ImageChops.multiply(img.convert("L"), vignette_layer).convert("L")


def add_film_grain(img: Image.Image, sigma: float = 8.0, opacity: float = 0.18) -> Image.Image:
	w, h = img.size
	# Pillow has effect_noise to generate gaussian-like noise
	noise = Image.effect_noise((w, h), sigma).convert("L")
	# Center noise around mid-gray to avoid shifting luminance too much
	noise = ImageOps.autocontrast(noise, cutoff=1)
	return Image.blend(img, noise, opacity)


def add_scanlines(img: Image.Image, line_opacity: int = 28, spacing: int = 3) -> Image.Image:
	w, h = img.size
	overlay = Image.new("L", (w, h), 0)
	draw = ImageDraw.Draw(overlay)
	for y in range(0, h, spacing):
		draw.line([(0, y), (w, y)], fill=line_opacity)
	return ImageChops.add(img, overlay)


def draw_hat(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: float, view: str):
	# Fedora-like shape
	brim_w, brim_h = int(180 * s), int(30 * s)
	crown_w, crown_h = int(120 * s), int(80 * s)
	# Brim
	draw.ellipse((ox - brim_w // 2, oy - brim_h // 2, ox + brim_w // 2, oy + brim_h // 2), outline=255, width=max(1, int(2 * s)))
	# Crown
	crown_top = oy - int(60 * s)
	draw.rounded_rectangle((ox - crown_w // 2, crown_top, ox + crown_w // 2, crown_top + crown_h), radius=int(12 * s), outline=255, width=max(1, int(2 * s)))
	# Ribbon
	ribbon_y = crown_top + int(40 * s)
	draw.line([(ox - crown_w // 2 + int(6 * s), ribbon_y), (ox + crown_w // 2 - int(6 * s), ribbon_y)], fill=255, width=max(1, int(2 * s)))


def draw_head_and_face(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: float, view: str):
	# Head oval
	head_w, head_h = int(120 * s), int(140 * s)
	draw.ellipse((ox - head_w // 2, oy - head_h // 2, ox + head_w // 2, oy + head_h // 2), outline=255, width=max(1, int(2 * s)))
	# Features vary by view
	if view == "front":
		# Eyes
		ey = oy - int(10 * s)
		for ex in (-int(22 * s), int(22 * s)):
			draw.ellipse((ox + ex - int(6 * s), ey - int(4 * s), ox + ex + int(6 * s), ey + int(4 * s)), outline=255, width=max(1, int(2 * s)))
		# Nose
		draw.line([(ox, oy - int(5 * s)), (ox, oy + int(18 * s))], fill=255, width=max(1, int(2 * s)))
		# Scruffy beard / stubble
		for i in range(45):
			a = random.uniform(0, math.pi)
			r = random.uniform(int(30 * s), int(55 * s))
			x = int(ox + math.cos(a) * r * 0.6)
			y = int(oy + math.sin(a) * r * 0.55)
			draw.line([(x, y), (x + random.randint(-2, 2), y + random.randint(1, 3))], fill=255, width=1)
	elif view in ("side", "three_quarter"):
		# Profile-ish
		nose_tip = (ox + int(34 * s), oy + int(6 * s)) if view == "three_quarter" else (ox + int(44 * s), oy + int(6 * s))
		draw.line([(ox, oy - int(10 * s)), nose_tip], fill=255, width=max(1, int(2 * s)))
		# Stubble
		for i in range(38):
			a = random.uniform(0.2 * math.pi, 0.9 * math.pi)
			r = random.uniform(int(28 * s), int(52 * s))
			x = int(ox + math.cos(a) * r * 0.6)
			y = int(oy + math.sin(a) * r * 0.55)
			draw.line([(x, y), (x + random.randint(0, 2), y + random.randint(1, 3))], fill=255, width=1)
	elif view == "back":
		# Hair line / nape suggestion
		base_y = oy + int(30 * s)
		draw.arc((ox - int(60 * s), base_y - int(40 * s), ox + int(60 * s), base_y + int(40 * s)), start=20, end=160, fill=255, width=max(1, int(2 * s)))


def draw_trench_and_body(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: float, view: str):
	# Shoulders and trench coat silhouette
	shoulder_w = int(240 * s)
	coat_len = int(260 * s)
	neck_y = oy + int(70 * s)
	base_y = neck_y + coat_len
	# Shoulders
	draw.line([(ox - shoulder_w // 2, neck_y), (ox + shoulder_w // 2, neck_y)], fill=255, width=max(1, int(2 * s)))
	# Lapels (front / 3/4)
	if view in ("front", "three_quarter"):
		lapel_left = [(ox - int(30 * s), neck_y), (ox - int(70 * s), neck_y + int(80 * s)), (ox - int(10 * s), neck_y + int(90 * s))]
		lapel_right = [(ox + int(30 * s), neck_y), (ox + int(70 * s), neck_y + int(80 * s)), (ox + int(10 * s), neck_y + int(90 * s))]
		draw.line(lapel_left, fill=255, width=max(1, int(2 * s)))
		draw.line(lapel_right, fill=255, width=max(1, int(2 * s)))
	# Coat outline
	draw.rectangle((ox - int(90 * s), neck_y + int(10 * s), ox + int(90 * s), base_y), outline=255, width=max(1, int(2 * s)))
	# Belt
	belt_y = neck_y + int(150 * s)
	draw.line([(ox - int(92 * s), belt_y), (ox + int(92 * s), belt_y)], fill=255, width=max(1, int(2 * s)))
	# Legs (suggested)
	leg_y1 = base_y
	leg_y2 = base_y + int(80 * s)
	draw.line([(ox - int(35 * s), leg_y1), (ox - int(40 * s), leg_y2)], fill=255, width=max(1, int(3 * s)))
	draw.line([(ox + int(35 * s), leg_y1), (ox + int(40 * s), leg_y2)], fill=255, width=max(1, int(3 * s)))
	# Shoes
	draw.line([(ox - int(50 * s), leg_y2), (ox - int(25 * s), leg_y2)], fill=255, width=max(1, int(3 * s)))
	draw.line([(ox + int(25 * s), leg_y2), (ox + int(50 * s), leg_y2)], fill=255, width=max(1, int(3 * s)))


def draw_camera(draw: ImageDraw.ImageDraw, ox: int, oy: int, s: float, view: str):
	# Period-accurate press camera suggestion (box with bellows/flash)
	cam_w, cam_h = int(90 * s), int(70 * s)
	cam_y = oy + int(150 * s)
	# Strap
	draw.line([(ox - int(10 * s), oy + int(80 * s)), (ox - int(10 * s), cam_y)], fill=255, width=max(1, int(2 * s)))
	draw.line([(ox + int(10 * s), oy + int(80 * s)), (ox + int(10 * s), cam_y)], fill=255, width=max(1, int(2 * s)))
	# Body
	draw.rectangle((ox - cam_w // 2, cam_y, ox + cam_w // 2, cam_y + cam_h), outline=255, width=max(1, int(2 * s)))
	# Lens
	lens_r = int(16 * s)
	draw.ellipse((ox - lens_r, cam_y + cam_h // 2 - lens_r, ox + lens_r, cam_y + cam_h // 2 + lens_r), outline=255, width=max(1, int(2 * s)))
	# Side-mounted flash bulb
	flash_r = int(14 * s)
	draw.ellipse((ox + cam_w // 2 + int(14 * s) - flash_r, cam_y + int(8 * s) - flash_r, ox + cam_w // 2 + int(14 * s) + flash_r, cam_y + int(8 * s) + flash_r), outline=255, width=max(1, int(2 * s)))


def draw_view(draw: ImageDraw.ImageDraw, panel: Tuple[int, int, int, int], label: str, view: str):
	left, top, right, bottom = panel
	w = right - left
	h = bottom - top
	# Draw panel frame
	draw.rectangle(panel, outline=255, width=2)
	# Compute character origin and scale
	margin_x = int(0.08 * w)
	margin_y = int(0.08 * h)
	cx = left + w // 2
	cy = top + int(0.18 * h)
	s = min((w - 2 * margin_x) / 400.0, (h - 2 * margin_y) / 500.0)
	# Label at top
	font = load_font(max(18, int(18 * s)))
	draw_text_centered(draw, (left, top + 8, right, top + int(40 * s) + 8), label.upper(), font, fill=200)
	# Character construction
	hat_y = cy - int(60 * s)
	draw_hat(draw, cx, hat_y, s, view)
	draw_head_and_face(draw, cx, cy, s, view)
	draw_trench_and_body(draw, cx, cy, s, view)
	draw_camera(draw, cx, cy, s, view)
	# Ground shadow
	shadow_y = top + h - int(40 * s)
	draw.ellipse((cx - int(120 * s), shadow_y - int(10 * s), cx + int(120 * s), shadow_y + int(10 * s)), outline=180, width=1)


def compose_reference_sheet(size: Tuple[int, int]) -> Image.Image:
	w, h = size
	img = Image.new("L", (w, h), 15)
	draw = ImageDraw.Draw(img)
	# Title
	title_font = load_font(max(20, w // 40))
	draw_text_centered(draw, (0, int(h * 0.02), w, int(h * 0.10)), "PI SIDEKICK — FILM NOIR REFERENCE", title_font, fill=235)
	# Grid 2x2 panels
	pad = int(min(w, h) * 0.04)
	grid_w = w - 2 * pad
	grid_h = h - int(h * 0.16) - pad
	grid_top = int(h * 0.14)
	col_w = (grid_w - pad) // 2
	row_h = (grid_h - pad) // 2
	panels = [
		(pad, grid_top, pad + col_w, grid_top + row_h),
		(pad + col_w + pad, grid_top, pad + col_w + pad + col_w, grid_top + row_h),
		(pad, grid_top + row_h + pad, pad + col_w, grid_top + row_h + pad + row_h),
		(pad + col_w + pad, grid_top + row_h + pad, pad + col_w + pad + col_w, grid_top + row_h + pad + row_h),
	]
	labels = ["Front", "Side", "3/4 View", "Back"]
	views = ["front", "side", "three_quarter", "back"]
	for panel, label, view in zip(panels, labels, views):
		draw_view(draw, panel, label, view)
	# Border
	draw.rectangle((int(2), int(2), w - int(2), h - int(2)), outline=230, width=3)
	return img


def apply_noir_postprocess(img: Image.Image) -> Image.Image:
	# High-contrast, vignette, film grain, and subtle scanlines
	img = ImageOps.autocontrast(img, cutoff=2)
	img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=130, threshold=2))
	img = add_film_grain(img, sigma=10.0, opacity=0.16)
	# Gentle vignette
	w, h = img.size
	v = Image.new("L", (w, h), 255)
	rad = Image.new("L", (w, h), 0)
	d = ImageDraw.Draw(rad)
	d.ellipse((-int(w * 0.25), -int(h * 0.25), int(w * 1.25), int(h * 1.25)), fill=200)
	r = rad.filter(ImageFilter.GaussianBlur(radius=int(min(w, h) * 0.12)))
	v = ImageChops.multiply(v, r)
	img = ImageChops.multiply(img, v)
	# Scanlines for vintage feel
	img = add_scanlines(img, line_opacity=18, spacing=4)
	return img


def main():
	parser = argparse.ArgumentParser(description="Generate film noir concept art reference sheet (B/W)")
	parser.add_argument("--out", type=str, default="/workspace/assets/noir_sidekick_reference.png", help="Output PNG path")
	parser.add_argument("--size", type=str, default="2048x1536", help="Canvas size, e.g., 2048x1536")
	args = parser.parse_args()

	w, h = parse_size(args.size)
	base = compose_reference_sheet((w, h))
	final = apply_noir_postprocess(base)
	final.save(args.out, format="PNG")
	print(f"Saved: {args.out} ({w}x{h})")


if __name__ == "__main__":
	main()