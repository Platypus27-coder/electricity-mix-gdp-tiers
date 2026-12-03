from abc import ABC, abstractmethod
from pathlib import Path
import pandas as pd


class DuLieuError(Exception):
    """Loi co so cho cac van de du lieu cua du an."""


class ThieuCotError(DuLieuError):
    """Loi khi bang thieu cot bat buoc."""


class DuLieuRongError(DuLieuError):
    """Loi khi bang khong co ban ghi hop le."""


class BoNapDuLieu(ABC):
    """Giao dien truu tuong cho cac bo nap du lieu."""

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc du lieu va tra ve bang pandas."""
        raise NotImplementedError


class BangDuLieu:
    """Dong goi bang du lieu va cung cap cac thong tin co ban."""

    def __init__(self, du_lieu: pd.DataFrame) -> None:
        self.du_lieu = du_lieu.copy()

    def __len__(self) -> int:
        return len(self.du_lieu)

    def __repr__(self) -> str:
        return f"BangDuLieu(so_dong={len(self)}, so_cot={len(self.du_lieu.columns)})"

    @property
    def so_cot(self) -> int:
        """So cot cua bang."""
        return len(self.du_lieu.columns)

    @staticmethod
    def doc_csv(duong_dan: str | Path) -> pd.DataFrame:
        """Doc tep CSV ma hoa UTF-8."""
        return pd.read_csv(duong_dan)
