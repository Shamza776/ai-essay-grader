from app.services.anonymizer import anonymize
from app.services.ai_grader import quote_in_text, _normalise
from app.services.scheme_grader import grade_with_scheme, score_criterion
from tests.conftest import SAMPLE_ESSAY


def test_anonymize_removes_identifiers_keeps_content():
    text = ("Name: Jane Wanjiku\nAdm No: 4521\nEmail me at jane@school.ac.ke or +254 712 345 678.\n"
            "My ID is SCT211-0001/2021. In 2023 rainfall fell by 30 percent.")
    out = anonymize(text)
    for secret in ("Jane", "Wanjiku", "4521", "jane@school", "712 345", "SCT211"):
        assert secret not in out
    assert "2023" in out and "30 percent" in out


def test_scheme_keywords_and_alternatives():
    c = {"criterion": "Causes", "max_score": 10, "keywords": ["greenhouse gas", "fossil fuel|coal", "methane"]}
    r = score_criterion(SAMPLE_ESSAY, c)
    assert r["matched_keywords"] == ["greenhouse gas", "fossil fuel|coal"]
    assert r["missing_keywords"] == ["methane"]
    assert r["score"] == round(2 / 3 * 10, 1)


def test_scheme_key_points_from_model_answer():
    model_answer = "Burning fossil fuels releases carbon dioxide. Renewable energy reduces emissions. Volcanoes erupt lava."
    result = grade_with_scheme(SAMPLE_ESSAY, [{"criterion": "Content", "max_score": 30}], model_answer)
    r = result["criteria"][0]
    assert r["used_model_answer"] and len(r["covered_points"]) == 2 and len(r["missed_points"]) == 1
    assert result["complete"]


def test_scheme_is_deterministic():
    c = [{"criterion": "Causes", "max_score": 10, "keywords": ["carbon", "drought"]}]
    assert grade_with_scheme(SAMPLE_ESSAY, c) == grade_with_scheme(SAMPLE_ESSAY, c)


def test_scheme_incomplete_without_data():
    result = grade_with_scheme(SAMPLE_ESSAY, [{"criterion": "Style", "max_score": 10}])
    assert result["criteria"] == [None] and not result["complete"]


def test_quote_verification():
    norm = _normalise(SAMPLE_ESSAY)
    assert quote_in_text("carbon dioxide traps heat in the atmosphere", norm)
    assert quote_in_text("Carbon dioxide traps heat ... raises global temperatures", norm)
    assert not quote_in_text("The essay discusses ocean acidification", norm)
