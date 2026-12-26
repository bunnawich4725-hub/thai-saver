#!/usr/bin/env python3
"""Turns a made-up document into Word and PDF files with several PDF makers, which write Thai in different ways.
make.py MODULE OUT_FOLDER [maker ...]; needs python-docx, reportlab, fpdf2, typst, weasyprint, LibreOffice or Chrome for the maker asked for."""
import glob, html, importlib, os, re, subprocess, sys
FONT = next(iter(glob.glob("/usr/share/fonts/**/Loma.otf", recursive=True)), "")
TTF = next(iter(glob.glob("/usr/share/fonts/**/Garuda.ttf", recursive=True) + glob.glob("/usr/share/fonts/**/Loma.ttf", recursive=True) + glob.glob("/tmp/w/fonts/*.ttf")), "")


def page_html(doc, header="", css=""):
    out = []
    for b in doc:
        if b[0] == "h":
            out.append(f"<h{b[1]}>{html.escape(b[2])}</h{b[1]}>")
        elif b[0] == "p":
            out.append(f"<p>{html.escape(b[1])}</p>")
        elif b[0] == "l":
            out.append(f"<ul><li>{html.escape(b[1])}</li></ul>")
        else:
            rows = "".join("<tr>" + "".join(f"<{t}>{html.escape(c)}</{t}>" for c in r) + "</tr>" for i, r in enumerate(b[2]) for t in ["th" if not i else "td"])
            out.append(f"<p><b>{html.escape(b[1])}</b></p><table><thead>" + rows.replace("</tr>", "</tr></thead>", 1) + "</table>")
    return f"""<!DOCTYPE html><html lang="th"><meta charset="utf-8"><style>@page {{size: A4; margin: 22mm 20mm; @top-center {{content: "{header}"; font-size: 9pt}} @bottom-center {{content: "หน้า " counter(page); font-size: 9pt}}}}
body {{font-family: Loma, Sarabun, Thonburi, 'Leelawadee UI', Tahoma; font-size: 11pt; line-height: 1.6}} h1 {{font-size: 17pt}} h2 {{font-size: 13pt}} table {{border-collapse: collapse; width: 100%}} td, th {{border: 1px solid #555; padding: 3px 6px; text-align: left}} {css}</style><body>{''.join(out)}</body></html>"""


def docx_file(doc, path, header=""):
    import docx
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    d = docx.Document()
    for s in d.styles:
        if s.type == 1:
            s.font.name = "Loma"
            s.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:cs"), "Loma")
    d.sections[0].header.paragraphs[0].text = header
    r = d.sections[0].footer.paragraphs[0].add_run("หน้า ")
    for kind, text in ("begin", None), (None, "PAGE"), ("end", None):
        r = d.sections[0].footer.paragraphs[0].add_run()
        e = OxmlElement("w:fldChar" if kind else "w:instrText")
        if kind:
            e.set(qn("w:fldCharType"), kind)
        else:
            e.text = text
        r._r.append(e)
    for b in doc:
        if b[0] == "h":
            d.add_heading(b[2], b[1])
        elif b[0] == "p":
            d.add_paragraph(b[1])
        elif b[0] == "l":
            d.add_paragraph(b[1], style="List Bullet")
        else:
            d.add_paragraph().add_run(b[1]).bold = True
            t = d.add_table(len(b[2]), len(b[2][0]), style="Table Grid")
            for i, row in enumerate(b[2]):
                for k, c in enumerate(row):
                    t.cell(i, k).text = c
            d.add_paragraph()
    d.save(path)


def libre(src, out):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out, src], check=True, capture_output=True, timeout=120)


def chrome(text, path):
    exe = next(x for x in ("google-chrome", "chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") if subprocess.run(["which", x], capture_output=True).returncode == 0)
    src = path + ".html"
    open(src, "w", encoding="utf-8").write(text)
    subprocess.run([exe, "--headless", "--no-sandbox", f"--print-to-pdf={path}", "file://" + os.path.abspath(src)], check=True, capture_output=True, timeout=120)
    os.remove(src)


def typst_file(doc, path, header=""):
    import typst
    esc = lambda s: re.sub(r"([\\#*_$@<>\[\]`~=+/-])", r"\\\1", s)
    out = [f'#set page(paper: "a4", header: [{esc(header)}], footer: context [หน้า #counter(page).display()])\n#set text(font: "Loma", size: 11pt, lang: "th")\n#set par(justify: true)']
    for b in doc:
        if b[0] == "h":
            out.append("=" * b[1] + " " + esc(b[2]))
        elif b[0] == "p":
            out.append(esc(b[1]))
        elif b[0] == "l":
            out.append("- " + esc(b[1]))
        else:
            out.append(f"*{esc(b[1])}*\n\n#table(columns: {len(b[2][0])}, " + ", ".join(f"[{esc(c)}]" for r in b[2] for c in r) + ")")
    src = path + ".typ"
    open(src, "w", encoding="utf-8").write("\n\n".join(out))
    typst.compile(src, output=path, font_paths=[os.path.dirname(FONT)])
    os.remove(src)


def lab(doc, path, header=""):
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table
    pdfmetrics.registerFont(TTFont("T", TTF))
    st = lambda n, s: ParagraphStyle(n, fontName="T", fontSize=s, leading=s * 1.6, wordWrap="CJK", spaceAfter=6)
    flow = []
    for b in doc:
        if b[0] == "h":
            flow.append(Paragraph(html.escape(b[2]), st("h", 17 if b[1] == 1 else 13)))
        elif b[0] in "pl":
            flow.append(Paragraph(("• " if b[0] == "l" else "") + html.escape(b[1]), st("p", 11)))
        else:  # no lines around the cells
            flow += [Paragraph(html.escape(b[1]), st("p", 11)), Table(b[2], style=[("FONT", (0, 0), (-1, -1), "T", 11), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)], hAlign="LEFT"), Spacer(1, 10)]

    def foot(c, d):
        c.setFont("T", 9)
        c.drawCentredString(297, 30, f"หน้า {d.page}")
        c.drawCentredString(297, 810, header)
    SimpleDocTemplate(path).build(flow, onFirstPage=foot, onLaterPages=foot)


def fpdf_file(doc, path, header=""):
    from fpdf import FPDF

    class Paper(FPDF):
        def footer(self):
            self.set_y(-15)
            self.set_font("T", size=9)
            self.cell(0, 8, f"หน้า {self.page_no()}", align="C")

        def header(self):
            self.set_font("T", size=9)
            self.cell(0, 8, header, align="C", new_x="LMARGIN", new_y="NEXT")
    f = Paper()
    f.add_font("T", fname=TTF)
    f.add_page()
    for b in doc:
        f.set_font("T", size={1: 17, 2: 13}.get(b[1], 11) if b[0] == "h" else 11)
        if b[0] in "hpl":
            f.multi_cell(0, 9, ("- " if b[0] == "l" else "") + b[-1], wrapmode="CHAR", new_x="LMARGIN", new_y="NEXT", align="J" if b[0] == "p" else "L")
        else:
            f.multi_cell(0, 9, b[1], new_x="LMARGIN", new_y="NEXT", align="L")
            with f.table(first_row_as_headings=False) as t:
                for r in b[2]:
                    row = t.row()
                    for c in r:
                        row.cell(c)
            f.ln(4)
    f.output(path)


def make(name, out, makers):
    m = importlib.import_module(name)
    doc, header = m.DOC, getattr(m, "HEADER", m.DOC[0][2])
    os.makedirs(out, exist_ok=True)
    p = lambda k: os.path.join(out, f"{name}-{k}.pdf")
    for k in makers:
        if k == "word":
            docx_file(doc, os.path.join(out, name + ".docx"), header)
        elif k == "libre":
            src = os.path.join(out, f"{name}-libre.docx")
            docx_file(doc, src, header)
            libre(src, out)
            os.remove(src)
        elif k == "weasy":
            import weasyprint
            weasyprint.HTML(string=page_html(doc, header)).write_pdf(p(k))
        elif k == "chrome":
            chrome(page_html(doc, header), p(k))
        else:
            {"typst": typst_file, "lab": lab, "fpdf": fpdf_file}[k](doc, p(k), header)
        print(k, "ok")


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    make(sys.argv[1], sys.argv[2], sys.argv[3:] or ["word", "libre", "weasy", "typst", "lab", "fpdf"])
