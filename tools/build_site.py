"""Build static reading pages and a complete application ZIP using stdlib only."""
from pathlib import Path
import hashlib
import html
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
FW = ROOT / "firmware/circuitpython"


def inline(text):
    pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)|`([^`]+)`|\*\*([^*]+)\*\*")
    result, cursor = [], 0
    for match in pattern.finditer(text):
        result.append(html.escape(text[cursor:match.start()]))
        label, url, code, bold = match.groups()
        if label is not None:
            if url.startswith(("https://", "http://", "#")) or not ":" in url:
                result.append('<a href="' + html.escape(url, quote=True) + '">' + html.escape(label) + '</a>')
            else:
                result.append(html.escape(label))
        elif code is not None:
            result.append('<code>' + html.escape(code) + '</code>')
        else:
            result.append('<strong>' + html.escape(bold) + '</strong>')
        cursor = match.end()
    result.append(html.escape(text[cursor:]))
    return ''.join(result)


def markdown(source):
    lines, output, index = source.splitlines(), [], 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if line.startswith('```'):
            code = []
            index += 1
            while index < len(lines) and not lines[index].startswith('```'):
                code.append(lines[index])
                index += 1
            output.append('<pre><code>' + html.escape('\n'.join(code)) + '</code></pre>')
        elif line.startswith('|'):
            rows = []
            while index < len(lines) and lines[index].startswith('|'):
                rows.append([cell.strip() for cell in lines[index].strip('|').split('|')])
                index += 1
            output.append('<table><thead><tr>' + ''.join('<th scope="col">' + inline(cell) + '</th>' for cell in rows[0]) + '</tr></thead><tbody>')
            output.extend('<tr>' + ''.join('<td>' + inline(cell) + '</td>' for cell in row) + '</tr>' for row in rows[2:])
            output.append('</tbody></table>')
            continue
        elif re.match(r'^#{1,3} ', line):
            marks, title = line.split(' ', 1)
            anchor = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
            output.append(f'<h{len(marks)} id="{anchor}">{inline(title)}</h{len(marks)}>')
        elif re.match(r'^(\d+\. |[-*] )', line):
            numbered = bool(re.match(r'^\d+\. ', line))
            tag, items = ('ol' if numbered else 'ul'), []
            pattern = r'^\d+\. ' if numbered else r'^[-*] '
            while index < len(lines) and re.match(pattern, lines[index]):
                items.append('<li>' + inline(re.sub(pattern, '', lines[index])) + '</li>')
                index += 1
            output.append('<' + tag + '>' + ''.join(items) + '</' + tag + '>')
            continue
        else:
            output.append('<p>' + inline(line) + '</p>')
        index += 1
    return '\n'.join(output)


def page(title, content):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} · CoryDora</title><link rel="stylesheet" href="styles.css"><link rel="stylesheet" href="polish.css"></head><body><header class="site-header"><a class="brand" href="./">CoryDora <span>Configurator</span></a><nav aria-label="Main navigation"><a href="./">Configurator</a><a href="blog.html">Build story</a><a href="guide.html">Setup</a><a href="https://github.com/0xCardinal/CoryDora">GitHub</a></nav></header><main class="article">{content}</main><footer>Original hardware by Balu and the CoryDora contributors. Fork and application extensions by 0xCardinal.</footer></body></html>'''


def build():
    downloads = SITE / 'downloads'
    downloads.mkdir(exist_ok=True)
    files = sorted(path for path in FW.rglob('*') if path.is_file() and '__pycache__' not in path.parts and not path.name.startswith('.'))
    manifest = {path.relative_to(FW).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    bundle = downloads / 'corydora-circuitpython.zip'
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(FW).as_posix())
        archive.write(ROOT / 'LICENSE-SOFTWARE', 'LICENSE-SOFTWARE')
        archive.writestr('SHA256SUMS.json', json.dumps(manifest, indent=2) + '\n')
        archive.writestr('INSTALL.txt', 'Back up CIRCUITPY. Copy these contents into its root, including lib/. Reconnect once to enable the data port. This is a CircuitPython application, not a UF2 image. Full instructions: https://0xcardinal.github.io/CoryDora/guide.html\n')
    (downloads / 'SHA256SUMS.json').write_text(json.dumps(manifest, indent=2) + '\n')
    for name in ('keymap.json', 'screen.json'):
        (downloads / name).write_bytes((FW / name).read_bytes())
    blog = markdown((ROOT / 'docs/blog.md').read_text())
    blog += '<h2>Complete application sources</h2><p>The following files match the application bundle built with this page. The source repository also includes the tests and the third-party display drivers.</p>'
    for path in files:
        if path.suffix == '.py' and 'lib' not in path.parts:
            blog += '<details><summary>' + html.escape(path.name) + '</summary><pre><code>' + html.escape(path.read_text()) + '</code></pre></details>'
    (SITE / 'blog.html').write_text(page('Solder, Debug, Bodge, Repeat.', blog))
    guide = markdown((ROOT / 'docs/getting-started.md').read_text())
    (SITE / 'guide.html').write_text(page('Setup and customization', guide))
    (SITE / '.nojekyll').write_text('')
    print('Built blog, setup guide, application ZIP, configuration downloads and SHA-256 manifest.')


if __name__ == '__main__':
    build()
