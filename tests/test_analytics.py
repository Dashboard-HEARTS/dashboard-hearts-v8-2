import pandas as pd

from src.analytics import cohort_codes, maturity_distribution


def test_cohort_requires_presence_in_every_selected_period():
    data = pd.DataFrame({"renipress": ["1", "1", "2"], "periodo": ["A", "B", "A"], "periodo_orden": [1, 2, 1]})
    assert cohort_codes(data, ["A", "B"]) == {"1"}


def test_maturity_percentages_sum_to_one_hundred():
    data = pd.DataFrame({"renipress": ["1", "2"], "periodo": ["A", "A"], "periodo_orden": [1, 1], "nivel": [1, 2], "nivel_nombre": ["Uno", "Dos"]})
    assert maturity_distribution(data, ["A"])["porcentaje"].sum() == 100
