"""Phan tich co cau nguon dien va xu huong ty trong tai tao theo mua."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot
from .phan_tich import (
    DUONG_DAN_CAU_HINH_MAC_DINH,
    TongHopDienGdp,
    chia_phan_tram,
    tinh_tong,
)

NHAT_KY = logging.getLogger(__name__)


def _doc_cau_hinh(
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None,
) -> dict[str, Any]:
    """Chuan hoa dau vao cau hinh ve tu dien tham so."""
    if isinstance(config, QuanLyCauHinh):
        return config.du_lieu
    if isinstance(config, dict):
        return config
    if config is None or isinstance(config, (str, Path)):
        return QuanLyCauHinh(config or DUONG_DAN_CAU_HINH_MAC_DINH).du_lieu
    raise LoiDinhDangDuLieu("config phai la QuanLyCauHinh, dict, str, Path hoac None.")


def _lay_muc(du_lieu: dict[str, Any], khoa: str) -> dict[str, Any]:
    """Lay mot muc bat buoc dang tu dien tu cau hinh YAML."""
    muc = du_lieu.get(khoa)
    if not isinstance(muc, dict):
        raise LoiDinhDangDuLieu(f"Thieu muc '{khoa}' hop le trong cau hinh.")
    return muc


def _doc_chuoi(muc: dict[str, Any], khoa: str, nhan: str) -> str:
    """Doc chuoi khong rong tu cau hinh YAML."""
    val = muc.get(khoa)
    if not isinstance(val, str) or not val.strip():
        raise LoiDinhDangDuLieu(f"Thieu gia tri chuoi '{nhan}' trong cau hinh.")
    return val.strip()


def _doc_ds_chuoi(muc: dict[str, Any], khoa: str, nhan: str) -> list[str]:
    """Doc danh sach chuoi khong rong tu cau hinh YAML."""
    ds = muc.get(khoa)
    if not isinstance(ds, list) or not ds:
        raise LoiDinhDangDuLieu(f"Thieu danh sach '{nhan}' trong cau hinh.")
    kq = [str(item).strip() for item in ds]
    if any(not item for item in kq):
        raise LoiDinhDangDuLieu(f"Danh sach '{nhan}' chua phan tu rong.")
    return kq


def _kiem_tra_so_nguyen(gia_tri: Any, nhan: str, toi_thieu: int | None = None) -> int:
    """Kiem tra gia tri la so nguyen hop le (khong phai bool)."""
    if isinstance(gia_tri, bool) or not isinstance(gia_tri, int):
        raise LoiDinhDangDuLieu(f"Gia tri '{nhan}' phai la so nguyen.")
    if toi_thieu is not None and gia_tri < toi_thieu:
        raise LoiDinhDangDuLieu(f"Gia tri '{nhan}' phai >= {toi_thieu}.")
    return gia_tri


class PhanTichTheoMua:
    """Phan tich co cau nguon phat dien va ty trong tai tao theo mua.

    Lop chua doi tuong TongHopDienGdp (Giai doan 2) de dung dung chi so san luong
    va ty trong tu Ember Monthly; toan bo tham so duoc doc tu cau_hinh.yaml.

    Tham so:
        bo_tong_hop: Doi tuong TongHopDienGdp cua Giai doan 2; neu None tu tao.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong PhanTichTheoMua.

    Ngoai le:
        LoiDinhDangDuLieu: Khi cau hinh thieu tham so bat buoc hoac sai kieu.
        CauHinhError: Khi tep cau hinh khong ton tai hoac sai cu phap YAML.
    """

    def __init__(
        self,
        bo_tong_hop: TongHopDienGdp | None = None,
        config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    ) -> None:
        """Khoi tao bo phan tich theo mua tu cau_hinh.yaml va TongHopDienGdp.

        Tham so:
            bo_tong_hop: Doi tuong TongHopDienGdp; neu None tu tao.
            config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiDinhDangDuLieu: Khi cau hinh sai kieu hoac thieu khoa bat buoc.
            CauHinhError: Khi tep cau hinh khong hop le.
        """
        if bo_tong_hop is not None and not isinstance(bo_tong_hop, TongHopDienGdp):
            raise LoiDinhDangDuLieu(
                "bo_tong_hop phai la doi tuong TongHopDienGdp hoac None."
            )

        if config is None and bo_tong_hop is not None:
            self._bo_tong_hop = bo_tong_hop
            self.config: dict[str, Any] = bo_tong_hop.config
        else:
            self.config = _doc_cau_hinh(config)
            self._bo_tong_hop = (
                bo_tong_hop
                if bo_tong_hop is not None
                else TongHopDienGdp(config=self.config)
            )

        cfg = _lay_muc(self.config, "phan_tich")
        duong_dan_cfg = _lay_muc(self.config, "duong_dan")
        tep_cfg = _lay_muc(self.config, "tep_du_lieu")
        cot_cfg = _lay_muc(self.config, "cot")
        tham_so_cfg = _lay_muc(self.config, "tham_so")

        self._encoding = _doc_chuoi(tham_so_cfg, "encoding", "tham_so.encoding")
        self._thu_muc_mac_dinh = Path(
            _doc_chuoi(duong_dan_cfg, "phan_tich_mua", "duong_dan.phan_tich_mua")
        )
        self._ten_tep = {
            "co_cau": _doc_chuoi(tep_cfg, "bang_co_cau_mua", "tep_du_lieu.bang_co_cau_mua"),
            "xu_huong": _doc_chuoi(
                tep_cfg, "bang_xu_huong_mua_nam", "tep_du_lieu.bang_xu_huong_mua_nam"
            ),
            "tom_tat": _doc_chuoi(
                tep_cfg, "tom_tat_phan_tich_mua", "tep_du_lieu.tom_tat_phan_tich_mua"
            )
        }

        self._nam_dau = _kiem_tra_so_nguyen(
            cfg.get("nam_bat_dau_theo_thang"), "phan_tich.nam_bat_dau_theo_thang"
        )
        self._nam_cuoi = _kiem_tra_so_nguyen(
            cfg.get("nam_ket_thuc"), "phan_tich.nam_ket_thuc"
        )
        if self._nam_dau > self._nam_cuoi:
            raise LoiDinhDangDuLieu(
                "phan_tich.nam_bat_dau_theo_thang phai <= phan_tich.nam_ket_thuc."
            )

        chi_mua_du = cfg.get("chi_mua_day_du")
        if not isinstance(chi_mua_du, bool):
            raise LoiDinhDangDuLieu("Gia tri 'phan_tich.chi_mua_day_du' phai la bool.")
        self._chi_mua_day_du = chi_mua_du

        self._lam_tron_bang = _kiem_tra_so_nguyen(
            cfg.get("so_chu_so_thap_phan_bang"),
            "phan_tich.so_chu_so_thap_phan_bang",
            toi_thieu=0,
        )
        self._lam_tron_tom_tat = _kiem_tra_so_nguyen(
            cfg.get("so_chu_so_thap_phan_tom_tat"),
            "phan_tich.so_chu_so_thap_phan_tom_tat",
            toi_thieu=0,
        )

        self._quy_uoc_mua: dict[int, str] = dict(self._bo_tong_hop.quy_uoc_mua)
        thu_tu_raw = _doc_ds_chuoi(cfg, "thu_tu_mua", "phan_tich.thu_tu_mua")
        if set(thu_tu_raw) != set(self._quy_uoc_mua.values()):
            raise LoiDinhDangDuLieu(
                "Danh sach 'phan_tich.thu_tu_mua' khong khop 'phan_tich.mua'."
            )
        self._thu_tu_mua = thu_tu_raw
        self._nguon_chinh = list(self._bo_tong_hop.nguon_chinh)

        self._ung_vien_iso3 = _doc_ds_chuoi(cot_cfg, "ung_vien_iso3", "cot.ung_vien_iso3")
        self._ung_vien_ngay = _doc_ds_chuoi(cot_cfg, "ung_vien_ngay", "cot.ung_vien_ngay")
        self._ung_vien_nam = _doc_ds_chuoi(cot_cfg, "ung_vien_nam", "cot.ung_vien_nam")
        self._ung_vien_mua = _doc_ds_chuoi(cot_cfg, "ung_vien_mua", "cot.ung_vien_mua")
        self._cot_nguon_dai = _doc_chuoi(cot_cfg, "nguon_dang_dai", "cot.nguon_dang_dai")
        self._cot_san_luong_dai = _doc_chuoi(
            cot_cfg, "san_luong_dang_dai", "cot.san_luong_dang_dai"
        )
        self._cot_mua_day_du = _doc_chuoi(cot_cfg, "co_mua_day_du", "cot.co_mua_day_du")
        self._cot_chi_so_gd2 = _doc_ds_chuoi(
            cot_cfg, "chi_so_giai_doan_2", "cot.chi_so_giai_doan_2"
        )

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        duong_dan: str | Path = DUONG_DAN_CAU_HINH_MAC_DINH,
    ) -> PhanTichTheoMua:
        """Khoi tao PhanTichTheoMua truc tiep tu tep cau_hinh.yaml.

        Tham so:
            duong_dan: Duong dan tuong doi toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong PhanTichTheoMua.

        Ngoai le:
            CauHinhError: Khi tep cau hinh khong ton tai hoac sai cu phap.
            LoiDinhDangDuLieu: Khi cau hinh thieu tham so bat buoc.
        """
        ql = QuanLyCauHinh(duong_dan)
        return cls(bo_tong_hop=TongHopDienGdp(config=ql), config=ql)

    @property
    def khoang_nam(self) -> tuple[int, int]:
        """Tra ve khoang nam phan tich theo thang (nam_dau, nam_cuoi).

        Tham so:
            Khong co tham so.

        Tra ve:
            Bo hai so nguyen (nam_dau, nam_cuoi).

        Ngoai le:
            Khong phat ngoai le.
        """
        return (self._nam_dau, self._nam_cuoi)

    @property
    def thu_tu_mua(self) -> list[str]:
        """Tra ve danh sach cac mua theo thu tu chuan tu cau_hinh.yaml.

        Tham so:
            Khong co tham so.

        Tra ve:
            Danh sach ten mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        return list(self._thu_tu_mua)

    @property
    def quy_uoc_mua_mo_ta(self) -> dict[str, list[int]]:
        """Tra ve ban do moi mua gom nhung thang nao theo cau_hinh.yaml.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien dang {ten_mua: [cac_thang]}.

        Ngoai le:
            Khong phat ngoai le.
        """
        ket_qua: dict[str, list[int]] = {}
        for mua in self._thu_tu_mua:
            ds_thang = sorted(
                t for t, ten_mua in self._quy_uoc_mua.items() if ten_mua == mua
            )
            if 12 in ds_thang and 1 in ds_thang:
                ds_thang = [t for t in ds_thang if t >= 10] + [
                    t for t in ds_thang if t < 10
                ]
            ket_qua[mua] = ds_thang
        return ket_qua

    @property
    def bo_tong_hop(self) -> TongHopDienGdp:
        """Tra ve doi tuong TongHopDienGdp duoc chua ben trong.

        Tham so:
            Khong co tham so.

        Tra ve:
            Doi tuong TongHopDienGdp cua Giai doan 2.

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._bo_tong_hop

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon PhanTichTheoMua.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi ghi khoang nam va danh sach mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        return (
            f"PhanTichTheoMua(nam={self._nam_dau}-{self._nam_cuoi}, "
            f"mua={self._thu_tu_mua})"
        )

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai PhanTichTheoMua theo cau hinh phan tich mua.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop va cung tham so phan tich mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return (
            self._nam_dau == doi_tuong_khac._nam_dau
            and self._nam_cuoi == doi_tuong_khac._nam_cuoi
            and self._quy_uoc_mua == doi_tuong_khac._quy_uoc_mua
            and self._thu_tu_mua == doi_tuong_khac._thu_tu_mua
            and self._chi_mua_day_du == doi_tuong_khac._chi_mua_day_du
            and self._bo_tong_hop == doi_tuong_khac._bo_tong_hop
        )

    @staticmethod
    def _tim_cot(df: pd.DataFrame, ung_vien: list[str]) -> str | None:
        """Tra ve ten cot dau tien trong danh sach ung vien co mat trong df."""
        return next((c for c in ung_vien if c in df.columns), None)

    def _ten_nguon_chuan(self, ten_cot: str) -> str:
        """Chuan hoa ten cot san luong ve ten nguon chuan theo cau_hinh.yaml."""
        ten = str(ten_cot).strip().lower()
        for hau_to in (" generation", "_generation", "_twh"):
            ten = ten.removesuffix(hau_to)
        return self._bo_tong_hop.chuan_hoa_nguon.get(ten, ten)

    def _lay_cot_san_luong(self, df: pd.DataFrame, ten_nguon: str) -> pd.Series:
        """Lay san luong (TWh) cua mot nguon; tai tao tu Share neu thieu cot TWh."""
        ten_chuan = ten_nguon.strip().lower()
        if ten_chuan == "fossil":
            return pd.to_numeric(df["Fossil Generation"], errors="coerce")

        cot_truc_tiep = [
            col
            for col in df.columns
            if self._ten_nguon_chuan(col) == ten_chuan
            and not str(col).strip().lower().endswith("share")
            and str(col).strip().lower() not in self._bo_tong_hop.cot_khong_phai_nguon
        ]
        if cot_truc_tiep:
            return tinh_tong(df, cot_truc_tiep)

        cot_share = f"{ten_chuan.capitalize()} Share"
        if cot_share in df.columns and "Total Generation" in df.columns:
            ty_trong = pd.to_numeric(df[cot_share], errors="coerce")
            tong = pd.to_numeric(df["Total Generation"], errors="coerce")
            return (ty_trong / 100.0) * tong
        return pd.Series(np.nan, index=df.index, dtype=float)

    def _tong_hop_theo_nhom(
        self,
        df_sach: pd.DataFrame,
        cot_nhom: list[str],
    ) -> pd.DataFrame:
        """Cong san luong (TWh) theo nhom roi chia lai ty trong de khong sai lech."""
        col_iso3 = self._tim_cot(df_sach, self._ung_vien_iso3)
        lam_viec = df_sach.copy()
        lam_viec["_gen_total"] = pd.to_numeric(
            lam_viec["Total Generation"], errors="coerce"
        )
        lam_viec["_gen_renewable"] = pd.to_numeric(
            lam_viec["Renewable Generation"], errors="coerce"
        )
        lam_viec["_gen_fossil"] = pd.to_numeric(
            lam_viec["Fossil Generation"], errors="coerce"
        )
        lam_viec["_gen_hydro"] = self._lay_cot_san_luong(lam_viec, "hydro")
        lam_viec["_gen_wind"] = self._lay_cot_san_luong(lam_viec, "wind")
        lam_viec["_gen_solar"] = self._lay_cot_san_luong(lam_viec, "solar")
        lam_viec["_gen_nuclear"] = self._lay_cot_san_luong(lam_viec, "nuclear")

        cot_sl = [
            "_gen_hydro",
            "_gen_wind",
            "_gen_solar",
            "_gen_nuclear",
            "_gen_renewable",
            "_gen_fossil",
            "_gen_total",
        ]
        nhom = lam_viec.groupby(cot_nhom, dropna=False, sort=False)
        tong = nhom[cot_sl].sum(min_count=1)
        tong["Renewable Share Median"] = nhom["Renewable Share"].median()
        tong["so_quan_sat"] = nhom.size().astype(int)
        tong["so_quoc_gia"] = (
            nhom[col_iso3].nunique().astype(int)
            if col_iso3 is not None
            else tong["so_quan_sat"]
        )
        tong = tong.reset_index()

        so_le = self._lam_tron_bang
        kq = tong[cot_nhom].copy()
        bang_cot_gen = (
            ("Total Generation", "_gen_total"),
            ("Renewable Generation", "_gen_renewable"),
            ("Fossil Generation", "_gen_fossil"),
            ("Hydro Generation", "_gen_hydro"),
            ("Wind Generation", "_gen_wind"),
            ("Solar Generation", "_gen_solar"),
            ("Nuclear Generation", "_gen_nuclear"),
        )
        for ten_ra, ten_noi in bang_cot_gen:
            kq[ten_ra] = tong[ten_noi].round(so_le)

        bang_cot_share = (
            ("Hydro Share", "_gen_hydro"),
            ("Wind Share", "_gen_wind"),
            ("Solar Share", "_gen_solar"),
            ("Fossil Share", "_gen_fossil"),
            ("Renewable Share", "_gen_renewable"),
            ("Nuclear Share", "_gen_nuclear"),
        )
        for ten_ra, ten_noi in bang_cot_share:
            kq[ten_ra] = chia_phan_tram(tong[ten_noi], tong["_gen_total"]).round(so_le)

        kq["Renewable Share Median"] = tong["Renewable Share Median"].round(so_le)
        kq["so_quan_sat"] = tong["so_quan_sat"].astype(int)
        kq["so_quoc_gia"] = tong["so_quoc_gia"].astype(int)
        return kq

    def _co_cot_san_luong_nguon(self, df: pd.DataFrame) -> bool:
        """Kiem tra bang co chua it nhat mot cot san luong nguon phat noi dia."""
        bo_qua = (
            self._bo_tong_hop.cot_khong_phai_nguon
            | self._bo_tong_hop.nguon_khong_tinh_noi_dia
        )
        for col in df.columns:
            ten = str(col).strip().lower()
            if ten.startswith("_") or ten in bo_qua or ten.endswith("share"):
                continue
            if pd.api.types.is_numeric_dtype(df[col]):
                return True
        return False

    def chuan_bi_du_lieu_mua(
        self,
        df: pd.DataFrame,
        chi_mua_day_du: bool | None = None,
    ) -> pd.DataFrame:
        """Chuan bi va loc bang du lieu mua dung chi so Giai doan 2 (khong sua df).

        Tham so:
            df: Bang Ember Monthly sach dang dai hoac bang mua Giai doan 2.
            chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.

        Tra ve:
            DataFrame sach theo (quoc gia, Year, Season) voi day du chi so Giai doan 2.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong hoac het du lieu sau loc.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi Year, Season hoac chi so san luong/ty trong sai kieu.
        """
        if df is None or df.empty:
            raise LoiDuLieuRong("Bang du lieu dau vao cho phan tich mua bi rong.")

        loc_mua_du = self._chi_mua_day_du if chi_mua_day_du is None else chi_mua_day_du
        ban = df.copy()
        so_dong_vao = len(ban)

        la_dang_dai = (
            self._cot_nguon_dai in ban.columns
            and self._cot_san_luong_dai in ban.columns
            and bool(set(self._ung_vien_ngay) & set(ban.columns))
        )

        if la_dang_dai:
            df_mua = self._bo_tong_hop.tong_hop_theo_mua(ban)
            df_mua = self._bo_tong_hop.tinh_ty_trong(df_mua)
        else:
            col_season = self._tim_cot(ban, self._ung_vien_mua)
            col_year = self._tim_cot(ban, self._ung_vien_nam)
            if col_season is None or col_year is None:
                raise LoiThieuCot(
                    "Bang dau vao phai co cot nam/mua hoac la Ember Monthly dang dai."
                )
            df_mua = ban.rename(columns={col_season: "Season", col_year: "Year"})

            thieu_gd2 = set(self._cot_chi_so_gd2) - set(df_mua.columns)
            if thieu_gd2:
                if self._co_cot_san_luong_nguon(df_mua):
                    df_mua = self._bo_tong_hop.tinh_ty_trong(df_mua)
                else:
                    raise LoiThieuCot(
                        f"Bang mua thieu cot chi so Giai doan 2: "
                        f"{', '.join(sorted(thieu_gd2))}."
                    )

        nam_so = pd.to_numeric(df_mua["Year"], errors="coerce")
        if nam_so.isna().all() or nam_so.isna().any() or (nam_so % 1 != 0).any():
            raise LoiDinhDangDuLieu("Cot 'Year' chua gia tri nam khong hop le.")
        df_mua["Year"] = nam_so.astype(int)

        df_mua["Season"] = df_mua["Season"].where(
            df_mua["Season"].isna(), df_mua["Season"].astype(str).str.strip()
        )
        if df_mua["Season"].isna().all():
            raise LoiDinhDangDuLieu("Cot 'Season' toan gia tri thieu.")
        mua_sai = sorted(set(df_mua["Season"].dropna()) - set(self._thu_tu_mua))
        if mua_sai:
            raise LoiDinhDangDuLieu(
                f"Ten mua khong nam trong quy uoc cau_hinh.yaml: {mua_sai}."
            )

        for cot in self._cot_chi_so_gd2:
            if cot not in df_mua.columns:
                raise LoiThieuCot(f"Thieu cot bat buoc '{cot}'.")
            df_mua[cot] = pd.to_numeric(df_mua[cot], errors="coerce")
            if df_mua[cot].isna().all():
                raise LoiDinhDangDuLieu(f"Cot '{cot}' toan gia tri thieu hoac sai kieu.")

        trong_nam = (df_mua["Year"] >= self._nam_dau) & (df_mua["Year"] <= self._nam_cuoi)
        so_ngoai_nam = int((~trong_nam).sum())
        df_mua = df_mua[trong_nam].copy()

        so_mua_thieu = 0
        if loc_mua_du and self._cot_mua_day_du in df_mua.columns:
            hop_le_mua = df_mua[self._cot_mua_day_du].fillna(False).astype(bool)
            so_mua_thieu = int((~hop_le_mua).sum())
            df_mua = df_mua[hop_le_mua].copy()

        hop_le_mau = (
            df_mua["Season"].notna()
            & df_mua["Total Generation"].notna()
            & (df_mua["Total Generation"] > 0)
        )
        df_mua = df_mua[hop_le_mau].copy()
        if df_mua.empty:
            raise LoiDuLieuRong(
                f"Khong con ban ghi hop le nao trong giai doan "
                f"{self._nam_dau}-{self._nam_cuoi}."
            )

        thu_tu_map = {m: i for i, m in enumerate(self._thu_tu_mua)}
        col_iso3 = self._tim_cot(df_mua, self._ung_vien_iso3)
        df_mua["_thu_tu"] = df_mua["Season"].map(thu_tu_map)
        cot_sx = [col_iso3, "Year", "_thu_tu"] if col_iso3 else ["Year", "_thu_tu"]
        df_mua = df_mua.sort_values(cot_sx).drop(columns=["_thu_tu"]).reset_index(drop=True)

        NHAT_KY.info(
            "Chuan bi du lieu mua (%d-%d): vao=%d, ra=%d, ngoai_nam=%d, mua_thieu=%d.",
            self._nam_dau,
            self._nam_cuoi,
            so_dong_vao,
            len(df_mua),
            so_ngoai_nam,
            so_mua_thieu,
        )
        return df_mua

    def _tong_hop_mua_tu_df_sach(self, df_sach: pd.DataFrame) -> pd.DataFrame:
        """Tong hop co cau theo mua tu bang du lieu mua da chuan hoa."""
        bang = self._tong_hop_theo_nhom(df_sach, cot_nhom=["Season"])
        quy_uoc_str = {
            m: ",".join(str(t) for t in ds)
            for m, ds in self.quy_uoc_mua_mo_ta.items()
        }
        bang.insert(1, "quy_uoc_thang", bang["Season"].map(quy_uoc_str))
        thu_tu_map = {m: i for i, m in enumerate(self._thu_tu_mua)}
        bang["_thu_tu"] = bang["Season"].map(thu_tu_map)
        return bang.sort_values("_thu_tu").drop(columns=["_thu_tu"]).reset_index(drop=True)

    def _xu_huong_tu_df_sach(self, df_sach: pd.DataFrame) -> pd.DataFrame:
        """Tinh xu huong ty trong tai tao theo nam-mua tu bang da chuan hoa."""
        bang = self._tong_hop_theo_nhom(df_sach, cot_nhom=["Year", "Season"])
        bang = bang.sort_values(["Season", "Year"]).reset_index(drop=True)

        so_le = self._lam_tron_bang
        nam_lien_ke = bang.groupby("Season")["Year"].diff() == 1
        yoy = bang.groupby("Season")["Renewable Share"].diff()
        bang["bien_dong_yoy_diem_pt"] = yoy.where(nam_lien_ke, np.nan).round(so_le)

        tk_nam = bang.groupby("Year")["Renewable Share"].agg(["min", "max", "count"])
        bien_do = (tk_nam["max"] - tk_nam["min"]).where(tk_nam["count"] >= 2, np.nan)
        bang["bien_do_mua_trong_nam"] = bang["Year"].map(bien_do).round(so_le)

        thu_tu_map = {m: i for i, m in enumerate(self._thu_tu_mua)}
        bang["_thu_tu"] = bang["Season"].map(thu_tu_map)
        return (
            bang.sort_values(["Year", "_thu_tu"])
            .drop(columns=["_thu_tu"])
            .reset_index(drop=True)
        )

    def tong_hop_co_cau_theo_mua(
        self,
        df: pd.DataFrame,
        chi_mua_day_du: bool | None = None,
    ) -> pd.DataFrame:
        """Tong hop va so sanh ty trong thuy dien, gio, mat troi, hoa thach theo mua.

        Tham so:
            df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
            chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.

        Tra ve:
            DataFrame gom 1 dong moi mua kem quy uoc thang, san luong va ty trong (%).

        Ngoai le:
            LoiDuLieuRong: Khi du lieu rong.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi du lieu sai kieu hoac sai ten mua.
        """
        df_sach = self.chuan_bi_du_lieu_mua(df, chi_mua_day_du=chi_mua_day_du)
        return self._tong_hop_mua_tu_df_sach(df_sach)

    def xu_huong_tai_tao_theo_mua_va_nam(
        self,
        df: pd.DataFrame,
        chi_mua_day_du: bool | None = None,
    ) -> pd.DataFrame:
        """Phan tich su thay doi ty trong dien tai tao giua cac mua qua cac nam.

        Tham so:
            df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
            chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.

        Tra ve:
            DataFrame theo tung cap (Year, Season) kem bien dong YoY va bien do mua.

        Ngoai le:
            LoiDuLieuRong: Khi du lieu rong.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi du lieu sai kieu hoac sai ten mua.
        """
        df_sach = self.chuan_bi_du_lieu_mua(df, chi_mua_day_du=chi_mua_day_du)
        return self._xu_huong_tu_df_sach(df_sach)

    def xac_dinh_mua_khac_biet(
        self,
        bang_theo_mua: pd.DataFrame,
        bang_theo_nam_mua: pd.DataFrame,
    ) -> dict[str, Any]:
        """Xac dinh mua co co cau nguon dien hoac ty trong tai tao khac biet dang chu y.

        Tham so:
            bang_theo_mua: Bang ket qua tu tong_hop_co_cau_theo_mua.
            bang_theo_nam_mua: Bang ket qua tu xu_huong_tai_tao_theo_mua_va_nam.

        Tra ve:
            Tu dien tom tat cac chi so noi bat, mua cao/thap nhat va bien do nguon.

        Ngoai le:
            LoiDuLieuRong: Khi mot trong hai bang rong.
            LoiThieuCot: Khi bang thieu cot can thiet.
            LoiDinhDangDuLieu: Khi cot ty trong toan gia tri thieu.
        """
        if bang_theo_mua is None or bang_theo_mua.empty:
            raise LoiDuLieuRong("Bang tong hop theo mua dang rong.")
        if bang_theo_nam_mua is None or bang_theo_nam_mua.empty:
            raise LoiDuLieuRong("Bang xu huong theo mua-nam dang rong.")

        for ten, bang, cot_can in (
            ("theo mua", bang_theo_mua, {"Season", "Renewable Share", "Fossil Share"}),
            ("theo mua-nam", bang_theo_nam_mua, {"Year", "Season", "Renewable Share"}),
        ):
            thieu = sorted(cot_can - set(bang.columns))
            if thieu:
                raise LoiThieuCot(f"Bang {ten} thieu cot: {', '.join(thieu)}.")

        mua_df = bang_theo_mua.copy()
        nam_df = bang_theo_nam_mua.copy()
        for col in ("Renewable Share", "Fossil Share"):
            mua_df[col] = pd.to_numeric(mua_df[col], errors="coerce")
            if mua_df[col].isna().all():
                raise LoiDinhDangDuLieu(f"Cot '{col}' trong bang theo mua toan thieu.")
        nam_df["Renewable Share"] = pd.to_numeric(
            nam_df["Renewable Share"], errors="coerce"
        )
        if nam_df["Renewable Share"].isna().all():
            raise LoiDinhDangDuLieu("Cot 'Renewable Share' trong bang mua-nam toan thieu.")

        so_le = self._lam_tron_tom_tat
        i_re_max = mua_df["Renewable Share"].idxmax()
        i_re_min = mua_df["Renewable Share"].idxmin()
        i_fo_max = mua_df["Fossil Share"].idxmax()
        i_fo_min = mua_df["Fossil Share"].idxmin()

        re_max = float(mua_df.loc[i_re_max, "Renewable Share"])
        re_min = float(mua_df.loc[i_re_min, "Renewable Share"])
        do_lech = mua_df["Renewable Share"] - float(mua_df["Renewable Share"].mean())
        i_lech = do_lech.abs().idxmax()

        bien_do_nguon: dict[str, dict[str, Any]] = {}
        nguon_manh_nhat, bien_do_max = "", -1.0
        for nguon in self._nguon_chinh:
            cot_share = f"{nguon.capitalize()} Share"
            if cot_share not in mua_df.columns:
                continue
            chuoi = pd.to_numeric(mua_df[cot_share], errors="coerce")
            if chuoi.isna().all():
                continue
            im, in_ = chuoi.idxmax(), chuoi.idxmin()
            vm, vn = float(chuoi.loc[im]), float(chuoi.loc[in_])
            bd = round(vm - vn, so_le)
            bien_do_nguon[nguon] = {
                "mua_cao_nhat": str(mua_df.loc[im, "Season"]),
                "gia_tri_cao_nhat": round(vm, so_le),
                "mua_thap_nhat": str(mua_df.loc[in_, "Season"]),
                "gia_tri_thap_nhat": round(vn, so_le),
                "bien_do_diem_pt": bd,
            }
            if bd > bien_do_max:
                bien_do_max, nguon_manh_nhat = bd, nguon

        tk_nam = nam_df.groupby("Year")["Renewable Share"].agg(["min", "max", "count"])
        nam_du = tk_nam[tk_nam["count"] >= 2]
        if not nam_du.empty:
            bd_nam = nam_du["max"] - nam_du["min"]
            nam_bd_max = int(bd_nam.idxmax())
            gt_bd_max = round(float(bd_nam.loc[nam_bd_max]), so_le)
        else:
            nam_bd_max, gt_bd_max = int(nam_df["Year"].min()), 0.0

        thay_doi_mua: dict[str, dict[str, Any]] = {}
        for mua in self._thu_tu_mua:
            nhom = (
                nam_df[nam_df["Season"] == mua]
                .dropna(subset=["Renewable Share"])
                .sort_values("Year")
            )
            if nhom.empty:
                continue
            dau, cuoi = nhom.iloc[0], nhom.iloc[-1]
            v_dau, v_cuoi = float(dau["Renewable Share"]), float(cuoi["Renewable Share"])
            thay_doi_mua[mua] = {
                "nam_dau": int(dau["Year"]),
                "gia_tri_dau": round(v_dau, so_le),
                "nam_cuoi": int(cuoi["Year"]),
                "gia_tri_cuoi": round(v_cuoi, so_le),
                "thay_doi_diem_pt": round(v_cuoi - v_dau, so_le),
            }

        co_qg = "so_quoc_gia" in nam_df.columns
        return {
            "pham_vi_nam": {
                "nam_dau": int(nam_df["Year"].min()),
                "nam_cuoi": int(nam_df["Year"].max()),
            },
            "quy_uoc_mua": self.quy_uoc_mua_mo_ta,
            "mua_tai_tao_cao_nhat": str(mua_df.loc[i_re_max, "Season"]),
            "ty_trong_tai_tao_cao_nhat": round(re_max, so_le),
            "mua_tai_tao_thap_nhat": str(mua_df.loc[i_re_min, "Season"]),
            "ty_trong_tai_tao_thap_nhat": round(re_min, so_le),
            "chenh_lech_tai_tao_giua_mua_diem_pt": round(re_max - re_min, so_le),
            "mua_hoa_thach_cao_nhat": str(mua_df.loc[i_fo_max, "Season"]),
            "ty_trong_hoa_thach_cao_nhat": round(
                float(mua_df.loc[i_fo_max, "Fossil Share"]), so_le
            ),
            "mua_hoa_thach_thap_nhat": str(mua_df.loc[i_fo_min, "Season"]),
            "ty_trong_hoa_thach_thap_nhat": round(
                float(mua_df.loc[i_fo_min, "Fossil Share"]), so_le
            ),
            "mua_lech_manh_nhat": str(mua_df.loc[i_lech, "Season"]),
            "do_lech_so_voi_trung_binh_diem_pt": round(
                float(do_lech.loc[i_lech]), so_le
            ),
            "nguon_bien_dong_mua_manh_nhat": nguon_manh_nhat,
            "bien_do_nguon_manh_nhat_diem_pt": round(max(bien_do_max, 0.0), so_le),
            "bien_do_theo_nguon": bien_do_nguon,
            "nam_chenh_lech_mua_lon_nhat": nam_bd_max,
            "chenh_lech_mua_lon_nhat_diem_pt": gt_bd_max,
            "thay_doi_tai_tao_qua_cac_nam": thay_doi_mua,
            "so_quoc_gia_toi_thieu": int(nam_df["so_quoc_gia"].min()) if co_qg else 0,
            "so_quoc_gia_toi_da": int(nam_df["so_quoc_gia"].max()) if co_qg else 0,
        }


    def chay_phan_tich(
        self,
        df: pd.DataFrame,
        thu_muc_ra: str | Path | None = None,
        chi_mua_day_du: bool | None = None,
        ghi_tep: bool = True,
    ) -> dict[str, Any]:
        """Chay tron bo phan tich theo mua va tuy chon xuat 3 tep ket qua.

        Tham so:
            df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
            thu_muc_ra: Thu muc xuat tep; neu None doc duong_dan.phan_tich_mua.
            chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.
            ghi_tep: True de ghi tep ra dia; False chi tinh trong bo nho.

        Tra ve:
            Tu dien chua cac bang ket qua, tom tat khac biet va duong dan tep xuat ra.

        Ngoai le:
            LoiDuLieuRong: Khi du lieu rong.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi du lieu sai kieu hoac sai quy uoc mua.
        """
        df_mua = self.chuan_bi_du_lieu_mua(df, chi_mua_day_du=chi_mua_day_du)
        bang_theo_mua = self._tong_hop_mua_tu_df_sach(df_mua)
        bang_theo_nam_mua = self._xu_huong_tu_df_sach(df_mua)
        khac_biet = self.xac_dinh_mua_khac_biet(bang_theo_mua, bang_theo_nam_mua)

        tep_da_luu: list[Path] = []
        if ghi_tep:
            dich = self._thu_muc_mac_dinh if thu_muc_ra is None else Path(thu_muc_ra)
            dich.mkdir(parents=True, exist_ok=True)
            tep_mua = dich / self._ten_tep["co_cau"]
            tep_nam = dich / self._ten_tep["xu_huong"]
            tep_json = dich / self._ten_tep["tom_tat"]

            bang_theo_mua.to_csv(tep_mua, index=False, encoding=self._encoding)
            bang_theo_nam_mua.to_csv(tep_nam, index=False, encoding=self._encoding)
            tep_json.write_text(
                json.dumps(khac_biet, ensure_ascii=False, indent=2),
                encoding=self._encoding,
            )
            tep_da_luu = [tep_mua, tep_nam, tep_json]
            NHAT_KY.info("Da xuat %d tep phan tich mua tai '%s'.", len(tep_da_luu), dich)

        return {
            "du_lieu_mua": df_mua,
            "bang_theo_mua": bang_theo_mua,
            "bang_theo_nam_mua": bang_theo_nam_mua,
            "khac_biet": khac_biet,
            "tep_da_luu": tep_da_luu,
        }


def tong_hop_co_cau_theo_mua(
    df: pd.DataFrame,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    chi_mua_day_du: bool | None = None,
) -> pd.DataFrame:
    """Ham vo mong tong hop co cau nguon dien theo mua tu du lieu Giai doan 2.

    Tham so:
        df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.
        chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.

    Tra ve:
        DataFrame thong ke san luong va ty trong cac nguon chinh theo mua.

    Ngoai le:
        LoiDuLieuRong: Khi du lieu rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichTheoMua(config=config).tong_hop_co_cau_theo_mua(
        df, chi_mua_day_du=chi_mua_day_du
    )


def xu_huong_tai_tao_theo_mua_va_nam(
    df: pd.DataFrame,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    chi_mua_day_du: bool | None = None,
) -> pd.DataFrame:
    """Ham vo mong phan tich xu huong ty trong tai tao theo mua qua cac nam.

    Tham so:
        df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.
        chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.

    Tra ve:
        DataFrame theo tung cap (Year, Season) kem bien dong YoY.

    Ngoai le:
        LoiDuLieuRong: Khi du lieu rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichTheoMua(config=config).xu_huong_tai_tao_theo_mua_va_nam(
        df, chi_mua_day_du=chi_mua_day_du
    )


def xac_dinh_mua_khac_biet(
    bang_theo_mua: pd.DataFrame,
    bang_theo_nam_mua: pd.DataFrame,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> dict[str, Any]:
    """Ham vo mong xac dinh mua co co cau va ty trong tai tao khac biet dang chu y.

    Tham so:
        bang_theo_mua: Bang tong hop theo mua.
        bang_theo_nam_mua: Bang xu huong theo mua va nam.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Tu dien chi tiet cac mua noi bat va bien do theo nguon.

    Ngoai le:
        LoiDuLieuRong: Khi bang dau vao rong.
        LoiThieuCot: Khi thieu cot can thiet.
        LoiDinhDangDuLieu: Khi du lieu khong hop le.
    """
    return PhanTichTheoMua(config=config).xac_dinh_mua_khac_biet(
        bang_theo_mua, bang_theo_nam_mua
    )


def chay_phan_tich_mua(
    df: pd.DataFrame,
    thu_muc_ra: str | Path | None = None,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    chi_mua_day_du: bool | None = None,
    ghi_tep: bool = True,
) -> dict[str, Any]:
    """Ham vo mong chay tron bo quy trinh phan tich co cau nguon dien theo mua.

    Tham so:
        df: Bang Ember Monthly sach hoac bang mua Giai doan 2.
        thu_muc_ra: Thu muc xuat tep ket qua; neu None doc tu cau_hinh.yaml.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.
        chi_mua_day_du: Co loc mua du thang; neu None doc tu cau_hinh.yaml.
        ghi_tep: True de ghi tep ket qua ra dia; False chi tinh trong bo nho.

    Tra ve:
        Tu dien chua cac bang ket qua, tom tat khac biet va duong dan tep xuat ra.

    Ngoai le:
        LoiDuLieuRong: Khi du lieu rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichTheoMua(config=config).chay_phan_tich(
        df, thu_muc_ra=thu_muc_ra, chi_mua_day_du=chi_mua_day_du, ghi_tep=ghi_tep
    )