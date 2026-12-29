#!/usr/bin/env python3
"""Make our own Office test documents (Apache-2.0, like the rest of this repo).

Writes the eight files listed in FILES to docparse/data/test_files/. The text,
the picture and the XML are written here from scratch; nothing is taken from
another project's test documents. Standard library only, and the same bytes on
every run.

    python3 docparse/data/make_test_files.py [output-dir]
"""
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.sax.saxutils import escape

XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
OOX = 'http://schemas.openxmlformats.org'
REL = f'{OOX}/officeDocument/2006/relationships'
CT = 'application/vnd.openxmlformats-officedocument'
W_NS = (f'xmlns:w="{OOX}/wordprocessingml/2006/main" xmlns:r="{REL}" '
        'xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
        'xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" mc:Ignorable="w14 w15"')
P_NS = f'xmlns:a="{OOX}/drawingml/2006/main" xmlns:r="{REL}" xmlns:p="{OOX}/presentationml/2006/main"'
WHEN = '2026-12-29T09:00:00Z'


# ── packaging ────────────────────────────────────────────────────────────

def write_zip(path, parts):
    with zipfile.ZipFile(path, 'w') as z:
        for name, data in parts.items():
            info = zipfile.ZipInfo(name, (2026, 12, 29, 9, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)


def rels(items):
    body = ''.join(f'<Relationship Id="{i}" Type="{t if "://" in t else REL + "/" + t}" Target="{target}"/>'
                   for i, t, target in items)
    return f'{XML}<Relationships xmlns="{OOX}/package/2006/relationships">{body}</Relationships>'


def package(main_part, title, overrides, parts):
    """Add the parts every Office file needs: content types, root rels, core properties."""
    types = {'/' + main_part[0]: main_part[1], '/docProps/core.xml':
             'application/vnd.openxmlformats-package.core-properties+xml', **overrides}
    ct = (f'{XML}<Types xmlns="{OOX}/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Default Extension="png" ContentType="image/png"/>'
          + ''.join(f'<Override PartName="{p}" ContentType="{t}"/>' for p, t in types.items()) + '</Types>')
    core = (f'{XML}<cp:coreProperties xmlns:cp="{OOX}/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{escape(title)}</dc:title><dc:creator>AILANG Demos</dc:creator>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{WHEN}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{WHEN}</dcterms:modified></cp:coreProperties>')
    root = rels([('rId1', 'officeDocument', main_part[0]),
                 ('rId2', f'{OOX}/package/2006/relationships/metadata/core-properties', 'docProps/core.xml')])
    return {'[Content_Types].xml': ct, '_rels/.rels': root, 'docProps/core.xml': core, **parts}


def png(width=160, height=90):
    """A small picture of our own: a sun over two hills."""
    rows = b''
    for y in range(height):
        row = b''
        for x in range(width):
            if (x - 120) ** 2 + (y - 25) ** 2 < 180:
                row += bytes((245, 158, 11))
            elif y > 55 + ((x - 50) / 9) ** 2 / 2 or y > 62 + ((x - 120) / 8) ** 2 / 2:
                row += bytes((49, 110, 82))
            else:
                row += bytes((214, 232, 245))
        rows += b'\0' + row

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


# ── Word ─────────────────────────────────────────────────────────────────

def run(text, tag='w:t'):
    return f'<w:r><{tag} xml:space="preserve">{escape(text)}</{tag}></w:r>'


def para(content, style=None):
    if not content.startswith('<'):
        content = run(content)
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
    return f'<w:p>{ppr}{content}</w:p>'


def cell(text, props=''):
    return f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/>{props}</w:tcPr>{para(run(text)) if text else "<w:p/>"}</w:tc>'


def table(rows, header=False, columns=None):
    """rows: lists of text or (text, cell properties)."""
    borders = ''.join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                      for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
    columns = columns or len(rows[0])
    look = f'<w:tblLook w:firstRow="{int(header)}" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>'
    out = (f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{borders}</w:tblBorders>{look}</w:tblPr>'
           '<w:tblGrid>' + '<w:gridCol w:w="1500"/>' * columns + '</w:tblGrid>')
    for i, row in enumerate(rows):
        head = '<w:trPr><w:tblHeader/></w:trPr>' if header and i < int(header) else ''
        out += f'<w:tr>{head}' + ''.join(cell(*c) if isinstance(c, tuple) else cell(c) for c in row) + '</w:tr>'
    return out + '</w:tbl>'


STYLES = (f'{XML}<w:styles {W_NS}>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="32"/></w:rPr></w:style></w:styles>')


def word(title, body, extra=None, sect=''):
    """extra: {part name: (relationship type, content type or None, data)}."""
    extra = {'styles.xml': ('styles', f'{CT}.wordprocessingml.styles+xml', STYLES), **(extra or {})}
    links, overrides, parts = [], {}, {}
    for i, (name, (kind, ctype, data)) in enumerate(extra.items(), 1):
        links.append((f'rId{i}', kind, name))
        parts['word/' + name] = data
        if ctype:
            overrides['/word/' + name] = ctype
    ids = {name: rid for rid, _, name in links}
    for name, rid in ids.items():
        body, sect = body.replace(f'@{name}@', rid), sect.replace(f'@{name}@', rid)
    doc = (f'{XML}<w:document {W_NS}><w:body>{body}<w:sectPr>{sect}<w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/>'
           '</w:sectPr></w:body></w:document>')
    return package(('word/document.xml', f'{CT}.wordprocessingml.document.main+xml'), title, overrides,
                   {'word/document.xml': doc, 'word/_rels/document.xml.rels': rels(links), **parts})


def tables_docx():
    """Three tables: with a header row, without one, and with an empty header row."""
    return word('Workshop bookings', ''.join([
        para('Workshop bookings', 'Heading1'),
        para('Spring programme, with a header row:'),
        table([['Workshop', 'Tutor', 'Places', 'Level'],
               ['Bread baking', 'Ines Falk', '12', 'Beginner'],
               ['Bicycle repair', 'Tomas Reed', '8', 'Intermediate'],
               ['Bookbinding', 'Priya Lund', '6', 'Beginner']], header=1),
        para('Rooms, without a header row:'),
        table([['Kitchen', 'Ground floor', '14 seats'], ['Workshop', 'Basement', '10 seats']]),
        para('Materials, with an empty header row:'),
        table([['', ''], ['Flour', '20 kg'], ['Linen thread', '4 reels']], header=1),
        para('Tutors confirm the numbers one week before each date.')]))


def header_rowspan_docx():
    """A 10 x 6 table: two header rows, cells merged down and one merged across."""
    start, more = '<w:vMerge w:val="restart"/>', '<w:vMerge/>'
    rows = [[('Station', start), ('Date', start), ('Tide height in metres', '<w:gridSpan w:val="3"/>'), ('Checked by', start)],
            [('', more), ('', more), 'Low', 'High', 'Range', ('', more)]]
    readings = [('North Quay', [(4, 0.6, 3.9), (5, 0.7, 4.0), (6, 0.9, 4.2), (7, 1.0, 4.4)], 'Mara'),
                ('Mill Creek', [(4, 0.4, 3.1), (5, 0.5, 3.3), (6, 0.6, 3.4), (7, 0.8, 3.6)], 'Oskar')]
    for name, days, who in readings:
        for i, (day, low, high) in enumerate(days):
            merge = start if i == 0 else more
            rows.append([(name if i == 0 else '', merge), f'{day} May', f'{low:.1f}', f'{high:.1f}',
                         f'{high - low:.1f}', (who if i == 0 else '', merge)])
    return word('Tide readings', para('Tide readings from two made-up stations.')
                + table(rows, header=2, columns=6) + para('Readings are invented for this test.'))


def image_vml_docx():
    """A picture placed the old way (w:pict and v:imagedata), with a header and a footer."""
    pict = ('<w:r><w:pict><v:shape id="hills" type="#_x0000_t75" style="width:160pt;height:90pt" alt="Sun over two hills">'
            '<v:imagedata r:id="@media/hills.png@" o:title="Sun over two hills"/></v:shape></w:pict></w:r>')
    part = lambda tag, text: f'{XML}<w:{tag} {W_NS}>{para(text)}</w:{tag}>'
    return word('Legacy picture', para('Legacy picture', 'Heading1')
                + para('The picture below uses the older VML markup.') + para(pict)
                + para('Text continues after the picture.'),
                {'media/hills.png': ('image', None, png()),
                 'header1.xml': ('header', f'{CT}.wordprocessingml.header+xml', part('hdr', 'Field notes')),
                 'footer1.xml': ('footer', f'{CT}.wordprocessingml.footer+xml', part('ftr', 'Printed on recycled paper'))},
                '<w:headerReference w:type="default" r:id="@header1.xml@"/><w:footerReference w:type="default" r:id="@footer1.xml@"/>')


def comments_docx():
    """Five comments: plain, across two paragraphs, nested, and a reply."""
    begin = lambda i: f'<w:commentRangeStart w:id="{i}"/>'
    end = lambda i: f'<w:commentRangeEnd w:id="{i}"/><w:r><w:commentReference w:id="{i}"/></w:r>'
    body = ''.join([
        para(run('The library opens at ') + begin(0) + run('nine') + end(0) + run(' on weekdays.')),
        para(run('Members may borrow ') + begin(1) + run('six books at a time.')),
        para(run('Each loan lasts three weeks') + end(1) + run(' and can be renewed once.')),
        para(run('The ') + begin(2) + run('reading room on the ') + begin(3) + begin(4) + run('second floor')
             + end(3) + end(4) + run(' is quiet') + end(2) + run(' all day.'))])
    notes = [('Lena Holt', 'LH', 'Ten on Fridays, I think.'), ('Sam Okoro', 'SO', 'Is this still the limit?'),
             ('Lena Holt', 'LH', 'Say who the room is for.'), ('Sam Okoro', 'SO', 'It moved to the third floor.'),
             ('Lena Holt', 'LH', 'Thanks, I will correct it.')]
    comments = ''.join(
        f'<w:comment w:id="{i}" w:author="{a}" w:initials="{n}" w:date="2026-12-29T09:0{i}:00Z">'
        f'<w:p w14:paraId="0000A00{i}" w14:textId="77777777">{run(t)}</w:p></w:comment>' for i, (a, n, t) in enumerate(notes))
    replies = ''.join(f'<w15:commentEx w15:paraId="0000A00{i}"' + (' w15:paraIdParent="0000A003"' if i == 4 else '')
                      + ' w15:done="0"/>' for i in range(5))
    return word('Library notice', body, {
        'comments.xml': ('comments', f'{CT}.wordprocessingml.comments+xml', f'{XML}<w:comments {W_NS}>{comments}</w:comments>'),
        'commentsExtended.xml': ('http://schemas.microsoft.com/office/2011/relationships/commentsExtended',
                                 f'{CT}.wordprocessingml.commentsExtended+xml',
                                 f'{XML}<w15:commentsEx {W_NS}>{replies}</w15:commentsEx>')})


def track_changes_docx():
    """One moved sentence, one insertion and one deletion."""
    who = lambda i: f'w:id="{i}" w:author="Lena Holt" w:date="{WHEN}"'
    line = 'Bring a waterproof jacket.'
    moved_from = (f'<w:moveFromRangeStart {who(1)} w:name="move1"/><w:moveFrom {who(2)}>{run(line)}</w:moveFrom>'
                  '<w:moveFromRangeEnd w:id="1"/>')
    moved_to = (f'<w:moveToRangeStart {who(3)} w:name="move1"/><w:moveTo {who(4)}>{run(line)}</w:moveTo>'
                '<w:moveToRangeEnd w:id="3"/>')
    return word('Walk plan', ''.join([
        para('We meet at the old bridge.'), para(moved_from),
        para(run('The walk takes ') + f'<w:del {who(5)}>{run("two", "w:delText")}</w:del>'
             + f'<w:ins {who(6)}>{run("three")}</w:ins>' + run(' hours.')),
        para('Lunch is at the mill.'), para(moved_to)]))


def nested_sdt_docx():
    """Content controls inside content controls; no paragraph stands outside them."""
    sdt = lambda i, tag, inner: (f'<w:sdt><w:sdtPr><w:alias w:val="{tag}"/><w:tag w:val="{tag}"/><w:id w:val="{i}"/></w:sdtPr>'
                                 f'<w:sdtContent>{inner}</w:sdtContent></w:sdt>')
    return word('Nested content controls', sdt(101, 'form', para('Outer control, first line.')
                + sdt(102, 'details', para('Inner control, a line of its own.')
                      + sdt(103, 'note', para('Innermost control.'))) + para('Outer control, last line.')))


# ── PowerPoint ───────────────────────────────────────────────────────────

EMPTY_TREE = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
              '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def box(x, y, w, h, tag='a'):
    return f'<{tag}:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></{tag}:xfrm>'


def shape(i, name, runs, where, placeholder=None):
    """runs: one list of text runs for each paragraph."""
    ph = f'<p:ph type="{placeholder}"/>' if placeholder else ''
    text = ''.join('<a:p>' + ''.join(f'<a:r><a:rPr lang="en-GB"/><a:t>{escape(t)}</a:t></a:r>' for t in p) + '</a:p>' for p in runs)
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr{"" if ph else " txBox=" + chr(34) + "1" + chr(34)}/><p:nvPr>{ph}</p:nvPr></p:nvSpPr>'
            f'<p:spPr>{box(*where)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/>{text}</p:txBody></p:sp>')


def theme():
    colours = [('dk1', '1F2933'), ('lt1', 'FFFFFF'), ('dk2', '314352'), ('lt2', 'F4F1EC'), ('accent1', 'E73C17'),
               ('accent2', 'F59E0B'), ('accent3', '316E52'), ('accent4', '3B7EA1'), ('accent5', '8A5A9E'),
               ('accent6', '6B7280'), ('hlink', '1D4ED8'), ('folHlink', '6D28D9')]
    font = '<a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/>'
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    line = f'<a:ln w="9525">{fill}</a:ln>'
    return (f'{XML}<a:theme xmlns:a="{OOX}/drawingml/2006/main" name="Plain"><a:themeElements><a:clrScheme name="Plain">'
            + ''.join(f'<a:{n}><a:srgbClr val="{v}"/></a:{n}>' for n, v in colours)
            + f'</a:clrScheme><a:fontScheme name="Plain"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="Plain"><a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>{line * 3}</a:lnStyleLst>'
            f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def diagram():
    """A SmartArt list of three steps: data, layout, style and colour parts."""
    ns = f'xmlns:dgm="{OOX}/drawingml/2006/diagram" xmlns:a="{OOX}/drawingml/2006/main"'
    steps = ['Collect', 'Sort', 'Share']
    uid = 'urn:sunholo:ailang-demos:diagram/three-steps'
    empty = '<dgm:spPr/><dgm:t><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-GB"/></a:p></dgm:t>'
    points = ('<dgm:pt modelId="1" type="doc"><dgm:prSet loTypeId="' + uid + '" loCatId="list" qsTypeId="' + uid
              + '/style" qsCatId="simple" csTypeId="' + uid + '/colour" csCatId="accent1"/>' + empty + '</dgm:pt>')
    links = ''
    for i, text in enumerate(steps):
        n = 10 * (i + 1)
        points += (f'<dgm:pt modelId="{n}"><dgm:prSet/><dgm:spPr/><dgm:t><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-GB"/>'
                   f'<a:t>{text}</a:t></a:r></a:p></dgm:t></dgm:pt>'
                   f'<dgm:pt modelId="{n + 1}" type="parTrans" cxnId="{n + 3}"><dgm:prSet/>{empty}</dgm:pt>'
                   f'<dgm:pt modelId="{n + 2}" type="sibTrans" cxnId="{n + 3}"><dgm:prSet/>{empty}</dgm:pt>')
        links += (f'<dgm:cxn modelId="{n + 3}" srcId="1" destId="{n}" srcOrd="{i}" destOrd="0" '
                  f'parTransId="{n + 1}" sibTransId="{n + 2}"/>')
    data = f'{XML}<dgm:dataModel {ns}><dgm:ptLst>{points}</dgm:ptLst><dgm:cxnLst>{links}</dgm:cxnLst><dgm:bg/><dgm:whole/></dgm:dataModel>'
    layout = (f'{XML}<dgm:layoutDef {ns} uniqueId="{uid}"><dgm:title val="Three steps"/><dgm:desc val=""/>'
              '<dgm:catLst><dgm:cat type="list" pri="1000"/></dgm:catLst>'
              '<dgm:layoutNode name="steps"><dgm:varLst><dgm:dir/></dgm:varLst><dgm:alg type="lin"/>'
              f'<dgm:shape xmlns:r="{REL}" r:blip=""><dgm:adjLst/></dgm:shape><dgm:presOf/>'
              '<dgm:constrLst><dgm:constr type="w" for="ch" forName="step" refType="w"/>'
              '<dgm:constr type="h" for="ch" forName="step" refType="w" refFor="ch" refForName="step" fact="0.5"/></dgm:constrLst><dgm:ruleLst/>'
              '<dgm:forEach name="each" axis="ch" ptType="node"><dgm:layoutNode name="step"><dgm:varLst/><dgm:alg type="tx"/>'
              f'<dgm:shape xmlns:r="{REL}" type="rect" r:blip=""><dgm:adjLst/></dgm:shape><dgm:presOf axis="desOrSelf" ptType="node"/>'
              '<dgm:constrLst/><dgm:ruleLst/></dgm:layoutNode></dgm:forEach></dgm:layoutNode></dgm:layoutDef>')
    style = (f'{XML}<dgm:styleDef {ns} uniqueId="{uid}/style"><dgm:title val=""/><dgm:desc val=""/>'
             '<dgm:catLst><dgm:cat type="simple" pri="1000"/></dgm:catLst></dgm:styleDef>').replace(
             '</dgm:styleDef>', '<dgm:styleLbl name="node1"><dgm:scene3d><a:camera prst="orthographicFront"/>'
             '<a:lightRig rig="threePt" dir="t"/></dgm:scene3d><dgm:sp3d/><dgm:txPr/><dgm:style><a:lnRef idx="2"><a:scrgbClr r="0" g="0" b="0"/></a:lnRef>'
             '<a:fillRef idx="1"><a:scrgbClr r="0" g="0" b="0"/></a:fillRef><a:effectRef idx="0"><a:scrgbClr r="0" g="0" b="0"/></a:effectRef>'
             '<a:fontRef idx="minor"><a:schemeClr val="lt1"/></a:fontRef></dgm:style></dgm:styleLbl></dgm:styleDef>')
    accent = '<a:schemeClr val="accent1"/>'
    colour = (f'{XML}<dgm:colorsDef {ns} uniqueId="{uid}/colour"><dgm:title val=""/><dgm:desc val=""/>'
              '<dgm:catLst><dgm:cat type="accent1" pri="1000"/></dgm:catLst><dgm:styleLbl name="node1">'
              f'<dgm:fillClrLst>{accent}</dgm:fillClrLst><dgm:linClrLst><a:schemeClr val="lt1"/></dgm:linClrLst><dgm:effectClrLst/>'
              '<dgm:txLinClrLst/><dgm:txFillClrLst/><dgm:txEffectClrLst/></dgm:styleLbl></dgm:colorsDef>')
    return {'data1.xml': ('diagramData', data), 'layout1.xml': ('diagramLayout', layout),
            'quickStyle1.xml': ('diagramQuickStyle', style), 'colors1.xml': ('diagramColors', colour)}


def slides_pptx():
    """Four slides: bullets, separate text boxes, a table with a picture, and SmartArt."""
    title_at, body_at = (600000, 300000, 10900000, 1000000), (600000, 1500000, 10900000, 4500000)
    title = lambda text: shape(2, 'Title', [text if isinstance(text, list) else [text]], title_at, 'title')
    s1 = title('Community garden') + shape(3, 'Body', [
        ['Twelve raised beds and one greenhouse'], ['Who waters, and when?'],
        ['Seeds are shared – take what you need'], ['Open to everyone on Saturdays']], body_at, 'body')
    # Runs that hold only a space: a parser must not join the words around them.
    s2 = title(['How', ' ', 'water', ' ', 'gets', ' ', 'around']) + ''.join(
        shape(3 + i, f'Box {i + 1}', text, (600000 + 3700000 * i, 2000000, 3400000, 2200000)) for i, text in enumerate([
            [['ROOF'], ['Rain runs into ', 'two barrels']], [['BARRELS'], ['Hold ', '400 litres', ' in all']],
            [['BEDS'], ['Drip hose, ', 'twice a day']]]))
    rows = [['Crop', 'Planted', 'Ready'], ['Broad beans', 'March', 'June'], ['Kale', 'May', 'October']]
    cells = ''.join('<a:tr h="500000">' + ''.join(
        f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-GB"/><a:t>{c}</a:t></a:r></a:p></a:txBody><a:tcPr/></a:tc>'
        for c in row) + '</a:tr>' for row in rows)
    frame = lambda i, name, where, uri, inner: (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{i}" name="{name}"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
        f'{box(*where, tag="p")}<a:graphic><a:graphicData uri="{OOX}/drawingml/2006/{uri}">{inner}</a:graphicData></a:graphic></p:graphicFrame>')
    s3 = (title('Crops this year') + frame(3, 'Crops', (600000, 1600000, 6000000, 1500000), 'table',
          '<a:tbl><a:tblPr firstRow="1"/><a:tblGrid>' + '<a:gridCol w="2000000"/>' * 3 + f'</a:tblGrid>{cells}</a:tbl>')
          + '<p:pic><p:nvPicPr><p:cNvPr id="4" name="Picture" descr="Sun over two hills"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
          '<p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
          f'<p:spPr>{box(7200000, 1600000, 4000000, 2250000)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
    s4 = title('Three steps') + frame(3, 'Steps', body_at, 'diagram',
        f'<dgm:relIds xmlns:dgm="{OOX}/drawingml/2006/diagram" r:dm="rId2" r:lo="rId3" r:qs="rId4" r:cs="rId5"/>')
    dgm = diagram()
    links = [[], [], [('rId2', 'image', '../media/image1.png')],
             [(f'rId{i}', kind, f'../diagrams/{name}') for i, (name, (kind, _)) in enumerate(dgm.items(), 2)]]

    ml = f'{CT}.presentationml'
    overrides = {'/ppt/slideMasters/slideMaster1.xml': f'{ml}.slideMaster+xml', '/ppt/slideLayouts/slideLayout1.xml': f'{ml}.slideLayout+xml',
                 '/ppt/theme/theme1.xml': f'{CT}.theme+xml'}
    parts = {'ppt/media/image1.png': png(), 'ppt/theme/theme1.xml': theme()}
    for name, (kind, data) in dgm.items():
        parts[f'ppt/diagrams/{name}'] = data
        overrides[f'/ppt/diagrams/{name}'] = f'{CT}.drawingml.{kind}+xml'.replace('diagramQuickStyle', 'diagramStyle')
    for i, (body, extra) in enumerate(zip([s1, s2, s3, s4], links), 1):
        parts[f'ppt/slides/slide{i}.xml'] = (f'{XML}<p:sld {P_NS}><p:cSld><p:spTree>{EMPTY_TREE}{body}</p:spTree></p:cSld>'
                                             '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
        parts[f'ppt/slides/_rels/slide{i}.xml.rels'] = rels([('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml')] + extra)
        overrides[f'/ppt/slides/slide{i}.xml'] = f'{ml}.slide+xml'
    layout = title('Title') + shape(3, 'Body', [['Text']], body_at, 'body')
    parts['ppt/slideLayouts/slideLayout1.xml'] = (f'{XML}<p:sldLayout {P_NS} type="obj"><p:cSld name="Title and text"><p:spTree>{EMPTY_TREE}{layout}'
                                                  '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
    parts['ppt/slideLayouts/_rels/slideLayout1.xml.rels'] = rels([('rId1', 'slideMaster', '../slideMasters/slideMaster1.xml')])
    clr = ' '.join(f'{a}="{b}"' for a, b in [('bg1', 'lt1'), ('tx1', 'dk1'), ('bg2', 'lt2'), ('tx2', 'dk2')]
                   + [(f'accent{i}', f'accent{i}') for i in range(1, 7)] + [('hlink', 'hlink'), ('folHlink', 'folHlink')])
    parts['ppt/slideMasters/slideMaster1.xml'] = (
        f'{XML}<p:sldMaster {P_NS}><p:cSld><p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        f'<p:spTree>{EMPTY_TREE}{layout}</p:spTree></p:cSld><p:clrMap {clr}/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '<p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>')
    parts['ppt/slideMasters/_rels/slideMaster1.xml.rels'] = rels([('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'),
                                                                  ('rId2', 'theme', '../theme/theme1.xml')])
    parts['ppt/presentation.xml'] = (f'{XML}<p:presentation {P_NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
                                     '<p:sldIdLst>' + ''.join(f'<p:sldId id="{255 + i}" r:id="rId{i + 1}"/>' for i in range(1, 5))
                                     + '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    parts['ppt/_rels/presentation.xml.rels'] = rels([('rId1', 'slideMaster', 'slideMasters/slideMaster1.xml')]
                                                    + [(f'rId{i + 1}', 'slide', f'slides/slide{i}.xml') for i in range(1, 5)]
                                                    + [('rId6', 'theme', 'theme/theme1.xml')])
    return package(('ppt/presentation.xml', f'{ml}.presentation.main+xml'), 'Community garden', overrides, parts)


# ── Excel ────────────────────────────────────────────────────────────────

def workbook_xlsx():
    """Two sheets: text, numbers, true/false and a lone cell; then formulas with saved results."""
    strings = []

    def c(ref, value):
        if isinstance(value, bool):
            return f'<c r="{ref}" t="b"><v>{int(value)}</v></c>'
        if isinstance(value, tuple):
            return f'<c r="{ref}"><f>{value[0]}</f><v>{value[1]}</v></c>'
        if isinstance(value, str):
            if value not in strings:
                strings.append(value)
            return f'<c r="{ref}" t="s"><v>{strings.index(value)}</v></c>'
        return f'<c r="{ref}"><v>{value}</v></c>'

    ns = f'xmlns="{OOX}/spreadsheetml/2006/main"'
    sheet = lambda rows: f'{XML}<worksheet {ns}><sheetData>' + ''.join(
        f'<row r="{n}">' + ''.join(c('ABCDEF'[i] + str(n), v) for i, v in enumerate(values)) + '</row>'
        for n, values in rows) + '</sheetData></worksheet>'
    boats = sheet([(1, ['Boat', 'Seats', 'Harbour', 'Ready']), (2, ['Heron', 6, 'Westpool', True]),
                   (3, ['Curlew', 4, 'Eastness', False]), (4, ['Dunlin', 9, 'Westpool', True]), (7, ['A note on its own'])])
    totals = sheet([(1, ['Harbour', 'Boats', 'Seats']),
                    (2, ['Westpool', ('COUNTIF(Boats!C2:C4,A2)', 2), ('SUMIF(Boats!C2:C4,A2,Boats!B2:B4)', 15)]),
                    (3, ['Eastness', ('COUNTIF(Boats!C2:C4,A3)', 1), ('SUMIF(Boats!C2:C4,A3,Boats!B2:B4)', 4)]),
                    (4, ['Total', ('SUM(B2:B3)', 3), ('SUM(C2:C3)', 19)])])
    shared = f'{XML}<sst {ns} uniqueCount="{len(strings)}">' + ''.join(f'<si><t>{escape(s)}</t></si>' for s in strings) + '</sst>'
    book = (f'{XML}<workbook {ns} xmlns:r="{REL}"><sheets><sheet name="Boats" sheetId="1" r:id="rId1"/>'
            '<sheet name="Totals" sheetId="2" r:id="rId2"/></sheets></workbook>')
    ml = f'{CT}.spreadsheetml'
    return package(('xl/workbook.xml', f'{ml}.sheet.main+xml'), 'Boat list',
                   {'/xl/worksheets/sheet1.xml': f'{ml}.worksheet+xml', '/xl/worksheets/sheet2.xml': f'{ml}.worksheet+xml',
                    '/xl/sharedStrings.xml': f'{ml}.sharedStrings+xml'},
                   {'xl/workbook.xml': book, 'xl/worksheets/sheet1.xml': boats, 'xl/worksheets/sheet2.xml': totals,
                    'xl/sharedStrings.xml': shared,
                    'xl/_rels/workbook.xml.rels': rels([('rId1', 'worksheet', 'worksheets/sheet1.xml'),
                                                        ('rId2', 'worksheet', 'worksheets/sheet2.xml'),
                                                        ('rId3', 'sharedStrings', 'sharedStrings.xml')])})


FILES = {
    'tables.docx': tables_docx,
    'table_header_rowspan.docx': header_rowspan_docx,
    'image_vml.docx': image_vml_docx,
    'comments.docx': comments_docx,
    'track_changes_move.docx': track_changes_docx,
    'nested_sdt.docx': nested_sdt_docx,
    'garden_slides.pptx': slides_pptx,
    'boats.xlsx': workbook_xlsx,
}

if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'test_files'
    for name, make in FILES.items():
        write_zip(out / name, make())
        print(out / name)
