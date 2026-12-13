"""Truc quan hoa co cau nguon dien va xu huong ty trong tai tao theo mua."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from .cau_hinh import QuanLyCauHinh
from .lop_co_so import LoiDinhDangDuLieu, LoiDuLieuRong, LoiThieuCot
from .phan_tich import DUONG_DAN_CAU_HINH_MAC_DINH
from .phan_tich_mua import (
    _doc_cau_hinh,
    _doc_chuoi,
    _doc_ds_chuoi,
    _kiem_tra_so_nguyen,
    _lay_muc,
)

NHAT_KY = logging.getLogger(__name__)


class BieuDoPhanTichMua:
    """Ve va xuat 2 bieu do phan tich theo mua (PNG) bang tham so tu cau_hinh.yaml.

    Gom: (1) bieu do so sanh co cau nguon dien giua cac mua va (2) bieu do xu huong
    ty trong dien tai tao theo mua qua cac nam. Truc tung bat dau tu 0, co nhan
    truc, don vi, chu giai va khong dung plt.show().

    Tham so:
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong BieuDoPhanTichMua.

    Ngoai le:
        LoiDinhDangDuLieu: Khi cau hinh thieu tham so hoac sai kieu/gia tri.
        CauHinhError: Khi tep cau hinh khong ton tai hoac sai cu phap YAML.
    """

    def __init__(
        self,
        config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
    ) -> None:
        """Khoi tao bo ve bieu do phan tich mua tu cau_hinh.yaml.

        Tham so:
            config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiDinhDangDuLieu: Khi cau hinh sai kieu hoac thieu tham so bat buoc.
            CauHinhError: Khi tep cau hinh khong hop le.
        """
        self.config: dict[str, Any] = _doc_cau_hinh(config)

        bd_cfg = _lay_muc(self.config, "bieu_do")
        pt_cfg = _lay_muc(self.config, "phan_tich")
        dd_cfg = _lay_muc(self.config, "duong_dan")
        tep_cfg = _lay_muc(self.config, "tep_du_lieu")

        dpi_min = _kiem_tra_so_nguyen(bd_cfg.get("dpi_toi_thieu"), "bieu_do.dpi_toi_thieu")
        self._dpi = _kiem_tra_so_nguyen(bd_cfg.get("dpi"), "bieu_do.dpi", toi_thieu=dpi_min)

        self._cot_nguon = _doc_ds_chuoi(
            bd_cfg, "cot_nguon_so_sanh", "bieu_do.cot_nguon_so_sanh"
        )
        kt_cfg = _lay_muc(bd_cfg, "kich_thuoc_hinh")
        self._kt_so_sanh = self._doc_kich_thuoc(
            kt_cfg, "so_sanh_mua", "bieu_do.kich_thuoc_hinh.so_sanh_mua"
        )
        self._kt_xu_huong = self._doc_kich_thuoc(
            kt_cfg, "xu_huong_mua", "bieu_do.kich_thuoc_hinh.xu_huong_mua"
        )

        self._mau_nguon = self._doc_tu_dien(bd_cfg, "mau_nguon", "bieu_do.mau_nguon")
        self._nhan_nguon = self._doc_tu_dien(bd_cfg, "nhan_nguon", "bieu_do.nhan_nguon")
        self._mau_mua = self._doc_tu_dien(bd_cfg, "mau_mua", "bieu_do.mau_mua")
        self._ky_hieu_mua = self._doc_tu_dien(bd_cfg, "ky_hieu_mua", "bieu_do.ky_hieu_mua")

        bang_mua = _lay_muc(pt_cfg, "mua")
        if not bang_mua:
            raise LoiDinhDangDuLieu("Thieu muc 'phan_tich.mua' trong cau hinh.")
        try:
            self._quy_uoc_mua = {
                int(str(k).strip()): str(v).strip() for k, v in bang_mua.items()
            }
        except ValueError as exc:
            raise LoiDinhDangDuLieu(
                "Khoa thang trong 'phan_tich.mua' phai la so nguyen."
            ) from exc

        thu_tu_raw = _doc_ds_chuoi(pt_cfg, "thu_tu_mua", "phan_tich.thu_tu_mua")
        if set(thu_tu_raw) != set(self._quy_uoc_mua.values()):
            raise LoiDinhDangDuLieu(
                "Danh sach 'phan_tich.thu_tu_mua' khong khop 'phan_tich.mua'."
            )
        self._thu_tu_mua = thu_tu_raw

        self._thu_muc_mac_dinh = Path(
            _doc_chuoi(dd_cfg, "phan_tich_mua", "duong_dan.phan_tich_mua")
        )
        self._ten_tep_so_sanh = _doc_chuoi(
            tep_cfg, "bieu_do_so_sanh_mua", "tep_du_lieu.bieu_do_so_sanh_mua"
        )
        self._ten_tep_xu_huong = _doc_chuoi(
            tep_cfg, "bieu_do_xu_huong_mua", "tep_du_lieu.bieu_do_xu_huong_mua"
        )

    @classmethod
    def tu_tep_cau_hinh(
        cls,
        duong_dan: str | Path = DUONG_DAN_CAU_HINH_MAC_DINH,
    ) -> BieuDoPhanTichMua:
        """Khoi tao BieuDoPhanTichMua tu tep cau_hinh.yaml.

        Tham so:
            duong_dan: Duong dan tuong doi toi tep cau_hinh.yaml.

        Tra ve:
            Doi tuong BieuDoPhanTichMua.

        Ngoai le:
            CauHinhError: Khi tep cau hinh khong ton tai hoac sai cu phap.
            LoiDinhDangDuLieu: Khi tham so trong cau hinh khong hop le.
        """
        return cls(config=QuanLyCauHinh(duong_dan))

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai DPI dung de xuat tep PNG.

        Tham so:
            Khong co tham so.

        Tra ve:
            So nguyen DPI doc tu cau_hinh.yaml.

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._dpi

    @property
    def thu_tu_mua(self) -> list[str]:
        """Tra ve danh sach cac mua theo thu tu hien thi nhat quan.

        Tham so:
            Khong co tham so.

        Tra ve:
            Danh sach ten mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        return list(self._thu_tu_mua)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon BieuDoPhanTichMua.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi ghi DPI va thu tu mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        return f"BieuDoPhanTichMua(dpi={self._dpi}, mua={self._thu_tu_mua})"

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai BieuDoPhanTichMua theo DPI va quy uoc mua.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop, cung DPI va cung quy uoc mua.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return (
            self._dpi == doi_tuong_khac._dpi
            and self._quy_uoc_mua == doi_tuong_khac._quy_uoc_mua
            and self._thu_tu_mua == doi_tuong_khac._thu_tu_mua
        )

    @staticmethod
    def _doc_tu_dien(muc: dict[str, Any], khoa: str, nhan: str) -> dict[str, str]:
        """Doc tu dien anh xa chuoi -> chuoi tu cau hinh YAML."""
        td = muc.get(khoa)
        if not isinstance(td, dict) or not td:
            raise LoiDinhDangDuLieu(f"Thieu tu dien '{nhan}' trong cau hinh.")
        return {str(k).strip(): str(v).strip() for k, v in td.items()}

    @staticmethod
    def _doc_kich_thuoc(
        muc: dict[str, Any], khoa: str, nhan: str
    ) -> tuple[float, float]:
        """Doc cap kich thuoc [rong, cao] > 0 tu cau hinh YAML."""
        gt = muc.get(khoa)
        if not isinstance(gt, (list, tuple)) or len(gt) != 2:
            raise LoiDinhDangDuLieu(f"Gia tri '{nhan}' phai la [rong, cao].")
        rong, cao = gt[0], gt[1]
        if (
            isinstance(rong, bool)
            or isinstance(cao, bool)
            or not isinstance(rong, (int, float))
            or not isinstance(cao, (int, float))
            or float(rong) <= 0.0
            or float(cao) <= 0.0
        ):
            raise LoiDinhDangDuLieu(f"Kich thuoc '{nhan}' phai la hai so duong.")
        return (float(rong), float(cao))

    @staticmethod
    def _kiem_tra_bang(df: pd.DataFrame, cot_can: list[str], ten: str) -> None:
        """Kiem tra bang khong rong va du cac cot bat buoc."""
        if df is None or df.empty:
            raise LoiDuLieuRong(f"{ten} bi rong, khong the ve bieu do.")
        thieu = [c for c in cot_can if c not in df.columns]
        if thieu:
            raise LoiThieuCot(f"{ten} thieu cot bat buoc: {', '.join(thieu)}.")

    def _nhan_truc_mua(self, ten_mua: str) -> str:
        """Tao nhan truc hoanh kem quy uoc thang cho tung mua."""
        ds = sorted(t for t, m in self._quy_uoc_mua.items() if m == ten_mua)
        if 12 in ds and 1 in ds:
            ds = [t for t in ds if t >= 10] + [t for t in ds if t < 10]
        return f"{ten_mua}\n({','.join(f'T{t}' for t in ds)})" if ds else ten_mua

    def _luu_hinh(self, fig: Figure, duong_dan_ra: str | Path) -> Path:
        """Ket xuat Figure ra tep PNG bang FigureCanvasAgg va tra ve Path."""
        dich = Path(duong_dan_ra)
        dich.parent.mkdir(parents=True, exist_ok=True)
        FigureCanvasAgg(fig).draw()
        fig.savefig(dich, dpi=self._dpi, bbox_inches="tight", facecolor="white")
        NHAT_KY.info("Da luu bieu do tai '%s' (dpi=%d).", dich, self._dpi)
        return dich

    def ve_so_sanh_co_cau_theo_mua(
        self,
        bang_theo_mua: pd.DataFrame,
        duong_dan_ra: str | Path,
    ) -> Path:
        """Ve bieu do cot nhom so sanh ty trong thuy dien, gio, mat troi va hoa thach.

        Tham so:
            bang_theo_mua: Bang tong hop tu PhanTichTheoMua.tong_hop_co_cau_theo_mua.
            duong_dan_ra: Duong dan tep PNG dau ra.

        Tra ve:
            Doi tuong Path tro toi tep bieu do PNG da luu.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong.
            LoiThieuCot: Khi thieu cot Season hoac cot ty trong nguon chinh.
            LoiDinhDangDuLieu: Khi cac cot ty trong toan gia tri thieu.
        """
        cot_nguon = list(self._cot_nguon)
        self._kiem_tra_bang(bang_theo_mua, ["Season"] + cot_nguon, "Bang co cau mua")

        thu_tu_map = {m: i for i, m in enumerate(self._thu_tu_mua)}
        df = bang_theo_mua.copy()
        df["_tt"] = df["Season"].map(lambda s: thu_tu_map.get(str(s), 999))
        df = df.sort_values("_tt").drop(columns=["_tt"]).reset_index(drop=True)

        for col in cot_nguon:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[cot_nguon].isna().all().all():
            raise LoiDinhDangDuLieu("Cac cot ty trong nguon chinh toan gia tri thieu.")

        fig = Figure(figsize=self._kt_so_sanh)
        ax = fig.add_subplot(1, 1, 1)

        vi_tri = np.arange(len(df))
        so_nguon = len(cot_nguon)
        do_rong = 0.76 / so_nguon
        gia_tri_max = float(np.nanmax(df[cot_nguon].to_numpy(dtype=float)))

        for idx, col in enumerate(cot_nguon):
            lech = (idx - (so_nguon - 1) / 2.0) * do_rong
            cac_cot = ax.bar(
                vi_tri + lech,
                df[col].fillna(0.0).to_numpy(dtype=float),
                width=do_rong * 0.92,
                label=self._nhan_nguon.get(col, col),
                color=self._mau_nguon.get(col, "#4c72b0"),
                edgecolor="white",
                linewidth=0.6,
            )
            for thanh, val in zip(cac_cot, df[col]):
                if pd.notna(val):
                    ax.text(
                        thanh.get_x() + thanh.get_width() / 2.0,
                        thanh.get_height() + max(gia_tri_max * 0.015, 0.4),
                        f"{val:.1f}%",
                        ha="center",
                        va="bottom",
                        fontsize=8.5,
                        color="#222222",
                    )

        ax.set_title(
            "So sanh ty trong cac nguon dien chinh giua cac mua (trong so san luong)",
            fontsize=12.5,
            fontweight="bold",
            pad=14,
        )
        ax.set_xlabel("Mua (quy uoc thang trong nam)", fontsize=10.5)
        ax.set_ylabel("Ty trong san luong dien noi dia (%)", fontsize=10.5)
        ax.set_xticks(vi_tri)
        ax.set_xticklabels([self._nhan_truc_mua(str(m)) for m in df["Season"]])
        ax.set_ylim(0.0, max(gia_tri_max * 1.22, 10.0))
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(title="Sources", frameon=True, ncol=2, loc="upper left")
        return self._luu_hinh(fig, duong_dan_ra)

    def ve_xu_huong_tai_tao_theo_mua(
        self,
        bang_theo_nam_mua: pd.DataFrame,
        duong_dan_ra: str | Path,
    ) -> Path:
        """Ve bieu do duong xu huong ty trong dien tai tao theo mua qua cac nam.

        Tham so:
            bang_theo_nam_mua: Bang ket qua tu xu_huong_tai_tao_theo_mua_va_nam.
            duong_dan_ra: Duong dan tep PNG dau ra.

        Tra ve:
            Doi tuong Path tro toi tep bieu do PNG da luu.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong.
            LoiThieuCot: Khi thieu cot Year, Season hoac Renewable Share.
            LoiDinhDangDuLieu: Khi Year hoac Renewable Share toan gia tri thieu.
        """
        self._kiem_tra_bang(
            bang_theo_nam_mua,
            ["Year", "Season", "Renewable Share"],
            "Bang xu huong theo mua-nam",
        )

        df = bang_theo_nam_mua.copy()
        df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
        df["Renewable Share"] = pd.to_numeric(df["Renewable Share"], errors="coerce")
        df = df.dropna(subset=["Year", "Season", "Renewable Share"])
        if df.empty:
            raise LoiDinhDangDuLieu(
                "Khong co gia tri hop le de ve xu huong ty trong tai tao theo mua."
            )
        df["Year"] = df["Year"].astype(int)

        fig = Figure(figsize=self._kt_xu_huong)
        ax = fig.add_subplot(1, 1, 1)

        for mua in (m for m in self._thu_tu_mua if m in set(df["Season"])):
            nhom = df[df["Season"] == mua].sort_values("Year")
            ax.plot(
                nhom["Year"].to_numpy(dtype=int),
                nhom["Renewable Share"].to_numpy(dtype=float),
                marker=self._ky_hieu_mua.get(mua, "o"),
                linewidth=2.1,
                markersize=5.5,
                color=self._mau_mua.get(mua, "#333333"),
                label=mua,
            )

        nam_min, nam_max = int(df["Year"].min()), int(df["Year"].max())
        gia_tri_max = float(df["Renewable Share"].max())

        ax.set_title(
            f"Xu huong ty trong dien tai tao theo mua qua cac nam ({nam_min}-{nam_max})",
            fontsize=12.5,
            fontweight="bold",
            pad=14,
        )
        ax.set_xlabel("Nam", fontsize=10.5)
        ax.set_ylabel("Ty trong dien tai tao (%)", fontsize=10.5)
        ax.set_ylim(0.0, min(max(gia_tri_max * 1.18, 10.0), 105.0))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(title="Seasons", loc="upper left", frameon=True, ncol=2)
        return self._luu_hinh(fig, duong_dan_ra)

    def ve_tat_ca(
        self,
        bang_theo_mua: pd.DataFrame,
        bang_theo_nam_mua: pd.DataFrame,
        thu_muc_ra: str | Path | None = None,
    ) -> list[Path]:
        """Ve du 2 bieu do phan tich mua va luu vao thu_muc_ra.

        Tham so:
            bang_theo_mua: Bang tong hop co cau nguon dien theo mua.
            bang_theo_nam_mua: Bang xu huong ty trong tai tao theo mua va nam.
            thu_muc_ra: Thu muc luu PNG; neu None doc duong_dan.phan_tich_mua.

        Tra ve:
            Danh sach Path tro toi 2 tep PNG da tao.

        Ngoai le:
            LoiDuLieuRong: Khi bang dau vao rong.
            LoiThieuCot: Khi thieu cot bat buoc.
            LoiDinhDangDuLieu: Khi du lieu toan gia tri thieu.
        """
        dich = self._thu_muc_mac_dinh if thu_muc_ra is None else Path(thu_muc_ra)
        dich.mkdir(parents=True, exist_ok=True)
        ds_tep = [
            self.ve_so_sanh_co_cau_theo_mua(bang_theo_mua, dich / self._ten_tep_so_sanh),
            self.ve_xu_huong_tai_tao_theo_mua(
                bang_theo_nam_mua, dich / self._ten_tep_xu_huong
            ),
        ]
        NHAT_KY.info("Da ve xong %d bieu do phan tich mua tai '%s'.", len(ds_tep), dich)
        return ds_tep


def ve_so_sanh_co_cau_theo_mua(
    bang_theo_mua: pd.DataFrame,
    duong_dan_ra: str | Path,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> Path:
    """Ham vo mong ve bieu do so sanh co cau nguon dien giua cac mua.

    Tham so:
        bang_theo_mua: Bang tong hop co cau nguon dien theo mua.
        duong_dan_ra: Duong dan tep PNG dau ra.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong Path tro toi tep PNG da tao.

    Ngoai le:
        LoiDuLieuRong: Khi bang rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return BieuDoPhanTichMua(config=config).ve_so_sanh_co_cau_theo_mua(
        bang_theo_mua, duong_dan_ra
    )


def ve_xu_huong_tai_tao_theo_mua(
    bang_theo_nam_mua: pd.DataFrame,
    duong_dan_ra: str | Path,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> Path:
    """Ham vo mong ve bieu do xu huong ty trong dien tai tao theo mua qua cac nam.

    Tham so:
        bang_theo_nam_mua: Bang xu huong theo mua va nam.
        duong_dan_ra: Duong dan tep PNG dau ra.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Doi tuong Path tro toi tep PNG da tao.

    Ngoai le:
        LoiDuLieuRong: Khi bang rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return BieuDoPhanTichMua(config=config).ve_xu_huong_tai_tao_theo_mua(
        bang_theo_nam_mua, duong_dan_ra
    )


def ve_bieu_do_mua(
    bang_theo_mua: pd.DataFrame,
    bang_theo_nam_mua: pd.DataFrame,
    thu_muc_ra: str | Path | None = None,
    config: QuanLyCauHinh | dict[str, Any] | str | Path | None = None,
) -> list[Path]:
    """Ham vo mong ve day du cac bieu do phan tich co cau nguon dien theo mua.

    Tham so:
        bang_theo_mua: Bang tong hop co cau nguon dien theo mua.
        bang_theo_nam_mua: Bang xu huong theo mua va nam.
        thu_muc_ra: Thu muc luu tep PNG; neu None doc tu cau_hinh.yaml.
        config: QuanLyCauHinh, dict, duong dan cau_hinh.yaml hoac None.

    Tra ve:
        Danh sach Path tro toi cac tep PNG da luu.

    Ngoai le:
        LoiDuLieuRong: Khi bang dau vao rong.
        LoiThieuCot: Khi thieu cot bat buoc.
        LoiDinhDangDuLieu: Khi du lieu hoac cau hinh khong hop le.
    """
    return BieuDoPhanTichMua(config=config).ve_tat_ca(
        bang_theo_mua, bang_theo_nam_mua, thu_muc_ra=thu_muc_ra
    )