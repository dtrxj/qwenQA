from contextlib import closing
from io import BytesIO
from pathlib import PurePath
from urllib.parse import quote
from xml.sax.saxutils import escape
from zipfile import ZipFile

from docx import Document
from fastapi import HTTPException
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pypdf import Configuration, PdfReader, apply_configuration
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from starlette.datastructures import UploadFile

from .quality import DIMENSIONS, WEIGHTS
from .schemas import MAX_TEXT

MAX_FILE = 10 * 1024 * 1024
MAX_PDF_STREAM = 16 * 1024 * 1024
PDF_CONFIGURATION = Configuration(
    maximum_declared_stream_length=MAX_PDF_STREAM,
    array_based_stream_maximum_output_length=MAX_PDF_STREAM,
    jbig2dec_binary=None,
    lzw_maximum_output_length=MAX_PDF_STREAM,
    run_length_maximum_output_length=MAX_PDF_STREAM,
    zlib_maximum_output_length=MAX_PDF_STREAM,
    brotli_maximum_output_length=MAX_PDF_STREAM,
    stream_decoding_work_maximum_length=2 * MAX_PDF_STREAM,
    page_tree_maximum_entries=512,
    page_tree_maximum_page_entries=20_000,
    xform_maximum_invocations_per_extraction=512,
)


def pdf_chunks(stream: BytesIO):
    with apply_configuration(PDF_CONFIGURATION):
        reader = PdfReader(stream, xref_stream_maximum_entries=100_000, xref_rebuild_maximum_entries=100_000)
        if reader.is_encrypted:
            raise HTTPException(422, "请上传已解除加密的 PDF。")
        if len(reader.pages) > 80:
            raise HTTPException(413, "PDF 页数不能超过 80 页。")
        for page in reader.pages:
            yield page.extract_text() or ""


def parse_document(upload: UploadFile) -> dict:
    name = (upload.filename or "").replace("\\", "/").split("/")[-1][:255]
    suffix = PurePath(name).suffix.lower()
    if suffix not in {".docx", ".pdf"}:
        raise HTTPException(415, "请选择 .docx 或可提取文字的 .pdf 文件。")
    content = upload.file.read(MAX_FILE + 1)
    if not content or len(content) > MAX_FILE:
        raise HTTPException(413, "文件需为非空且不超过 10 MB。")
    try:
        stream = BytesIO(content)
        if suffix == ".docx":
            with ZipFile(stream) as archive:
                entries = archive.infolist()
                if len(entries) > 2048 or sum(item.file_size for item in entries) > 40 * 1024 * 1024:
                    raise HTTPException(413, "Word 文档解压后体积过大。")
            stream.seek(0)
            doc = Document(stream)
            chunks = (
                line for block in doc.iter_inner_content()
                for line in ([block.text] if hasattr(block, "text") else
                             (" | ".join(cell.text for cell in row.cells) for row in block.rows))
            )
        else:
            if b"%PDF-" not in content[:1024]:
                raise HTTPException(422, "文档解析失败，请确认文件完整并能正常打开。")
            chunks = pdf_chunks(stream)
        lines = []
        length = 0
        with closing(chunks):
            for chunk in chunks:
                line = chunk.strip()
                if not line:
                    continue
                length += len(line) + bool(lines)
                if length > MAX_TEXT:
                    raise HTTPException(413, f"提取内容超过 {MAX_TEXT} 字，请先拆分文档。")
                lines.append(line)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(422, "文档解析失败，请确认文件完整并能正常打开。") from error
    if not lines:
        raise HTTPException(422, "没有提取到文字。请上传文字版 PDF，或直接粘贴需求文本。")
    return {"source": name, "text": "\n".join(lines)}


def attachment(buffer: BytesIO, name: str, suffix: str, media: str) -> Response:
    return Response(buffer.getvalue(), media_type=media, headers={
        "Content-Disposition": f"attachment; filename=report.{suffix}; filename*=UTF-8''{quote(name + '.' + suffix, safe='')}",
        "Cache-Control": "private, no-store",
    })


def excel(name: str, project: str, label: str, cases: list[dict]) -> Response:
    book = Workbook()
    sheet = book.active
    sheet.title = "测试用例"
    columns = ["编号", "标题", "类型", "关联需求点", "前置条件", "测试数据", "操作步骤", "预期结果"]
    keys = ["id", "title", "type", "point", "setup", "data", "steps", "expected"]
    sheet.append(columns)
    for row, case in enumerate(cases, 2):
        for col, key in enumerate(keys, 1):
            cell = sheet.cell(row, col, str(case.get(key, "")))
            cell.data_type = "s"
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0037B0")
    for col, width in zip("ABCDEFGH", (13, 38, 12, 17, 28, 28, 60, 55)):
        sheet.column_dimensions[col].width = width
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    info = book.create_sheet("导出信息")
    for row, values in enumerate([("项目", project), ("用例集", name), ("版本", label)], 1):
        for col, value in enumerate(values, 1):
            info.cell(row, col, value).data_type = "s"
    info.column_dimensions["B"].width = 56
    output = BytesIO()
    book.save(output)
    return attachment(output, f"{name}-{label}-测试用例", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def pdf(name: str, project: str, label: str, report: dict, previous: dict | None) -> Response:
    font = "STSong-Light"
    pdfmetrics.registerFont(UnicodeCIDFont(font))
    body = ParagraphStyle("body", fontName=font, fontSize=10, leading=15, wordWrap="CJK")
    title = ParagraphStyle("title", parent=body, fontSize=22, leading=30, spaceAfter=14)
    heading = ParagraphStyle("heading", parent=body, fontSize=14, leading=21, spaceBefore=14, spaceAfter=8)
    output = BytesIO()
    document = SimpleDocTemplate(output, title="测试用例质量评估报告", leftMargin=46, rightMargin=46, topMargin=43, bottomMargin=40)

    def paragraph(value, style=body):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), style)

    rows = [[paragraph(value) for value in ("评估维度", "权重", "本次得分", "优化前", "变化")]]
    for index, dimension in enumerate(DIMENSIONS):
        current = report["scores"][index]
        before = previous["scores"][index] if previous else None
        values = (dimension, f"{WEIGHTS[index]}%", f"{current:.1f}", f"{before:.1f}" if before is not None else "—",
                  f"{current - before:+.1f}" if before is not None else "—")
        rows.append([paragraph(value) for value in values])
    table = Table(rows, colWidths=[136, 64, 88, 88, 88], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE1FF")),
                              ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 6)]))
    story = [
        paragraph("测试用例质量评估报告", title), paragraph(f"项目 · {project}"), paragraph(f"用例集 · {name}"),
        paragraph(f"评估对象 · {label}    时间 · {report['time']}"),
        paragraph(f"评估方式 · {report['model'] or '本地规则演示'}    规则 · {report['ruleset']}"),
        paragraph(f"加权总分 {report['score']:.1f}    已验证需求点 {report['covered']} / {report['pointsCount']}", heading), table,
    ]
    if previous:
        story.append(paragraph(f"优化前总分 {previous['score']:.1f}，变化 {report['score'] - previous['score']:+.1f} 分"))
    story.append(paragraph("问题明细", heading))
    if not report["issues"]:
        story.append(paragraph("本次评估没有发现问题。"))
    for item in report["issues"]:
        story.extend([paragraph(f"{item['id']} · {DIMENSIONS[item['dimension']]} · {item['title']}"),
                      paragraph(item["detail"]), Spacer(1, 8)])
    document.build(story)
    return attachment(output, f"{name}-{label}-质量报告", "pdf", "application/pdf")
