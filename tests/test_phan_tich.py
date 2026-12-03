import pandas as pd
import pytest
from src.co_cau_dien_gdp.phan_tich import tong_hop, tra_loi_cau_hoi
from src.co_cau_dien_gdp.lop_co_so import ThieuCotError, DuLieuRongError


def df_mau():
    rows = []
    for iso, country, gdp in [
        ("AAA", "A", 1000), ("BBB", "B", 2000),
        ("CCC", "C", 3000), ("DDD", "D", 4000)
    ]:
        for source, value in [("hydro", 6), ("coal", 4)]:
            rows.append({
                "iso3": iso, "country": country, "year": 2000, "month": 1,
                "date": pd.Timestamp("2000-01-01"), "nhom_gdp": "Q1_thap",
                "mua": "Dong", "source": source, "generation_twh": value,
                "gdp_per_capita_ppp_2021": gdp,
            })
    return pd.DataFrame(rows)


def test_tong_hop_tinh_tong():
    result = tong_hop(df_mau(), ["source"])
    assert set(result["source"]) == {"hydro", "coal"}


def test_tong_hop_thieu_cot():
    with pytest.raises(ThieuCotError):
        tong_hop(df_mau(), ["cot_khong_co"])


def test_tra_loi_cau_hoi_co_bang_ket_qua():
    result = tra_loi_cau_hoi(df_mau())
    assert "co_cau_theo_nam" in result
    assert "co_cau_theo_mua" in result


def test_tra_loi_cau_hoi_bang_rong():
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(pd.DataFrame())
