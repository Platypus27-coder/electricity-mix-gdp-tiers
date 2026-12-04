"""Lop truu tuong, lop boc bang du lieu va cac ngoai le dung chung."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuLieu(Exception):
    """Ngoai le goc cho moi loi lien quan den du lieu trong du an.

    Tham so:
        thong_bao: Mo ta chi tiet loi da xay ra.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


class LoiTepKhongTonTai(LoiDuLieu):
    """Ngoai le khi duong dan tep du lieu khong ton tai hoac khong phai tep.

    Tham so:
        thong_bao: Mo ta ten tep bi thieu.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


class LoiDinhDangDuLieu(LoiDuLieu):
    """Ngoai le khi tep du lieu sai duoi, sai encoding hoac sai dinh dang.

    Tham so:
        thong_bao: Mo ta chi tiet loi dinh dang.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


class LoiThieuCot(LoiDuLieu):
    """Ngoai le khi bang du lieu thieu mot hoac nhieu cot bat buoc.

    Tham so:
        thong_bao: Mo ta tep va danh sach cot bi thieu.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


class LoiDuLieuRong(LoiDuLieu):
    """Ngoai le khi tep hoac bang du lieu khong co ban ghi nao.

    Tham so:
        thong_bao: Mo ta nguon du lieu bi rong.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


class LoiKetNoiApi(LoiDuLieu):
    """Ngoai le khi goi REST API that bai hoac nhan phan hoi loi.

    Tham so:
        thong_bao: Mo ta loi ket noi hoac ma trang thai HTTP.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat ngoai le phu.
    """


# Ten goi tuong thich nguoc cho cac mo-dun khac trong goi
DuLieuError = LoiDuLieu
ThieuCotError = LoiThieuCot
DuLieuRongError = LoiDuLieuRong


class BoNapDuLieu(ABC):
    """Lop truu tuong dinh nghia giao dien chung cho cac bo nap du lieu.

    Tham so:
        duong_dan: Duong dan toi tep hoac bo dem du lieu nguon.

    Tra ve:
        Doi tuong bo nap du lieu.

    Ngoai le:
        Khong phat ngoai le khi khoi tao.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Khoi tao bo nap voi duong dan du lieu.

        Tham so:
            duong_dan: Duong dan toi tep du lieu nguon.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat ngoai le khi khoi tao.
        """
        self._duong_dan = Path(duong_dan)

    @property
    def duong_dan(self) -> Path:
        """Tra ve duong dan tep du lieu dang duoc cau hinh.

        Tham so:
            Khong co tham so.

        Tra ve:
            Doi tuong Path tro toi tep du lieu.

        Ngoai le:
            Khong phat ngoai le.
        """
        return self._duong_dan

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc du lieu tu nguon va tra ve bang pandas DataFrame.

        Tham so:
            Khong co tham so.

        Tra ve:
            Bang du lieu tho dang pandas DataFrame.

        Ngoai le:
            LoiDuLieu: Khi qua trinh nap hoac kiem tra du lieu that bai.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua bo nap de ghi nhat ky.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi mo ta ten lop va duong dan tep.

        Ngoai le:
            Khong phat ngoai le.
        """
        return f"{self.__class__.__name__}(duong_dan='{self._duong_dan}')"

    def __eq__(self, doi_tuong_khac: object) -> bool:
        """So sanh hai bo nap theo loai lop va duong dan tep.

        Tham so:
            doi_tuong_khac: Doi tuong can so sanh.

        Tra ve:
            True neu cung lop va cung duong dan, nguoc lai False.

        Ngoai le:
            Khong phat ngoai le.
        """
        if type(self) is not type(doi_tuong_khac):
            return False
        return self._duong_dan == doi_tuong_khac.duong_dan


class BangDuLieu:
    """Dong goi bang du lieu pandas va cung cap cac thong tin co ban.

    Tham so:
        du_lieu: Bang pandas DataFrame can dong goi.

    Tra ve:
        Doi tuong BangDuLieu.

    Ngoai le:
        Khong phat ngoai le khi khoi tao.
    """

    def __init__(self, du_lieu: pd.DataFrame) -> None:
        """Khoi tao BangDuLieu bang ban sao cua DataFrame truyen vao.

        Tham so:
            du_lieu: Bang pandas DataFrame dau vao.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat ngoai le.
        """
        self.du_lieu = du_lieu.copy()

    def __len__(self) -> int:
        """Tra ve so dong cua bang du lieu.

        Tham so:
            Khong co tham so.

        Tra ve:
            So nguyen la so dong trong bang.

        Ngoai le:
            Khong phat ngoai le.
        """
        return len(self.du_lieu)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta kich thuoc bang du lieu.

        Tham so:
            Khong co tham so.

        Tra ve:
            Chuoi mo ta so dong va so cot.

        Ngoai le:
            Khong phat ngoai le.
        """
        return f"BangDuLieu(so_dong={len(self)}, so_cot={self.so_cot})"

    @property
    def so_cot(self) -> int:
        """Tra ve so cot cua bang du lieu.

        Tham so:
            Khong co tham so.

        Tra ve:
            So nguyen la so cot trong bang.

        Ngoai le:
            Khong phat ngoai le.
        """
        return len(self.du_lieu.columns)
