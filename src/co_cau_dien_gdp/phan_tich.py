import numpy as np
import pandas as pd
from .lop_co_so import ThieuCotError, DuLieuRongError


class BoPhanTich:
    """Tong hop ty trong nguon dien theo nhom GDP, nam va mua."""

    def __init__(self, df: pd.DataFrame, cau_hinh: dict | None = None) -> None:
        self.df = df.copy()
        self.cau_hinh = cau_hinh or {}

    def _phan_nhom_gdp(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gan nhom GDP theo cac tu phan vi cua GDP trung vi moi quoc gia."""
        muc = df.groupby("iso3")["gdp_per_capita_ppp_2021"].median()
        labels = self.cau_hinh.get("phan_tich", {}).get("nhom_gdp", {}).get(
            "nhan", ["Q1_thap", "Q2_trung_binh_thap", "Q3_trung_binh_cao", "Q4_cao"]
        )
        if muc.nunique() < 4:
            df["nhom_gdp"] = "Khong_du_phan_nhom"
            return df
        ranks = muc.rank(method="first")
        try:
            nhom = pd.qcut(ranks, q=4, labels=labels)
            df["nhom_gdp"] = df["iso3"].map(nhom.astype(str))
        except ValueError:
            df["nhom_gdp"] = "Khong_du_phan_nhom"
        return df

    def _gan_mua(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gan mua khi du lieu co cot hemisphere; mac dinh Bac neu thieu."""
        if "hemisphere" not in df.columns:
            df["hemisphere"] = "north"
        thang = df["date"].dt.month.astype(str)
        bac = self.cau_hinh.get("phan_tich", {}).get("mua", {}).get("bac", {})
        nam = self.cau_hinh.get("phan_tich", {}).get("mua", {}).get("nam", {})
        df["mua"] = [
            (nam if str(h).lower() in {"south", "nam"} else bac).get(m, "Khong_ro")
            for h, m in zip(df["hemisphere"], thang)
        ]
        return df

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop san luong dien theo cac cot duoc chi dinh."""
        thieu = [cot for cot in theo if cot not in self.df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot: {thieu}")
        return self.df.groupby(theo, dropna=False)["generation_twh"].agg(
            tong_twh="sum", trung_vi_twh="median", so_quan_sat="count"
        ).reset_index()

    def tra_loi(self) -> dict[str, object]:
        """Tinh ty trong tai tao, chenh lech trung vi va co cau theo nam/mua."""
        if self.df.empty:
            raise DuLieuRongError("Khong co du lieu de phan tich")
        df = self.df.copy()
        df = self._phan_nhom_gdp(df)
        df = self._gan_mua(df)
        analysis_cfg = self.cau_hinh.get("phan_tich", {})
        renewable = analysis_cfg.get("nguon_tai_tao", ["hydro", "wind", "solar"])
        fossil = analysis_cfg.get("nguon_hoa_thach", ["coal", "gas", "oil", "fossil"])
        df["loai_nhom"] = np.select(
            [df["source"].isin(renewable), df["source"].isin(fossil)],
            ["tai_tao", "hoa_thach"],
            default="khac",
        )

        # Tong hop theo quoc gia-thoi gian truoc khi tinh ty trong.
        nhom = df.groupby(
            ["iso3", "country", "year", "month", "nhom_gdp", "mua", "source"],
            as_index=False
        )["generation_twh"].sum()
        tong = nhom.groupby(
            ["iso3", "country", "year", "month", "nhom_gdp", "mua"],
            as_index=False
        )["generation_twh"].sum().rename(columns={"generation_twh": "tong_dien_twh"})
        nhom = nhom.merge(
            tong, on=["iso3", "country", "year", "month", "nhom_gdp", "mua"]
        )
        nhom["ty_trong_pct"] = np.where(
            nhom["tong_dien_twh"] > 0,
            nhom["generation_twh"] / nhom["tong_dien_twh"] * 100,
            np.nan,
        )
        nhom["loai_nhom"] = np.select(
            [nhom["source"].isin(renewable), nhom["source"].isin(fossil)],
            ["tai_tao", "hoa_thach"], default="khac"
        )

        renewable_share = nhom[nhom["loai_nhom"] == "tai_tao"].groupby(
            ["iso3", "country", "year", "nhom_gdp"], as_index=False
        )["ty_trong_pct"].sum().rename(
            columns={"ty_trong_pct": "ty_trong_tai_tao_pct"}
        )
        trung_vi = renewable_share.groupby("nhom_gdp")[
            "ty_trong_tai_tao_pct"
        ].median()
        chenhlech = (
            float(trung_vi.max() - trung_vi.min()) if not trung_vi.empty else None
        )

        annual = nhom.groupby(
            ["year", "source"], as_index=False
        )["generation_twh"].sum()
        annual_total = annual.groupby("year")["generation_twh"].transform("sum")
        annual["ty_trong_pct"] = np.where(
            annual_total > 0, annual["generation_twh"] / annual_total * 100, np.nan
        )

        seasonal = nhom.groupby(
            ["mua", "source"], as_index=False
        )["generation_twh"].sum()
        seasonal_total = seasonal.groupby("mua")["generation_twh"].transform("sum")
        seasonal["ty_trong_pct"] = np.where(
            seasonal_total > 0, seasonal["generation_twh"] / seasonal_total * 100,
            np.nan
        )
        return {
            "du_lieu_chi_tiet": nhom,
            "ty_trong_tai_tao_theo_quoc_gia": renewable_share,
            "trung_vi_theo_nhom_gdp": trung_vi.rename("trung_vi_tai_tao_pct").reset_index(),
            "chenh_lech_diem_phan_tram": chenhlech,
            "co_cau_theo_nam": annual,
            "co_cau_theo_mua": seasonal,
        }


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop san luong theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi kem tong, trung vi va so quan sat.

    Ngoai le:
        ThieuCotError: khi cot nhom khong ton tai.
    """
    return BoPhanTich(df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac bang tong hop.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien cac bang ket qua phan tich.
    """
    return BoPhanTich(df).tra_loi()
