"""Bo kiem thu offline cho phan_tich_gdp va bieu_do_gdp (Giai doan 3)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from co_cau_dien_gdp.bieu_do_gdp import VeBieuDoGdp, ve_bieu_do_gdp  # noqa: E402
from co_cau_dien_gdp.cau_hinh import QuanLyCauHinh  # noqa: E402
from co_cau_dien_gdp.lop_co_so import (  # noqa: E402
    LoiDinhDangDuLieu,
    LoiDuLieuRong,
    LoiThieuCot,
)
from co_cau_dien_gdp.phan_tich_gdp import (  # noqa: E402
    PhanTichNhomGdp,
    phan_tich_nhom_gdp,
)

TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"


def _tao_dong_gdp(
    iso3: str,
    nam: int,
    gdp_tier: object,
    tai_tao: object,
    hydro: float = 10.0,
    wind: float = 5.0,
    solar: float = 5.0,
    fossil: float = 50.0,
    tong_san_luong: float = 100.0,
) -> dict[str, object]:
    """Tao nhanh mot dong du lieu cap quoc gia-nam dung luoc do Giai doan 2."""
    return {
        "country": f"QuocGia_{iso3}",
        "iso3": iso3,
        "Year": nam,
        "Total Generation": tong_san_luong,
        "Renewable Share": tai_tao,
        "Hydro Share": hydro,
        "Wind Share": wind,
        "Solar Share": solar,
        "Fossil Share": fossil,
        "gdp_tier": gdp_tier,
    }


def _tao_bang_4_nhom_2_nam() -> pd.DataFrame:
    """Tao bang mau gom du 4 nhom Q1-Q4 trong 2 nam (2020 va 2024)."""
    return pd.DataFrame(
        [
            # Nam 2020:
            # Q1 (3 nuoc): Renewable Share = [10, 20, 90] -> trung vi = 20.0
            # (Luu y: nuoc C tong san luong rat lon 1000 TWh -> ty trong gop ~76%
            # nhung trung vi cap quoc gia phai dung bang 20.0!)
            _tao_dong_gdp("AA1", 2020, "Q1_thap", 10.0, 8.0, 1.0, 1.0, 85.0, 10.0),
            _tao_dong_gdp("AA2", 2020, "Q1_thap", 20.0, 15.0, 3.0, 2.0, 75.0, 20.0),
            _tao_dong_gdp("AA3", 2020, "Q1_thap", 90.0, 80.0, 5.0, 5.0, 10.0, 1000.0),
            # Q2: trung vi = 25.0
            _tao_dong_gdp("BB1", 2020, "Q2_trung_binh_thap", 25.0, 15.0, 5.0, 5.0, 70.0),
            # Q3: trung vi = 35.0
            _tao_dong_gdp("CC1", 2020, "Q3_trung_binh_cao", 35.0, 20.0, 10.0, 5.0, 55.0),
            # Q4 (3 nuoc): [30, 50, 70] -> trung vi = 50.0 (co dien hat nhan 20%)
            _tao_dong_gdp("DD1", 2020, "Q4_cao", 30.0, 10.0, 15.0, 5.0, 50.0),
            _tao_dong_gdp("DD2", 2020, "Q4_cao", 50.0, 20.0, 20.0, 10.0, 30.0),
            _tao_dong_gdp("DD3", 2020, "Q4_cao", 70.0, 40.0, 20.0, 10.0, 10.0),
            # Nam 2024: BB1 tang tu Q2 len Q3 (nhom GDP thay doi theo nam!)
            # Q1: trung vi = 18.0; Q4: trung vi = 62.0 -> Q4 - Q1 = +44.0 diem %
            _tao_dong_gdp("AA1", 2024, "Q1_thap", 18.0, 12.0, 3.0, 3.0, 80.0),
            _tao_dong_gdp("BB1", 2024, "Q3_trung_binh_cao", 40.0, 20.0, 12.0, 8.0, 50.0),
            _tao_dong_gdp("DD1", 2024, "Q4_cao", 62.0, 15.0, 32.0, 15.0, 25.0),
        ]
    )


def test_phan_tich_gdp_trung_vi_cap_quoc_gia_va_chenh_lech_q4_q1() -> None:
    """Tinh dung trung vi tu ty trong cap quoc gia va chenh lech Q4-Q1 diem %."""
    df_goc = _tao_bang_4_nhom_2_nam()
    ban_sao = df_goc.copy(deep=True)
    pt = PhanTichNhomGdp.tu_tep_cau_hinh(df_goc, TEP_CAU_HINH)

    # Khong lam thay doi DataFrame dau vao
    pd.testing.assert_frame_equal(df_goc, ban_sao)

    bang_tv = pt.trung_vi_tai_tao_theo_nam()
    q1_2020 = bang_tv[(bang_tv["Year"] == 2020) & (bang_tv["gdp_tier"] == "Q1_thap")]
    q4_2020 = bang_tv[(bang_tv["Year"] == 2020) & (bang_tv["gdp_tier"] == "Q4_cao")]
    # Trung vi cap quoc gia [10, 20, 90] phai la 20.0 (khong bi lech boi AA3 1000 TWh)
    assert q1_2020["trung_vi_tai_tao_pct"].iloc[0] == pytest.approx(20.0)
    assert q4_2020["trung_vi_tai_tao_pct"].iloc[0] == pytest.approx(50.0)

    bang_cl = pt.chenh_lech_q4_q1_theo_nam()
    cl_2020 = bang_cl.loc[bang_cl["Year"] == 2020, "chenh_lech_q4_q1_diem_pt"].iloc[0]
    cl_2024 = bang_cl.loc[bang_cl["Year"] == 2024, "chenh_lech_q4_q1_diem_pt"].iloc[0]
    assert cl_2020 == pytest.approx(30.0)
    assert cl_2024 == pytest.approx(44.0)

    bien_dong = pt.phan_tich_bien_dong_chenh_lech()
    assert bien_dong["co_du_q4_va_q1"] is True
    assert bien_dong["thay_doi_dau_den_cuoi_diem_pt"] == pytest.approx(14.0)
    assert bien_dong["trung_vi_chenh_lech_diem_pt"] == pytest.approx(37.0)


def test_phan_tich_gdp_co_cau_4_nguon_va_phan_con_lai() -> None:
    """So sanh 4 nguon chinh va giai thich phan con lai khi tong khac 100%."""
    pt = PhanTichNhomGdp(_tao_bang_4_nhom_2_nam(), cau_hinh=QuanLyCauHinh(TEP_CAU_HINH))
    co_cau = pt.so_sanh_co_cau_nguon_theo_nhom(theo_nam=False)

    q4 = co_cau[co_cau["gdp_tier"] == "Q4_cao"].iloc[0]
    # DD1..DD3 (2020) co tong 4 nguon = 80%, DD1 (2024) co tong 4 nguon = 87%
    assert q4["tong_4_nguon_chinh_trung_vi_pct"] == pytest.approx(80.0)
    assert q4["phan_nguon_con_lai_trung_vi_pct"] == pytest.approx(20.0)


def test_phan_tich_gdp_thieu_nhom_q1_so_sanh_cao_thap_hien_co() -> None:
    """Khi tap du lieu khong co Q1_thap, Q4-Q1 la NaN va tinh dung Q4-Q2."""
    df_khong_q1 = pd.DataFrame(
        [
            _tao_dong_gdp("BIH", 2020, "Q2_trung_binh_thap", 35.0, 30.0, 2.0, 3.0, 65.0),
            _tao_dong_gdp("DEU", 2020, "Q4_cao", 45.0, 5.0, 25.0, 10.0, 40.0),
            _tao_dong_gdp("XKX", 2024, "Q2_trung_binh_thap", 10.0, 5.0, 3.0, 2.0, 90.0),
            _tao_dong_gdp("DEU", 2024, "Q4_cao", 55.0, 5.0, 30.0, 15.0, 35.0),
        ]
    )
    pt = PhanTichNhomGdp.tu_tep_cau_hinh(df_khong_q1, TEP_CAU_HINH)
    bang_cl = pt.chenh_lech_q4_q1_theo_nam()

    assert bang_cl["chenh_lech_q4_q1_diem_pt"].isna().all()
    assert list(bang_cl["chenh_lech_cao_thap_hien_co_diem_pt"]) == pytest.approx(
        [10.0, 45.0]
    )
    bien_dong = pt.phan_tich_bien_dong_chenh_lech()
    assert bien_dong["co_du_q4_va_q1"] is False
    assert "Q1_thap" in bien_dong["nhom_khong_co_du_lieu"]
    assert bien_dong["cap_so_sanh_chinh"] == "Q4_cao - Q2_trung_binh_thap"


def test_phan_tich_gdp_xu_ly_du_lieu_thieu_va_bat_thuong() -> None:
    """Thong ke va loai dung cac dong thieu gdp_tier, mau so <= 0 va ty trong loi."""
    df = pd.DataFrame(
        [
            _tao_dong_gdp("AUT", 2024, "Q4_cao", 75.0),
            _tao_dong_gdp("VNM", 2024, "Q2_trung_binh_thap", 40.0),
            _tao_dong_gdp("XKX", 2005, None, 2.0),  # thieu gdp_tier
            _tao_dong_gdp("BAD", 2024, "Q3_trung_binh_cao", None),  # thieu share
            _tao_dong_gdp("ZER", 2024, "Q3_trung_binh_cao", 20.0, tong_san_luong=0.0),
            _tao_dong_gdp("OVR", 2024, "Q3_trung_binh_cao", 125.0),  # > 100%
            _tao_dong_gdp("OLD", 1995, "Q4_cao", 50.0),  # ngoai 2000-2025
        ]
    )
    pt = PhanTichNhomGdp.tu_tep_cau_hinh(df, TEP_CAU_HINH)

    assert len(pt) == 2
    bc = pt.bao_cao_du_lieu_thieu
    assert bc["so_dong_vao"] == 7
    assert bc["so_dong_ngoai_khoang_nam"] == 1
    assert bc["so_dong_thieu_hoac_sai_gdp_tier"] == 1
    assert bc["so_dong_thieu_renewable_share"] == 1
    assert bc["so_dong_mau_so_khong_duong"] == 1
    assert bc["so_dong_ty_trong_bat_thuong"] == 1
    assert bc["so_dong_hop_le"] == 2


def test_phan_tich_gdp_trung_khoa_iso3_year() -> None:
    """Phat LoiDinhDangDuLieu khi phat hien ban ghi trung khoa (iso3, Year)."""
    df_trung = pd.DataFrame(
        [
            _tao_dong_gdp("AUT", 2024, "Q4_cao", 75.0),
            _tao_dong_gdp("AUT", 2024, "Q4_cao", 76.0),
        ]
    )
    with pytest.raises(LoiDinhDangDuLieu, match="trung khoa"):
        PhanTichNhomGdp.tu_tep_cau_hinh(df_trung, TEP_CAU_HINH)


def test_phan_tich_gdp_ca_bien_bang_rong() -> None:
    """Ca bien 1: phat LoiDuLieuRong khi bang dau vao rong."""
    with pytest.raises(LoiDuLieuRong):
        phan_tich_nhom_gdp(pd.DataFrame(), cau_hinh=TEP_CAU_HINH)


def test_phan_tich_gdp_ca_bien_thieu_cot_bat_buoc() -> None:
    """Ca bien 2: phat LoiThieuCot khi thieu cot bat buoc gdp_tier."""
    df_thieu = _tao_bang_4_nhom_2_nam().drop(columns=["gdp_tier"])
    with pytest.raises(LoiThieuCot, match="gdp_tier"):
        phan_tich_nhom_gdp(df_thieu, cau_hinh=TEP_CAU_HINH)


def test_phan_tich_gdp_ca_bien_cot_toan_gia_tri_thieu() -> None:
    """Ca bien 3: phat LoiDinhDangDuLieu khi cot gdp_tier hoac Renewable Share toan NA."""
    df_thieu_tier = _tao_bang_4_nhom_2_nam()
    df_thieu_tier["gdp_tier"] = pd.NA
    with pytest.raises(LoiDinhDangDuLieu, match="gdp_tier"):
        phan_tich_nhom_gdp(df_thieu_tier, cau_hinh=TEP_CAU_HINH)

    df_thieu_share = _tao_bang_4_nhom_2_nam()
    df_thieu_share["Renewable Share"] = pd.NA
    with pytest.raises(LoiDinhDangDuLieu, match="Renewable Share"):
        phan_tich_nhom_gdp(df_thieu_share, cau_hinh=TEP_CAU_HINH)


def test_phan_tich_gdp_luu_bang_va_phuong_thuc_dac_biet(tmp_path: Path) -> None:
    """Kiem tra __len__, __repr__, __eq__, ham vo mong va luu CSV/JSON."""
    df = _tao_bang_4_nhom_2_nam()
    pt_1 = PhanTichNhomGdp.tu_tep_cau_hinh(df, TEP_CAU_HINH)
    pt_2 = PhanTichNhomGdp(df, cau_hinh=QuanLyCauHinh(TEP_CAU_HINH))

    assert pt_1 == pt_2
    assert len(pt_1) == 11
    assert "PhanTichNhomGdp" in repr(pt_1)
    assert pt_1.khoang_nam == (2000, 2025)

    ket_qua_ham = phan_tich_nhom_gdp(df, cau_hinh=TEP_CAU_HINH)
    assert set(ket_qua_ham.keys()) == {
        "trung_vi_tai_tao_theo_nam",
        "chenh_lech_q4_q1",
        "co_cau_nguon_theo_nhom",
        "co_cau_nguon_theo_nhom_nam",
        "tom_tat",
    }

    cac_tep = pt_1.luu_ket_qua_bang(thu_muc_ra=tmp_path)
    assert len(cac_tep) == 5
    for tep in cac_tep.values():
        assert tep.is_file() and tep.stat().st_size > 0


def test_ve_bieu_do_gdp_xuat_3_tep_png_hop_le(tmp_path: Path) -> None:
    """Kiem tra VeBieuDoGdp va ve_bieu_do_gdp xuat du 3 tep PNG hop le >= 150 dpi."""
    ket_qua = phan_tich_nhom_gdp(_tao_bang_4_nhom_2_nam(), cau_hinh=TEP_CAU_HINH)
    bo_ve_1 = VeBieuDoGdp.tu_tep_cau_hinh(thu_muc_ra=tmp_path, duong_dan=TEP_CAU_HINH)
    bo_ve_2 = VeBieuDoGdp(thu_muc_ra=tmp_path, cau_hinh=QuanLyCauHinh(TEP_CAU_HINH))

    assert bo_ve_1 == bo_ve_2
    assert bo_ve_1.dpi >= 150
    assert bo_ve_1.thu_muc_ra == tmp_path
    assert "VeBieuDoGdp" in repr(bo_ve_1)

    cac_hinh = ve_bieu_do_gdp(
        bang_trung_vi=ket_qua["trung_vi_tai_tao_theo_nam"],
        bang_chenh_lech=ket_qua["chenh_lech_q4_q1"],
        bang_co_cau=ket_qua["co_cau_nguon_theo_nhom"],
        thu_muc_ra=tmp_path,
        cau_hinh=TEP_CAU_HINH,
    )
    assert len(cac_hinh) == 3
    for hinh in cac_hinh:
        assert hinh.is_file()
        assert hinh.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_ve_bieu_do_gdp_ca_bien_bang_rong_va_dpi_thap(tmp_path: Path) -> None:
    """Phat LoiDuLieuRong khi bang ve rong va LoiDinhDangDuLieu khi dpi < 150."""
    with pytest.raises(LoiDinhDangDuLieu):
        VeBieuDoGdp(thu_muc_ra=tmp_path, cau_hinh={"bieu_do": {"dpi": 72}})

    bo_ve = VeBieuDoGdp(thu_muc_ra=tmp_path, cau_hinh=TEP_CAU_HINH)
    with pytest.raises(LoiDuLieuRong):
        bo_ve.ve_trung_vi_tai_tao_theo_nhom_gdp(pd.DataFrame())
    with pytest.raises(LoiThieuCot):
        bo_ve.ve_co_cau_nguon_theo_nhom_gdp(pd.DataFrame({"gdp_tier": ["Q4_cao"]}))
