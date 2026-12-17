#!/usr/bin/env python3
"""Turn an email draft (markdown) into Gmail-pasteable HTML plus a plain-text fallback.

Usage: python3 md_to_gmail.py <draft.md> <out_dir> [name]

The draft may carry a header above the first '---' line (drop it) and a private
'### Note for Divyanshu' section after the last '---' (drop it). Only the
sendable body goes into the output.
"""
import re
import sys
from pathlib import Path

import markdown

QUOTE = ('<blockquote style="margin:8px 0;padding:4px 12px;'
         'border-left:3px solid #999;color:#444;background:#f6f6f6">')
STYLES = {
    '<blockquote>': QUOTE,
    '<p>': '<p style="margin:6px 0">',
    '<ul>': '<ul style="margin:4px 0 8px 0">',
    '<ol>': '<ol style="margin:4px 0 8px 0">',
    '<table>': '<table style="border-collapse:collapse;margin:8px 0;font-size:13px">',
    '<th>': '<th style="border:1px solid #bbb;padding:3px 8px;background:#eee;text-align:left">',
    '<td>': '<td style="border:1px solid #ccc;padding:3px 8px;vertical-align:top">',
}


def sendable_body(text: str) -> str:
    if '\n---\n' in text:
        text = text.split('\n---\n', 1)[1]
    text = re.split(r'\n---\n+### Note for Divyanshu', text)[0]
    text = text.split('### Note for Divyanshu')[0]
    return text.strip()


def main() -> None:
    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    name = sys.argv[3] if len(sys.argv) > 3 else src.stem
    out.mkdir(parents=True, exist_ok=True)

    body = sendable_body(src.read_text())
    # markdown needs a blank line before a list, inside or outside a quote
    body = re.sub(r'(^> [^\n-][^\n]*\n)(> - )', r'\1>\n\2', body, flags=re.M)
    body = re.sub(r'(^[^\n>-][^\n]*\n)(- )', r'\1\n\2', body, flags=re.M)

    html = markdown.markdown(body, extensions=['tables'])
    # alignment attrs from the tables extension: keep them, but add the cell styles
    html = re.sub(r'<(th|td) style="text-align: (\w+);">', r'<\1 style="border:1px solid #ccc;padding:3px 8px;text-align:\2">', html)
    for a, b in STYLES.items():
        html = html.replace(a, b)
    page = (
        '<!doctype html><html><head><meta charset="utf-8">'
        f'<title>{name}</title></head>'
        '<body style="font-family:Arial,sans-serif;font-size:14px;'
        'line-height:1.45;max-width:820px;margin:20px">\n'
        '<p style="color:#b00;font-size:12px">Select all (Ctrl+A), copy (Ctrl+C), '
        'paste into the Gmail reply. Delete this line after pasting.</p>\n'
        f'{html}\n</body></html>'
    )
    (out / f'{name}.html').write_text(page)
    (out / f'{name}.txt').write_text(re.sub(r'\*\*(.+?)\*\*', r'\1', body) + '\n')
    print(out / f'{name}.html')
    print(out / f'{name}.txt')


if __name__ == '__main__':
    main()
