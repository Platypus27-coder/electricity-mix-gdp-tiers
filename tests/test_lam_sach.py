import pandas as pd
import pytest
from src.co_cau_dien_gdp.lam_sach import lam_sach, thong_ke_lam_sach
from src.co_cau_dien_gdp.lop_co_so import ThieuCotError, DuLieuRongError


def bang_mau():
    return pd.DataFrame({
        "country": ["A", "A"], "iso3": ["AAA", "AAA"],
        "date": ["2000-01-01", "2000-01-01"],
        "source": ["Hydropower", "Hydropower"],
        "generation_twh": ["2.0", "2.0"], "year": ["2000", "2000"],
        "gdp_per_capita_ppp_2021": ["10000", "10000"],
    })


def test_lam_sach_du_lieu_hop_le():
    result = lam_sach(bang_mau())
    assert len(result) == 1
    assert result.iloc[0]["source"] == "hydro"


def test_lam_sach_bang_rong():
    with pytest.raises(DuLieuRongError):
        lam_sach(pd.DataFrame())


def test_lam_sach_thieu_cot():
    with pytest.raises(ThieuCotError):
        lam_sach(pd.DataFrame({"country": ["A"]}))


def test_lam_sach_cot_toan_thieu():
    df = bang_mau()
    df["generation_twh"] = None
    with pytest.raises(DuLieuRongError):
        lam_sach(df)


def test_lam_sach_khong_sua_bang_goc():
    df = bang_mau()
    ban_dau = df.copy(deep=True)
    lam_sach(df)
    pd.testing.assert_frame_equal(df, ban_dau)


def test_thong_ke_lam_sach_co_bon_khoa():
    df = bang_mau()
    clean = lam_sach(df)
    stats = thong_ke_lam_sach(df, clean)
    assert set(stats) == {
        "gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"
    }
    assert stats["ban_ghi_trung"] == 1
