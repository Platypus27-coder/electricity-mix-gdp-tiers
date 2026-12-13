"""Kiem thu don vi, bat bien va ca bien cho phan_tich_mua.py va bieu_do_mua.py."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any
import sys
import numpy as np
import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from co_cau_dien_gdp.bieu_do_mua import (
    ve_bieu_do_mua,
    ve_so_sanh_co_cau_theo_mua,
    ve_xu_huong_tai_tao_theo_mua,
)
from co_cau_dien_gdp.cau_hinh import QuanLyCauHinh
from co_cau_dien_gdp.lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot
from co_cau_dien_gdp.phan_tich import DUONG_DAN_CAU_HINH_MAC_DINH, TongHopDienGdp
from co_cau_dien_gdp.phan_tich_mua import (
    PhanTichTheoMua,
    chay_phan_tich_mua,
    tong_hop_co_cau_theo_mua,
    xac_dinh_mua_khac_biet,
    xu_huong_tai_tao_theo_mua_va_nam,
)


@pytest.fixture
def cau_hinh_mau() -> dict[str, Any]:
    """Doc cau_hinh.yaml va tra ve ban sao doc lap."""
    return copy.deepcopy(QuanLyCauHinh(DUONG_DAN_CAU_HINH_MAC_DINH).du_lieu)


@pytest.fixture
def df_mua_mau(cau_hinh_mau: dict[str, Any]) -> pd.DataFrame:
    """Tao bang mua Giai doan 2 gon nhe (2 nam x 4 mua, tong 100 TWh/mua)."""
    du_lieu = [
        # (Year, Season, hydro, wind, solar, bioenergy, coal, gas, nuclear)
        (2020, "Spring", 30.0, 20.0, 10.0, 5.0, 15.0, 10.0, 10.0),
        (2020, "Summer", 25.0, 10.0, 25.0, 5.0, 15.0, 10.0, 10.0),
        (2020, "Autumn", 20.0, 15.0, 5.0, 5.0, 25.0, 20.0, 10.0),
        (2020, "Winter", 15.0, 25.0, 2.0, 3.0, 25.0, 20.0, 10.0),
        (2021, "Spring", 35.0, 25.0, 15.0, 5.0, 5.0, 5.0, 10.0),
        (2021, "Summer", 25.0, 15.0, 35.0, 5.0, 5.0, 5.0, 10.0),
        (2021, "Autumn", 20.0, 20.0, 10.0, 5.0, 20.0, 15.0, 10.0),
        (2021, "Winter", 15.0, 30.0, 5.0, 5.0, 20.0, 15.0, 10.0),
    ]
    dong = [
        {
            "country": "Alpha",
            "iso3": "AAA",
            "Year": y,
            "Season": s,
            "hydro": h,
            "wind": w,
            "solar": so,
            "bioenergy": bio,
            "coal": c,
            "gas": g,
            "nuclear": nu,
            "so_thang_co_du_lieu": 3,
            "so_thang_ky_vong": 3,
            "mua_day_du": True,
        }
        for y, s, h, w, so, bio, c, g, nu in du_lieu
    ]
    return TongHopDienGdp(config=cau_hinh_mau).tinh_ty_trong(pd.DataFrame(dong))


# ---------------------------------------------------------------------------
# 1. Kiem thu bat bien va truong hop thuong (phan_tich_mua.py)
# ---------------------------------------------------------------------------
def test_tong_hop_co_cau_theo_mua_bat_bien_trong_so(
    cau_hinh_mau: dict[str, Any],
) -> None:
    """So sanh dap so tinh tay: ty trong theo trong so TWh, khong lay TB cong %."""
    bang_tho = pd.DataFrame(
        [
            {
                "country": "Small",
                "iso3": "SML",
                "Year": 2020,
                "Season": "Spring",
                "hydro": 10.0,
                "coal": 0.0,
                "nuclear": 0.0,
                "mua_day_du": True,
            },
            {
                "country": "Large",
                "iso3": "LRG",
                "Year": 2020,
                "Season": "Spring",
                "hydro": 0.0,
                "coal": 90.0,
                "nuclear": 0.0,
                "mua_day_du": True,
            },
        ]
    )
    df_gd2 = TongHopDienGdp(config=cau_hinh_mau).tinh_ty_trong(bang_tho)
    kq = tong_hop_co_cau_theo_mua(df_gd2, config=cau_hinh_mau).iloc[0]

    assert kq["Total Generation"] == pytest.approx(100.0)
    assert kq["Hydro Share"] == pytest.approx(10.0)
    assert kq["Fossil Share"] == pytest.approx(90.0)
    assert kq["Renewable Share"] + kq["Fossil Share"] == pytest.approx(100.0)


def test_tong_hop_co_cau_theo_mua_du_bon_mua(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Tong hop 4 mua theo thu tu YAML, tong 3 nhom = 100% va khong sua df goc."""
    ban_goc = df_mua_mau.copy(deep=True)
    bang = tong_hop_co_cau_theo_mua(df_mua_mau, config=cau_hinh_mau)

    pd.testing.assert_frame_equal(df_mua_mau, ban_goc)
    assert list(bang["Season"]) == cau_hinh_mau["phan_tich"]["thu_tu_mua"]
    tong = bang["Renewable Share"] + bang["Fossil Share"] + bang["Nuclear Share"]
    assert np.allclose(tong.to_numpy(dtype=float), 100.0, atol=1e-4)

    spring = bang.loc[bang["Season"] == "Spring"].iloc[0]
    assert spring["Hydro Share"] == pytest.approx(32.5)
    assert spring["Renewable Share"] == pytest.approx(72.5)


def test_chuan_bi_du_lieu_mua_loc_nam_va_mua_thieu(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Loc dung giai doan YAML va ton trong co chi_mua_day_du trong cau_hinh.yaml."""
    nam_dau = cau_hinh_mau["phan_tich"]["nam_bat_dau_theo_thang"]
    ngoai_nam = df_mua_mau.iloc[[0]].assign(Year=nam_dau - 1)
    mua_thieu = df_mua_mau.iloc[[0]].assign(Year=2022, mua_day_du=False)
    hop = pd.concat([df_mua_mau, ngoai_nam, mua_thieu], ignore_index=True)

    da_loc = PhanTichTheoMua(config=cau_hinh_mau).chuan_bi_du_lieu_mua(hop)
    assert set(da_loc["Year"]) == {2020, 2021}
    assert len(da_loc) == len(df_mua_mau)

    cau_hinh_mo = copy.deepcopy(cau_hinh_mau)
    cau_hinh_mo["phan_tich"]["chi_mua_day_du"] = False
    giu_thieu = PhanTichTheoMua(config=cau_hinh_mo).chuan_bi_du_lieu_mua(hop)
    assert 2022 in set(giu_thieu["Year"])


def test_xu_huong_tai_tao_theo_mua_va_nam_hop_le(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Tinh dung Renewable Share, bien dong YoY va bien do mua trong nam."""
    bang = xu_huong_tai_tao_theo_mua_va_nam(df_mua_mau, config=cau_hinh_mau)
    s20 = bang[(bang["Year"] == 2020) & (bang["Season"] == "Spring")].iloc[0]
    s21 = bang[(bang["Year"] == 2021) & (bang["Season"] == "Spring")].iloc[0]

    assert len(bang) == 8
    assert pd.isna(s20["bien_dong_yoy_diem_pt"])
    assert s21["bien_dong_yoy_diem_pt"] == pytest.approx(15.0)
    assert s20["bien_do_mua_trong_nam"] == pytest.approx(20.0)


def test_xac_dinh_mua_khac_biet_hop_le(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Xac dinh dung mua tai tao cao/thap nhat va nguon bien dong manh nhat."""
    bang_mua = tong_hop_co_cau_theo_mua(df_mua_mau, config=cau_hinh_mau)
    bang_nam = xu_huong_tai_tao_theo_mua_va_nam(df_mua_mau, config=cau_hinh_mau)
    tom_tat = xac_dinh_mua_khac_biet(bang_mua, bang_nam, config=cau_hinh_mau)

    assert tom_tat["ty_trong_tai_tao_cao_nhat"] == pytest.approx(72.5)
    assert tom_tat["ty_trong_tai_tao_thap_nhat"] == pytest.approx(50.0)
    assert tom_tat["nguon_bien_dong_mua_manh_nhat"] == "solar"
    assert tom_tat["bien_do_nguon_manh_nhat_diem_pt"] == pytest.approx(26.5)


def test_chay_phan_tich_mua_xuat_tep(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Xuat du 3 tep ket qua CSV/JSON khop ten trong cau_hinh.yaml."""
    kq = chay_phan_tich_mua(
        df_mua_mau, thu_muc_ra=tmp_path, config=cau_hinh_mau, ghi_tep=True
    )
    tep_cfg = cau_hinh_mau["tep_du_lieu"]
    ten_ky_vong = {
        tep_cfg["bang_co_cau_mua"],
        tep_cfg["bang_xu_huong_mua_nam"],
        tep_cfg["tom_tat_phan_tich_mua"]
    }
    assert {p.name for p in kq["tep_da_luu"]} == ten_ky_vong
    assert all(p.is_file() and p.stat().st_size > 0 for p in kq["tep_da_luu"])


# ---------------------------------------------------------------------------
# 2. Kiem thu 3 ca bien bat buoc: bang rong, thieu cot, cot toan gia tri thieu
# ---------------------------------------------------------------------------
def test_tong_hop_co_cau_theo_mua_bang_rong(
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Bang rong phat LoiDuLieuRong."""
    with pytest.raises(LoiDuLieuRong):
        tong_hop_co_cau_theo_mua(pd.DataFrame(), config=cau_hinh_mau)


def test_tong_hop_co_cau_theo_mua_thieu_cot(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Thieu cot Season phat LoiThieuCot."""
    with pytest.raises(LoiThieuCot):
        tong_hop_co_cau_theo_mua(
            df_mua_mau.drop(columns=["Season"]), config=cau_hinh_mau
        )


def test_tong_hop_co_cau_theo_mua_cot_toan_thieu(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Cot Total Generation toan NaN phat LoiDinhDangDuLieu."""
    df_nan = df_mua_mau.assign(**{"Total Generation": np.nan})
    with pytest.raises(LoiDinhDangDuLieu):
        tong_hop_co_cau_theo_mua(df_nan, config=cau_hinh_mau)


def test_xac_dinh_mua_khac_biet_ca_bien(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
) -> None:
    """Bang rong hoac thieu cot o xac_dinh_mua_khac_biet phat dung ngoai le."""
    bang_mua = tong_hop_co_cau_theo_mua(df_mua_mau, config=cau_hinh_mau)
    bang_nam = xu_huong_tai_tao_theo_mua_va_nam(df_mua_mau, config=cau_hinh_mau)

    with pytest.raises(LoiDuLieuRong):
        xac_dinh_mua_khac_biet(pd.DataFrame(), bang_nam, config=cau_hinh_mau)
    with pytest.raises(LoiThieuCot):
        xac_dinh_mua_khac_biet(
            bang_mua.drop(columns=["Fossil Share"]), bang_nam, config=cau_hinh_mau
        )


# ---------------------------------------------------------------------------
# 3. Kiem thu bieu_do_mua.py (truong hop thuong va ca bien)
# ---------------------------------------------------------------------------
def test_ve_bieu_do_mua_xuat_png(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Xuat du 2 tep bieu do PNG khop ten trong cau_hinh.yaml."""
    bang_mua = tong_hop_co_cau_theo_mua(df_mua_mau, config=cau_hinh_mau)
    bang_nam = xu_huong_tai_tao_theo_mua_va_nam(df_mua_mau, config=cau_hinh_mau)
    ds_png = ve_bieu_do_mua(
        bang_mua, bang_nam, thu_muc_ra=tmp_path, config=cau_hinh_mau
    )

    tep_cfg = cau_hinh_mau["tep_du_lieu"]
    ten_ky_vong = {
        tep_cfg["bieu_do_so_sanh_mua"],
        tep_cfg["bieu_do_xu_huong_mua"],
    }
    assert {p.name for p in ds_png} == ten_ky_vong
    assert all(p.suffix == ".png" and p.is_file() and p.stat().st_size > 0 for p in ds_png)


def test_ve_bieu_do_mua_ca_bien(
    df_mua_mau: pd.DataFrame,
    cau_hinh_mau: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Bang rong hoac thieu cot khi ve bieu do phat dung ngoai le."""
    bang_mua = tong_hop_co_cau_theo_mua(df_mua_mau, config=cau_hinh_mau)
    bang_nam = xu_huong_tai_tao_theo_mua_va_nam(df_mua_mau, config=cau_hinh_mau)

    with pytest.raises(LoiDuLieuRong):
        ve_so_sanh_co_cau_theo_mua(
            pd.DataFrame(), tmp_path / "rong.png", config=cau_hinh_mau
        )
    with pytest.raises(LoiThieuCot):
        ve_so_sanh_co_cau_theo_mua(
            bang_mua.drop(columns=["Solar Share"]),
            tmp_path / "thieu.png",
            config=cau_hinh_mau,
        )
    with pytest.raises(LoiThieuCot):
        ve_xu_huong_tai_tao_theo_mua(
            bang_nam.drop(columns=["Renewable Share"]),
            tmp_path / "thieu_xh.png",
            config=cau_hinh_mau,
        )