#!/usr/bin/env python3
"""Видео 9:16 или 1:1 из готовой деки Wrapped для сторис, рилс и постов.

Каждый экран снимается в режиме картинки (?s=N&png&still), кадры склеиваются с растворением.
На каждом кадре остаётся подпись AI Mindset Wrapped с адресом, если деку собрали без --no-brand.

  uv run --with playwright python scripts/reel.py out/wrapped.html -o out/wrapped-reel.mp4
  uv run --with playwright python scripts/reel.py out/wrapped.html --screens 1,6,9,15 --format square

Нужны ffmpeg и браузер: сначала берётся установленный Google Chrome, иначе Chromium из Playwright
(`uv run --with playwright playwright install chromium`)."""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path


def screens_arg(value, total):
    if not value:
        return list(range(1, total + 1))
    picked = [int(x) for x in value.split(',') if x.strip()]
    bad = [n for n in picked if not 1 <= n <= total]
    if bad:
        raise SystemExit(f'нет экранов {bad}: в деке {total}')
    return picked


def capture(html, folder, fmt, wanted):
    from playwright.sync_api import sync_playwright
    height = 450 if fmt == 'square' else 800
    query = 'png=1x1' if fmt == 'square' else 'png'
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel='chrome')
        except Exception:
            browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 450, 'height': height}, device_scale_factor=2.4)
        url = html if isinstance(html, str) else html.resolve().as_uri()
        page.goto(f'{url}?s=1&{query}&still&sound=0')
        page.wait_for_function('document.fonts.status === "loaded"')
        total = page.evaluate('''() => {
          const m = (document.querySelector('.slide .chrome span')?.textContent || '').match(/\\/\\s*(\\d+)/);
          return m ? Number(m[1]) : document.querySelectorAll('.slide').length;
        }''')
        frames = []
        for n in screens_arg(wanted, total):
            page.goto(f'{url}?s={n}&{query}&still&sound=0')
            page.wait_for_function('document.fonts.status === "loaded"')
            page.wait_for_timeout(400)
            path = folder / f'f{n:02d}.png'
            page.screenshot(path=str(path))
            frames.append(path)
        browser.close()
    return frames


def stitch(frames, out, seconds, fade):
    if len(frames) == 1:
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', str(seconds), '-i', str(frames[0])]
        graph = '[0:v]format=yuv420p[v]'
    else:
        cmd = ['ffmpeg', '-y', '-loglevel', 'error']
        for f in frames:
            cmd += ['-loop', '1', '-t', str(seconds + fade), '-i', str(f)]
        parts, last = [], '0:v'
        for i in range(1, len(frames)):
            offset = round(i * seconds, 3)
            label = f'x{i}'
            parts.append(f'[{last}][{i}:v]xfade=transition=fade:duration={fade}:offset={offset}[{label}]')
            last = label
        parts.append(f'[{last}]format=yuv420p[v]')
        graph = ';'.join(parts)
    cmd += ['-filter_complex', graph, '-map', '[v]', '-r', '30', '-c:v', 'libx264', '-crf', '20',
            '-preset', 'medium', '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('html', help='готовая дека: файл, например out/wrapped.html, или адрес https://…')
    ap.add_argument('-o', '--output', type=Path, default=None)
    ap.add_argument('--screens', default='', help='номера экранов через запятую, по умолчанию все')
    ap.add_argument('--format', choices=('story', 'square'), default='story', help='story 1080×1920, square 1080×1080')
    ap.add_argument('--seconds', type=float, default=2.4, help='сколько держится каждый экран')
    ap.add_argument('--fade', type=float, default=0.4, help='длина растворения между экранами')
    args = ap.parse_args()
    web = args.html.startswith(('http://', 'https://'))
    if not web:
        args.html = Path(args.html)
        if not args.html.exists():
            raise SystemExit(f'нет файла {args.html}')
    elif not args.output:
        raise SystemExit('для адреса укажи -o файл.mp4')
    if not shutil.which('ffmpeg'):
        raise SystemExit('нужен ffmpeg: brew install ffmpeg или пакет ffmpeg вашей системы')
    out = args.output or Path(args.html).with_name(args.html.stem + ('-square' if args.format == 'square' else '-reel') + '.mp4')
    with tempfile.TemporaryDirectory() as tmp:
        frames = capture(args.html, Path(tmp), args.format, args.screens)
        stitch(frames, out, args.seconds, args.fade)
    seconds = round(len(frames) * args.seconds + args.fade, 1)
    print(f'{out} · {len(frames)} экранов · {seconds} с · {out.stat().st_size / 1e6:.1f} МБ')


if __name__ == '__main__':
    sys.exit(main())
