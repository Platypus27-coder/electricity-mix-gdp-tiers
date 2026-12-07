"""Bo kiem thu cho module lam sach du lieu Ember Yearly."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from co_cau_dien_gdp.cau_hinh import QuanLyCauHinh  # noqa: E402
from co_cau_dien_gdp.lam_sach_ember_nam import (  # noqa: E402
    BoLamSachEmberNam,
    lam_sach_ember_nam,
)
from co_cau_dien_gdp.lop_co_so import (  # noqa: E402
    LoiDinhDangDuLieu,
    LoiDuLieuRong,
    LoiThieuCot,
)

TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"
TEP_YEARLY_MAU = Path(__file__).resolve().parent / "du_lieu_mau" / "ember_yearly_mau.csv"


def _tao_bang_ember_mau(cac_dong: list[dict[str, object]]) -> pd.DataFrame:
    """Tao nhanh DataFrame dung du 7 cot goc Ember Yearly cho kiem thu."""
    return pd.DataFrame(cac_dong)


def test_lam_sach_ember_nam_du_lieu_mau_hop_le() -> None:
    """Lam sach thanh cong tep mau Ember Yearly, giu dung 5 cot va khong sua df goc."""
    df_goc = pd.read_csv(TEP_YEARLY_MAU)
    ban_sao = df_goc.copy(deep=True)
    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)

    df_sach_1 = bo_lam_sach.lam_sach(df_goc)
    df_sach_2 = bo_lam_sach.lam_sach(df_goc)

    pd.testing.assert_frame_equal(df_goc, ban_sao)
    pd.testing.assert_frame_equal(df_sach_1, df_sach_2)
    assert list(df_sach_1.columns) == [
        "country",
        "iso3",
        "year",
        "source",
        "generation_twh",
    ]
    assert "EU" not in set(df_sach_1["country"])
    assert {"AUT", "DEU", "TUR", "UKR"} == set(df_sach_1["iso3"])
    assert pd.api.types.is_integer_dtype(df_sach_1["year"])
    assert pd.api.types.is_float_dtype(df_sach_1["generation_twh"])


def test_lam_sach_ember_nam_giu_hard_coal_va_khong_cong_trung() -> None:
    """Giu duoc Hard coal (Is aggregated=True) va khong cong trung Wind/Coal/Fossil."""
    df_tho = _tao_bang_ember_mau(
        [
            {
                "Area": "United Kingdom",
                "ISO 3 code": " gbr ",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Onshore wind",
                "Is aggregated source": False,
                "Generation (TWh)": 34.81,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "gbr",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Offshore wind",
                "Is aggregated source": False,
                "Generation (TWh)": 48.80,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Wind",
                "Is aggregated source": True,
                "Generation (TWh)": 83.61,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Lignite",
                "Is aggregated source": False,
                "Generation (TWh)": 0.10,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Hard coal",
                "Is aggregated source": True,
                "Generation (TWh)": 1.90,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Coal",
                "Is aggregated source": True,
                "Generation (TWh)": 2.00,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Gas",
                "Is aggregated source": False,
                "Generation (TWh)": 86.30,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Fossil",
                "Is aggregated source": True,
                "Generation (TWh)": 88.30,
            },
            {
                "Area": "United Kingdom",
                "ISO 3 code": "GBR",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Total generation",
                "Is aggregated source": True,
                "Generation (TWh)": 171.91,
            },
        ]
    )

    bo_lam_sach = BoLamSachEmberNam(QuanLyCauHinh(TEP_CAU_HINH))
    df_sach = bo_lam_sach.lam_sach(df_tho)
    theo_nguon = df_sach.set_index("source")["generation_twh"].to_dict()

    assert theo_nguon["wind"] == pytest.approx(83.61)
    assert theo_nguon["coal"] == pytest.approx(2.00)
    assert theo_nguon["gas"] == pytest.approx(86.30)
    assert "fossil" not in theo_nguon
    assert bo_lam_sach.thong_ke_chi_tiet["so_cap_khong_khop"] == 0


def test_lam_sach_ember_nam_giu_net_imports_am_va_loai_phat_am() -> None:
    """Giu net_imports am (xuat khau rong) nhung loai san luong am o nguon phat."""
    df_tho = _tao_bang_ember_mau(
        [
            {
                "Area": "Austria",
                "ISO 3 code": "aut",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Hydro",
                "Is aggregated source": False,
                "Generation (TWh)": 45.71,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": -2.50,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Net imports",
                "Is aggregated source": False,
                "Generation (TWh)": -6.78,
            },
        ]
    )

    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)
    df_sach = bo_lam_sach.lam_sach(df_tho)
    theo_nguon = df_sach.set_index("source")["generation_twh"].to_dict()

    assert theo_nguon["hydro"] == pytest.approx(45.71)
    assert theo_nguon["net_imports"] == pytest.approx(-6.78)
    assert "solar" not in theo_nguon
    assert bo_lam_sach.thong_ke_chi_tiet["so_dong_net_imports_am_giu"] == 1
    assert bo_lam_sach.thong_ke_chi_tiet["so_dong_phat_am_loai"] == 1


def test_lam_sach_ember_nam_bat_bien_thong_ke_tinh_tay() -> None:
    """Kiem thu bat bien: so sanh thong_ke() voi dap so tinh tay tren tap nho."""
    # Tap mau gom:
    # - 1 dong khu vuc EU (bi loai khi loc quoc gia, khong tinh vao thieu bat buoc)
    # - 1 dong thieu gia tri (ISO3='12' khong hop le) -> gia_tri_thieu = 1
    # - 2 dong sai kieu (1 Year='abc', 1 Generation='loi') -> kieu_sai = 2,
    #   va 2 dong nay sau khi coerce tro thanh NaN nen cung bi dem vao gia_tri_thieu -> +2
    #   => tong gia_tri_thieu = 3, kieu_sai = 2
    # - 1 dong trung lap chinh xac (AUT, 2024, Solar) -> ban_ghi_trung = 1
    # - 2 dong hop le duoc doi ten chuan hoa ('Solar'->'solar', 'Hydro'->'hydro')
    #   => danh_muc_chuan_hoa = 2
    df_tho = _tao_bang_ember_mau(
        [
            {
                "Area": "EU",
                "ISO 3 code": "",
                "Year": 2024,
                "Area type": "Region",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 307.3,
            },
            {
                "Area": "BadISO",
                "ISO 3 code": "12",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 1.0,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": "abc",
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 5.0,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": "loi",
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 8.14,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "aut",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 8.14,
            },
            {
                "Area": "Austria",
                "ISO 3 code": "AUT",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Hydro",
                "Is aggregated source": False,
                "Generation (TWh)": 45.71,
            },
        ]
    )

    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)
    df_sach = bo_lam_sach.lam_sach(df_tho)
    tk = bo_lam_sach.thong_ke()

    assert len(df_sach) == 2
    assert tk == {
        "gia_tri_thieu": 3,
        "ban_ghi_trung": 1,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 2,
    }


def test_lam_sach_ember_nam_doi_chieu_phat_hien_lech() -> None:
    """Phat hien cap (iso3, year) co tong thanh phan lech voi Total generation."""
    df_tho = _tao_bang_ember_mau(
        [
            {
                "Area": "Germany",
                "ISO 3 code": "DEU",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Solar",
                "Is aggregated source": False,
                "Generation (TWh)": 70.0,
            },
            {
                "Area": "Germany",
                "ISO 3 code": "DEU",
                "Year": 2024,
                "Area type": "Country or economy",
                "Electricity source": "Total generation",
                "Is aggregated source": True,
                "Generation (TWh)": 100.0,
            },
        ]
    )
    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)
    _ = bo_lam_sach.lam_sach(df_tho)
    doi_chieu = bo_lam_sach.bang_doi_chieu_gan_nhat

    assert len(doi_chieu) == 1
    assert bool(doi_chieu.iloc[0]["khop"]) is False
    assert doi_chieu.iloc[0]["chenh_lech_twh"] == pytest.approx(30.0)


def test_lam_sach_ember_nam_ca_bien_bang_rong() -> None:
    """Phat LoiDuLieuRong khi truyen vao DataFrame rong."""
    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)

    with pytest.raises(LoiDuLieuRong):
        bo_lam_sach.lam_sach(pd.DataFrame())


def test_lam_sach_ember_nam_ca_bien_thieu_cot_bat_buoc() -> None:
    """Phat LoiThieuCot khi DataFrame thieu cot bat buoc 'Generation (TWh)'."""
    df_thieu = pd.read_csv(TEP_YEARLY_MAU).drop(columns=["Generation (TWh)"])
    bo_lam_sach = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)

    with pytest.raises(LoiThieuCot, match="Generation \\(TWh\\)"):
        bo_lam_sach.lam_sach(df_thieu)


def test_lam_sach_ember_nam_ca_bien_cot_toan_gia_tri_thieu() -> None:
    """Phat LoiDinhDangDuLieu khi cot Generation (TWh) toan gia tri thieu."""
    df_toan_thieu = pd.read_csv(TEP_YEARLY_MAU).head(5).copy()
    df_toan_thieu["Generation (TWh)"] = pd.NA

    with pytest.raises(LoiDinhDangDuLieu, match="Generation \\(TWh\\)"):
        lam_sach_ember_nam(df_toan_thieu, cau_hinh=QuanLyCauHinh(TEP_CAU_HINH))


def test_lam_sach_ember_nam_luu_du_lieu_va_phuong_thuc_dac_biet(tmp_path: Path) -> None:
    """Kiem tra luu_du_lieu ra CSV va cac phuong thuc __repr__, __eq__."""
    df_tho = pd.read_csv(TEP_YEARLY_MAU)
    bo_1 = BoLamSachEmberNam.tu_tep_cau_hinh(TEP_CAU_HINH)
    bo_2 = BoLamSachEmberNam(QuanLyCauHinh(TEP_CAU_HINH))

    assert bo_1 == bo_2
    assert "BoLamSachEmberNam" in repr(bo_1)

    df_sach = bo_1.lam_sach(df_tho)
    tep_dich = tmp_path / "ember_yearly_clean.csv"
    duong_dan = bo_1.luu_du_lieu(df_sach, duong_dan_ra=tep_dich)

    assert duong_dan.is_file()
    df_doc_lai = pd.read_csv(duong_dan)
    assert len(df_doc_lai) == len(df_sach)
    assert list(df_doc_lai.columns) == [
        "country",
        "iso3",
        "year",
        "source",
        "generation_twh",
    ]
