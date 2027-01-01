from src.roles import classify_title, normalize_title


def test_priority_and_family() -> None:
    match = classify_title("Senior Data Analyst")
    assert match.role == "Data Analyst"
    assert match.is_analyst_family
    assert match.matches == ["Data Analyst", "Other Analyst"]


def test_bi_variants_and_architect_exclusion() -> None:
    assert classify_title("BI Data Analyst").role == "BI Analyst"
    assert classify_title("Business Intelligence Analyst").role == "BI Analyst"
    architect = classify_title("Business Intelligence Data Architect")
    assert architect.role == "Other data role"


def test_management_guard() -> None:
    assert classify_title("Head of Analytics Engineering").role == "Other data role"
    assert classify_title("Director, Data Science").role == "Other data role"
    assert classify_title("VP Data Scientist").role == "Other data role"
    assert classify_title("Chief Data Engineer").role == "Other data role"


def test_other_roles() -> None:
    assert classify_title("Applied Scientist").role == "Other data role"
    assert classify_title("Analytics Engineer").role == "Analytics Engineer"
    assert classify_title("AI/ML Engineer").role == "ML/AI Engineer"
    assert classify_title("Machine Learning Engineer").role == "ML/AI Engineer"
    assert classify_title("Product Analyst").role == "Other Analyst"
    assert classify_title("Data Engineer").role == "Data Engineer"


def test_normalisation() -> None:
    assert normalize_title("  Senior   Data\tAnalyst ") == "Senior Data Analyst"
    assert classify_title("senior data scientist").role == "Data Scientist"
