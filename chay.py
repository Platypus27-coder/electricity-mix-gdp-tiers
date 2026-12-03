"""Diem vao duy nhat de nap, lam sach, phan tich va ve bieu do."""

import argparse
import json
import logging
import pickle
import platform
import sys
import time
from pathlib import Path
from typing import Sequence

import pandas as pd

from src.co_cau_dien_gdp.bieu_do import BoBieuDo
from src.co_cau_dien_gdp.cau_hinh import CauHinhError, QuanLyCauHinh
from src.co_cau_dien_gdp.lam_sach import lam_sach, thong_ke_lam_sach
from src.co_cau_dien_gdp.lop_co_so import DuLieuError
from src.co_cau_dien_gdp.nap import NapThuMucDuLieu
from src.co_cau_dien_gdp.phan_tich import BoPhanTich


def tao_bo_ghi_log(duong_dan: Path) -> None:
    """Cau hinh logging ghi thoi diem va thong tin vao tep nhat ky."""
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(duong_dan, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )


def ghi_bat_dau(giai_doan: str) -> float:
    """Ghi thoi diem bat dau va tra ve moc thoi gian de tinh thoi luong."""
    logging.info("BAT_DAU giai_doan=%s", giai_doan)
    return time.perf_counter()


def ghi_tong_ket(
    giai_doan: str,
    bat_dau: float,
    so_dong_vao: int,
    so_dong_ra: int,
    ly_do_loai: str,
    so_dong_bi_loai: int | None = None,
) -> None:
    """Ghi so dong dau vao, dau ra, bi loai va ly do cua giai doan."""
    bi_loai = (
        max(so_dong_vao - so_dong_ra, 0)
        if so_dong_bi_loai is None else so_dong_bi_loai
    )
    logging.info(
        "KET_THUC giai_doan=%s vao=%s ra=%s bi_loai=%s ly_do=%s "
        "thoi_gian_giay=%.2f",
        giai_doan,
        so_dong_vao,
        so_dong_ra,
        bi_loai,
        ly_do_loai,
        time.perf_counter() - bat_dau,
    )


def nap_du_lieu(raw_dir: Path, data: dict, raw_file: Path) -> pd.DataFrame:
    """Nap cac tep CSV trong raw, ghep du lieu va luu bang trung gian."""
    bat_dau = ghi_bat_dau("nap")
    df_raw = NapThuMucDuLieu(raw_dir, data).nap()
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    df_raw.to_csv(raw_file, index=False, encoding="utf-8")
    ghi_tong_ket("nap", bat_dau, len(df_raw), len(df_raw), "khong loai dong")
    return df_raw


def doc_bang_tho(raw_dir: Path, data: dict, raw_file: Path) -> pd.DataFrame:
    """Doc bang trung gian; neu chua co thi nap tu cac tep CSV goc."""
    if raw_file.is_file():
        return pd.read_csv(raw_file)
    return nap_du_lieu(raw_dir, data, raw_file)


def lam_sach_du_lieu(
    raw_dir: Path,
    data: dict,
    raw_file: Path,
    clean_file: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Lam sach bang da ghep va tra ve bang tho, bang sach, thong ke."""
    df_raw = doc_bang_tho(raw_dir, data, raw_file)
    bat_dau = ghi_bat_dau("lam-sach")
    phan_tich_cfg = data["phan_tich"]
    df_clean = lam_sach(
        df_raw,
        chuan_hoa_nguon=phan_tich_cfg["chuan_hoa_nguon"],
        nam_bat_dau=int(phan_tich_cfg["nam_bat_dau"]),
        nam_ket_thuc=int(phan_tich_cfg["nam_ket_thuc"]),
    )
    stats = thong_ke_lam_sach(
        df_raw, df_clean, phan_tich_cfg["chuan_hoa_nguon"]
    )
    clean_file.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(clean_file, index=False, encoding="utf-8")
    ly_do = (
        f"thieu={stats['gia_tri_thieu']}; trung={stats['ban_ghi_trung']}; "
        f"kieu_sai={stats['kieu_sai']}; "
        f"danh_muc_chuan_hoa={stats['danh_muc_chuan_hoa']}; "
        "loc nam ngoai khoang phan tich va gia tri am/khong hop le"
    )
    ghi_tong_ket("lam-sach", bat_dau, len(df_raw), len(df_clean), ly_do)
    return df_raw, df_clean, stats


def phan_tich_du_lieu(
    clean_file: Path,
    data: dict,
    analysis_file: Path,
    bang_dir: Path,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Phan tich bang sach, luu ket qua pickle va cac bang CSV."""
    if not clean_file.is_file():
        raise DuLieuError(
            f"Chua co tep du lieu sach '{clean_file}'. "
            "Hay chay giai doan lam-sach."
        )
    bat_dau = ghi_bat_dau("phan-tich")
    df_clean = pd.read_csv(clean_file, parse_dates=["date"])
    result = BoPhanTich(df_clean, data).tra_loi()
    bang_dir.mkdir(parents=True, exist_ok=True)
    for ten, bang in result.items():
        if isinstance(bang, pd.DataFrame):
            bang.to_csv(bang_dir / f"{ten}.csv", index=False, encoding="utf-8")
    analysis_file.parent.mkdir(parents=True, exist_ok=True)
    with analysis_file.open("wb") as tep:
        pickle.dump(result, tep)
    so_dong_ra = len(result["du_lieu_chi_tiet"])
    ghi_tong_ket(
        "phan-tich", bat_dau, len(df_clean), so_dong_ra,
        "tong hop theo quoc gia, nam, thang va nguon dien; khong loai them dong",
        so_dong_bi_loai=0,
    )
    return df_clean, result


def ve_bieu_do(
    result: dict[str, object], hinh_dir: Path, dpi: int
) -> list[Path]:
    """Ve cac bieu do PNG voi DPI doc tu cau hinh."""
    bat_dau = ghi_bat_dau("bieu-do")
    files = BoBieuDo(result, dpi=dpi).ve(hinh_dir)
    so_dong_vao = len(result["du_lieu_chi_tiet"])
    ghi_tong_ket(
        "bieu-do", bat_dau, so_dong_vao, so_dong_vao,
        "khong loai ban ghi; tao tep PNG tu cac bang ket qua",
        so_dong_bi_loai=0,
    )
    logging.info("bieu-do so_tep_png=%s", len(files))
    return files


def tao_tom_tat(
    data: dict,
    raw_dir: Path,
    df_raw: pd.DataFrame,
    df_clean: pd.DataFrame,
    stats: dict[str, int],
    result: dict[str, object],
    files: list[Path],
    out_dir: Path,
    bat_dau_toan_bo: float,
) -> None:
    """Ghi tom tat JSON theo dung cac khoa bat buoc cua muc 5.4."""
    bang_dir = out_dir / "bang"
    summary = {
        "nhom": data["du_an"].get("nhom", ""),
        "thanh_vien": [
            str(member.get("mssv", ""))
            for member in data["du_an"].get("thanh_vien", [])
        ],
        "cau_hoi": data["du_an"]["cau_hoi"],
        "nguon_du_lieu": [
            {
                "ten": ten_tep,
                "loai": "csv",
                "duong_dan": (raw_dir / ten_tep).as_posix(),
            }
            for ten_tep in data["tep_du_lieu"].values()
        ],
        "so_dong_tho": int(len(df_raw)),
        "so_dong_sach": int(len(df_clean)),
        "thong_ke_lam_sach": stats,
        "ket_qua": {
            "chenh_lech_trung_vi_diem_phan_tram":
                result["chenh_lech_diem_phan_tram"],
            "trung_vi_theo_nhom_gdp":
                result["trung_vi_theo_nhom_gdp"].to_dict(orient="records"),
            "co_cau_theo_nam":
                result["co_cau_theo_nam"].to_dict(orient="records"),
            "co_cau_theo_mua":
                result["co_cau_theo_mua"].to_dict(orient="records"),
        },
        "hinh": [Path(path).as_posix() for path in files],
        "bang": [
            path.as_posix() for path in sorted(bang_dir.glob("*.csv"))
        ],
        "seed": int(data.get("seed", 2026)),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(
            time.perf_counter() - bat_dau_toan_bo, 2
        ),
    }
    summary_path = Path(data["duong_dan"]["tom_tat"])
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def chay(giai_doan: str, tep_cau_hinh: str) -> None:
    """Chay mot giai doan hoac toan bo quy trinh phan tich."""
    bat_dau_toan_bo = time.perf_counter()
    cfg = QuanLyCauHinh(tep_cau_hinh)
    data = cfg.du_lieu
    tao_bo_ghi_log(Path(data["duong_dan"]["nhat_ky"]))

    raw_dir = Path(data["duong_dan"]["raw"])
    interim_dir = Path(data["duong_dan"]["interim"])
    processed_dir = Path(data["duong_dan"]["processed"])
    out_dir = Path(data["duong_dan"]["ket_qua"])
    bang_dir = Path(data["duong_dan"].get("bang", out_dir / "bang"))
    hinh_dir = Path(data["duong_dan"]["hinh"])

    for directory in (interim_dir, processed_dir, bang_dir, hinh_dir):
        directory.mkdir(parents=True, exist_ok=True)

    raw_file = interim_dir / "du_lieu_da_ghep.csv"
    clean_file = processed_dir / "du_lieu_sach.csv"
    analysis_file = processed_dir / "ket_qua_phan_tich.pkl"

    if giai_doan == "nap":
        nap_du_lieu(raw_dir, data, raw_file)
        print("[xong] nap")
        return

    if giai_doan == "lam-sach":
        lam_sach_du_lieu(raw_dir, data, raw_file, clean_file)
        print("[xong] lam-sach")
        return

    if giai_doan == "phan-tich":
        if not clean_file.is_file():
            lam_sach_du_lieu(raw_dir, data, raw_file, clean_file)
        phan_tich_du_lieu(clean_file, data, analysis_file, bang_dir)
        print("[xong] phan-tich")
        return

    if giai_doan == "bieu-do":
        if not analysis_file.is_file():
            raise DuLieuError(
                f"Chua co tep ket qua '{analysis_file}'. "
                "Hay chay --giai-doan phan-tich truoc."
            )
        with analysis_file.open("rb") as tep:
            result = pickle.load(tep)
        ve_bieu_do(result, hinh_dir, int(data["bieu_do"]["dpi"]))
        print("[xong] bieu-do")
        return

    # Giai doan tat-ca: luon tao lai toan bo ket qua tu cac tep raw.
    df_raw = nap_du_lieu(raw_dir, data, raw_file)
    df_raw, df_clean, stats = lam_sach_du_lieu(
        raw_dir, data, raw_file, clean_file
    )
    _, result = phan_tich_du_lieu(clean_file, data, analysis_file, bang_dir)
    files = ve_bieu_do(result, hinh_dir, int(data["bieu_do"]["dpi"]))
    tao_tom_tat(
        data, raw_dir, df_raw, df_clean, stats, result, files, out_dir,
        bat_dau_toan_bo,
    )
    logging.info(
        "HOAN_TAT toan_bo thoi_gian_giay=%.2f",
        time.perf_counter() - bat_dau_toan_bo,
    )
    print("[xong] tat-ca")


def main(argv: Sequence[str] | None = None) -> int:
    """Phan tich tham so dong lenh va tra ve ma thoat cua chuong trinh."""
    parser = argparse.ArgumentParser(
        description="Phan tich co cau dien va GDP PPP theo quoc gia"
    )
    parser.add_argument(
        "--giai-doan",
        required=True,
        choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"],
    )
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args(argv)
    try:
        chay(args.giai_doan, args.cau_hinh)
    except (CauHinhError, DuLieuError, FileNotFoundError, KeyError, ValueError) as exc:
        logging.error("LOI: %s", exc)
        print(f"[loi] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # Ghi truy vet vao log, khong de lo ra terminal.
        logging.exception("LOI KHONG DU KIEN: %s", exc)
        print(
            f"[loi] Khong the hoan tat quy trinh. Chi tiet: {exc}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())