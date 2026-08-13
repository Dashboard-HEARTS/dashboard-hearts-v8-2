from src.pipeline import file_metadata, renipress


def test_renipress_keeps_leading_zeros():
    assert renipress(5053) == "00005053"
    assert renipress("00006196") == "00006196"


def test_period_is_inferred_from_filename():
    assert file_metadata("HTA_2026_S1.xlsx") == ("HTA", 2026, 1, "2026-S1", 20261)

