"""Lam sach va chuan hoa du lieu Ember Yearly theo cau hinh YAML."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot

NHAT_KY = logging.getLogger(__name__)

COT_DAU_RA_CHUAN: tuple[str, ...] = (
    "country",
    "iso3",
    "year",
    "source",
    "generation_twh",
)

COT_BAT_BUOC_MAC_DINH: tuple[str, ...] = (
    "Area",
    "ISO 3 code",
    "Year",
    "Area type",
    "Electricity source",
    "Is aggregated source",
    "Generation (TWh)",
)

# Nguon tong hop -> cac nguon con tuong ung trong Ember (de tranh cong trung)
NGUON_TONG_HOP_TRUNG: dict[str, tuple[str, ...]] = {
    "wind": ("onshore wind", "offshore wind"),
    "coal": ("lignite", "hard coal"),
    "fossil": ("lignite", "hard coal", "coal", "gas", "other fossil"),
}

NGUONG_LECH_MAC_DINH_TWH = 0.05


class BoLamSachEmberNam:
    """Lam sach, chuan hoa va doi chieu du lieu san luong dien Ember theo nam.

    Tham so:
        cau_hinh: Doi tuong QuanLyCauHinh hoac tu dien doc tu cau_hinh.yaml.

    Tra ve:
        Doi tuong BoLamSachEmberNam.

    Ngoai le:
        LoiDinhDangDuLieu: Khi cau hinh truyen vao khong hop le.
    """

    def __init__(self, cau_hinh: QuanLyCauHinh | dict[str, Any]) -> None:
        """Khoi tao bo lam sach voi cau hinh duoc tiem vao (quan he chua).

        Tham so:
            cau_hinh: Doi tuong QuanLyCauHinh hoac tu dien cau hinh YAML.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiDinhDangDuLieu: Khi cau hinh khong phai QuanLyCauHinh/dict hop le.
        """
        if isinstance(cau_hinh, QuanLyCauHinh):
            self._quan_ly_cau_hinh: QuanLyCauHinh | None = cau_hinh
            self._cau_hinh: dict[str, Any] = cau_hinh.du_lieu
        elif isinstance(cau_hinh, dict):
            self._quan_ly_cau_hinh = None
            self._cau_hinh = cau_hinh
        else:
            raise LoiDinhDangDuLieu("cau_hinh phai la QuanLyCauHinh hoac dict.")

        self._thong_ke_chi_tiet: dict[str, int] = {}
        self._bang_doi_chieu_gan_nhat = pd.DataFrame()

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        duong_dan: str | Path = "cau_hinh.yaml",
    ) -> BoLamSachEmberNam:
        """Tao BoLamSachEmberNam bang cach doc tep cau_hinh.yaml qua QuanLyCauHinh.

        Tham so:
            duong_dan: Duong dan toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong BoLamSachEmberNam da gan QuanLyCauHinh.

        Ngoai le:
            CauHinhError: Khi tep cau hinh khong ton tai hoac sai cau truc.
        """
        return cls(cau_hinh=QuanLyCauHinh(duong_dan))

    @property
    def cot_bat_buoc(self) -> list[str]:
        """Tra ve danh sach cot bat buoc cua Ember Yearly tu cau hinh YAML.

        Tham so:
            Khong co tham so.

        Tra ve:
            Danh sach ten cot bat buoc can co trong bang dau vao.

        Ngoai le:
            Khong phat ngoai le.
        """
        muc_cot = self._cau_hinh.get("cot", {})
        if isinstance(muc_cot, dict) and "ember_nam_goc" in muc_cot:
            return [str(cot) for cot in muc_cot["ember_nam_goc"]]
        return list(COT_BAT_BUOC_MAC_DINH)

    @property
    def chuan_hoa_nguon(self) -> dict[str, str]:
        """Tra ve bang anh xa chuan hoa ten nguon dien tu cau hinh YAML.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien anh xa ten nguon viet thuong sang ten nguon chuan hoa.

        Ngoai le:
            LoiDinhDangDuLieu: Khi thieu muc phan_tich.chuan_hoa_nguon.
        """
        phan_tich = self._cau_hinh.get("phan_tich", {})
        bang_nguon = (
            phan_tich.get("chuan_hoa_nguon") if isinstance(phan_tich, dict) else None
        )
        if not isinstance(bang_nguon, dict) or not bang_nguon:
            raise LoiDinhDangDuLieu(
                "Thieu muc 'phan_tich.chuan_hoa_nguon' trong cau hinh."
            )
        return {str(k).strip().lower(): str(v).strip() for k, v in bang_nguon.items()}

    @property
    def khoang_nam(self) -> tuple[int, int]:
        """Tra ve (nam_bat_dau, nam_ket_thuc) tu cau hinh YAML.

        Tham so:
            Khong co tham so.

        Tra ve:
            Bo hai so nguyen (nam_bat_dau, nam_ket_thuc).

        Ngoai le:
            Khong phat ngoai le.
        """
        if self._quan_ly_cau_hinh is not None:
            return (
                self._quan_ly_cau_hinh.nam_bat_dau,
                self._quan_ly_cau_hinh.nam_ket_thuc,
            )
        phan_tich = self._cau_hinh.get("phan_tich", {})
        return (
            int(phan_tich.get("nam_bat_dau", 2000)),
            int(phan_tich.get("nam_ket_thuc", 2025)),
        )

    @property
    def thong_ke_chi_tiet(self) -> dict[str, int]:
        """Tra ve ban sao thong ke chi tiet cua lan lam sach gan nhat.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien ghi so luong dong duoc xu ly o tung buoc.

        Ngoai le:
            Khong phat ngoai le.
        """
        return dict(self._thong_ke_chi_tiet)

    @property
    def bang_doi_chieu_gan_nhat(self) -> pd.DataFrame:
        """Tra ve bang doi chieu giua Total generation va tong nguon thanh phan.

        Tham so:
            Khong co tham so.

        Tra ve:
            Ban sao DataFrame doi chieu theo tung cap (iso3, year).

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._bang_doi_chieu_gan_nhat.copy()

    def thong_ke(self) -> dict[str, int]:
        """Tra ve thong ke 4 nhom khuyet tat chuan cua lan lam sach gan nhat.

        Tham so:
            Khong co tham so.

        Tra ve:
            Tu dien gom 4 khoa: gia_tri_thieu, ban_ghi_trung,
            kieu_sai, danh_muc_chuan_hoa.

        Ngoai le:
            Khong phat ngoai le.
        """
        return {
            "gia_tri_thieu": self._thong_ke_chi_tiet.get("gia_tri_thieu", 0),
            "ban_ghi_trung": self._thong_ke_chi_tiet.get("ban_ghi_trung", 0),
            "kieu_sai": self._thong_ke_chi_tiet.get("kieu_sai", 0),
            "danh_muc_chuan_hoa": self._thong_ke_chi_tiet.get("danh_muc_chuan_hoa", 0),
        }

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua doi tuong BoLamSachEmberNam.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi mo ta khoang nam cau hinh cua bo lam sach.

        Ngoai le:
            Khong phat ngoai le.
        """
        nam_dau, nam_cuoi = self.khoang_nam
        return f"BoLamSachEmberNam(nam_bat_dau={nam_dau}, nam_ket_thuc={nam_cuoi})"

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai BoLamSachEmberNam theo khoang nam va bang nguon.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop va cung cau hinh loc/chuan hoa.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return (
            self.khoang_nam == doi_tuong_khac.khoang_nam
            and self.chuan_hoa_nguon == doi_tuong_khac.chuan_hoa_nguon
        )

    @staticmethod
    def _chuan_hoa_chuoi_iso3(cot_iso: pd.Series) -> pd.Series:
        """Cat khoang trang, viet hoa ma ISO3; ma khong du 3 chu cai thanh NA."""
        ket_qua: list[object] = []
        for gia_tri in cot_iso:
            if pd.isna(gia_tri):
                ket_qua.append(pd.NA)
                continue
            ma = str(gia_tri).strip().upper()
            if len(ma) == 3 and ma.isascii() and ma.isalpha():
                ket_qua.append(ma)
            else:
                ket_qua.append(pd.NA)
        return pd.Series(ket_qua, index=cot_iso.index, dtype="object")

    @staticmethod
    def _chuan_hoa_chuoi(cot: pd.Series) -> pd.Series:
        """Cat khoang trang dau cuoi va doi chuoi rong thanh NA."""
        ket_qua: list[object] = []
        for gia_tri in cot:
            if pd.isna(gia_tri):
                ket_qua.append(pd.NA)
                continue
            chuoi = str(gia_tri).strip()
            ket_qua.append(chuoi if chuoi else pd.NA)
        return pd.Series(ket_qua, index=cot.index, dtype="object")

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Kiem tra bang dau vao khong rong va co du cac cot bat buoc."""
        if df.empty:
            raise LoiDuLieuRong("Bang du lieu Ember Yearly dau vao bi rong.")

        cot_thieu = [cot for cot in self.cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise LoiThieuCot(
                f"Bang Ember Yearly thieu cac cot bat buoc: {', '.join(cot_thieu)}."
            )

    def _chuan_hoa_cot_va_kieu(
        self,
        df: pd.DataFrame,
        thong_ke: dict[str, int],
    ) -> pd.DataFrame:
        """Doi ten cot chuan, ep kieu so va dem so o bi loi kieu."""
        bang = pd.DataFrame(
            {
                "country": self._chuan_hoa_chuoi(df["Area"]),
                "iso3": self._chuan_hoa_chuoi_iso3(df["ISO 3 code"]),
                "year_goc": df["Year"],
                "area_type": self._chuan_hoa_chuoi(df["Area type"]),
                "source_goc": self._chuan_hoa_chuoi(df["Electricity source"]),
                "generation_goc": df["Generation (TWh)"],
            }
        )

        year_so = pd.to_numeric(bang["year_goc"], errors="coerce")
        year_so[year_so.notna() & (year_so % 1 != 0)] = pd.NA
        gen_so = pd.to_numeric(bang["generation_goc"], errors="coerce")

        loi_kieu_nam = int((bang["year_goc"].notna() & year_so.isna()).sum())
        loi_kieu_gen = int((bang["generation_goc"].notna() & gen_so.isna()).sum())
        thong_ke["kieu_sai"] = loi_kieu_nam + loi_kieu_gen

        if year_so.isna().all():
            raise LoiDinhDangDuLieu("Cot 'Year' khong co gia tri nam hop le nao.")
        if gen_so.isna().all():
            raise LoiDinhDangDuLieu(
                "Cot 'Generation (TWh)' toan gia tri thieu hoac sai kieu."
            )

        bang["year"] = year_so
        bang["generation_twh"] = gen_so
        return bang

    def _loc_quoc_gia_va_khoang_nam(
        self,
        bang: pd.DataFrame,
        gioi_han_nam: bool,
        thong_ke: dict[str, int],
    ) -> pd.DataFrame:
        """Giu dong cap quoc gia hop le va loc theo khoang nam cau hinh."""
        area_type_giu = str(
            self._cau_hinh.get("doc_du_lieu", {}).get(
                "ember_area_type_giu", "Country or economy"
            )
        )
        la_quoc_gia = bang["area_type"] == area_type_giu
        thong_ke["so_dong_khu_vuc_loai"] = int((~la_quoc_gia).sum())
        ket_qua = bang[la_quoc_gia].copy()

        cot_kiem = ["country", "iso3", "year", "source_goc", "generation_twh"]
        thieu_bat_buoc = ket_qua[cot_kiem].isna().any(axis=1)
        thong_ke["gia_tri_thieu"] = int(thieu_bat_buoc.sum())
        ket_qua = ket_qua[~thieu_bat_buoc].copy()
        ket_qua["year"] = ket_qua["year"].astype(int)

        if gioi_han_nam:
            nam_dau, nam_cuoi = self.khoang_nam
            trong_khoang = (ket_qua["year"] >= nam_dau) & (ket_qua["year"] <= nam_cuoi)
            thong_ke["so_dong_ngoai_khoang_nam"] = int((~trong_khoang).sum())
            ket_qua = ket_qua[trong_khoang].copy()
        else:
            thong_ke["so_dong_ngoai_khoang_nam"] = 0

        return ket_qua

    @staticmethod
    def _loai_nguon_tong_hop_trung(bang: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Bo dong nguon cha (wind, coal, fossil) neu da co nguon con o cung (iso3, year).

        Giup giu duoc 'Hard coal' (von bi gan Is aggregated source=True trong Ember)
        ma van tranh cong trung hai lan giua nguon cha va nguon con.
        """
        nguon_thuong = bang["source_lower"]
        giu_dong = [True] * len(bang)
        cac_cap = list(zip(bang["iso3"], bang["year"]))

        for nguon_cha, tap_con in NGUON_TONG_HOP_TRUNG.items():
            dong_con = bang[nguon_thuong.isin(tap_con)]
            if dong_con.empty:
                continue
            cap_co_con = set(zip(dong_con["iso3"], dong_con["year"]))
            for i, (nguon, cap) in enumerate(zip(nguon_thuong, cac_cap)):
                if nguon == nguon_cha and cap in cap_co_con:
                    giu_dong[i] = False

        so_dong_loai = giu_dong.count(False)
        return bang[giu_dong].copy(), so_dong_loai

    def _chuan_hoa_va_xu_ly_nguon(
        self,
        bang: pd.DataFrame,
        thong_ke: dict[str, int],
    ) -> pd.DataFrame:
        """Loai trung lap, chuan hoa ten nguon theo YAML va xu ly gia tri am."""
        bang = bang.copy()
        bang["source_lower"] = bang["source_goc"].str.lower()

        # 1. Loai ban ghi trung theo khoa goc (iso3, year, source_lower)
        trung_lap = bang.duplicated(subset=["iso3", "year", "source_lower"], keep="first")
        thong_ke["ban_ghi_trung"] = int(trung_lap.sum())
        bang = bang[~trung_lap].copy()

        # 2. Chi giu cac nguon co trong bang chuan_hoa_nguon cua cau_hinh.yaml
        bang_anh_xa = self.chuan_hoa_nguon
        co_trong_yaml = bang["source_lower"].isin(bang_anh_xa)
        thong_ke["so_dong_nguon_tong_hop_bo"] = int((~co_trong_yaml).sum())
        bang = bang[co_trong_yaml].copy()

        # 3. Bo nguon cha neu da co nguon con de tranh cong trung 2 lan
        bang, so_trung_cap = self._loai_nguon_tong_hop_trung(bang)
        thong_ke["so_dong_nguon_tong_hop_bo"] += so_trung_cap

        bang["source"] = bang["source_lower"].map(bang_anh_xa)
        thong_ke["danh_muc_chuan_hoa"] = int((bang["source"] != bang["source_goc"]).sum())

        # 4. Giu net_imports am (xuat khau rong), loai nguon phat dien am bat thuong
        la_net_imports = bang["source"] == "net_imports"
        la_am = bang["generation_twh"] < 0
        thong_ke["so_dong_net_imports_am_giu"] = int((la_am & la_net_imports).sum())

        am_bat_thuong = la_am & (~la_net_imports)
        thong_ke["so_dong_phat_am_loai"] = int(am_bat_thuong.sum())
        if thong_ke["so_dong_phat_am_loai"] > 0:
            NHAT_KY.warning(
                "Loai %d dong san luong am bat thuong (khong phai net_imports).",
                thong_ke["so_dong_phat_am_loai"],
            )
        bang = bang[~am_bat_thuong].copy()

        # 5. Cong gop cac nguon con da quy ve cung ten chuan (vd Onshore + Offshore)
        ket_qua = (
            bang.groupby(["country", "iso3", "year", "source"], as_index=False)[
                "generation_twh"
            ]
            .sum()
            .sort_values(["iso3", "year", "source"])
            .reset_index(drop=True)
        )
        ket_qua["generation_twh"] = ket_qua["generation_twh"].round(6)
        return ket_qua[list(COT_DAU_RA_CHUAN)]

    def kiem_tra_nhat_quan(
        self,
        df_tho: pd.DataFrame,
        df_sach: pd.DataFrame,
        nguong_lech_twh: float = NGUONG_LECH_MAC_DINH_TWH,
    ) -> pd.DataFrame:
        """Doi chieu Total generation goc voi tong cac nguon phat thanh phan.

        Tham so:
            df_tho: Bang du lieu Ember Yearly goc (co dong Total generation).
            df_sach: Bang du lieu da lam sach gom cac nguon thanh phan.
            nguong_lech_twh: Nguong sai so lam tron cho phep (don vi TWh).

        Tra ve:
            Bang DataFrame doi chieu theo tung cap (iso3, year) gom
            total_generation_twh, tong_thanh_phan_twh, chenh_lech_twh, khop.

        Ngoai le:
            Khong phat ngoai le neu khong co dong Total generation de doi chieu.
        """
        cot_can = {
            "ISO 3 code",
            "Year",
            "Area type",
            "Electricity source",
            "Generation (TWh)",
        }
        cot_ket_qua = [
            "iso3",
            "year",
            "total_generation_twh",
            "tong_thanh_phan_twh",
            "chenh_lech_twh",
            "khop",
        ]
        if not cot_can.issubset(df_tho.columns) or df_sach.empty:
            return pd.DataFrame(columns=cot_ket_qua)

        area_type_giu = str(
            self._cau_hinh.get("doc_du_lieu", {}).get(
                "ember_area_type_giu", "Country or economy"
            )
        )
        nguon_tho = self._chuan_hoa_chuoi(df_tho["Electricity source"]).str.lower()
        khu_vuc_tho = self._chuan_hoa_chuoi(df_tho["Area type"])
        la_tong = (khu_vuc_tho == area_type_giu) & (nguon_tho == "total generation")

        bang_tong = pd.DataFrame(
            {
                "iso3": self._chuan_hoa_chuoi_iso3(df_tho.loc[la_tong, "ISO 3 code"]),
                "year": pd.to_numeric(df_tho.loc[la_tong, "Year"], errors="coerce"),
                "total_generation_twh": pd.to_numeric(
                    df_tho.loc[la_tong, "Generation (TWh)"], errors="coerce"
                ),
            }
        ).dropna()

        if bang_tong.empty:
            return pd.DataFrame(columns=cot_ket_qua)

        bang_tong["year"] = bang_tong["year"].astype(int)
        bang_tong = bang_tong.drop_duplicates(subset=["iso3", "year"])

        # Khong tinh net_imports vao tong san luong phat dien noi dia
        thanh_phan = df_sach[df_sach["source"] != "net_imports"]
        tong_tp = (
            thanh_phan.groupby(["iso3", "year"], as_index=False)["generation_twh"]
            .sum()
            .rename(columns={"generation_twh": "tong_thanh_phan_twh"})
        )

        doi_chieu = bang_tong.merge(tong_tp, on=["iso3", "year"], how="inner")
        doi_chieu["chenh_lech_twh"] = (
            doi_chieu["total_generation_twh"] - doi_chieu["tong_thanh_phan_twh"]
        ).abs().round(6)
        doi_chieu["khop"] = doi_chieu["chenh_lech_twh"] <= nguong_lech_twh
        return doi_chieu.sort_values(["iso3", "year"]).reset_index(drop=True)

    def lam_sach(
        self,
        df: pd.DataFrame,
        gioi_han_nam: bool = True,
    ) -> pd.DataFrame:
        """Lam sach bang du lieu Ember Yearly va tra ve DataFrame moi.

        Ham khong sua doi bang dau vao va khong ghi tep ra dia.

        Tham so:
            df: Bang du lieu Ember Yearly tho doc tu CSV.
            gioi_han_nam: Neu True se loc trong khoang nam cau hinh (2000-2025).

        Tra ve:
            Bang da lam sach voi 5 cot: country, iso3, year, source, generation_twh.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong hoac khong con du lieu sau loc.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi cot Year hoac Generation (TWh) toan gia tri sai.
        """
        self._kiem_tra_dau_vao(df)
        thong_ke: dict[str, int] = {"so_dong_vao": int(len(df))}

        bang = self._chuan_hoa_cot_va_kieu(df, thong_ke)
        bang = self._loc_quoc_gia_va_khoang_nam(bang, gioi_han_nam, thong_ke)
        ket_qua = self._chuan_hoa_va_xu_ly_nguon(bang, thong_ke)

        if ket_qua.empty:
            raise LoiDuLieuRong(
                "Khong con ban ghi hop le nao sau khi lam sach Ember Yearly."
            )

        doi_chieu = self.kiem_tra_nhat_quan(df_tho=df, df_sach=ket_qua)
        thong_ke["so_cap_doi_chieu"] = int(len(doi_chieu))
        thong_ke["so_cap_khong_khop"] = (
            int((~doi_chieu["khop"]).sum()) if not doi_chieu.empty else 0
        )
        thong_ke["so_dong_ra"] = int(len(ket_qua))

        self._thong_ke_chi_tiet = thong_ke
        self._bang_doi_chieu_gan_nhat = doi_chieu

        NHAT_KY.info(
            "Lam sach Ember Yearly xong: vao=%d, ra=%d, thieu=%d, trung=%d, "
            "kieu_sai=%d, chuan_hoa=%d, doi_chieu_khong_khop=%d/%d.",
            thong_ke["so_dong_vao"],
            thong_ke["so_dong_ra"],
            thong_ke["gia_tri_thieu"],
            thong_ke["ban_ghi_trung"],
            thong_ke["kieu_sai"],
            thong_ke["danh_muc_chuan_hoa"],
            thong_ke["so_cap_khong_khop"],
            thong_ke["so_cap_doi_chieu"],
        )
        return ket_qua

    def luu_du_lieu(
        self,
        df_sach: pd.DataFrame,
        duong_dan_ra: str | Path | None = None,
    ) -> Path:
        """Luu bang Ember Yearly da lam sach ra tep CSV trong data/interim/.

        Tham so:
            df_sach: Bang du lieu da lam sach.
            duong_dan_ra: Duong dan tep dich; neu None se luu tai
                `<duong_dan.interim>/ember_yearly_clean.csv`.

        Tra ve:
            Doi tuong Path tro toi tep CSV vua luu.

        Ngoai le:
            LoiDuLieuRong: Khi bang du lieu can luu bi rong.
            LoiThieuCot: Khi bang khong du 5 cot chuan dau ra.
        """
        if df_sach.empty:
            raise LoiDuLieuRong("Khong the luu bang Ember Yearly sach bi rong.")

        cot_thieu = [cot for cot in COT_DAU_RA_CHUAN if cot not in df_sach.columns]
        if cot_thieu:
            raise LoiThieuCot(
                f"Bang dau ra thieu cac cot chuan: {', '.join(cot_thieu)}."
            )

        if duong_dan_ra is None:
            thu_muc_interim = self._cau_hinh.get("duong_dan", {}).get(
                "interim", "data/interim"
            )
            dich = Path(thu_muc_interim) / "ember_yearly_clean.csv"
        else:
            dich = Path(duong_dan_ra)

        dich.parent.mkdir(parents=True, exist_ok=True)
        df_sach.to_csv(dich, index=False, encoding="utf-8")
        NHAT_KY.info(
            "Da luu du lieu Ember Yearly sach tai '%s' (%d dong).",
            dich,
            len(df_sach),
        )
        return dich


def lam_sach_ember_nam(
    df: pd.DataFrame,
    cau_hinh: QuanLyCauHinh | dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Ham vo mong lam sach du lieu Ember Yearly theo cau hinh YAML.

    Tham so:
        df: Bang du lieu Ember Yearly tho.
        cau_hinh: Doi tuong QuanLyCauHinh hoac dict; neu None se doc cau_hinh.yaml.

    Tra ve:
        Bang du lieu Ember Yearly da lam sach va chuan hoa.

    Ngoai le:
        LoiDuLieuRong: Khi bang rong hoac khong con du lieu sau loc.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh sai dinh dang.
    """
    bo_lam_sach = (
        BoLamSachEmberNam.tu_tep_cau_hinh()
        if cau_hinh is None
        else BoLamSachEmberNam(cau_hinh=cau_hinh)
    )
    return bo_lam_sach.lam_sach(df)
