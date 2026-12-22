"""Build a focused Tableau replay workbook from the full project workbook."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

source = Path('data/tableau/zambia_drought_watch_dashboard.twb')
destination = Path('deliverables/Zambia_Drought_Watch_Replay.twb')
with source.open(encoding='utf-8', newline='') as f:
    xml = f.read()

def section(tag, transform):
    global xml
    pattern = rf'(<{tag}\b[^>]*>)([\s\S]*?)(</{tag}>)'
    xml, count = re.subn(pattern, lambda m: m[1] + transform(m[2]) + m[3], xml, count=1)
    if not count:
        raise ValueError(f'Missing {tag}')

names = {'2023-24 alert map', 'District history', '2023-24 follow-up ranking'}

def worksheets(body):
    def keep(m):
        name = m[1]
        if name not in names:
            return ''
        sheet = m[0]
        titles = {
            '2023-24 alert map': '<run>Crop alerts | </run><run>[Parameters].[Parameter 2252635260264449]</run><run> | Select a district</run>',
            '2023-24 follow-up ranking': '<run>District follow-up priority</run>',
            'District history': '<run>District rainfall history (mm)</run>',
        }
        sheet = re.sub(r'<title>[\s\S]*?</title>',
            lambda _: '<title><formatted-text>' + titles[name] + '</formatted-text></title>', sheet, count=1)
        if name == '2023-24 follow-up ranking':
            ds = 'federated.12egt4e1vsyrtb13y2tyw1k99zo5'
            sheet = re.sub(r'<rows>[\s\S]*?</rows>',
                f"<rows>([{ds}].[none:priority_rank:ok] / [{ds}].[none:district_name:nk])</rows>", sheet, count=1)
            sheet = re.sub(r'<cols\s*/>', f'<cols>[{ds}].[none:priority_level_rank:qk]</cols>', sheet, count=1)
            sheet = sheet.replace("<mark class='Automatic' />", "<mark class='Bar' />", 1)
            sheet = sheet.replace("<mark class='Bar' />", f"<mark class='Bar' />\r\n            <encodings><color column='[{ds}].[none:level:nk]' /></encodings>", 1)
        return sheet
    return re.sub(r"<worksheet\s+name='([^']+)'[\s\S]*?</worksheet>", keep, body)

section('worksheets', worksheets)

def dashboards(body):
    return re.sub(r"<dashboard\b[^>]*name='([^']+)'[\s\S]*?</dashboard>",
        lambda m: simplify_dashboard(m[0]) if m[1] == '2023-24 drought replay' else '', body)

def simplify_dashboard(block):
    m = re.search(r'<zones>[\s\S]*?</zones>', block)
    old = ET.fromstring(m[0])
    leaves = {z.get('id'): z for z in old.iter('zone') if not z.findall('zone')}
    out = ET.Element('zones')
    root = ET.SubElement(out, 'zone', {'id':'4','type-v2':'layout-basic','x':'0','y':'0','w':'100000','h':'100000'})
    for ident,x,y,w,h in [('3',0,0,79000,55000),('16',79000,0,21000,8000),
        ('17',79000,8000,21000,8000),('8',79000,16000,21000,14000),
        ('10',0,55000,55000,45000),('9',55000,55000,45000,45000)]:
        z = leaves[ident]
        for key in ('fixed-size','is-fixed'):
            z.attrib.pop(key, None)
        z.attrib.update(x=str(x),y=str(y),w=str(w),h=str(h))
        root.append(z)
    ET.indent(out, space='  ', level=3)
    return block[:m.start()] + ET.tostring(out,encoding='unicode').replace('"',"'").replace('\n','\r\n') + block[m.end():]

section('dashboards', dashboards)
def actions(body):
    def keep(m):
        if 'Map or list click shows district history' not in m[0]:
            return ''
        a = re.sub(r"<source dashboard='2023-24 drought replay' type='sheet'>[\s\S]*?</source>",
            "<source dashboard='2023-24 drought replay' type='sheet' worksheet='2023-24 alert map' />", m[0])
        return a.replace('2023-24 follow-up ranking,2023-24 alert map,2023-24 duration map,2023-24 severity map',
                         '2023-24 follow-up ranking,2023-24 alert map')
    return re.sub(r'<action\b[\s\S]*?</action>', keep, body)
section('actions', actions)

def windows(body):
    return re.sub(r"<window\b[^>]*class='([^']+)'[^>]*name='([^']+)'[\s\S]*?</window>",
        lambda m: m[0] if m[2] in names or m[2] == '2023-24 drought replay' else '', body)
section('windows', windows)
with destination.open('w',encoding='utf-8',newline='') as f:
    f.write(xml)
