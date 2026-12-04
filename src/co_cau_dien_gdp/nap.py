"""Cac lop va ham nap du lieu cho du an (phan CSV Ember)."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from pandas.errors import EmptyDataError, ParserError

from .lop_co_so import (
    BoNapDuLieu,
    LoiDinhDangDuLieu,
    LoiDuLieuRong,
    LoiTepKhongTonTai,
    LoiThieuCot,
)

NHAT_KY = logging.getLogger(__name__)

# Cac cot co ban luon co trong tep CSV Ember (ca Monthly va Yearly)
COT_BAT_BUOC_EMBER_CHUNG: tuple[str, ...] = (
    "Area",
    "ISO 3 code",
    "Area type",
    "Electricity source",
    "Is aggregated source",
    "Generation (TWh)",
    "Share of generation (%)",
)

# Tep Ember phai co it nhat mot trong hai cot thoi gian nay
COT_THOI_GIAN_EMBER: tuple[str, ...] = ("Date", "Year")

# Anh xa tu khoa tep trong cau_hinh.yaml sang khoa danh sach cot bat buoc
ANH_XA_KHOA_COT_EMBER: dict[str, str] = {
    "san_luong_dien_theo_thang": "ember_thang_goc",
    "san_luong_dien_theo_nam": "ember_nam_goc",
}


class BoNapEmberCsv(BoNapDuLieu):
    """Bo nap du lieu CSV tu nguon Ember (ho tro ca Monthly va Yearly).

    Tham so:
        duong_dan: Duong dan toi tep CSV Ember.
        encoding: Bang ma ky tu dung de doc tep, mac dinh la "utf-8".
        cot_bat_buoc: Danh sach ten cot bat buoc phai co trong tep.

    Tra ve:
        Doi tuong BoNapEmberCsv.

    Ngoai le:
        Khong phat ngoai le khi khoi tao.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        encoding: str = "utf-8",
        cot_bat_buoc: list[str] | None = None,
    ) -> None:
        """Khoi tao bo nap CSV Ember voi cac tham so kiem tra.

        Tham so:
            duong_dan: Duong dan toi tep CSV Ember.
            encoding: Bang ma ky tu cua tep, mac dinh "utf-8".
            cot_bat_buoc: Danh sach cot bat buoc; neu None se dung bo cot chuan.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat ngoai le khi khoi tao.
        """
        super().__init__(duong_dan=duong_dan)
        self._encoding = encoding
        if cot_bat_buoc is None:
            self._cot_bat_buoc = list(COT_BAT_BUOC_EMBER_CHUNG)
            self._kiem_tra_cot_thoi_gian = True
        else:
            self._cot_bat_buoc = list(cot_bat_buoc)
            self._kiem_tra_cot_thoi_gian = False

    @property
    def encoding(self) -> str:
        """Tra ve bang ma ky tu dang duoc dung de doc tep CSV.

        Tham so:
            Khong co tham so.

        Tra ve:
            Ten bang ma ky tu, vi du "utf-8".

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._encoding

    @property
    def cot_bat_buoc(self) -> list[str]:
        """Tra ve ban sao danh sach cac cot bat buoc phai co trong tep.

        Tham so:
            Khong co tham so.

        Tra ve:
            Danh sach ten cac cot bat buoc.

        Ngoai le:
            Khong phat ngoai le.
        """
        return list(self._cot_bat_buoc)

    @classmethod
    def tu_cau_hinh(
        cls,
        cau_hinh: dict[str, object],
        khoa_duong_dan: str = "san_luong_dien_theo_thang",
    ) -> BoNapEmberCsv:
        """Tao BoNapEmberCsv tu tu dien cau hinh doc tu cau_hinh.yaml.

        Ho tro cau truc chuan cua cau_hinh.yaml (`duong_dan.raw` +
        `tep_du_lieu[khoa_duong_dan]` + `cot`) va ca cau truc gian luoc
        (`du_lieu[khoa_duong_dan]`).

        Tham so:
            cau_hinh: Tu dien cau hinh cua du an.
            khoa_duong_dan: Ten khoa tep trong `tep_du_lieu` (mac dinh
                "san_luong_dien_theo_thang") hoac trong `du_lieu`.

        Tra ve:
            Doi tuong BoNapEmberCsv da gan duong dan, encoding va cot bat buoc.

        Ngoai le:
            LoiDinhDangDuLieu: Khi khong tim thay khoa duong dan trong cau hinh.
        """
        muc_duong_dan = cau_hinh.get("duong_dan")
        muc_tep = cau_hinh.get("tep_du_lieu")
        muc_du_lieu = cau_hinh.get("du_lieu")

        duong_dan: Path | None = None
        if isinstance(muc_tep, dict) and khoa_duong_dan in muc_tep:
            thu_muc_raw = "data/raw"
            if isinstance(muc_duong_dan, dict) and "raw" in muc_duong_dan:
                thu_muc_raw = str(muc_duong_dan["raw"])
            duong_dan = Path(thu_muc_raw) / str(muc_tep[khoa_duong_dan])
        elif isinstance(muc_du_lieu, dict) and khoa_duong_dan in muc_du_lieu:
            duong_dan = Path(str(muc_du_lieu[khoa_duong_dan]))

        if duong_dan is None:
            raise LoiDinhDangDuLieu(
                f"Khong tim thay khoa '{khoa_duong_dan}' trong cau hinh."
            )

        encoding = "utf-8"
        muc_tham_so = cau_hinh.get("tham_so")
        if isinstance(muc_tham_so, dict) and "encoding" in muc_tham_so:
            encoding = str(muc_tham_so["encoding"])

        cot_bat_buoc: list[str] | None = None
        muc_cot = cau_hinh.get("cot")
        khoa_cot = ANH_XA_KHOA_COT_EMBER.get(khoa_duong_dan)
        if isinstance(muc_cot, dict) and khoa_cot and khoa_cot in muc_cot:
            danh_sach = muc_cot[khoa_cot]
            if isinstance(danh_sach, list):
                cot_bat_buoc = [str(cot) for cot in danh_sach]
        elif isinstance(muc_tham_so, dict) and "cot_bat_buoc_ember" in muc_tham_so:
            danh_sach = muc_tham_so["cot_bat_buoc_ember"]
            if isinstance(danh_sach, list):
                cot_bat_buoc = [str(cot) for cot in danh_sach]

        return cls(duong_dan=duong_dan, encoding=encoding, cot_bat_buoc=cot_bat_buoc)

    @staticmethod
    def kiem_tra_cot(
        df: pd.DataFrame,
        cot_bat_buoc: list[str],
        ten_tep: str = "",
    ) -> None:
        """Kiem tra bang du lieu co du cac cot bat buoc hay khong.

        Tham so:
            df: Bang du lieu can kiem tra.
            cot_bat_buoc: Danh sach ten cot phai co mat trong df.
            ten_tep: Ten tep de ghi ro trong thong bao loi.

        Tra ve:
            Khong tra ve gia tri neu hop le.

        Ngoai le:
            LoiThieuCot: Khi co it nhat mot cot bat buoc khong co trong df.
        """
        cot_bi_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_bi_thieu:
            nhan_tep = f"Tep '{ten_tep}'" if ten_tep else "Bang du lieu"
            danh_sach = ", ".join(cot_bi_thieu)
            raise LoiThieuCot(f"{nhan_tep} thieu cac cot bat buoc: {danh_sach}.")

    def _kiem_tra_tep_dau_vao(self) -> None:
        """Kiem tra tep ton tai, dung duoi .csv va khong rong 0 byte."""
        if not self._duong_dan.exists():
            raise LoiTepKhongTonTai(
                f"Khong tim thay tep du lieu CSV: '{self._duong_dan}'."
            )

        if not self._duong_dan.is_file():
            raise LoiTepKhongTonTai(
                f"Duong dan '{self._duong_dan}' khong phai la tep tin hop le."
            )

        if self._duong_dan.suffix.lower() != ".csv":
            raise LoiDinhDangDuLieu(
                f"Tep '{self._duong_dan}' khong co dinh dang .csv."
            )

        if self._duong_dan.stat().st_size == 0:
            raise LoiDuLieuRong(
                f"Tep CSV '{self._duong_dan}' bi rong (0 byte)."
            )

    def _xac_dinh_encoding_thuc_te(self) -> str:
        """Kiem tra byte dau tep de xu ly UTF-8 BOM va xac minh encoding."""
        with open(self._duong_dan, "rb") as tep_nhi_phan:
            dau_tep = tep_nhi_phan.read(4)

        encoding_doc = self._encoding
        if self._encoding.lower() in {"utf-8", "utf8"} and dau_tep.startswith(
            b"\xef\xbb\xbf"
        ):
            encoding_doc = "utf-8-sig"

        try:
            with open(self._duong_dan, "r", encoding=encoding_doc) as tep_van_ban:
                tep_van_ban.read(65536)
        except (UnicodeDecodeError, LookupError) as loi:
            raise LoiDinhDangDuLieu(
                f"Tep '{self._duong_dan}' sai bang ma ky tu '{self._encoding}'."
            ) from loi

        return encoding_doc

    def _doc_bang_csv(self, encoding_doc: str) -> pd.DataFrame:
        """Doc tep CSV thanh DataFrame va bat cac loi dinh dang cua pandas."""
        try:
            df = pd.read_csv(self._duong_dan, encoding=encoding_doc)
        except EmptyDataError as loi:
            raise LoiDuLieuRong(
                f"Tep CSV '{self._duong_dan}' khong co du lieu de doc."
            ) from loi
        except (ParserError, UnicodeDecodeError, OSError) as loi:
            raise LoiDinhDangDuLieu(
                f"Tep '{self._duong_dan}' sai dinh dang CSV: {loi}"
            ) from loi

        if df.empty:
            raise LoiDuLieuRong(
                f"Tep CSV '{self._duong_dan}' chi co tieu de, khong co dong du lieu."
            )

        return df

    def _kiem_tra_cau_truc_va_dinh_dang(self, df: pd.DataFrame) -> None:
        """Kiem tra ten cot bat buoc, cot thoi gian va dinh dang thoi gian."""
        ten_tep = str(self._duong_dan)
        self.kiem_tra_cot(df=df, cot_bat_buoc=self._cot_bat_buoc, ten_tep=ten_tep)

        if self._kiem_tra_cot_thoi_gian:
            co_cot_thoi_gian = any(cot in df.columns for cot in COT_THOI_GIAN_EMBER)
            if not co_cot_thoi_gian:
                raise LoiThieuCot(
                    f"Tep '{ten_tep}' thieu cot thoi gian ('Date' hoac 'Year')."
                )

        if "Date" in df.columns:
            ngay_hop_le = pd.to_datetime(df["Date"], format="mixed", errors="coerce")
            if ngay_hop_le.isna().all():
                raise LoiDinhDangDuLieu(
                    f"Tep '{ten_tep}', cot 'Date' khong chua gia tri ngay hop le."
                )

        if "Year" in df.columns:
            nam_hop_le = pd.to_numeric(df["Year"], errors="coerce")
            if nam_hop_le.isna().all():
                raise LoiDinhDangDuLieu(
                    f"Tep '{ten_tep}', cot 'Year' khong chua gia tri nam hop le."
                )

    def nap(self) -> pd.DataFrame:
        """Doc tep CSV Ember, kiem tra dinh dang/cot va tra ve DataFrame.

        Tham so:
            Khong co tham so.

        Tra ve:
            Bang du lieu tho doc tu tep CSV Ember (khong sua tep goc).

        Ngoai le:
            LoiTepKhongTonTai: Khi tep khong ton tai hoac khong phai tep.
            LoiDuLieuRong: Khi tep rong hoac khong co dong du lieu.
            LoiDinhDangDuLieu: Khi tep sai duoi, sai encoding hoac sai dinh dang.
            LoiThieuCot: Khi bang du lieu thieu cot bat buoc.
        """
        NHAT_KY.info("Bat dau nap du lieu tu %r", self)
        self._kiem_tra_tep_dau_vao()
        encoding_doc = self._xac_dinh_encoding_thuc_te()
        df = self._doc_bang_csv(encoding_doc=encoding_doc)
        self._kiem_tra_cau_truc_va_dinh_dang(df=df)
        NHAT_KY.info(
            "Da nap xong tep '%s': %d dong, %d cot (encoding=%s).",
            self._duong_dan,
            len(df),
            len(df.columns),
            encoding_doc,
        )
        return df


# Ten goi tuong thich nguoc
NapCSV = BoNapEmberCsv


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Ham cong khai nap du lieu tu tep nguon (lop vo mong goi BoNapEmberCsv).

    Tham so:
        duong_dan: Duong dan toi tep du lieu CSV Ember.

    Tra ve:
        Bang du lieu tho dang pandas DataFrame.

    Ngoai le:
        LoiTepKhongTonTai: Khi tep khong ton tai.
        LoiDuLieuRong: Khi tep rong.
        LoiDinhDangDuLieu: Khi tep sai dinh dang hoac encoding.
        LoiThieuCot: Khi tep thieu cot bat buoc.
    """
    bo_nap = BoNapEmberCsv(duong_dan=duong_dan)
    return bo_nap.nap()
