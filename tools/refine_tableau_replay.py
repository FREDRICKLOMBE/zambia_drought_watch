"""Arrange the replay dashboard in the Tableau workbook. Run from repository root."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

path = Path('data/tableau/zambia_drought_watch_dashboard.twb')
with path.open(encoding='utf-8', newline='') as source:
    xml = source.read()
match = re.search(r"<dashboard\b[^>]*name=['\"]2023-24 drought replay['\"][\s\S]*?</dashboard>", xml)
if not match:
    raise ValueError('Replay dashboard not found')
block = match.group()
zones_match = re.search(r'<zones>[\s\S]*?</zones>', block)
zones = ET.fromstring(zones_match.group())
leaves = {int(z.get('id')): z for z in zones.iter('zone') if z.get('id') and len(z.findall('zone')) == 0}
required = [3, 9, 10, 12, 14, 8, 11, 13, 15, 16, 17]
if not all(i in leaves for i in required):
    raise ValueError('Unexpected replay layout')

def container(parent, ident, kind, x, y, w, h, **extra):
    return ET.SubElement(parent, 'zone', {'id': str(ident), 'type-v2': kind,
        'x': str(x), 'y': str(y), 'w': str(w), 'h': str(h), **extra})

def place(parent, ident, x, y, w, h):
    z = leaves[ident]
    for key in ('fixed-size', 'is-fixed'):
        z.attrib.pop(key, None)
    z.attrib.update(x=str(x), y=str(y), w=str(w), h=str(h))
    parent.append(z)

out = ET.Element('zones')
root = container(out, 4, 'layout-basic', 0, 0, 100000, 100000)
place(root, 3, 0, 0, 44000, 53000)
place(root, 9, 44000, 0, 39000, 53000)
for ident, y, h in [(16,0,6500),(17,6500,6500),(8,13000,11000),(11,24000,5000),(13,29000,8000),(15,37000,10000)]:
    place(root, ident, 83000, y, 17000, h)
for ident, x, w in [(10,0,50000),(12,50000,25000),(14,75000,25000)]:
    place(root, ident, x, 53000, w, 47000)

ET.indent(out, space='  ', level=3)
replacement = ET.tostring(out, encoding='unicode').replace('"', "'").replace('\n', '\r\n')
block = block[:zones_match.start()] + replacement + block[zones_match.end():]
block = re.sub(r'<size\b[^>]*/>', "<size maxheight='900' maxwidth='1440' minheight='900' minwidth='1440' sizing-mode='fixed' />", block, count=1)
block = re.sub(r'<devicelayouts>[\s\S]*?</devicelayouts>', '', block, count=1)
xml = xml[:match.start()] + block + xml[match.end():]
with path.open('w', encoding='utf-8', newline='') as target:
    target.write(xml)
