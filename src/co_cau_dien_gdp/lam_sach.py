import pandas as pd
from .lop_co_so import ThieuCotError, DuLieuRongError

COT_BAT_BUOC = [
    "country", "iso3", "date", "source", "generation_twh",
    "year", "gdp_per_capita_ppp_2021",
]
CHUAN_NGUON = {
    "hydro": "hydro", "hydropower": "hydro", "thuy dien": "hydro",
    "wind": "wind", "onshore wind": "wind", "offshore wind": "wind", "gio": "wind",
    "solar": "solar", "solar photovoltaic": "solar", "mat troi": "solar",
    "coal": "coal", "than": "coal", "gas": "gas", "natural gas": "gas",
    "oil": "oil", "petroleum": "oil", "fossil": "fossil",
}


class BoLamSach:
    """Lam sach bang dien-GDP: kieu du lieu, thieu, trung va danh muc nguon."""

    def __init__(
        self,
        bang: pd.DataFrame,
        chuan_hoa_nguon: dict[str, str] | None = None,
        nam_bat_dau: int = 2000,
        nam_ket_thuc: int = 2025,
    ) -> None:
        self.bang = bang.copy(deep=True)
        self.chuan_hoa_nguon = chuan_hoa_nguon or CHUAN_NGUON
        self.nam_bat_dau = nam_bat_dau
        self.nam_ket_thuc = nam_ket_thuc

    def thuc_hien(self) -> pd.DataFrame:
        """Tra ve bang moi da chuan hoa va loc trong khoang nam phan tich."""
        df = self.bang.copy(deep=True)
        if df.empty:
            raise DuLieuRongError("Bang du lieu rong")
        thieu_cot = [cot for cot in COT_BAT_BUOC if cot not in df.columns]
        if thieu_cot:
            raise ThieuCotError(f"Thieu cot bat buoc: {thieu_cot}")

        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df["generation_twh"] = pd.to_numeric(df["generation_twh"], errors="coerce")
        df["gdp_per_capita_ppp_2021"] = pd.to_numeric(
            df["gdp_per_capita_ppp_2021"], errors="coerce"
        )
        df["iso3"] = df["iso3"].astype("string").str.strip().str.upper()
        df["country"] = df["country"].astype("string").str.strip()
        df["source"] = (
            df["source"].astype("string").str.strip().str.lower()
            .map(lambda x: self.chuan_hoa_nguon.get(x, x))
        )
        df = df.dropna(subset=[
            "iso3", "date", "year", "source",
            "generation_twh", "gdp_per_capita_ppp_2021"
        ])
        df = df[(df["generation_twh"] >= 0) & (df["gdp_per_capita_ppp_2021"] > 0)]
        df["year"] = df["year"].astype(int)
        df["month"] = df["date"].dt.month
        df = df.drop_duplicates(subset=["iso3", "date", "source"], keep="first")
        df = df[df["year"].between(self.nam_bat_dau, self.nam_ket_thuc)]
        if df.empty:
            raise DuLieuRongError("Khong con ban ghi hop le sau khi lam sach")
        return df.reset_index(drop=True)


def lam_sach(
    df: pd.DataFrame,
    chuan_hoa_nguon: dict[str, str] | None = None,
    nam_bat_dau: int = 2000,
    nam_ket_thuc: int = 2025,
) -> pd.DataFrame:
    """Lam sach bang du lieu ma khong thay doi bang dau vao.

    Tham so:
        df: bang du lieu tho da ghep hai nguon.

    Tra ve:
        Bang moi da chuan hoa kieu du lieu va danh muc.

    Ngoai le:
        DuLieuRongError: khi bang rong hoac khong con dong hop le.
        ThieuCotError: khi thieu cot bat buoc.
    """
    return BoLamSach(
        df, chuan_hoa_nguon, nam_bat_dau, nam_ket_thuc
    ).thuc_hien()


def thong_ke_lam_sach(
    truoc: pd.DataFrame,
    sau: pd.DataFrame,
    chuan_hoa_nguon: dict[str, str] | None = None,
) -> dict[str, int]:
    """Thong ke so o thieu, ban ghi trung, kieu sai va danh muc da chuan hoa.

    Tham so:
        truoc: bang truoc khi lam sach.
        sau: bang sau khi lam sach.

    Tra ve:
        Tu dien gom dung bon khoa thong ke lam sach.
    """
    thieu = int(truoc.isna().sum().sum())
    trung = int(truoc.duplicated(
        subset=[c for c in ["iso3", "date", "source"] if c in truoc.columns]
    ).sum())
    kieu_sai = 0
    for cot in ["date", "generation_twh", "year", "gdp_per_capita_ppp_2021"]:
        if cot in truoc.columns:
            if cot == "date":
                kieu_sai += int(pd.to_datetime(truoc[cot], errors="coerce").isna().sum())
            else:
                kieu_sai += int(pd.to_numeric(truoc[cot], errors="coerce").isna().sum())
    danh_muc = 0
    if "source" in truoc.columns:
        mapping = chuan_hoa_nguon or CHUAN_NGUON
        danh_muc = int(
            truoc["source"].astype("string").str.strip().str.lower()
            .isin(mapping).sum()
        )
    return {
        "gia_tri_thieu": thieu,
        "ban_ghi_trung": trung,
        "kieu_sai": kieu_sai,
        "danh_muc_chuan_hoa": danh_muc,
    }
