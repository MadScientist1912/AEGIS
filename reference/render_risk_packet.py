"""Render the single synthetic rates case locally. Run with an empty output directory."""
import argparse
from decimal import Decimal
from pathlib import Path

from docx import Document
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches
import xlsxwriter

RUN = "SYNTH-RATES-001"
TITLE = "Rates desk | Parallel yield shock"
BASIS = "Synthetic desk • USD • +50 bp parallel yield shift • first-order estimate"


def render(target):
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise ValueError("Choose an empty output directory")
    shock = 50
    names = ["Current portfolio", "Proposed hedge scenario"]
    exposures = [12000, 10000]
    losses = [int(-Decimal(dv01) * shock) for dv01 in exposures]
    detail = "Positive DV01 is the USD gain for a one basis point fall. Scenario excludes convexity, basis risk and hedge costs."
    basis = f"{BASIS} | {RUN}"
    with xlsxwriter.Workbook(target / "Scenario.xlsx") as book:
        sheet = book.add_worksheet("Scenario")
        bold = book.add_format({"bold": True, "font_color": "#153953"})
        money = book.add_format({"num_format": '#,##0;[Red](#,##0);0'})
        sheet.set_column("A:A", 29)
        sheet.set_column("B:D", 23)
        sheet.write("A1", TITLE, bold)
        sheet.write("A2", basis)
        sheet.write_row("A4", ["Portfolio", "DV01 (USD/bp)", "Shock (bp)", "Scenario P&L (USD)"], bold)
        for i, (name, dv01, loss) in enumerate(zip(names, exposures, losses), start=5):
            sheet.write(f"A{i}", name)
            sheet.write_number(f"B{i}", dv01, money)
            sheet.write_number(f"C{i}", shock)
            sheet.write_formula(f"D{i}", f"=-B{i}*C{i}", money, loss)
        sheet.write("A8", detail)
        sheet.freeze_panes(4, 1)
    doc = Document()
    doc.add_heading(TITLE, 0)
    doc.add_paragraph(basis)
    doc.add_paragraph("The proposed hedge reduces the estimated loss by USD 100,000 under the specified shock.")
    table = doc.add_table(rows=0, cols=3)
    for row in [["Portfolio", "DV01 (USD/bp)", "Scenario P&L (USD)"]] + [[name, f"{vol:,}", f"{loss:,}"] for name, vol, loss in zip(names, exposures, losses)]:
        for cell, label in zip(table.add_row().cells, row):
            cell.text = label
    doc.add_paragraph(detail)
    doc.save(target / "Desk_memo.docx")
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    slide.shapes.title.text = TITLE
    chart_data = CategoryChartData()
    chart_data.categories = names
    chart_data.add_series("Scenario P&L (USD)", losses)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(.55), Inches(1.8), Inches(8.8), Inches(4.05), chart_data).chart
    chart.has_legend = False
    chart.plots[0].has_data_labels = True
    chart.plots[0].data_labels.number_format = '#,##0;(#,##0)'
    slide.shapes.add_textbox(Inches(.65), Inches(1.1), Inches(9), Inches(.6)).text = f"Synthetic scenario • {RUN} • +50 bp"
    footer = slide.shapes.add_textbox(Inches(.65), Inches(6.1), Inches(8.8), Inches(.8)).text_frame
    footer.word_wrap = True
    footer.text = detail
    deck.save(target / "Risk_brief.pptx")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
