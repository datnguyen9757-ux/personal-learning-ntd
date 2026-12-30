import io
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from . import stats as S

REPORTS = {"flights", "country", "airline", "time", "all"}
HDR = PatternFill("solid", fgColor="1F4E79")


def collect(db, f: S.Filters, report: str):
    q = S.flights_query(f).order_by(S.m.Flight.scheduled_at)
    rows = [dict(date=r.Flight.arrival_date, flight=r.Flight.flight_number, airline=r.airline or S.UNKNOWN,
                 origin=r.airport, city=r.city or S.UNKNOWN, country=r.country or S.UNKNOWN,
                 scheduled=r.Flight.scheduled_at, estimated=r.Flight.estimated_at, status=r.Flight.status or "",
                 source=r.Flight.source) for r in db.execute(q).all()]
    return dict(report=report, filters=f.describe(), summary=S.summary(db, f), countries=S.by_country(db, f),
                cities=S.by_city(db, f), airlines=S.by_airline(db, f), daily=S.timeseries(db, f, "day"),
                monthly=S.growth(S.timeseries(db, f, "month")), flights=rows, generated=datetime.now())


def _kpis(s):
    return [("Tổng chuyến bay", s["total_flights"]), ("Chuyến đã hủy (không tính vào tổng)", s["cancelled_flights"]), ("Chuyến bị hoãn (không tính vào tổng)", s["delayed_flights"]), ("Chuyến quốc tế (international)", s["international_flights"]),
            ("Chuyến chưa rõ quốc gia", s["unknown_country_flights"]), ("Số quốc gia", s["countries"]),
            ("Số thành phố", s["cities"]), ("Số hãng bay", s["airlines"]), ("Trung bình/ngày", s["avg_per_day"])]


def _sheet(wb, title, headers, rows, widths=None):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = HDR; c.alignment = Alignment(horizontal="center")
    for r in rows: ws.append(r)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 1)}"
    for i, h in enumerate(headers, 1):
        w = (widths or {}).get(i) or max(len(str(h)), *(len(str(r[i - 1])) for r in rows[:200])) + 3 if rows else len(str(h)) + 3
        ws.column_dimensions[get_column_letter(i)].width = min(w, 45)
    return ws


def build_xlsx(d: dict) -> bytes:
    rep = d["report"]; wb = Workbook(); ws = wb.active; ws.title = "Executive Summary"
    ws["A1"] = "Cam Ranh Flight Analytics — Báo cáo chuyến đến"; ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Tạo lúc: {d['generated']:%Y-%m-%d %H:%M}   |   Loại báo cáo: {rep}"
    if d["summary"]["has_sample"]: ws["A3"] = "⚠ CSDL chứa DỮ LIỆU MẪU (source='sample'), không phải dữ liệu thật."
    r = 5; ws.cell(r, 1, "Bộ lọc đã dùng").font = Font(bold=True); r += 1
    for k, v in d["filters"]: ws.cell(r, 1, k); ws.cell(r, 2, str(v)); r += 1
    r += 1; ws.cell(r, 1, "KPI").font = Font(bold=True); r += 1
    for k, v in _kpis(d["summary"]): ws.cell(r, 1, k); ws.cell(r, 2, v); r += 1
    ws.column_dimensions["A"].width = 36; ws.column_dimensions["B"].width = 34
    if rep in ("flights", "all"):
        _sheet(wb, "Flight Details", ["Ngày", "Số hiệu", "Hãng", "Sân bay đi", "Thành phố", "Quốc gia", "Giờ dự kiến (scheduled)", "Giờ ước tính (estimated)", "Trạng thái", "Nguồn"],
               [[x["date"], x["flight"], x["airline"], x["origin"], x["city"], x["country"], x["scheduled"], x["estimated"], x["status"], x["source"]] for x in d["flights"]])
        fd = wb["Flight Details"]
        for row in fd.iter_rows(min_row=2, min_col=7, max_col=8):
            for c in row: c.number_format = "yyyy-mm-dd hh:mm"
        for row in fd.iter_rows(min_row=2, max_col=1):
            row[0].number_format = "yyyy-mm-dd"
    if rep in ("country", "all"):
        w = _sheet(wb, "Country Analytics", ["Quốc gia", "Số chuyến", "Số thành phố", "Tỷ trọng %"], [[c["name"], c["flights"], c["cities"], c["share"]] for c in d["countries"]])
        n = min(len(d["countries"]), 10)
        if n:
            ch = BarChart(); ch.title = "Top quốc gia"; ch.add_data(Reference(w, min_col=2, min_row=1, max_row=n + 1), titles_from_data=True)
            ch.set_categories(Reference(w, min_col=1, min_row=2, max_row=n + 1)); ch.height, ch.width = 8, 16; w.add_chart(ch, "F2")
        _sheet(wb, "City Analytics", ["Thành phố", "Số chuyến", "Quốc gia"], [[c["name"], c["flights"], c["country"]] for c in d["cities"]])
    if rep in ("airline", "all"):
        w = _sheet(wb, "Airline Analytics", ["Hãng bay", "Số chuyến", "Tỷ trọng %"], [[c["name"], c["flights"], c["share"]] for c in d["airlines"]])
        n = min(len(d["airlines"]), 10)
        if n:
            ch = PieChart(); ch.title = "Thị phần hãng (top 10)"; ch.add_data(Reference(w, min_col=2, min_row=1, max_row=n + 1), titles_from_data=True)
            ch.set_categories(Reference(w, min_col=1, min_row=2, max_row=n + 1)); ch.height, ch.width = 8, 12; w.add_chart(ch, "E2")
    if rep in ("time", "all"):
        w = _sheet(wb, "Monthly Statistics", ["Tháng", "Số chuyến", "Tăng trưởng % so với kỳ trước"], [[x["period"], x["flights"], x["growth_pct"]] for x in d["monthly"]])
        if d["monthly"]:
            ch = LineChart(); ch.title = "Chuyến bay theo tháng"; ch.add_data(Reference(w, min_col=2, min_row=1, max_row=len(d["monthly"]) + 1), titles_from_data=True)
            ch.set_categories(Reference(w, min_col=1, min_row=2, max_row=len(d["monthly"]) + 1)); ch.height, ch.width = 8, 16; w.add_chart(ch, "E2")
        _sheet(wb, "Daily Statistics", ["Ngày", "Số chuyến"], [[x["period"], x["flights"]] for x in d["daily"]])
    b = io.BytesIO(); wb.save(b); return b.getvalue()


def _font():
    import matplotlib as mpl
    p = Path(mpl.get_data_path()) / "fonts" / "ttf"
    if "VN" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("VN", str(p / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("VN-B", str(p / "DejaVuSans-Bold.ttf")))
    plt.rcParams["font.family"] = "DejaVu Sans"


def _chart(kind, labels, vals, title):
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=130)
    if kind == "barh":
        ax.barh(labels[::-1], vals[::-1], color="#2a6fb0")
    elif kind == "line":
        ax.plot(labels, vals, color="#2a6fb0", marker="o", ms=3)
        step = max(1, len(labels) // 10); ax.set_xticks(range(0, len(labels), step)); ax.set_xticklabels(labels[::step], rotation=45, ha="right", fontsize=7)
    ax.set_title(title, fontsize=10); ax.grid(alpha=.25); fig.tight_layout()
    b = io.BytesIO(); fig.savefig(b, format="png"); plt.close(fig); b.seek(0)
    return Image(b, width=16 * cm, height=7.3 * cm)


def build_pdf(d: dict) -> bytes:
    _font(); rep = d["report"]; ss = getSampleStyleSheet()
    N = ParagraphStyle("n", parent=ss["Normal"], fontName="VN", fontSize=9)
    H = ParagraphStyle("h", parent=ss["Heading2"], fontName="VN-B")
    T = ParagraphStyle("t", parent=ss["Title"], fontName="VN-B")
    b = io.BytesIO()
    doc = SimpleDocTemplate(b, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm)

    def tbl(head, rows, widths=None):
        t = Table([head] + rows, repeatRows=1, colWidths=widths)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "VN", 8), ("FONT", (0, 0), (-1, 0), "VN-B", 8),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
                               ("GRID", (0, 0), (-1, -1), .25, colors.grey)]))
        return t
    el = [Paragraph("Cam Ranh Flight Analytics — Báo cáo chuyến đến", T),
          Paragraph(f"Tạo lúc: {d['generated']:%Y-%m-%d %H:%M} | Loại báo cáo: {rep}", N)]
    if d["summary"]["has_sample"]:
        el.append(Paragraph("<b>CẢNH BÁO:</b> CSDL chứa DỮ LIỆU MẪU (source='sample'), không phải dữ liệu thật.", N))
    el += [Paragraph("Bộ lọc áp dụng", H), tbl(["Bộ lọc", "Giá trị"], [[k, str(v)] for k, v in d["filters"]], [6 * cm, 12 * cm]),
           Paragraph("KPI", H), tbl(["Chỉ số", "Giá trị"], [[k, str(v)] for k, v in _kpis(d["summary"])], [8 * cm, 4 * cm])]
    if rep in ("country", "all") and d["countries"]:
        top = d["countries"][:10]; el += [PageBreak(), Paragraph("Theo quốc gia", H), _chart("barh", [c["name"] for c in top], [c["flights"] for c in top], "Top 10 quốc gia"),
                                          tbl(["Quốc gia", "Chuyến", "Thành phố", "%"], [[c["name"], c["flights"], c["cities"], c["share"]] for c in d["countries"][:40]], [8 * cm, 3 * cm, 3 * cm, 3 * cm])]
    if rep in ("airline", "all") and d["airlines"]:
        top = d["airlines"][:10]; el += [PageBreak(), Paragraph("Theo hãng bay", H), _chart("barh", [c["name"] for c in top], [c["flights"] for c in top], "Top 10 hãng"),
                                         tbl(["Hãng", "Chuyến", "%"], [[c["name"], c["flights"], c["share"]] for c in d["airlines"][:40]], [9 * cm, 4 * cm, 4 * cm])]
    if rep in ("time", "all") and d["monthly"]:
        el += [PageBreak(), Paragraph("Theo thời gian", H), _chart("line", [x["period"] for x in d["monthly"]], [x["flights"] for x in d["monthly"]], "Chuyến bay theo tháng"),
               tbl(["Tháng", "Chuyến", "Tăng trưởng %"], [[x["period"], x["flights"], "" if x["growth_pct"] is None else x["growth_pct"]] for x in d["monthly"]], [6 * cm, 4 * cm, 5 * cm])]
    if rep in ("flights", "all"):
        cap = 500
        el += [PageBreak(), Paragraph(f"Chi tiết chuyến bay (hiển thị tối đa {cap}/{len(d['flights'])}; xem Excel để có đầy đủ)", H),
               tbl(["Ngày", "Số hiệu", "Hãng", "Xuất phát", "Quốc gia", "Giờ", "Trạng thái"],
                   [[str(x["date"]), x["flight"], x["airline"][:18], x["origin"][:26], x["country"][:14], x["scheduled"].strftime("%H:%M") if x["scheduled"] else "", x["status"][:12]] for x in d["flights"][:cap]])]

    def pg(c, _):
        c.setFont("VN", 8); c.drawRightString(A4[0] - 1.5 * cm, 0.8 * cm, f"Trang {c.getPageNumber()}")
    doc.build(el, onFirstPage=pg, onLaterPages=pg)
    return b.getvalue()
