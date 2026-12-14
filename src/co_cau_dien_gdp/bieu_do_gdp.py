"""Ve cac bieu do phan tich co cau nguon dien va ty trong tai tao theo nhom GDP."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .cau_hinh import QuanLyCauHinh  # noqa: E402
from .lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot  # noqa: E402
from .phan_tich import DUONG_DAN_CAU_HINH_MAC_DINH, tai_cau_hinh  # noqa: E402

NHAT_KY = logging.getLogger(__name__)

MAU_NHOM_GDP: dict[str, str] = {
    "Q1_thap": "#d62728",
    "Q2_trung_binh_thap": "#ff7f0e",
    "Q3_trung_binh_cao": "#1f77b4",
    "Q4_cao": "#2ca02c",
}
NHAN_HIEN_THI_GDP: dict[str, str] = {
    "Q1_thap": "Q1 (Thap)",
    "Q2_trung_binh_thap": "Q2 (Trung binh thap)",
    "Q3_trung_binh_cao": "Q3 (Trung binh cao)",
    "Q4_cao": "Q4 (Cao)",
}
MAU_NGUON_MAC_DINH: dict[str, str] = {
    "Hydro Share": "#1f77b4",
    "Wind Share": "#17becf",
    "Solar Share": "#f2a900",
    "Fossil Share": "#595959",
}
NHAN_NGUON_MAC_DINH: dict[str, str] = {
    "Hydro Share": "Thuy dien (Hydro)",
    "Wind Share": "Gio (Wind)",
    "Solar Share": "Mat troi (Solar)",
    "Fossil Share": "Hoa thach (Fossil)",
}


class VeBieuDoGdp:
    """Ve va xuat tep PNG cac bieu do phan tich co cau nguon dien theo nhom GDP.

    Tham so:
        thu_muc_ra: Thu muc luu tep PNG; neu None lay `<ket_qua>/phan_tich_gdp`.
        cau_hinh: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong VeBieuDoGdp.

    Ngoai le:
        LoiDinhDangDuLieu: Khi cau hinh hoac gia tri dpi khong hop le.
    """

    def __init__(
        self,
        thu_muc_ra: str | Path | None = None,
        cau_hinh: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    ) -> None:
        """Khoi tao bo ve bieu do nhom GDP voi dpi, bang mau va thu muc tu YAML.

        Tham so:
            thu_muc_ra: Thu muc xuat bieu do; neu None doc tu cau_hinh.yaml.
            cau_hinh: QuanLyCauHinh, dict, duong dan YAML hoac None.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiDinhDangDuLieu: Khi gia tri dpi nho hon nguong toi thieu hoac sai kieu.
        """
        self._cau_hinh = self._doc_cau_hinh(cau_hinh)
        self._dpi = self._lay_dpi(self._cau_hinh)
        self._thu_muc_ra = self._xac_dinh_thu_muc(thu_muc_ra, self._cau_hinh)
        self._nhan_nhom_gdp = self._lay_nhan_nhom_gdp(self._cau_hinh)
        bieu_do_cfg = self._cau_hinh.get("bieu_do", {})
        if not isinstance(bieu_do_cfg, dict):
            bieu_do_cfg = {}
        self._mau_nguon = dict(bieu_do_cfg.get("mau_nguon", MAU_NGUON_MAC_DINH))
        self._nhan_nguon = dict(bieu_do_cfg.get("nhan_nguon", NHAN_NGUON_MAC_DINH))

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
    def _lay_dpi(cau_hinh: dict[str, Any]) -> int:
        """Doc dpi tu cau_hinh.yaml va dam bao dat nguong toi thieu (>= 150 dpi)."""
        bieu_do = cau_hinh.get("bieu_do", {})
        dpi_toi_thieu = int(
            bieu_do.get("dpi_toi_thieu", 150) if isinstance(bieu_do, dict) else 150
        )
        dpi_raw = bieu_do.get("dpi", 150) if isinstance(bieu_do, dict) else 150
        if isinstance(dpi_raw, bool) or not isinstance(dpi_raw, int):
            raise LoiDinhDangDuLieu("Gia tri 'bieu_do.dpi' phai la so nguyen.")
        if dpi_raw < dpi_toi_thieu:
            raise LoiDinhDangDuLieu(
                f"Gia tri dpi ({dpi_raw}) phai lon hon hoac bang {dpi_toi_thieu}."
            )
        return dpi_raw

    @staticmethod
    def _xac_dinh_thu_muc(
        thu_muc_ra: str | Path | None,
        cau_hinh: dict[str, Any],
    ) -> Path:
        """Xac dinh thu muc xuat hinh anh PNG."""
        if thu_muc_ra is not None:
            return Path(thu_muc_ra)
        duong_dan = cau_hinh.get("duong_dan", {})
        if isinstance(duong_dan, dict) and duong_dan.get("phan_tich_gdp"):
            return Path(str(duong_dan["phan_tich_gdp"]))
        ket_qua = (
            str(duong_dan.get("ket_qua", "ket_qua"))
            if isinstance(duong_dan, dict)
            else "ket_qua"
        )
        return Path(ket_qua) / "phan_tich_gdp"

    @staticmethod
    def _lay_nhan_nhom_gdp(cau_hinh: dict[str, Any]) -> list[str]:
        """Lay thu tu nhan nhom GDP Q1-Q4 tu cau_hinh.yaml."""
        phan_tich = cau_hinh.get("phan_tich", {})
        nhom = (
            phan_tich.get("nhom_gdp", {}).get("nhan")
            if isinstance(phan_tich, dict)
            and isinstance(phan_tich.get("nhom_gdp"), dict)
            else None
        )
        if isinstance(nhom, list) and len(nhom) >= 2:
            return [str(ten).strip() for ten in nhom]
        return list(NHAN_HIEN_THI_GDP.keys())

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        thu_muc_ra: str | Path | None = None,
        duong_dan: str | Path = DUONG_DAN_CAU_HINH_MAC_DINH,
    ) -> VeBieuDoGdp:
        """Tao VeBieuDoGdp tu duong dan tep cau_hinh.yaml.

        Tham so:
            thu_muc_ra: Thu muc dich; neu None se lay tu cau_hinh.yaml.
            duong_dan: Duong dan toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong VeBieuDoGdp.

        Ngoai le:
            CauHinhError: Khi tep cau hinh khong ton tai hoac sai cau truc.
            LoiDinhDangDuLieu: Khi dpi trong cau hinh khong hop le.
        """
        return cls(thu_muc_ra=thu_muc_ra, cau_hinh=QuanLyCauHinh(duong_dan))

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai dpi dung khi xuat tep PNG.

        Tham so:
            Khong co tham so.

        Tra ve:
            So nguyen dpi (>= 150).

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._dpi

    @property
    def thu_muc_ra(self) -> Path:
        """Tra ve duong dan thu muc dich luu cac tep hinh PNG.

        Tham so:
            Khong co tham so.

        Tra ve:
            Doi tuong Path tro toi thu muc dich.

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._thu_muc_ra

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua VeBieuDoGdp.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi mo ta thu muc ra va gia tri dpi.

        Ngoai le:
            Khong phat ngoai le.
        """
        return f"VeBieuDoGdp(thu_muc_ra='{self._thu_muc_ra}', dpi={self._dpi})"

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai VeBieuDoGdp theo thu muc ra va do phan giai dpi.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop, cung thu muc ra va cung dpi.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return (
            self._thu_muc_ra == doi_tuong_khac._thu_muc_ra
            and self._dpi == doi_tuong_khac._dpi
        )

    @staticmethod
    def _kiem_tra_bang(df: pd.DataFrame, cot_bat_buoc: list[str], ten: str) -> None:
        """Kiem tra bang khong rong va du cot bat buoc truoc khi ve bieu do."""
        if df is None or df.empty:
            raise LoiDuLieuRong(f"Bang du lieu '{ten}' bi rong, khong the ve bieu do.")
        thieu = [c for c in cot_bat_buoc if c not in df.columns]
        if thieu:
            raise LoiThieuCot(
                f"Bang '{ten}' thieu cac cot bat buoc: {', '.join(thieu)}."
            )

    def _luu_hinh(self, fig: plt.Figure, ten_tep: str) -> Path:
        """Luu doi tuong Figure ra tep PNG voi dpi cau hinh va dong Figure."""
        self._thu_muc_ra.mkdir(parents=True, exist_ok=True)
        duong_dan = self._thu_muc_ra / ten_tep
        fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
        plt.close(fig)
        NHAT_KY.info("Da xuat bieu do '%s' (dpi=%d).", duong_dan, self._dpi)
        return duong_dan

    def ve_trung_vi_tai_tao_theo_nhom_gdp(
        self,
        bang_trung_vi: pd.DataFrame,
        ten_tep: str = "b1_trung_vi_tai_tao_theo_nhom_gdp.png",
    ) -> Path:
        """Ve bieu do duong trung vi ty trong dien tai tao theo nhom GDP qua cac nam.

        Tham so:
            bang_trung_vi: Bang ket qua tu PhanTichNhomGdp.trung_vi_tai_tao_theo_nam().
            ten_tep: Ten tep PNG xuat ra trong thu muc dich.

        Tra ve:
            Doi tuong Path tro toi tep PNG vua tao.

        Ngoai le:
            LoiDuLieuRong: Khi bang du lieu rong.
            LoiThieuCot: Khi thieu cot Year, gdp_tier hoac trung_vi_tai_tao_pct.
        """
        self._kiem_tra_bang(
            bang_trung_vi,
            ["Year", "gdp_tier", "trung_vi_tai_tao_pct"],
            "trung_vi_tai_tao_theo_nam",
        )
        nam_dau = int(bang_trung_vi["Year"].min())
        nam_cuoi = int(bang_trung_vi["Year"].max())

        fig, ax = plt.subplots(figsize=(10.5, 5.8))
        nhom_co_du_lieu: list[str] = []
        for nhom in self._nhan_nhom_gdp:
            con = bang_trung_vi[bang_trung_vi["gdp_tier"] == nhom].sort_values("Year")
            if con.empty:
                continue
            nhom_co_du_lieu.append(nhom)
            ax.plot(
                con["Year"],
                con["trung_vi_tai_tao_pct"],
                marker="o",
                linewidth=2.0,
                markersize=4.5,
                color=MAU_NHOM_GDP.get(nhom),
                label=NHAN_HIEN_THI_GDP.get(nhom, nhom),
            )

        if not nhom_co_du_lieu:
            plt.close(fig)
            raise LoiDuLieuRong("Khong co nhom GDP hop le nao de ve bieu do.")

        gia_tri_max = float(bang_trung_vi["trung_vi_tai_tao_pct"].max())
        ax.set_ylim(0, min(105.0, max(10.0, gia_tri_max * 1.15)))
        ax.set_title(
            f"Trung vi ty trong dien tai tao theo nhom GDP ({nam_dau}-{nam_cuoi})",
            fontsize=12.5,
            fontweight="bold",
        )
        ax.set_xlabel("Nam")
        ax.set_ylabel("Trung vi ty trong dien tai tao (%)")
        ax.grid(True, linestyle="--", alpha=0.45)
        ax.legend(title="Nhom GDP (PPP 2021)", loc="best")
        fig.tight_layout()
        return self._luu_hinh(fig, ten_tep)

    def ve_chenh_lech_tai_tao_gdp(
        self,
        bang_chenh_lech: pd.DataFrame,
        ten_tep: str = "b2_chenh_lech_tai_tao_theo_nhom_gdp.png",
    ) -> Path:
        """Ve bieu do chenh lech trung vi ty trong tai tao (diem phan tram) qua cac nam.

        Uu tien hien thi chenh lech Q4 - Q1 neu co du du lieu; neu thieu Q1 se hien
        thi minh bach cap nhom cao nhat - thap nhat hien co.

        Tham so:
            bang_chenh_lech: Bang tu PhanTichNhomGdp.chenh_lech_q4_q1_theo_nam().
            ten_tep: Ten tep PNG xuat ra trong thu muc dich.

        Tra ve:
            Doi tuong Path tro toi tep PNG vua tao.

        Ngoai le:
            LoiDuLieuRong: Khi bang rong hoac khong co gia tri chenh lech hop le.
            LoiThieuCot: Khi thieu cot Year hoac cot chenh lech.
        """
        self._kiem_tra_bang(
            bang_chenh_lech,
            ["Year", "chenh_lech_q4_q1_diem_pt"],
            "chenh_lech_q4_q1",
        )
        co_q4_q1 = bang_chenh_lech["chenh_lech_q4_q1_diem_pt"].notna().any()
        if co_q4_q1:
            cot_ve = "chenh_lech_q4_q1_diem_pt"
            nhan_cap = f"{self._nhan_nhom_gdp[-1]} - {self._nhan_nhom_gdp[0]}"
        elif (
            "chenh_lech_cao_thap_hien_co_diem_pt" in bang_chenh_lech.columns
            and bang_chenh_lech["chenh_lech_cao_thap_hien_co_diem_pt"].notna().any()
        ):
            cot_ve = "chenh_lech_cao_thap_hien_co_diem_pt"
            dong_dau = bang_chenh_lech.dropna(subset=[cot_ve]).iloc[0]
            nhan_cap = (
                f"{dong_dau.get('nhom_cao_hien_co', 'Cao')} - "
                f"{dong_dau.get('nhom_thap_hien_co', 'Thap')} (khong co Q1)"
            )
        else:
            raise LoiDuLieuRong("Khong co gia tri chenh lech hop le de ve bieu do.")

        hop_le = bang_chenh_lech.dropna(subset=[cot_ve]).sort_values("Year")
        nam_dau = int(hop_le["Year"].min())
        nam_cuoi = int(hop_le["Year"].max())
        gia_tri = hop_le[cot_ve].to_numpy(dtype=float)
        mau_cot = ["#2ca02c" if v >= 0 else "#d62728" for v in gia_tri]

        fig, ax = plt.subplots(figsize=(10.5, 5.8))
        ax.bar(
            hop_le["Year"],
            gia_tri,
            color=mau_cot,
            alpha=0.82,
            width=0.72,
            label=f"Chenh lech {nhan_cap}",
        )
        ax.axhline(0.0, color="#222222", linewidth=1.1, linestyle="-")
        trung_vi = float(np.median(gia_tri))
        ax.axhline(
            trung_vi,
            color="#1f77b4",
            linewidth=1.6,
            linestyle="--",
            label=f"Trung vi ca giai doan ({trung_vi:+.2f} diem %)",
        )

        ax.set_title(
            f"Bien dong chenh lech trung vi ty trong tai tao: "
            f"{nhan_cap} ({nam_dau}-{nam_cuoi})",
            fontsize=12.0,
            fontweight="bold",
        )
        ax.set_xlabel("Nam")
        ax.set_ylabel("Chenh lech ty trong tai tao (diem phan tram)")
        ax.grid(True, axis="y", linestyle="--", alpha=0.45)
        ax.legend(loc="best")
        fig.tight_layout()
        return self._luu_hinh(fig, ten_tep)

    def ve_co_cau_nguon_theo_nhom_gdp(
        self,
        bang_co_cau: pd.DataFrame,
        ten_tep: str = "b3_co_cau_nguon_dien_theo_nhom_gdp.png",
        pham_vi_nam: tuple[int, int] = (2000, 2025),
    ) -> Path:
        """Ve bieu do cot nhom so sanh 4 nguon dien chinh giua cac nhom GDP.

        Tham so:
            bang_co_cau: Bang tu PhanTichNhomGdp.so_sanh_co_cau_nguon_theo_nhom().
            ten_tep: Ten tep PNG xuat ra trong thu muc dich.
            pham_vi_nam: Cap (nam_dau, nam_cuoi) de ghi ro tren tieu de bieu do.

        Tra ve:
            Doi tuong Path tro toi tep PNG vua tao.

        Ngoai le:
            LoiDuLieuRong: Khi bang du lieu rong.
            LoiThieuCot: Khi thieu cot gdp_tier hoac cot 4 nguon dien chinh.
        """
        cot_nguon_trung_vi = [
            ("hydro_trung_vi_pct", "Hydro Share"),
            ("wind_trung_vi_pct", "Wind Share"),
            ("solar_trung_vi_pct", "Solar Share"),
            ("fossil_trung_vi_pct", "Fossil Share"),
        ]
        self._kiem_tra_bang(
            bang_co_cau,
            ["gdp_tier"] + [c for c, _ in cot_nguon_trung_vi],
            "co_cau_nguon_theo_nhom",
        )

        x = np.arange(len(bang_co_cau), dtype=float)
        so_nguon = len(cot_nguon_trung_vi)
        do_rong = 0.78 / so_nguon

        fig, ax = plt.subplots(figsize=(10.5, 6.0))
        gia_tri_max = 0.0
        for idx, (cot_tv, khoa_share) in enumerate(cot_nguon_trung_vi):
            vi_tri = x + (idx - (so_nguon - 1) / 2.0) * do_rong
            chieu_cao = bang_co_cau[cot_tv].to_numpy(dtype=float)
            gia_tri_max = max(gia_tri_max, float(np.nanmax(chieu_cao)))
            cac_cot = ax.bar(
                vi_tri,
                chieu_cao,
                width=do_rong,
                color=self._mau_nguon.get(khoa_share, MAU_NGUON_MAC_DINH[khoa_share]),
                label=self._nhan_nguon.get(khoa_share, NHAN_NGUON_MAC_DINH[khoa_share]),
            )
            for thanh in cac_cot:
                h = thanh.get_height()
                if h >= 1.0:
                    ax.text(
                        thanh.get_x() + thanh.get_width() / 2.0,
                        h + 0.8,
                        f"{h:.1f}%",
                        ha="center",
                        va="bottom",
                        fontsize=8.0,
                    )

        nhan_truc_x = [
            NHAN_HIEN_THI_GDP.get(str(nhom), str(nhom))
            for nhom in bang_co_cau["gdp_tier"]
        ]
        ax.set_xticks(x)
        ax.set_xticklabels(nhan_truc_x)
        ax.set_ylim(0, min(105.0, max(10.0, gia_tri_max * 1.18)))
        ax.set_title(
            f"So sanh trung vi ty trong 4 nguon dien chinh theo nhom GDP "
            f"({pham_vi_nam[0]}-{pham_vi_nam[1]})",
            fontsize=12.0,
            fontweight="bold",
        )
        ax.set_xlabel("Nhom GDP binh quan dau nguoi (PPP 2021)")
        ax.set_ylabel("Trung vi ty trong san luong dien (%)")
        ax.grid(True, axis="y", linestyle="--", alpha=0.45)
        ax.legend(title="Nguon phat dien", loc="best")
        fig.text(
            0.01,
            0.01,
            "Ghi chu: Tong 4 nguon chinh khong mac dinh bang 100% do con dien hat nhan, "
            "sinh khoi va tai tao khac.",
            fontsize=8.5,
            style="italic",
            color="#444444",
        )
        fig.tight_layout(rect=(0.0, 0.04, 1.0, 1.0))
        return self._luu_hinh(fig, ten_tep)

    def ve_tat_ca(
        self,
        bang_trung_vi: pd.DataFrame,
        bang_chenh_lech: pd.DataFrame,
        bang_co_cau: pd.DataFrame,
        pham_vi_nam: tuple[int, int] = (2000, 2025),
    ) -> list[Path]:
        """Ve va luu day du 3 bieu do phan tich theo nhom GDP.

        Tham so:
            bang_trung_vi: Bang trung vi tai tao theo nhom GDP va nam.
            bang_chenh_lech: Bang chenh lech Q4-Q1 (va cao-thap hien co) theo nam.
            bang_co_cau: Bang so sanh 4 nguon dien chinh giua cac nhom GDP.
            pham_vi_nam: Khoang nam ghi tren tieu de bieu do co cau nguon.

        Tra ve:
            Danh sach 3 doi tuong Path tro toi cac tep PNG da luu.

        Ngoai le:
            LoiDuLieuRong: Khi bat ky bang dau vao nao bi rong.
            LoiThieuCot: Khi bang dau vao thieu cot bat buoc.
        """
        return [
            self.ve_trung_vi_tai_tao_theo_nhom_gdp(bang_trung_vi),
            self.ve_chenh_lech_tai_tao_gdp(bang_chenh_lech),
            self.ve_co_cau_nguon_theo_nhom_gdp(
                bang_co_cau, pham_vi_nam=pham_vi_nam
            ),
        ]


def ve_bieu_do_gdp(
    bang_trung_vi: pd.DataFrame,
    bang_chenh_lech: pd.DataFrame,
    bang_co_cau: pd.DataFrame,
    thu_muc_ra: str | Path | None = None,
    cau_hinh: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> list[Path]:
    """Ham vo mong ve toan bo 3 bieu do phan tich nhom GDP ra tep PNG.

    Tham so:
        bang_trung_vi: Bang trung vi ty trong tai tao theo nhom GDP va nam.
        bang_chenh_lech: Bang chenh lech ty trong tai tao theo nam.
        bang_co_cau: Bang so sanh co cau 4 nguon dien chinh giua cac nhom GDP.
        thu_muc_ra: Thu muc xuat tep PNG; neu None lay tu cau_hinh.yaml.
        cau_hinh: QuanLyCauHinh, dict, duong dan YAML hoac None.

    Tra ve:
        Danh sach duong dan cac tep PNG da tao.

    Ngoai le:
        LoiDuLieuRong: Khi bang dau vao rong.
        LoiThieuCot: Khi bang dau vao thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi gia tri dpi hoac cau hinh khong hop le.
    """
    bo_ve = VeBieuDoGdp(thu_muc_ra=thu_muc_ra, cau_hinh=cau_hinh)
    nam_dau = int(bang_trung_vi["Year"].min()) if "Year" in bang_trung_vi.columns else 2000
    nam_cuoi = int(bang_trung_vi["Year"].max()) if "Year" in bang_trung_vi.columns else 2025
    return bo_ve.ve_tat_ca(
        bang_trung_vi=bang_trung_vi,
        bang_chenh_lech=bang_chenh_lech,
        bang_co_cau=bang_co_cau,
        pham_vi_nam=(nam_dau, nam_cuoi),
    )
