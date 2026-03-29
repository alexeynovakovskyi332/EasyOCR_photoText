#!/usr/bin/env python3
"""
Универсальный OCR скрипт.
Читает любое изображение, распознаёт текст с координатами
и генерирует HTML файл где текст расположен как на фото.

Установка зависимостей:
    pip install easyocr Pillow numpy

Использование:
    python3 ocr_to_html.py image.jpg
    python3 ocr_to_html.py image.png --lang en
"""

import argparse
import numpy as np
import easyocr
from PIL import Image, ImageFilter, ImageEnhance
from pathlib import Path


def preprocess_image(image_path: str) -> tuple[np.ndarray, int, int]:
    image = Image.open(image_path)
    orig_w, orig_h = image.size

    image = image.convert("L")                         # чёрно-белое
    image = ImageEnhance.Contrast(image).enhance(2.0)  # контраст
    image = image.filter(ImageFilter.SHARPEN)           # резкость

    return np.array(image), orig_w, orig_h


def extract_with_coords(image_path: str, lang: str) -> tuple[list, int, int]:
    print("Предобработка изображения...")
    image_array, orig_w, orig_h = preprocess_image(image_path)

    print(f"Загрузка модели OCR (язык: {lang})...")
    reader = easyocr.Reader(lang.split("+"))

    print("Распознавание текста...")
    results = reader.readtext(image_array)

    items = []
    for (bbox, text, confidence) in results:
        if confidence < 0.1 or not text.strip():
            continue
        # bbox = [[x1,y1],[x2,y1],[x2,y2],[x1,y2]]
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        x = min(xs)
        y = min(ys)
        w = max(xs) - x
        h = max(ys) - y
        items.append({"text": text, "x": x, "y": y, "w": w, "h": h})

    return items, orig_w, orig_h


def generate_html(items: list, img_w: int, img_h: int, image_path: str, output_path: str):
    # Масштабируем координаты под отображаемый размер
    display_w = min(img_w, 1200)
    scale = display_w / img_w
    display_h = int(img_h * scale)

    # Базовый размер шрифта пропорционально изображению
    base_font = max(12, int(14 * scale))

    items_html = ""
    for item in items:
        x = int(item["x"] * scale)
        y = int(item["y"] * scale)
        h = int(item["h"] * scale)
        font_size = max(10, int(h * 0.85))
        text = item["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        items_html += f'''    <span style="left:{x}px;top:{y}px;font-size:{font_size}px">{text}</span>\n'''

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>OCR Result – {Path(image_path).name}</title>
<style>
  body {{
    margin: 0;
    padding: 20px;
    background: #1a1a1a;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 20px;
    font-family: 'Courier New', monospace;
  }}

  h2 {{
    color: #ccc;
    font-size: 14px;
    font-weight: normal;
    letter-spacing: 1px;
  }}

  .toggle-btn {{
    background: #333;
    color: #eee;
    border: 1px solid #555;
    padding: 6px 16px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 13px;
  }}

  .toggle-btn:hover {{ background: #444; }}

  .container {{
    position: relative;
    width: {display_w}px;
    height: {display_h}px;
    overflow: hidden;
    border-radius: 4px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.5);
  }}

  .bg-image {{
    position: absolute;
    top: 0; left: 0;
    width: 100%; height: 100%;
    object-fit: cover;
    opacity: 0.35;
    transition: opacity 0.3s;
  }}

  .bg-image.visible {{ opacity: 1; }}

  .text-layer {{
    position: absolute;
    top: 0; left: 0;
    width: 100%; height: 100%;
  }}

  .text-layer span {{
    position: absolute;
    color: #1a1a1a;
    white-space: nowrap;
    line-height: 1;
    cursor: text;
    user-select: text;
  }}

  .text-layer.on-image span {{ color: #111; text-shadow: 0 0 4px #fff, 0 0 2px #fff; }}
  .text-layer.dark-mode span {{ color: #e8e0cc; }}
</style>
</head>
<body>

<h2>OCR RESULT — {Path(image_path).name}</h2>

<div style="display:flex;gap:10px">
  <button class="toggle-btn" onclick="toggleImage()">Показать / скрыть фото</button>
  <button class="toggle-btn" onclick="toggleTheme()">Светлый / тёмный текст</button>
</div>

<div class="container">
  <img class="bg-image" src="{Path(image_path).name}" alt="original">
  <div class="text-layer dark-mode" id="textLayer">
{items_html}  </div>
</div>

<script>
  const img = document.querySelector('.bg-image');
  const layer = document.getElementById('textLayer');
  let imgVisible = false;
  let darkMode = true;

  function toggleImage() {{
    imgVisible = !imgVisible;
    img.classList.toggle('visible', imgVisible);
    layer.classList.toggle('on-image', imgVisible);
    layer.classList.toggle('dark-mode', !imgVisible);
  }}

  function toggleTheme() {{
    darkMode = !darkMode;
    document.body.style.background = darkMode ? '#1a1a1a' : '#f0ece4';
    layer.classList.toggle('dark-mode', darkMode && !imgVisible);
  }}
</script>

</body>
</html>
"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)


def main():
    parser = argparse.ArgumentParser(description="OCR → HTML с расположением текста как на фото")
    parser.add_argument("image", help="Путь к изображению")
    parser.add_argument("--lang", default="en", help="Язык(и): en, ru, en+ru (по умолчанию: en)")
    args = parser.parse_args()

    items, img_w, img_h = extract_with_coords(args.image, args.lang)

    output_path = str(Path(args.image).with_suffix(".html"))
    generate_html(items, img_w, img_h, args.image, output_path)

    print(f"\n✅ HTML файл сохранён: {output_path}")
    print(f"   Распознано элементов: {len(items)}")
    print(f"   Откройте файл в браузере для просмотра.")


if __name__ == "__main__":
    main()