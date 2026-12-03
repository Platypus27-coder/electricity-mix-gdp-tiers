from pathlib import Path
import pandas as pd
from .lop_co_so import BoNapDuLieu, DuLieuError


class NapCSV(BoNapDuLieu):
    """Nap mot tep CSV tu duong dan duoc cung cap."""

    def __init__(self, duong_dan: str | Path) -> None:
        self.duong_dan = Path(duong_dan)

    def nap(self) -> pd.DataFrame:
        """Doc tep CSV va bao loi ro rang neu tep khong ton tai."""
        if not self.duong_dan.is_file():
            raise DuLieuError(f"Khong tim thay tep du lieu: {self.duong_dan}")
        try:
            return pd.read_csv(self.duong_dan)
        except (UnicodeDecodeError, pd.errors.ParserError) as exc:
            raise DuLieuError(f"Khong doc duoc tep {self.duong_dan}: {exc}") from exc


class NapThuMucDuLieu(BoNapDuLieu):
    """Nap hai nguon va ghep san luong dien voi GDP theo ISO3 va nam."""

    def __init__(self, thu_muc: str | Path, cau_hinh: dict) -> None:
        self.thu_muc = Path(thu_muc)
        self.cau_hinh = cau_hinh

    def nap(self) -> pd.DataFrame:
        """Doc san luong dien thang, GDP PPP nam va ghep theo ma quoc gia-nam."""
        tep = self.cau_hinh["tep_du_lieu"]
        dien = NapCSV(self.thu_muc / tep["san_luong_dien"]).nap()
        gdp = NapCSV(self.thu_muc / tep["gdp_ppp"]).nap()

        cot_dien = self.cau_hinh["cot"]["san_luong_bat_buoc"]
        cot_gdp = self.cau_hinh["cot"]["gdp_bat_buoc"]
        for cot in cot_dien:
            if cot not in dien.columns:
                raise DuLieuError(f"Thieu cot '{cot}' trong tep san luong dien")
        for cot in cot_gdp:
            if cot not in gdp.columns:
                raise DuLieuError(f"Thieu cot '{cot}' trong tep GDP PPP")

        dien = dien.copy()
        gdp = gdp.copy()
        dien["date"] = pd.to_datetime(dien["date"], errors="coerce")
        dien["year"] = dien["date"].dt.year
        gdp["year"] = pd.to_numeric(gdp["year"], errors="coerce")
        gdp = gdp.rename(columns={"country": "country_gdp"})
        cot_gdp_ghep = ["iso3", "year", "gdp_per_capita_ppp_2021"]
        cot_gdp_ghep.extend(
            cot for cot in self.cau_hinh["cot"].get("gdp_tuy_chon", [])
            if cot in gdp.columns
        )
        ghep = dien.merge(
            gdp[cot_gdp_ghep],
            on=["iso3", "year"],
            how="left",
            validate="many_to_one",
        )
        return ghep


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap va hop nhat cac tep du lieu trong thu muc raw.

    Tham so:
        duong_dan: duong dan thu muc chua cac tep CSV theo cau hinh mac dinh.

    Tra ve:
        Bang san luong dien da ghep GDP PPP theo ma quoc gia va nam.

    Ngoai le:
        DuLieuError: khi tep khong ton tai hoac khong dung cau truc.
    """
    from .cau_hinh import QuanLyCauHinh
    cau_hinh = QuanLyCauHinh("cau_hinh.yaml").du_lieu
    return NapThuMucDuLieu(duong_dan, cau_hinh).nap()
