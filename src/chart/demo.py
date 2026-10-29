"""Synthetic moving rectangles: API illustration, not an accuracy benchmark."""
import csv
from pathlib import Path

import numpy as np

from . import NAHCTrack
from .cli import FIELDS, replay


def synthetic_frames():
    """Two moving objects, low-confidence detections and a brief missing span."""
    frames = {}
    for t in range(1, 181):
        rows = []
        x = 55 + 3 * t
        if not 70 <= t <= 77:
            rows.append([x, 170, x + 62, 225, .28 if 105 <= t <= 125 else .92, 0])
        x = 780 - 2.6 * t
        rows.append([x, 325, x + 78, 382, .86, 0])
        frames[t] = rows
    return frames


def run_demo(output, make_gif=False):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    frames = synthetic_frames()
    with (output/'detections.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        for t, rows in frames.items():
            writer.writerows([[t, *row] for row in rows])
    replay(frames, output/'tracks.txt', num_frames=180)
    tracker = NAHCTrack(frame_rate=30)
    trails = {}
    images = []
    palette = ['#237f72', '#31649a', '#bc5138', '#9c772b']
    if make_gif:
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError as exc:
            raise ValueError('GIF rendering needs Pillow: pip install -e ".[demo]"') from exc
        font = ImageFont.load_default(size=17)
        title_font = ImageFont.load_default(size=23)
    for t, rows in frames.items():
        tracks = tracker.update(np.asarray(rows, dtype=float), image_shape=(540, 960))
        for row in tracks:
            identity = int(row[4])
            trails.setdefault(identity, []).append(((row[0]+row[2])/2, row[3]))
        if make_gif and (t % 3 == 0 or t == 1):
            img = Image.new('RGB', (960, 540), '#f6f8fa')
            draw = ImageDraw.Draw(img)
            draw.text((30, 22), 'NAHCTrack  /  tracking from detections', font=title_font, fill='#163244')
            draw.text((30, 58), 'Synthetic illustration  |  no model weights  |  frame '+str(t), font=font, fill='#596b77')
            for y in [150, 285, 420]:
                draw.line((25, y, 935, y), fill='#d3dce0', width=2)
            for identity, points in trails.items():
                if len(points) > 1:
                    draw.line(points[-48:], fill=palette[(identity-1) % 4], width=3)
            for row in tracks:
                identity = int(row[4])
                color = palette[(identity-1) % 4]
                draw.rectangle(tuple(row[:4]), outline=color, width=3)
                draw.text((int(row[0]), int(row[1])-24), f'ID {identity}', font=font, fill=color)
            note = ('Object 1: no detection; prediction only' if 70 <= t <= 77 else
                    'Object 1: low-confidence continuation' if 105 <= t <= 125 else
                    'Confirmed tracks keep independent identities')
            draw.text((30, 475), note, font=font, fill='#163244')
            draw.text((30, 505), 'Demonstrates API behavior; not evidence of dataset accuracy.', font=font, fill='#596b77')
            images.append(img)
    elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">',
                '<rect width="960" height="540" fill="#f6f8fa"/>',
                '<g font-family="sans-serif" fill="#163244"><text x="30" y="46" font-size="26">NAHCTrack: synthetic trajectory demo</text>',
                '<text x="30" y="78" font-size="17">180 frames / two objects / missing and low-confidence detections</text></g>']
    for identity, points in trails.items():
        coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
        color = palette[(identity-1) % 4]
        elements.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4"/>')
        x, y = points[-1]
        elements.append(f'<text x="{x:.2f}" y="{y-12:.2f}" font-family="sans-serif" fill="{color}" font-size="20">ID {identity}</text>')
    elements.append('<text x="30" y="500" font-family="sans-serif" font-size="17" fill="#596b77">Synthetic API illustration; not a dataset performance claim.</text></svg>')
    (output/'trajectories.svg').write_text('\n'.join(elements), encoding='utf-8')
    if make_gif:
        images[0].save(output/'demo.gif', save_all=True, append_images=images[1:], duration=100, loop=0)
    print(f'Synthetic demo saved to {output}')
