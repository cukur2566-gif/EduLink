"""Generate the EduLink ERD SVG and PNG from docs/erd/edulink.dbml.

Uses only the standard library and Pillow (already required by the project).
Run: python docs/erd/generate_erd.py
"""

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DBML = HERE / 'edulink.dbml'

# Grid layout by table name (3 columns x 4 rows).
LAYOUT = [
    [
        'auth_user',
        'accounts_profile',
        'notifications_notification',
        'chat_chatmessage',
    ],
    [
        'courses_category',
        'courses_course',
        'courses_lesson',
        'courses_enrollment_completed_lessons',
    ],
    [
        'courses_enrollment',
        'tutoring_availabilityslot',
        'tutoring_booking',
        'tutoring_review',
    ],
]

BOX_W = 310
HEADER_H = 30
ROW_H = 21
PAD_BOTTOM = 10
COL_GAP = 55
ROW_GAP = 55
MARGIN_X = 40
MARGIN_TOP = 100
SCALE = 2

COLORS = {
    'header': '#334155',
    'border': '#94a3b8',
    'body': '#ffffff',
    'text': '#1e293b',
    'muted': '#475569',
    'key': '#2563eb',
    'line': '#64748b',
    'title': '#0f172a',
}


def parse_dbml(text):
    tables = {}
    refs = []

    table_pattern = re.compile(r'Table\s+(\w+)\s*\{(.*?)\n\}', re.S)
    for name, body in table_pattern.findall(text):
        fields = []
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith('//') or line.startswith('indexes'):
                continue
            if line.startswith('Note:'):
                continue
            parts = line.split()
            if len(parts) >= 2 and not line.startswith('('):
                field_name = parts[0]
                field_type = parts[1]
                flags = ' '.join(parts[2:])
                tag = ''
                if 'pk' in flags:
                    tag = 'PK'
                elif 'unique' in flags:
                    tag = 'UQ'
                fields.append((field_name, field_type, tag))
        tables[name] = fields

    for line in text.splitlines():
        match = re.match(r'Ref:\s*(\w+)\.(\w+)\s*([>\-])\s*(\w+)\.(\w+)', line.strip())
        if match:
            refs.append(match.groups())

    return tables, refs


def load_font(size):
    for candidate in (
        'C:/Windows/Fonts/arial.ttf',
        'C:/Windows/Fonts/segoeui.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def build_boxes(tables):
    boxes = {}
    x_positions = [
        MARGIN_X + col * (BOX_W + COL_GAP)
        for col in range(len(LAYOUT))
    ]
    y = MARGIN_TOP

    for row_cells in zip(*LAYOUT):
        row_names = [name for name in row_cells if name in tables]
        heights = [
            HEADER_H + max(1, len(tables[name])) * ROW_H + PAD_BOTTOM
            for name in row_names
        ]
        for col, name in enumerate(row_names):
            boxes[name] = (
                x_positions[col],
                y,
                BOX_W,
                HEADER_H + max(1, len(tables[name])) * ROW_H + PAD_BOTTOM,
            )
        y += max(heights, default=0) + ROW_GAP

    width = max(x + BOX_W for x in x_positions) + MARGIN_X
    height = y + 20
    return boxes, width, height


def connection_points(src, dst):
    sx, sy, sw, sh = src
    dx, dy, dw, dh = dst
    scx, scy = sx + sw / 2, sy + sh / 2
    dcx, dcy = dx + dw / 2, dy + dh / 2
    if abs(scx - dcx) > abs(scy - dcy):
        if scx < dcx:
            return (sx + sw, scy), (dx, dcy)
        return (sx, scy), (dx + dw, dcy)
    if scy < dcy:
        return (scx, sy + sh), (dcx, dy)
    return (scx, sy), (dcx, dy + dh)


def write_svg(tables, refs, boxes, width, height, path):
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker></defs>',
        f'<rect width="{width}" height="{height}" fill="#f8fafc"/>',
        f'<text x="{MARGIN_X}" y="42" font-family="Arial, sans-serif" '
        f'font-size="24" font-weight="bold" fill="{COLORS["title"]}">'
        'EduLink | Entity Relationship Diagram</text>',
        f'<text x="{MARGIN_X}" y="68" font-family="Arial, sans-serif" '
        f'font-size="13" fill="{COLORS["muted"]}">'
        'MySQL (local) / SQLite (deployment) · 10 application models + '
        'Django auth &amp; M2M progress table</text>',
    ]

    for src_table, src_field, cardinality, dst_table, dst_field in refs:
        if src_table not in boxes or dst_table not in boxes:
            continue
        p1, p2 = connection_points(boxes[src_table], boxes[dst_table])
        lines.append(
            f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" '
            f'x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" '
            f'stroke="{COLORS["line"]}" stroke-width="1.4" '
            f'marker-end="url(#arrow)" opacity="0.7"/>'
        )

    for name, (x, y, w, h) in boxes.items():
        lines.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" '
            f'fill="{COLORS["body"]}" stroke="{COLORS["border"]}"/>'
        )
        lines.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{HEADER_H}" rx="4" '
            f'fill="{COLORS["header"]}"/>'
        )
        lines.append(
            f'<text x="{x + 10}" y="{y + 20}" font-family="Arial, sans-serif" '
            f'font-size="13" font-weight="bold" fill="white">{name}</text>'
        )
        for index, (field, ftype, tag) in enumerate(tables[name]):
            fy = y + HEADER_H + 15 + index * ROW_H
            lines.append(
                f'<text x="{x + 10}" y="{fy}" font-family="Arial, sans-serif" '
                f'font-size="12" fill="{COLORS["text"]}">{field}</text>'
            )
            lines.append(
                f'<text x="{x + 165}" y="{fy}" font-family="Arial, sans-serif" '
                f'font-size="11" fill="{COLORS["muted"]}">{ftype}</text>'
            )
            if tag:
                lines.append(
                    f'<text x="{x + w - 38}" y="{fy}" '
                    f'font-family="Arial, sans-serif" font-size="11" '
                    f'font-weight="bold" fill="{COLORS["key"]}">{tag}</text>'
                )

    lines.append('</svg>')
    path.write_text('\n'.join(lines), encoding='utf-8')


def write_png(tables, refs, boxes, width, height, path):
    image = Image.new(
        'RGB',
        (width * SCALE, height * SCALE),
        '#f8fafc',
    )
    draw = ImageDraw.Draw(image)
    title_font = load_font(24 * SCALE)
    subtitle_font = load_font(13 * SCALE)
    header_font = load_font(13 * SCALE)
    font = load_font(12 * SCALE)
    small_font = load_font(11 * SCALE)

    draw.text(
        (MARGIN_X * SCALE, 20 * SCALE),
        'EduLink | Entity Relationship Diagram',
        fill=COLORS['title'],
        font=title_font,
    )
    draw.text(
        (MARGIN_X * SCALE, 52 * SCALE),
        'MySQL (local) / SQLite (deployment) - 10 application models '
        '+ Django auth & M2M progress table',
        fill=COLORS['muted'],
        font=subtitle_font,
    )

    for src_table, _, _, dst_table, _ in refs:
        if src_table not in boxes or dst_table not in boxes:
            continue
        p1, p2 = connection_points(boxes[src_table], boxes[dst_table])
        draw.line(
            [tuple(int(v * SCALE) for v in p1),
             tuple(int(v * SCALE) for v in p2)],
            fill=COLORS['line'],
            width=2,
        )

    for name, (x, y, w, h) in boxes.items():
        rect = (
            x * SCALE,
            y * SCALE,
            (x + w) * SCALE,
            (y + h) * SCALE,
        )
        draw.rounded_rectangle(
            rect,
            radius=4 * SCALE,
            fill=COLORS['body'],
            outline=COLORS['border'],
            width=SCALE,
        )
        draw.rectangle(
            (x * SCALE, y * SCALE, (x + w) * SCALE, (y + HEADER_H) * SCALE),
            fill=COLORS['header'],
        )
        draw.text(
            ((x + 10) * SCALE, (y + 8) * SCALE),
            name,
            fill='white',
            font=header_font,
        )
        for index, (field, ftype, tag) in enumerate(tables[name]):
            fy = (y + HEADER_H + 4 + index * ROW_H) * SCALE
            draw.text(
                ((x + 10) * SCALE, fy),
                field,
                fill=COLORS['text'],
                font=font,
            )
            draw.text(
                ((x + 165) * SCALE, fy),
                ftype,
                fill=COLORS['muted'],
                font=small_font,
            )
            if tag:
                draw.text(
                    ((x + w - 38) * SCALE, fy),
                    tag,
                    fill=COLORS['key'],
                    font=small_font,
                )

    image.save(path, 'PNG')


def main():
    tables, refs = parse_dbml(DBML.read_text(encoding='utf-8'))
    boxes, width, height = build_boxes(tables)
    write_svg(tables, refs, boxes, width, height, HERE / 'edulink_erd.svg')
    write_png(tables, refs, boxes, width, height, HERE / 'edulink_erd.png')
    print(f'Generated ERD for {len(tables)} tables and {len(refs)} relationships.')


if __name__ == '__main__':
    main()
