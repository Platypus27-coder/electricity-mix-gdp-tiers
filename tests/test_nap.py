"""Bo kiem thu cho chuc nang nap du lieu CSV Ember."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from co_cau_dien_gdp import nap_du_lieu  # noqa: E402
from co_cau_dien_gdp.lop_co_so import (  # noqa: E402
    LoiDinhDangDuLieu,
    LoiDuLieuRong,
    LoiTepKhongTonTai,
    LoiThieuCot,
)
from co_cau_dien_gdp.nap import BoNapEmberCsv  # noqa: E402

THU_MUC_MAU = Path(__file__).resolve().parent / "du_lieu_mau"
TEP_MONTHLY_MAU = THU_MUC_MAU / "ember_monthly_mau.csv"
TEP_YEARLY_MAU = THU_MUC_MAU / "ember_yearly_mau.csv"


def _tinh_sha256(duong_dan: Path) -> str:
    """Tinh ma bam SHA-256 cua tep de kiem tra tinh nguyen ven."""
    return hashlib.sha256(duong_dan.read_bytes()).hexdigest()


def test_nap_du_lieu_csv_monthly_hop_le() -> None:
    """Doc thanh cong tep mau Ember Monthly va kiem tra cau truc co ban."""
    df = nap_du_lieu(TEP_MONTHLY_MAU)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 34
    assert len(df.columns) == 23
    assert "Date" in df.columns
    assert "Türkiye" in set(df["Area"])


def test_nap_du_lieu_csv_yearly_hop_le() -> None:
    """Doc thanh cong tep mau Ember Yearly va kiem tra cot Year."""
    df = nap_du_lieu(TEP_YEARLY_MAU)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 35
    assert "Year" in df.columns
    assert "Germany" in set(df["Area"])


def test_nap_du_lieu_khong_thay_doi_tep_goc() -> None:
    """Dam bao ham nap_du_lieu khong sua doi mot byte nao cua tep goc."""
    ma_bam_truoc = _tinh_sha256(TEP_MONTHLY_MAU)
    _ = nap_du_lieu(TEP_MONTHLY_MAU)
    ma_bam_sau = _tinh_sha256(TEP_MONTHLY_MAU)

    assert ma_bam_truoc == ma_bam_sau


def test_nap_du_lieu_encoding_utf8_bom(tmp_path: Path) -> None:
    """Doc dung tep CSV co UTF-8 BOM va ten cot dau khong dinh ky tu la."""
    noi_dung = TEP_MONTHLY_MAU.read_text(encoding="utf-8")
    tep_bom = tmp_path / "ember_bom.csv"
    tep_bom.write_text(noi_dung, encoding="utf-8-sig")

    df = nap_du_lieu(tep_bom)

    assert df.columns[0] == "Area"
    assert len(df) == 34


def test_nap_du_lieu_tep_khong_ton_tai(tmp_path: Path) -> None:
    """Phat LoiTepKhongTonTai khi truyen duong dan khong ton tai."""
    tep_khong_co = tmp_path / "khong_ton_tai.csv"

    with pytest.raises(LoiTepKhongTonTai):
        nap_du_lieu(tep_khong_co)


def test_nap_du_lieu_duong_dan_la_thu_muc(tmp_path: Path) -> None:
    """Phat LoiTepKhongTonTai khi duong dan la thu muc thay vi tep CSV."""
    with pytest.raises(LoiTepKhongTonTai):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_sai_duoi_tep(tmp_path: Path) -> None:
    """Phat LoiDinhDangDuLieu khi tep khong co phan mo rong .csv."""
    tep_txt = tmp_path / "du_lieu.txt"
    tep_txt.write_text("noi dung bat ky", encoding="utf-8")

    with pytest.raises(LoiDinhDangDuLieu):
        nap_du_lieu(tep_txt)


def test_nap_du_lieu_sai_encoding(tmp_path: Path) -> None:
    """Phat LoiDinhDangDuLieu khi tep chua byte khong hop le voi UTF-8."""
    tep_loi_ma = tmp_path / "sai_encoding.csv"
    tep_loi_ma.write_bytes(b"\xff\xfeArea,Year\nAustria,2024\n")

    with pytest.raises(LoiDinhDangDuLieu):
        nap_du_lieu(tep_loi_ma)


def test_nap_du_lieu_bang_rong_khong_byte(tmp_path: Path) -> None:
    """Phat LoiDuLieuRong khi tep CSV co kich thuoc 0 byte."""
    tep_rong = tmp_path / "rong.csv"
    tep_rong.write_bytes(b"")

    with pytest.raises(LoiDuLieuRong):
        nap_du_lieu(tep_rong)


def test_nap_du_lieu_bang_rong_chi_co_tieu_de(tmp_path: Path) -> None:
    """Phat LoiDuLieuRong khi tep CSV chi co dong tieu de, 0 dong du lieu."""
    dong_tieu_de = TEP_MONTHLY_MAU.read_text(encoding="utf-8").splitlines()[0]
    tep_chi_tieu_de = tmp_path / "chi_tieu_de.csv"
    tep_chi_tieu_de.write_text(dong_tieu_de + "\n", encoding="utf-8")

    with pytest.raises(LoiDuLieuRong):
        nap_du_lieu(tep_chi_tieu_de)


def test_nap_du_lieu_thieu_cot_bat_buoc(tmp_path: Path) -> None:
    """Phat LoiThieuCot khi tep CSV thieu mot cot bat buoc (Generation (TWh))."""
    df_mau = pd.read_csv(TEP_MONTHLY_MAU)
    df_thieu = df_mau.drop(columns=["Generation (TWh)"])
    tep_thieu_cot = tmp_path / "thieu_cot.csv"
    df_thieu.to_csv(tep_thieu_cot, index=False)

    with pytest.raises(LoiThieuCot, match="Generation \\(TWh\\)"):
        nap_du_lieu(tep_thieu_cot)


def test_nap_du_lieu_thieu_cot_thoi_gian(tmp_path: Path) -> None:
    """Phat LoiThieuCot khi tep CSV thieu ca cot Date lan cot Year."""
    df_mau = pd.read_csv(TEP_MONTHLY_MAU)
    df_thieu_thoi_gian = df_mau.drop(columns=["Date"])
    tep_thieu = tmp_path / "thieu_thoi_gian.csv"
    df_thieu_thoi_gian.to_csv(tep_thieu, index=False)

    with pytest.raises(LoiThieuCot):
        nap_du_lieu(tep_thieu)


def test_nap_du_lieu_sai_dinh_dang_ngay(tmp_path: Path) -> None:
    """Phat LoiDinhDangDuLieu khi cot Date khong chua gia tri ngay hop le."""
    df_mau = pd.read_csv(TEP_MONTHLY_MAU).head(3).copy()
    df_mau["Date"] = "khong_phai_ngay"
    tep_sai_ngay = tmp_path / "sai_ngay.csv"
    df_mau.to_csv(tep_sai_ngay, index=False)

    with pytest.raises(LoiDinhDangDuLieu, match="Date"):
        nap_du_lieu(tep_sai_ngay)


def test_bo_nap_ember_tu_cau_hinh_chuan_monthly() -> None:
    """Kiem tra tu_cau_hinh khop cau truc cau_hinh.yaml moi cho tep Monthly."""
    cau_hinh_moi = {
        "duong_dan": {"raw": str(THU_MUC_MAU)},
        "tep_du_lieu": {"san_luong_dien_theo_thang": "ember_monthly_mau.csv"},
        "cot": {
            "ember_thang_goc": [
                "Area",
                "ISO 3 code",
                "Date",
                "Area type",
                "Electricity source",
                "Is aggregated source",
                "Generation (TWh)",
            ]
        },
    }
    bo_nap = BoNapEmberCsv.tu_cau_hinh(
        cau_hinh_moi, khoa_duong_dan="san_luong_dien_theo_thang"
    )

    assert bo_nap.duong_dan == TEP_MONTHLY_MAU
    assert "Date" in bo_nap.cot_bat_buoc
    assert len(bo_nap.nap()) == 34


def test_bo_nap_ember_tu_cau_hinh_chuan_yearly() -> None:
    """Kiem tra tu_cau_hinh khop cau truc cau_hinh.yaml moi cho tep Yearly."""
    cau_hinh_moi = {
        "duong_dan": {"raw": str(THU_MUC_MAU)},
        "tep_du_lieu": {"san_luong_dien_theo_nam": "ember_yearly_mau.csv"},
        "cot": {
            "ember_nam_goc": [
                "Area",
                "ISO 3 code",
                "Year",
                "Area type",
                "Electricity source",
                "Is aggregated source",
                "Generation (TWh)",
            ]
        },
    }
    bo_nap = BoNapEmberCsv.tu_cau_hinh(
        cau_hinh_moi, khoa_duong_dan="san_luong_dien_theo_nam"
    )

    assert bo_nap.duong_dan == TEP_YEARLY_MAU
    assert "Year" in bo_nap.cot_bat_buoc
    assert len(bo_nap.nap()) == 35


def test_bo_nap_ember_tu_cau_hinh_va_phuong_thuc_dac_biet() -> None:
    """Kiem tra classmethod tu_cau_hinh, property, __repr__ va __eq__."""
    cau_hinh_gia = {
        "du_lieu": {"ember_monthly": str(TEP_MONTHLY_MAU)},
        "tham_so": {"encoding": "utf-8"},
    }
    bo_nap_1 = BoNapEmberCsv.tu_cau_hinh(cau_hinh_gia, khoa_duong_dan="ember_monthly")
    bo_nap_2 = BoNapEmberCsv(duong_dan=TEP_MONTHLY_MAU, encoding="utf-8")

    assert bo_nap_1 == bo_nap_2
    assert bo_nap_1.encoding == "utf-8"
    assert "BoNapEmberCsv" in repr(bo_nap_1)
    assert len(bo_nap_1.nap()) == 34
