"""Typeset paper/main.tex as a two-column IEEE-style PDF with ReportLab (no TeX installation needed).

    python paper/build_pdf.py
It understands the small LaTeX subset used in main.tex. The authoritative source is main.tex; compile that
with IEEEtran for the final submission. This PDF is a preview of the same text, tables and figures."""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, FrameBreak, Frame, Image, KeepTogether, NextPageTemplate, PageTemplate, Paragraph, Spacer, Table, TableStyle

HERE = Path(__file__).parent
FD = "/usr/share/fonts/truetype/liberation/"
pdfmetrics.registerFont(TTFont("Serif", FD + "LiberationSerif-Regular.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Bold", FD + "LiberationSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Italic", FD + "LiberationSerif-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Serif-BoldItalic", FD + "LiberationSerif-BoldItalic.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold", italic="Serif-Italic", boldItalic="Serif-BoldItalic")

COLW = 3.5 * inch
GUT = 0.25 * inch
LM = (letter[0] - 2 * COLW - GUT) / 2
TM = BM = 0.75 * inch

BODY = ParagraphStyle("body", fontName="Serif", fontSize=9.6, leading=11.4, alignment=TA_JUSTIFY, firstLineIndent=0.17 * inch, spaceAfter=0)
BODY0 = ParagraphStyle("body0", parent=BODY, firstLineIndent=0)
ABS = ParagraphStyle("abs", parent=BODY, fontName="Serif-Bold", fontSize=9, leading=10.6, firstLineIndent=0)
H1 = ParagraphStyle("h1", fontName="Serif", fontSize=9.6, leading=11.5, alignment=TA_CENTER, spaceBefore=8, spaceAfter=4)
H2 = ParagraphStyle("h2", fontName="Serif-Italic", fontSize=9.6, leading=11.5, alignment=TA_LEFT, spaceBefore=5, spaceAfter=2)
TITLE = ParagraphStyle("title", fontName="Serif", fontSize=19, leading=22, alignment=TA_CENTER, spaceAfter=10)
AUTH = ParagraphStyle("auth", fontName="Serif", fontSize=10, leading=12, alignment=TA_CENTER)
CAP = ParagraphStyle("cap", fontName="Serif", fontSize=8.2, leading=9.6, alignment=TA_CENTER, spaceBefore=3, spaceAfter=5)
TCAP = ParagraphStyle("tcap", fontName="Serif", fontSize=8.2, leading=9.6, alignment=TA_CENTER, spaceBefore=4, spaceAfter=3)
CELL = ParagraphStyle("cell", fontName="Serif", fontSize=7.8, leading=9, alignment=TA_LEFT)
REF = ParagraphStyle("ref", fontName="Serif", fontSize=8, leading=9.3, alignment=TA_JUSTIFY, leftIndent=0.26 * inch, firstLineIndent=-0.26 * inch, spaceAfter=1.5)
ITEM = ParagraphStyle("item", parent=BODY, firstLineIndent=0, leftIndent=0.22 * inch, bulletIndent=0.04 * inch)

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
GREEK = {"lambda": "λ", "theta": "θ", "tau": "τ", "delta": "δ", "rho": "ρ", "varepsilon": "ε", "omega": "ω", "phi": "φ", "Sigma": "Σ", "sigma": "σ", "sum": "Σ"}
SYMS = {r"\geq": "≥", r"\ge": "≥", r"\leq": "≤", r"\le": "≤", r"\times": "×", r"\approx": "≈", r"\in": " in ", r"\mathbb{R}": "R", r"\lVert": "‖", r"\rVert": "‖", r"\dots": "…", r"\ldots": "…",
        r"\forall": "for all ", r"\exists": "there exists ", r"\max": "max", r"\min": "min", r"\cdot": "·", r"\quad": "  ", r"\,": " ", r"\;": " "}


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def math_inline(m: str) -> str:
    m = m.strip().replace("\\boldsymbol", "").replace("\\dot\\delta", "δ\u2032")
    m = re.sub(r"([_^])\\text\{([^{}]*)\}", r"\1{\2}", m)
    m = re.sub(r"\\text\{([^{}]*)\}", lambda x: "\u0001" + x.group(1) + "\u0002", m)
    m = re.sub(r"\\mathbf\{([^{}]*)\}", lambda x: "\u0003" + x.group(1) + "\u0004", m)
    m = re.sub(r"\\tfrac(\w)\{([^{}]*)\}", r"\1/\2", m)
    m = re.sub(r"\\tfrac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", m)
    for k in sorted(SYMS, key=len, reverse=True):
        m = m.replace(k, SYMS[k])
    for k, v in GREEK.items():
        m = re.sub(r"\\" + k + r"(?![A-Za-z])", v, m)
    m = re.sub(r"\\(?:big|Big|bigg|left|right)(?![A-Za-z])", "", m)
    m = m.replace("\\{", "{").replace("\\}", "}").replace("\\", "")
    m = esc(m)
    m = re.sub(r"_\{([^{}]*)\}", r"<sub>\1</sub>", m)
    m = re.sub(r"_(\w)", r"<sub>\1</sub>", m)
    m = re.sub(r"\^\{([^{}]*)\}", r"<super>\1</super>", m)
    m = re.sub(r"\^(\w)", r"<super>\1</super>", m)
    m = m.replace("{", "").replace("}", "")
    # italic variable letters, upright for \text{} and bold for \mathbf{}
    out = ["<i>"]
    for ch in m:
        if ch == "\u0001":
            out.append("</i>")
        elif ch == "\u0002":
            out.append("<i>")
        elif ch == "\u0003":
            out.append("</i><b>")
        elif ch == "\u0004":
            out.append("</b><i>")
        else:
            out.append(ch)
    out.append("</i>")
    s = "".join(out)
    return s.replace("<i></i>", "")


def braced(text: str, cmd: str) -> str:
    """Contents of the first {...} group after cmd, with nested braces balanced."""
    i = text.index(cmd) + len(cmd)
    while text[i] != "{":
        i += 1
    depth, j = 0, i
    while True:
        depth += text[j] == "{"
        depth -= text[j] == "}"
        j += 1
        if depth == 0:
            return text[i + 1:j - 1]


class Doc:
    def __init__(self, tex: str):
        t = re.sub(r"(?<!\\)%.*", "", tex)
        t = t.replace("{table*}", "{table}")  # the preview has one column; main.tex keeps table* for IEEEtran
        self.t = t
        self.bib = re.findall(r"\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})", t, re.S)
        self.bibnum = {k: i + 1 for i, (k, _) in enumerate(self.bib)}
        self.labels = {}
        self._number_labels()
        self.eqn = 0

    def _number_labels(self):
        body = self.t[self.t.index("\\maketitle"):]
        sec = tab = fig = 0
        for m in re.finditer(r"\\section\{[^}]*\}\s*\\label\{([^}]+)\}|\\begin\{(table|figure)\}(?:.*?)\\label\{([^}]+)\}|\\section\{[^}]*\}", body, re.S):
            if m.group(1):
                sec += 1
                self.labels[m.group(1)] = ROMAN[sec - 1]
            elif m.group(2) == "table":
                tab += 1
                self.labels[m.group(3)] = ROMAN[tab - 1]
            elif m.group(2) == "figure":
                fig += 1
                self.labels[m.group(3)] = str(fig)
            else:
                sec += 1

    def inline(self, s: str) -> str:
        s = s.strip()
        s = re.sub(r"\\IEEEauthorblock.*?\{", "", s)
        # math first (protect with placeholders)
        maths = []

        def keep(m):
            maths.append(math_inline(m.group(1)))
            return f"\u0010{len(maths) - 1}\u0011"

        s = re.sub(r"\$([^$]+)\$", keep, s)
        s = s.replace("\\%", "\u0012").replace("\\&", "\u0013").replace("\\_", "_").replace("\\textquotesingle", "'")
        s = esc(s)
        s = re.sub(r"\\emph\{([^{}]*)\}", r"<i>\1</i>", s)
        s = re.sub(r"\\textit\{([^{}]*)\}", r"<i>\1</i>", s)
        s = re.sub(r"\\textbf\{([^{}]*)\}", r"<b>\1</b>", s)
        s = re.sub(r"\\url\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\cite\{([^}]+)\}", lambda m: "[" + ", ".join(str(self.bibnum[k.strip()]) for k in m.group(1).split(",")) + "]", s)
        s = re.sub(r"(Table|Fig\.|Figure|Section)~\\ref\{([^}]+)\}", lambda m: ("Fig." if m.group(1) in ("Fig.", "Figure") else m.group(1)) + "\u00a0" + self.labels[m.group(2)], s)
        s = re.sub(r"\\ref\{([^}]+)\}", lambda m: self.labels[m.group(1)], s)
        s = s.replace("``", "\u201c").replace("''", "\u201d").replace("---", "\u2014").replace("--", "\u2013").replace("~", "\u00a0")
        s = s.replace("\\\\", "<br/>").replace("\\ ", " ").replace("\\@", "")
        s = re.sub(r"\\(?:ddot|dot)\{?(\w)\}?", r"\1", s)
        s = s.replace('\\"o', "ö").replace("\\\"o", "ö").replace("\\'e", "é")
        s = re.sub(r"\{\\\"o\}", "ö", s)
        s = s.replace("P\\\"opper", "Pöpper").replace("Sch\\\"olkopf", "Schölkopf").replace("\\\"", "")
        s = re.sub(r"\\[a-zA-Z]+\*?", "", s)
        s = s.replace("{", "").replace("}", "")
        s = s.replace("\u0012", "%").replace("\u0013", "&amp;")
        s = re.sub(r"\u0010(\d+)\u0011", lambda m: maths[int(m.group(1))], s)
        return re.sub(r"\s+", " ", s).strip()

    def equation(self, expr: str):
        self.eqn += 1
        e = re.sub(r"\s+", " ", expr.strip())
        e = e.replace("\\text{", "\\mathrm{").replace("\\tfrac", "\\frac").replace("\\big", "").replace("\\Big", "").replace("\\lVert", "\\Vert").replace("\\rVert", "\\Vert")
        e = e.replace("\\mathbf{1}", "\\mathbf{1}").replace("\\,", "\\ ").replace("\\ \\ ", "\\ ")
        e = re.sub(r"\\mathbb\{1\}", "1", e)
        e = e.replace("\\boldsymbol", "")
        e = re.sub(r"\\le(?![A-Za-z])", r"\\leq", e)
        e = re.sub(r"\\ge(?![A-Za-z])", r"\\geq", e)
        e = re.sub(r"\\dot\\(\w+)", r"\\dot{\\\1}", e)
        parts = [e]
        for attempt in range(2):
            img = self._eq_png(parts)
            if img[1] <= COLW - 0.4 * inch or attempt:
                break
            cut = e.find(",", len(e) // 2)  # split a long line at a comma near the middle
            parts = [e[: cut + 1], "\\quad " + e[cut + 1:]] if cut > 0 else [e]
        name, w, h = img
        im = Image(name, width=w, height=h)
        t = Table([[im, Paragraph(f"({self.eqn})", ParagraphStyle("eq", fontName="Serif", fontSize=9.6, alignment=2))]], colWidths=[COLW - 0.38 * inch, 0.38 * inch])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (0, 0), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        return t

    def _eq_png(self, parts):
        n = len(parts)
        fig = plt.figure(figsize=(3.4, 0.28 * n + 0.1))
        for i, p in enumerate(parts):
            fig.text(0.5, 1 - (i + 0.55) / n, f"${p}$", ha="center", va="center", fontsize=9.5)
        name = str(HERE / f"figs/_eq{self.eqn}_{n}.png")
        fig.savefig(name, dpi=300, bbox_inches="tight", pad_inches=0.03, facecolor="white")
        plt.close(fig)
        from PIL import Image as PI

        w, h = PI.open(name).size
        return name, w / 300 * inch, h / 300 * inch

    def table(self, block: str):
        cap = braced(block, "\\caption")
        spec = re.search(r"\\begin\{tabular\}\{@\{\}(.*?)@\{\}\}", block, re.S).group(1)
        body = re.search(r"\\begin\{tabular\}\{.*?\}\s*\n(.*?)\\end\{tabular\}", block, re.S).group(1)
        widths = []
        for m in re.finditer(r"p\{([\d.]+)cm\}|([lcr])", spec):
            widths.append(float(m.group(1)) / 2.54 * inch if m.group(1) else None)
        rows, rules = [], []
        for line in re.split(r"\\\\", body):
            line = line.strip()
            tops = [r for r in ("\\toprule", "\\midrule", "\\bottomrule") if r in line]
            line = re.sub(r"\\(toprule|midrule|bottomrule)", "", line).strip()
            rules.append(tops)
            if line:
                rows.append((len(rows), tops, [c.strip() for c in line.split("&")]))
        data = [[Paragraph(self.inline(c), CELL if i else ParagraphStyle("hd", parent=CELL, fontName="Serif-Bold")) for c in cells] for i, _, cells in rows]
        ncol = len(data[0])
        fixed = sum(w for w in widths if w)
        free = [i for i, w in enumerate(widths) if not w]
        total = COLW
        cw = [(w if w else (total - fixed) / max(1, len(free))) for w in widths]
        sc = total / sum(cw)
        cw = [c * sc for c in cw]
        style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]
        for i, tops, _ in rows:
            if "\\toprule" in tops:
                style.append(("LINEABOVE", (0, i), (-1, i), 0.9, colors.black))
            if "\\midrule" in tops:
                style.append(("LINEABOVE", (0, i), (-1, i), 0.5, colors.black))
        # a rule written after the last row belongs below it
        if "\\bottomrule" in body:
            style.append(("LINEBELOW", (0, len(rows) - 1), (-1, len(rows) - 1), 0.9, colors.black))
        # booktabs puts \midrule on the line that follows the previous row's \\ ; first midrule precedes row 1
        t = Table(data, colWidths=cw, style=TableStyle(style), hAlign="CENTER")
        num = self.labels[re.search(r"\\label\{([^}]+)\}", block).group(1)]
        return KeepTogether([Paragraph(f"TABLE {num}<br/>" + self.inline(cap).upper(), TCAP), t, Spacer(1, 6)])

    def figure(self, block: str):
        cap = braced(block, "\\caption")
        f = re.search(r"\\includegraphics\[width=([\d.]+)\\columnwidth\]\{([^}]+)\}", block)
        from PIL import Image as PI

        path = HERE / f.group(2)
        w, h = PI.open(path).size
        W = float(f.group(1)) * COLW
        num = self.labels[re.search(r"\\label\{([^}]+)\}", block).group(1)]
        return KeepTogether([Image(str(path), width=W, height=W * h / w), Paragraph(f"Fig. {num}. " + self.inline(cap), CAP)])

    def build(self, out: Path):
        t = self.t
        title = self.inline(re.search(r"\\title\{(.*?)\}\s*\\author", t, re.S).group(1))
        auths = re.findall(r"\\IEEEauthorblockN\{([^}]*)\}\s*\\IEEEauthorblockA\{(.*?)\}\s*(?=\\and|\})", t, re.S)
        story = [Paragraph(title, TITLE)]
        cells = []
        for n, a in auths:
            a = re.sub(r"\\textit\{([^}]*)\}", r"<i>\1</i>", a).replace("\\\\", "<br/>")
            cells.append(Paragraph(f"{n}<br/>{self.inline(a) if '<i>' not in a else a}", AUTH))
        at = Table([cells], colWidths=[COLW] * len(cells) if len(cells) > 1 else [2 * COLW])
        at.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [at, FrameBreak()]
        abs_ = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", t, re.S).group(1)
        story.append(Paragraph("<i>Abstract</i>\u2014" + self.inline(abs_), ABS))
        kw = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", t, re.S).group(1)
        story.append(Spacer(1, 4))
        story.append(Paragraph("<i>Index Terms</i>\u2014" + self.inline(kw), ABS))
        body = t[t.index("\\section{Introduction}"): t.index("\\begin{thebibliography}")]
        sec_i = sub_i = 0
        pos = 0
        pattern = re.compile(r"\\section\*\{([^}]*)\}|\\section\{([^}]*)\}|\\subsection\{([^}]*)\}|\\begin\{(table|figure|equation|enumerate|itemize)\}(.*?)\\end\{\4\}", re.S)
        buf = []
        first = True

        def flush():
            nonlocal first
            txt = " ".join(buf).strip()
            buf.clear()
            if not txt:
                return
            for para in re.split(r"\n\s*\n", txt):
                para = para.strip()
                if para:
                    story.append(Paragraph(self.inline(para), BODY0 if first else BODY))
                    first = False

        # split into paragraphs by blank lines while walking structure
        for m in pattern.finditer(body):
            seg = body[pos:m.start()]
            seg = re.sub(r"\\label\{[^}]*\}", "", seg)
            for para in re.split(r"\n\s*\n", seg):
                if para.strip():
                    story.append(Paragraph(self.inline(para), BODY0 if first else BODY))
                    first = False
            pos = m.end()
            if m.group(1) is not None:  # unnumbered section (Acknowledgment)
                story.append(Paragraph(m.group(1).upper(), H1))
                first = True
            elif m.group(2) is not None:
                sec_i += 1
                sub_i = 0
                story.append(Paragraph(f"{ROMAN[sec_i - 1]}.\u00a0{m.group(2).upper()}", H1))
                first = True
            elif m.group(3) is not None:
                sub_i += 1
                story.append(Paragraph(f"{chr(64 + sub_i)}.\u00a0{self.inline(m.group(3))}", H2))
                first = True
            else:
                kind = m.group(4)
                block = m.group(0)
                if kind == "table":
                    story.append(self.table(block))
                elif kind == "figure":
                    story.append(self.figure(block))
                elif kind == "equation":
                    story.append(self.equation(m.group(5)))
                else:
                    items = [i.strip() for i in re.split(r"\\item", m.group(5)) if i.strip()]
                    for n, it in enumerate(items, 1):
                        story.append(Paragraph(self.inline(it), ITEM, bulletText=(f"{n}." if kind == "enumerate" else "\u2022")))
        seg = re.sub(r"\\label\{[^}]*\}", "", body[pos:])
        for para in re.split(r"\n\s*\n", seg):
            if para.strip() and not para.strip().startswith("\\section*"):
                story.append(Paragraph(self.inline(para), BODY0 if first else BODY))
                first = False
        story.append(Paragraph("REFERENCES", H1))
        for k, txt in self.bib:
            story.append(Paragraph(f"[{self.bibnum[k]}]\u00a0" + self.inline(txt), REF))

        def footer(c, d):
            c.setFont("Serif", 8)
            c.drawCentredString(letter[0] / 2, 0.45 * inch, str(d.page))

        H = letter[1]
        title_h = 1.95 * inch
        f_title = Frame(LM, H - TM - title_h, 2 * COLW + GUT, title_h, id="t", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        ytop2 = H - TM - title_h
        f1 = Frame(LM, BM, COLW, ytop2 - BM, id="c1", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        f2 = Frame(LM + COLW + GUT, BM, COLW, ytop2 - BM, id="c2", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        g1 = Frame(LM, BM, COLW, H - TM - BM, id="d1", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        g2 = Frame(LM + COLW + GUT, BM, COLW, H - TM - BM, id="d2", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        doc = BaseDocTemplate(str(out), pagesize=letter, leftMargin=LM, rightMargin=LM, topMargin=TM, bottomMargin=BM,
                              title="A Ten-Layer Causal Detector for GNSS Spoofing on UAVs", author="")
        doc.addPageTemplates([PageTemplate(id="first", frames=[f_title, f1, f2], onPage=footer, autoNextPageTemplate="later"), PageTemplate(id="later", frames=[g1, g2], onPage=footer)])
        doc.build(story)


if __name__ == "__main__":
    Doc((HERE / "main.tex").read_text()).build(HERE / "paper_draft.pdf")
    print("wrote", HERE / "paper_draft.pdf")
