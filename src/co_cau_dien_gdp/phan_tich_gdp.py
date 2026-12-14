"""Phan tich su khac biet co cau nguon dien va ty trong tai tao theo nhom GDP."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot
from .phan_tich import DUONG_DAN_CAU_HINH_MAC_DINH, tai_cau_hinh

NHAT_KY = logging.getLogger(__name__)

COT_BAT_BUOC_PHAN_TICH_GDP = [
    "iso3",
    "Total Generation",
    "Renewable Share",
    "Fossil Share",
    "Hydro Share",
    "Wind Share",
    "Solar Share",
    "gdp_tier",
]
COT_NGUON_CHINH_MAC_DINH = [
    "Hydro Share",
    "Wind Share",
    "Solar Share",
    "Fossil Share",
]
NHAN_NHOM_GDP_MAC_DINH = [
    "Q1_thap",
    "Q2_trung_binh_thap",
    "Q3_trung_binh_cao",
    "Q4_cao",
]


class PhanTichNhomGdp:
    """Phan tich ty trong dien tai tao va co cau nguon dien theo cac nhom GDP Q1-Q4.

    Su dung truc tiep cac chi so ty trong cap quoc gia theo tung nam da tinh o
    Giai doan 2, khong tinh lai ty trong cap quoc gia tu du lieu tho.

    Tham so:
        df_gdp: Bang du lieu cap quoc gia-nam da ghep GDP va gdp_tier tu Giai doan 2.
        cau_hinh: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong PhanTichNhomGdp.

    Ngoai le:
        LoiDuLieuRong: Khi bang du lieu rong hoac het dong hop le sau loc.
        LoiThieuCot: Khi thieu cot bat buoc hoac thieu cot nam.
        LoiDinhDangDuLieu: Khi trung khoa (iso3, Year), cot toan thieu hoac sai cau hinh.
    """

    def __init__(
        self,
        df_gdp: pd.DataFrame,
        cau_hinh: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    ) -> None:
        """Khoi tao bo phan tich theo nhom GDP va kiem tra du lieu dau vao.

        Tham so:
            df_gdp: Bang du lieu da hop nhat Ember va World Bank tu Giai doan 2.
            cau_hinh: QuanLyCauHinh, dict, duong dan YAML hoac None.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong hoac khong con dong hop le.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi sai cau hinh, sai kieu hoac trung khoa (iso3, Year).
        """
        self._cau_hinh = self._doc_cau_hinh(cau_hinh)
        phan_tich = self._cau_hinh.get("phan_tich", {})
        if not isinstance(phan_tich, dict):
            raise LoiDinhDangDuLieu("Thieu muc 'phan_tich' hop le trong cau hinh.")

        self._nam_bat_dau, self._nam_ket_thuc = self._lay_khoang_nam(phan_tich)
        self._nhan_nhom_gdp = self._lay_nhan_nhom_gdp(phan_tich)
        self._cot_nguon_so_sanh = self._lay_cot_nguon_so_sanh(self._cau_hinh)
        self._lam_tron_bang = int(phan_tich.get("so_chu_so_thap_phan_bang", 6))
        self._lam_tron_tom_tat = int(phan_tich.get("so_chu_so_thap_phan_tom_tat", 2))
        self._encoding = str(
            self._cau_hinh.get("tham_so", {}).get("encoding", "utf-8")
        )
        self._thu_muc_ket_qua = self._lay_thu_muc_ket_qua(self._cau_hinh)
        self._bao_cao_du_lieu_thieu: dict[str, int] = {}
        self._du_lieu = self._chuan_bi_du_lieu(df_gdp)

    @staticmethod
    def _doc_cau_hinh(
        cau_hinh: QuanLyCauHinh | dict[str, Any] | str | Path | None,
    ) -> dict[str, Any]:
        """Doc tu dien cau hinh tu QuanLyCauHinh, dict hoac duong dan YAML."""
        if isinstance(cau_hinh, QuanLyCauHinh):
            return cau_hinh.du_lieu
        if isinstance(cau_hinh, dict):
            return cau_hinh
        if cau_hinh is None or isinstance(cau_hinh, (str, Path)):
            duong_dan = DUONG_DAN_CAU_HINH_MAC_DINH if cau_hinh is None else cau_hinh
            return tai_cau_hinh(duong_dan)
        raise LoiDinhDangDuLieu("cau_hinh phai la QuanLyCauHinh, dict, str hoac Path.")

    @staticmethod
    def _lay_khoang_nam(phan_tich: dict[str, Any]) -> tuple[int, int]:
        """Lay khoang nam phan tich [nam_bat_dau, nam_ket_thuc] tu cau hinh."""
        nam_dau = int(phan_tich.get("nam_bat_dau", 2000))
        nam_cuoi = int(phan_tich.get("nam_ket_thuc", 2025))
        if nam_dau > nam_cuoi:
            raise LoiDinhDangDuLieu(
                f"Khoang nam khong hop le: {nam_dau} > {nam_cuoi}."
            )
        return nam_dau, nam_cuoi

    @staticmethod
    def _lay_nhan_nhom_gdp(phan_tich: dict[str, Any]) -> list[str]:
        """Lay danh sach 4 nhan nhom GDP Q1-Q4 theo dung thu tu tu cau hinh."""
        nhom_gdp = phan_tich.get("nhom_gdp", {})
        nhan = (
            nhom_gdp.get("nhan", NHAN_NHOM_GDP_MAC_DINH)
            if isinstance(nhom_gdp, dict)
            else NHAN_NHOM_GDP_MAC_DINH
        )
        if not isinstance(nhan, list) or len(nhan) < 2:
            raise LoiDinhDangDuLieu(
                "Muc 'phan_tich.nhom_gdp.nhan' phai la danh sach it nhat 2 nhan."
            )
        return [str(ten).strip() for ten in nhan]

    @staticmethod
    def _lay_cot_nguon_so_sanh(cau_hinh: dict[str, Any]) -> list[str]:
        """Lay danh sach 4 cot ty trong nguon dien chinh tu muc bieu_do."""
        bieu_do = cau_hinh.get("bieu_do", {})
        cot = (
            bieu_do.get("cot_nguon_so_sanh", COT_NGUON_CHINH_MAC_DINH)
            if isinstance(bieu_do, dict)
            else COT_NGUON_CHINH_MAC_DINH
        )
        if not isinstance(cot, list) or not cot:
            return list(COT_NGUON_CHINH_MAC_DINH)
        return [str(ten).strip() for ten in cot]

    @staticmethod
    def _lay_thu_muc_ket_qua(cau_hinh: dict[str, Any]) -> Path:
        """Xac dinh thu muc xuat ket qua ket_qua/phan_tich_gdp tu cau hinh."""
        duong_dan = cau_hinh.get("duong_dan", {})
        if isinstance(duong_dan, dict) and duong_dan.get("phan_tich_gdp"):
            return Path(str(duong_dan["phan_tich_gdp"]))
        ket_qua = (
            str(duong_dan.get("ket_qua", "ket_qua"))
            if isinstance(duong_dan, dict)
            else "ket_qua"
        )
        return Path(ket_qua) / "phan_tich_gdp"

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        df_gdp: pd.DataFrame,
        duong_dan: str | Path = DUONG_DAN_CAU_HINH_MAC_DINH,
    ) -> PhanTichNhomGdp:
        """Tao PhanTichNhomGdp tu duong dan tep cau_hinh.yaml.

        Tham so:
            df_gdp: Bang du lieu cap quoc gia-nam da ghep GDP tu Giai doan 2.
            duong_dan: Duong dan toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong PhanTichNhomGdp.

        Ngoai le:
            CauHinhError: Khi tep cau hinh khong ton tai hoac sai cau truc.
            LoiDuLieu: Khi du lieu dau vao khong hop le.
        """
        return cls(df_gdp=df_gdp, cau_hinh=QuanLyCauHinh(duong_dan))

    @property
    def du_lieu(self) -> pd.DataFrame:
        """Tra ve ban sao bang du lieu hop le dung cho phan tich nhom GDP.

        Tham so:
            Khong co tham so.

        Tra ve:
            Ban sao DataFrame da loc trong khoang nam va du gdp_tier/ty trong.

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._du_lieu.copy()

    @property
    def khoang_nam(self) -> tuple[int, int]:
        """Tra ve khoang nam phan tich (nam_bat_dau, nam_ket_thuc).

        Tham so:
            Khong co tham so.

        Tra ve:
            Bo hai so nguyen (nam_bat_dau, nam_ket_thuc).

        Ngoai le:
            Khong phat ngoai le.
        """
        return (self._nam_bat_dau, self._nam_ket_thuc)

    @property
    def nhan_nhom_gdp(self) -> list[str]:
        """Tra ve ban sao danh sach nhan nhom GDP theo thu tu Q1 den Q4.

        Tham so:
            Khong co tham so.

        Tra ve:
            Danh sach ten nhom GDP tu thap den cao.

        Ngoai le:
            Khong phat ngoai le.
        """
        return list(self._nhan_nhom_gdp)

    @property
    def bao_cao_du_lieu_thieu(self) -> dict[str, int]:
        """Tra ve thong ke cac dong bi loai do thieu hoac bat thuong truoc phan tich.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien ghi so dong vao, so dong loai theo tung ly do va so dong hop le.

        Ngoai le:
            Khong phat ngoai le.
        """
        return dict(self._bao_cao_du_lieu_thieu)

    def __len__(self) -> int:
        """Tra ve so quan sat cap quoc gia-nam hop le trong bo phan tich.

        Tham so:
            Khong co tham so.

        Tra ve:
            So dong du lieu hop le.

        Ngoai le:
            Khong phat ngoai le.
        """
        return len(self._du_lieu)

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua PhanTichNhomGdp.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi ghi so quan sat va khoang nam phan tich.

        Ngoai le:
            Khong phat ngoai le.
        """
        return (
            f"PhanTichNhomGdp(so_dong={len(self)}, "
            f"khoang_nam={self._nam_bat_dau}-{self._nam_ket_thuc})"
        )

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai PhanTichNhomGdp theo khoang nam, nhan nhom va so dong.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop, cung cau hinh va cung du lieu phan tich.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return (
            self._nam_bat_dau == doi_tuong_khac._nam_bat_dau
            and self._nam_ket_thuc == doi_tuong_khac._nam_ket_thuc
            and self._nhan_nhom_gdp == doi_tuong_khac._nhan_nhom_gdp
            and self._du_lieu.equals(doi_tuong_khac._du_lieu)
        )

    def _kiem_tra_cot_dau_vao(self, df_gdp: pd.DataFrame) -> tuple[pd.DataFrame, str]:
        """Kiem tra bang khong rong, du cot bat buoc va xac dinh cot nam."""
        if df_gdp is None or df_gdp.empty:
            raise LoiDuLieuRong("Bang du lieu dau vao cho phan tich GDP bi rong.")

        cot_nam = "Year" if "Year" in df_gdp.columns else (
            "year" if "year" in df_gdp.columns else ""
        )
        if not cot_nam:
            raise LoiThieuCot("Bang du lieu thieu cot nam ('Year' hoac 'year').")

        cot_can = list(dict.fromkeys(COT_BAT_BUOC_PHAN_TICH_GDP + self._cot_nguon_so_sanh))
        cot_thieu = [c for c in cot_can if c not in df_gdp.columns]
        if cot_thieu:
            raise LoiThieuCot(
                f"Bang phan tich GDP thieu cac cot bat buoc: {', '.join(cot_thieu)}."
            )
        return df_gdp.copy(), cot_nam

    def _chuan_bi_du_lieu(self, df_gdp: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa khoa, kiem tra trung, loc thieu/bat thuong va gioi han nam."""
        bang, cot_nam = self._kiem_tra_cot_dau_vao(df_gdp)
        bc: dict[str, int] = {"so_dong_vao": int(len(bang))}

        bang["iso3"] = bang["iso3"].where(
            bang["iso3"].isna(), bang["iso3"].astype(str).str.strip().str.upper()
        )
        bang["gdp_tier"] = bang["gdp_tier"].where(
            bang["gdp_tier"].isna(), bang["gdp_tier"].astype(str).str.strip()
        )
        bang.loc[bang["gdp_tier"] == "", "gdp_tier"] = pd.NA

        nam_so = pd.to_numeric(bang[cot_nam], errors="coerce")
        if nam_so.isna().all():
            raise LoiDinhDangDuLieu(f"Cot '{cot_nam}' khong chua gia tri nam hop le.")
        bang["Year"] = nam_so

        cot_so = list(
            dict.fromkeys(["Total Generation", "Renewable Share"] + self._cot_nguon_so_sanh)
        )
        for cot in cot_so:
            bang[cot] = pd.to_numeric(bang[cot], errors="coerce")

        if bang["gdp_tier"].isna().all():
            raise LoiDinhDangDuLieu("Cot 'gdp_tier' toan gia tri thieu.")
        if bang["Renewable Share"].isna().all():
            raise LoiDinhDangDuLieu("Cot 'Renewable Share' toan gia tri thieu.")

        # Loc trong giai doan nam cau hinh (2000-2025)
        hop_le_nam = bang["Year"].notna() & (bang["Year"] >= self._nam_bat_dau) & (
            bang["Year"] <= self._nam_ket_thuc
        )
        bc["so_dong_ngoai_khoang_nam"] = int((~hop_le_nam).sum())
        bang = bang[hop_le_nam].copy()
        bang["Year"] = bang["Year"].astype(int)

        if bang.duplicated(subset=["iso3", "Year"]).any():
            raise LoiDinhDangDuLieu(
                "Phat hien ban ghi trung khoa (iso3, Year) trong bang dau vao."
            )

        # Thong ke va loai thieu gdp_tier, nhom ngoai cau hinh, mau so <= 0, ty trong loi
        thieu_tier = bang["gdp_tier"].isna() | (~bang["gdp_tier"].isin(self._nhan_nhom_gdp))
        thieu_tai_tao = bang["Renewable Share"].isna()
        mau_so_khong_duong = bang["Total Generation"].isna() | (
            bang["Total Generation"] <= 0
        )
        ty_trong_bat_thuong = (bang["Renewable Share"] < 0) | (
            bang["Renewable Share"] > 100.0001
        )

        bc["so_dong_thieu_hoac_sai_gdp_tier"] = int(thieu_tier.sum())
        bc["so_dong_thieu_renewable_share"] = int(thieu_tai_tao.sum())
        bc["so_dong_mau_so_khong_duong"] = int(mau_so_khong_duong.sum())
        bc["so_dong_ty_trong_bat_thuong"] = int(ty_trong_bat_thuong.sum())

        loai = thieu_tier | thieu_tai_tao | mau_so_khong_duong | ty_trong_bat_thuong
        bang = bang[~loai].copy()
        if bang.empty:
            raise LoiDuLieuRong(
                "Khong con ban ghi hop le nao sau khi loc du lieu thieu va bat thuong."
            )

        bc["so_dong_hop_le"] = int(len(bang))
        self._bao_cao_du_lieu_thieu = bc
        NHAT_KY.info(
            "Chuan bi phan tich nhom GDP xong: vao=%d, hop_le=%d, thieu_tier=%d.",
            bc["so_dong_vao"],
            bc["so_dong_hop_le"],
            bc["so_dong_thieu_hoac_sai_gdp_tier"],
        )
        return bang.sort_values(["Year", "iso3"]).reset_index(drop=True)

    def trung_vi_tai_tao_theo_nam(self) -> pd.DataFrame:
        """Tinh trung vi ty trong dien tai tao cua tung nhom GDP theo tung nam.

        Trung vi duoc tinh truc tiep tu cot Renewable Share cap quoc gia, khong
        tinh lai tu tong san luong cua ca nhom.

        Tham so:
            Khong co tham so.

        Tra ve:
            DataFrame gom: Year, gdp_tier, so_quoc_gia, trung_vi_tai_tao_pct,
            trung_binh_tai_tao_pct, q25_tai_tao_pct, q75_tai_tao_pct.

        Ngoai le:
            Khong phat ngoai le.
        """
        nhom = self._du_lieu.groupby(["Year", "gdp_tier"], sort=True)["Renewable Share"]
        bang = nhom.agg(
            so_quoc_gia="count",
            trung_vi_tai_tao_pct="median",
            trung_binh_tai_tao_pct="mean",
            q25_tai_tao_pct=lambda s: float(s.quantile(0.25)),
            q75_tai_tao_pct=lambda s: float(s.quantile(0.75)),
        ).reset_index()

        thu_tu_nhom = {ten: i for i, ten in enumerate(self._nhan_nhom_gdp)}
        bang["_thu_tu"] = bang["gdp_tier"].map(thu_tu_nhom)
        bang = (
            bang.sort_values(["Year", "_thu_tu"])
            .drop(columns=["_thu_tu"])
            .reset_index(drop=True)
        )
        cot_lam_tron = [
            "trung_vi_tai_tao_pct",
            "trung_binh_tai_tao_pct",
            "q25_tai_tao_pct",
            "q75_tai_tao_pct",
        ]
        bang[cot_lam_tron] = bang[cot_lam_tron].round(self._lam_tron_bang)
        return bang

    def chenh_lech_q4_q1_theo_nam(self) -> pd.DataFrame:
        """Tinh chenh lech trung vi ty trong tai tao Q4 - Q1 (diem phan tram) theo nam.

        Dong thoi tinh chenh lech giua nhom cao nhat va thap nhat hien co trong
        truong hop tap du lieu khong co quoc gia nao thuoc Q1_thap.

        Tham so:
            Khong co tham so.

        Tra ve:
            DataFrame theo tung nam voi trung vi tung nhom Q1-Q4,
            chenh_lech_q4_q1_diem_pt, thay_doi_q4_q1_yoy_diem_pt va chenh lech
            giua hai nhom cao-thap hien co.

        Ngoai le:
            Khong phat ngoai le.
        """
        trung_vi = self.trung_vi_tai_tao_theo_nam()
        xoay = trung_vi.pivot(
            index="Year", columns="gdp_tier", values="trung_vi_tai_tao_pct"
        )
        xoay = xoay.reindex(columns=self._nhan_nhom_gdp).reset_index()
        xoay.columns.name = None

        nhom_q1 = self._nhan_nhom_gdp[0]
        nhom_q4 = self._nhan_nhom_gdp[-1]
        xoay["chenh_lech_q4_q1_diem_pt"] = xoay[nhom_q4] - xoay[nhom_q1]
        xoay["thay_doi_q4_q1_yoy_diem_pt"] = xoay["chenh_lech_q4_q1_diem_pt"].diff()

        # Bo sung so sanh nhom cao nhat va thap nhat co du lieu (huu ich khi thieu Q1)
        nhom_co_du_lieu = [
            ten for ten in self._nhan_nhom_gdp if xoay[ten].notna().any()
        ]
        nhom_thap_hien_co = nhom_co_du_lieu[0]
        nhom_cao_hien_co = nhom_co_du_lieu[-1]
        xoay["nhom_thap_hien_co"] = nhom_thap_hien_co
        xoay["nhom_cao_hien_co"] = nhom_cao_hien_co
        xoay["chenh_lech_cao_thap_hien_co_diem_pt"] = (
            xoay[nhom_cao_hien_co] - xoay[nhom_thap_hien_co]
        )

        cot_so = self._nhan_nhom_gdp + [
            "chenh_lech_q4_q1_diem_pt",
            "thay_doi_q4_q1_yoy_diem_pt",
            "chenh_lech_cao_thap_hien_co_diem_pt",
        ]
        xoay[cot_so] = xoay[cot_so].round(self._lam_tron_bang)
        return xoay.sort_values("Year").reset_index(drop=True)

    def phan_tich_bien_dong_chenh_lech(self) -> dict[str, Any]:
        """Phan tich xu huong bien dong chenh lech ty trong tai tao qua thoi gian.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien tom tat chenh lech Q4-Q1 (va cao-thap hien co): trung vi,
            trung binh, nam cao nhat/thap nhat va bien dong dau ky - cuoi ky.

        Ngoai le:
            Khong phat ngoai le.
        """
        bang = self.chenh_lech_q4_q1_theo_nam()
        nhom_thieu = [
            ten for ten in self._nhan_nhom_gdp if not bang[ten].notna().any()
        ]
        q4_q1 = bang.dropna(subset=["chenh_lech_q4_q1_diem_pt"])
        co_du_q4_q1 = not q4_q1.empty

        cot_chinh = (
            "chenh_lech_q4_q1_diem_pt"
            if co_du_q4_q1
            else "chenh_lech_cao_thap_hien_co_diem_pt"
        )
        hop_le = bang.dropna(subset=[cot_chinh])
        if hop_le.empty:
            return {
                "co_du_q4_va_q1": False,
                "nhom_khong_co_du_lieu": nhom_thieu,
                "so_nam_so_sanh": 0,
            }

        dong_dau = hop_le.iloc[0]
        dong_cuoi = hop_le.iloc[-1]
        dong_max = hop_le.loc[hop_le[cot_chinh].idxmax()]
        dong_min = hop_le.loc[hop_le[cot_chinh].idxmin()]
        n = self._lam_tron_tom_tat

        ket_qua: dict[str, Any] = {
            "co_du_q4_va_q1": co_du_q4_q1,
            "nhom_khong_co_du_lieu": nhom_thieu,
            "cap_so_sanh_chinh": (
                f"{self._nhan_nhom_gdp[-1]} - {self._nhan_nhom_gdp[0]}"
                if co_du_q4_q1
                else f"{dong_dau['nhom_cao_hien_co']} - {dong_dau['nhom_thap_hien_co']}"
            ),
            "so_nam_so_sanh": int(len(hop_le)),
            "nam_dau_so_sanh": int(dong_dau["Year"]),
            "nam_cuoi_so_sanh": int(dong_cuoi["Year"]),
            "chenh_lech_nam_dau_diem_pt": round(float(dong_dau[cot_chinh]), n),
            "chenh_lech_nam_cuoi_diem_pt": round(float(dong_cuoi[cot_chinh]), n),
            "thay_doi_dau_den_cuoi_diem_pt": round(
                float(dong_cuoi[cot_chinh] - dong_dau[cot_chinh]), n
            ),
            "trung_vi_chenh_lech_diem_pt": round(float(hop_le[cot_chinh].median()), n),
            "trung_binh_chenh_lech_diem_pt": round(float(hop_le[cot_chinh].mean()), n),
            "nam_chenh_lech_cao_nhat": int(dong_max["Year"]),
            "chenh_lech_cao_nhat_diem_pt": round(float(dong_max[cot_chinh]), n),
            "nam_chenh_lech_thap_nhat": int(dong_min["Year"]),
            "chenh_lech_thap_nhat_diem_pt": round(float(dong_min[cot_chinh]), n),
        }
        return ket_qua

    def so_sanh_co_cau_nguon_theo_nhom(
        self,
        theo_nam: bool = False,
    ) -> pd.DataFrame:
        """So sanh co cau 4 nguon chinh (Hydro, Wind, Solar, Fossil) giua cac nhom GDP.

        Dong thoi tinh tong 4 nguon chinh va phan nguon con lai (vi du nuclear,
        bioenergy, other_renewables) de giai thich vi sao tong khong bang 100%.

        Tham so:
            theo_nam: Neu True tinh theo tung cap (Year, gdp_tier); False tinh ca giai doan.

        Tra ve:
            DataFrame gom trung vi (va trung binh) ty trong 4 nguon chinh,
            Renewable Share, tong 4 nguon chinh va phan nguon con lai (%).

        Ngoai le:
            Khong phat ngoai le.
        """
        khoa_nhom = ["Year", "gdp_tier"] if theo_nam else ["gdp_tier"]
        cot_can_tinh = list(dict.fromkeys(self._cot_nguon_so_sanh + ["Renewable Share"]))

        cac_cot_tong_hop: dict[str, tuple[str, Any]] = {
            "so_quan_sat": ("iso3", "count"),
            "so_quoc_gia": ("iso3", "nunique"),
        }
        for cot in cot_can_tinh:
            ten_ngan = cot.lower().replace(" share", "").replace(" ", "_")
            cac_cot_tong_hop[f"{ten_ngan}_trung_vi_pct"] = (cot, "median")
            cac_cot_tong_hop[f"{ten_ngan}_trung_binh_pct"] = (cot, "mean")

        bang = self._du_lieu.groupby(khoa_nhom, sort=True).agg(**cac_cot_tong_hop)
        bang = bang.reset_index()

        # Tinh tong 4 nguon chinh theo trung binh tung dong de kiem tra phan con lai
        du_lieu_tam = self._du_lieu[khoa_nhom + self._cot_nguon_so_sanh].copy()
        du_lieu_tam["_tong_4_nguon"] = du_lieu_tam[self._cot_nguon_so_sanh].sum(
            axis=1, min_count=1
        )
        du_lieu_tam["_phan_con_lai"] = 100.0 - du_lieu_tam["_tong_4_nguon"]
        phu = (
            du_lieu_tam.groupby(khoa_nhom, sort=True)[["_tong_4_nguon", "_phan_con_lai"]]
            .median()
            .reset_index()
            .rename(
                columns={
                    "_tong_4_nguon": "tong_4_nguon_chinh_trung_vi_pct",
                    "_phan_con_lai": "phan_nguon_con_lai_trung_vi_pct",
                }
            )
        )
        bang = bang.merge(phu, on=khoa_nhom, how="left")

        thu_tu_nhom = {ten: i for i, ten in enumerate(self._nhan_nhom_gdp)}
        bang["_thu_tu"] = bang["gdp_tier"].map(thu_tu_nhom)
        cot_sap_xep = ["Year", "_thu_tu"] if theo_nam else ["_thu_tu"]
        bang = bang.sort_values(cot_sap_xep).drop(columns=["_thu_tu"]).reset_index(drop=True)

        cot_so = [
            c for c in bang.columns if c.endswith("_pct")
        ]
        bang[cot_so] = bang[cot_so].round(self._lam_tron_bang)
        return bang

    def tom_tat_ket_qua(self) -> dict[str, Any]:
        """Tong hop cac so lieu chinh cua phan tich theo nhom GDP thanh dict JSON.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien chua pham vi nam, bao cao du lieu thieu, trung vi toan giai
            doan theo nhom GDP va bien dong chenh lech Q4-Q1.

        Ngoai le:
            Khong phat ngoai le.
        """
        co_cau = self.so_sanh_co_cau_nguon_theo_nhom(theo_nam=False)
        n = self._lam_tron_tom_tat
        trung_vi_toan_ky: dict[str, float] = {}
        for _, dong in co_cau.iterrows():
            trung_vi_toan_ky[str(dong["gdp_tier"])] = round(
                float(dong["renewable_trung_vi_pct"]), n
            )

        return {
            "pham_vi_nam": [self._nam_bat_dau, self._nam_ket_thuc],
            "so_quan_sat_hop_le": int(len(self._du_lieu)),
            "so_quoc_gia_duy_nhat": int(self._du_lieu["iso3"].nunique()),
            "bao_cao_du_lieu_thieu": self.bao_cao_du_lieu_thieu,
            "trung_vi_tai_tao_toan_ky_theo_nhom_pct": trung_vi_toan_ky,
            "bien_dong_chenh_lech": self.phan_tich_bien_dong_chenh_lech(),
        }

    def luu_ket_qua_bang(
        self,
        thu_muc_ra: str | Path | None = None,
    ) -> dict[str, Path]:
        """Xuat cac bang thong ke CSV va tep tom tat JSON vao ket_qua/phan_tich_gdp/.

        Tham so:
            thu_muc_ra: Thu muc dich; neu None se dung ket_qua/phan_tich_gdp/.

        Tra ve:
            Tu dien anh xa ten ket qua sang doi tuong Path vua ghi.

        Ngoai le:
            Khong phat ngoai le.
        """
        dich = self._thu_muc_ket_qua if thu_muc_ra is None else Path(thu_muc_ra)
        dich.mkdir(parents=True, exist_ok=True)

        cac_bang = {
            "trung_vi_tai_tao_theo_nam": (
                "trung_vi_tai_tao_theo_nhom_gdp_nam.csv",
                self.trung_vi_tai_tao_theo_nam(),
            ),
            "chenh_lech_q4_q1": (
                "chenh_lech_tai_tao_q4_q1_theo_nam.csv",
                self.chenh_lech_q4_q1_theo_nam(),
            ),
            "co_cau_nguon_theo_nhom": (
                "co_cau_nguon_dien_theo_nhom_gdp.csv",
                self.so_sanh_co_cau_nguon_theo_nhom(theo_nam=False),
            ),
            "co_cau_nguon_theo_nhom_nam": (
                "co_cau_nguon_dien_theo_nhom_gdp_nam.csv",
                self.so_sanh_co_cau_nguon_theo_nhom(theo_nam=True),
            ),
        }

        ket_qua_luu: dict[str, Path] = {}
        for khoa, (ten_tep, df_xuat) in cac_bang.items():
            duong_dan = dich / ten_tep
            df_xuat.to_csv(duong_dan, index=False, encoding=self._encoding)
            ket_qua_luu[khoa] = duong_dan

        tep_tom_tat = dich / "tom_tat_phan_tich_gdp.json"
        tep_tom_tat.write_text(
            json.dumps(self.tom_tat_ket_qua(), ensure_ascii=False, indent=2),
            encoding=self._encoding,
        )
        ket_qua_luu["tom_tat_json"] = tep_tom_tat

        NHAT_KY.info("Da luu %d tep ket qua phan tich GDP tai '%s'.", len(ket_qua_luu), dich)
        return ket_qua_luu


def phan_tich_nhom_gdp(
    df_gdp: pd.DataFrame,
    cau_hinh: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> dict[str, Any]:
    """Ham vo mong chay toan bo phan tich co cau nguon dien theo nhom GDP Q1-Q4.

    Tham so:
        df_gdp: Bang du lieu cap quoc gia-nam da ghep GDP tu Giai doan 2.
        cau_hinh: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Tu dien chua cac bang ket qua va tom tat so lieu (khong ghi tep).

    Ngoai le:
        LoiDuLieuRong: Khi du lieu rong hoac het ban ghi hop le.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh sai dinh dang.
    """
    bo_phan_tich = PhanTichNhomGdp(df_gdp=df_gdp, cau_hinh=cau_hinh)
    return {
        "trung_vi_tai_tao_theo_nam": bo_phan_tich.trung_vi_tai_tao_theo_nam(),
        "chenh_lech_q4_q1": bo_phan_tich.chenh_lech_q4_q1_theo_nam(),
        "co_cau_nguon_theo_nhom": bo_phan_tich.so_sanh_co_cau_nguon_theo_nhom(
            theo_nam=False
        ),
        "co_cau_nguon_theo_nhom_nam": bo_phan_tich.so_sanh_co_cau_nguon_theo_nhom(
            theo_nam=True
        ),
        "tom_tat": bo_phan_tich.tom_tat_ket_qua(),
    }
