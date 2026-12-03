import pandas as pd
import pytest
from src.co_cau_dien_gdp.nap import NapCSV
from src.co_cau_dien_gdp.lop_co_so import DuLieuError


def test_nap_csv_thanh_cong(tmp_path):
    p = tmp_path / "mau.csv"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    assert NapCSV(p).nap().shape == (1, 2)


def test_nap_csv_khong_ton_tai(tmp_path):
    with pytest.raises(DuLieuError):
        NapCSV(tmp_path / "khong_co.csv").nap()
