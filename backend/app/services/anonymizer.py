"""Remove student-identifying details before essay text is sent to an AI model.

The model should judge the writing, not the writer. Names, admission/registration
numbers, emails and phone numbers can all carry cues (gender, ethnicity, school)
that are irrelevant to the rubric, so they are replaced with neutral placeholders.
"""
import re

REDACTED = "[REDACTED]"

# Header-style lines such as "Name: Jane Wanjiku" or "Adm No. 4521"
_LABELS = (
    r"(?:student\s*)?(?:full\s*)?name|student|candidate(?:\s*name)?|"
    r"adm(?:ission)?\.?\s*(?:no|number|#)?|reg(?:istration)?\.?\s*(?:no|number|#)?|"
    r"student\s*(?:id|no|number)|index\s*(?:no|number)|roll\s*(?:no|number)|"
    r"school|class|stream|form|grade|teacher|lecturer|instructor|email|phone|tel"
)
_LABEL_LINE = re.compile(rf"(?im)^(\s*(?:{_LABELS})\s*[:#\-–.]\s*)(.+)$")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?){2,4}\d{3,4}(?!\w)")
# Codes like ADM/1234/2020 or SCT211-0001/2021
_ID_CODE = re.compile(r"\b[A-Za-z]{2,}\d*[/-]\d+(?:[/-]\w+)*\b")
# Long digit runs (IDs); 4-digit numbers are left alone so years survive
_LONG_NUMBER = re.compile(r"\b\d{6,}\b")


def anonymize(text: str) -> str:
    """Return text with identifying details replaced by [REDACTED]."""
    if not text:
        return text
    out = _LABEL_LINE.sub(lambda m: m.group(1) + REDACTED, text)
    out = _EMAIL.sub(REDACTED, out)
    out = _ID_CODE.sub(REDACTED, out)
    out = _PHONE.sub(lambda m: REDACTED if sum(c.isdigit() for c in m.group(0)) >= 9 else m.group(0), out)
    out = _LONG_NUMBER.sub(REDACTED, out)
    return out
