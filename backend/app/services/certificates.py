import uuid
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.core.config import get_settings

_FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
_FONT_REGULAR = "DejaVuSans"
_FONT_BOLD = "DejaVuSans-Bold"


@lru_cache(maxsize=1)
def _register_fonts() -> tuple[str, str]:
    regular_path = _FONTS_DIR / "DejaVuSans.ttf"
    bold_path = _FONTS_DIR / "DejaVuSans-Bold.ttf"
    if not regular_path.is_file() or not bold_path.is_file():
        raise FileNotFoundError(
            f"Certificate fonts not found in {_FONTS_DIR}. "
            "Expected DejaVuSans.ttf and DejaVuSans-Bold.ttf"
        )
    pdfmetrics.registerFont(TTFont(_FONT_REGULAR, str(regular_path)))
    pdfmetrics.registerFont(TTFont(_FONT_BOLD, str(bold_path)))
    return _FONT_REGULAR, _FONT_BOLD


def generate_certificate_pdf(
    *,
    user_full_name: str,
    course_title: str,
    issued_at: datetime,
) -> tuple[str, str]:
    """Returns (relative_file_path, certificate_code)."""
    font_regular, font_bold = _register_fonts()
    code = uuid.uuid4().hex[:12].upper()
    root = Path(get_settings().certificates_root)
    root.mkdir(parents=True, exist_ok=True)
    filename = f"{code}.pdf"
    full_path = root / filename

    pdf = canvas.Canvas(str(full_path), pagesize=A4)
    width, height = A4
    pdf.setTitle(f"Certificate {code}")

    pdf.setFont(font_bold, 24)
    pdf.drawCentredString(width / 2, height - 4 * cm, "Learn It")
    pdf.setFont(font_regular, 16)
    pdf.drawCentredString(width / 2, height - 6 * cm, "Certificate of Completion")
    pdf.setFont(font_bold, 18)
    pdf.drawCentredString(width / 2, height - 9 * cm, user_full_name)
    pdf.setFont(font_regular, 14)
    pdf.drawCentredString(width / 2, height - 11 * cm, "has successfully completed the course")
    pdf.setFont(font_bold, 16)
    pdf.drawCentredString(width / 2, height - 13 * cm, course_title)
    pdf.setFont(font_regular, 12)
    pdf.drawCentredString(width / 2, height - 16 * cm, f"Date: {issued_at.strftime('%d.%m.%Y')}")
    pdf.drawCentredString(width / 2, height - 17.5 * cm, f"Code: {code}")
    pdf.showPage()
    pdf.save()

    return filename, code
