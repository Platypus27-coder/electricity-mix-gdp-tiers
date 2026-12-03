from pathlib import Path
from typing import Any
import yaml


class CauHinhError(Exception):
    """Loi khi tep cau hinh thieu hoac sai gia tri."""


class QuanLyCauHinh:
    """Doc va cung cap cau hinh cua du an."""

    def __init__(self, duong_dan: str | Path) -> None:
        self._duong_dan = Path(duong_dan)
        if not self._duong_dan.is_file():
            raise CauHinhError(f"Khong tim thay tep cau hinh: {self._duong_dan}")
        with self._duong_dan.open("r", encoding="utf-8") as tep:
            self._du_lieu = yaml.safe_load(tep) or {}
        self._kiem_tra()

    def _kiem_tra(self) -> None:
        for muc in ("duong_dan", "tep_du_lieu", "phan_tich", "cot"):
            if muc not in self._du_lieu:
                raise CauHinhError(f"Thieu muc '{muc}' trong cau hinh")
        if self.nam_bat_dau > self.nam_ket_thuc:
            raise CauHinhError("Nam bat dau phai nho hon hoac bang nam ket thuc")

    @property
    def du_lieu(self) -> dict[str, Any]:
        """Tra ve noi dung cau hinh."""
        return self._du_lieu

    @property
    def nam_bat_dau(self) -> int:
        """Nam dau cua khoang phan tich."""
        return int(self._du_lieu["phan_tich"]["nam_bat_dau"])

    @property
    def nam_ket_thuc(self) -> int:
        """Nam cuoi cua khoang phan tich."""
        return int(self._du_lieu["phan_tich"]["nam_ket_thuc"])

    def duong_dan(self, khoa: str) -> Path:
        """Tra ve duong dan tuong doi theo khoa cau hinh."""
        try:
            return Path(self._du_lieu["duong_dan"][khoa])
        except KeyError as exc:
            raise CauHinhError(f"Khong co duong dan '{khoa}'") from exc
