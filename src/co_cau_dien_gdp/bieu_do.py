from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


class BoBieuDo:
    """Tao cac bieu do co cau dien va ty trong tai tao."""

    def __init__(
        self, ket_qua: dict[str, object], dpi: int = 150
    ) -> None:
        self.ket_qua = ket_qua
        self.dpi = dpi

    def ve(self, thu_muc_ra: str | Path) -> list[Path]:
        """Luu bieu do PNG vao thu muc dau ra."""
        out = Path(thu_muc_ra)
        out.mkdir(parents=True, exist_ok=True)
        files = []

        annual = self.ket_qua["co_cau_theo_nam"]
        fig, ax = plt.subplots(figsize=(11, 6))
        for source, part in annual.groupby("source"):
            ax.plot(part["year"], part["ty_trong_pct"], marker="o", label=source)
        ax.set(title="Co cau san luong dien theo nam",
               xlabel="Nam", ylabel="Ty trong san luong dien (%)")
        ax.legend(title="Nguon dien")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        p = out / "h1_co_cau_dien_theo_nam.png"
        fig.savefig(p, dpi=self.dpi)
        plt.close(fig)
        files.append(p)

        seasonal = self.ket_qua["co_cau_theo_mua"]
        fig, ax = plt.subplots(figsize=(9, 6))
        pivot = seasonal.pivot(index="mua", columns="source", values="ty_trong_pct")
        pivot.plot(kind="bar", ax=ax)
        ax.set(title="Co cau san luong dien theo mua",
               xlabel="Mua", ylabel="Ty trong san luong dien (%)")
        ax.legend(title="Nguon dien")
        ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()
        p = out / "h2_co_cau_dien_theo_mua.png"
        fig.savefig(p, dpi=self.dpi)
        plt.close(fig)
        files.append(p)

        median = self.ket_qua["trung_vi_theo_nhom_gdp"]
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.bar(median["nhom_gdp"], median["trung_vi_tai_tao_pct"])
        ax.set(title="Trung vi ty trong dien tai tao theo nhom GDP",
               xlabel="Nhom GDP PPP", ylabel="Trung vi ty trong dien tai tao (%)")
        ax.tick_params(axis="x", rotation=20)
        ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()
        p = out / "h3_trung_vi_tai_tao_theo_gdp.png"
        fig.savefig(p, dpi=self.dpi)
        plt.close(fig)
        files.append(p)
        return files


def ve_bieu_do(
    df: pd.DataFrame, thu_muc_ra: str | Path, dpi: int = 150
) -> list[Path]:
    """Ve bieu do tu bang ket qua phan tich.

    Tham so:
        df: bang ket qua co cac cot tong hop.
        thu_muc_ra: thu muc luu cac tep PNG.

    Tra ve:
        Danh sach duong dan cac tep bieu do da tao.
    """
    # Ham cong khai nhan DataFrame theo chu ky giao dien bat buoc.
    # Du lieu tong hop can co cot year/source/generation_twh.
    annual = df.groupby(["year", "source"], as_index=False)["generation_twh"].sum()
    total = annual.groupby("year")["generation_twh"].transform("sum")
    annual["ty_trong_pct"] = annual["generation_twh"] / total * 100
    ket_qua = {
        "co_cau_theo_nam": annual,
        "co_cau_theo_mua": df.groupby(["mua", "source"], as_index=False)[
            "generation_twh"
        ].sum().assign(ty_trong_pct=lambda x: x["generation_twh"] /
            x.groupby("mua")["generation_twh"].transform("sum") * 100),
        "trung_vi_theo_nhom_gdp": df.groupby("nhom_gdp", as_index=False)[
            "ty_trong_tai_tao_pct"
        ].median().rename(columns={"ty_trong_tai_tao_pct": "trung_vi_tai_tao_pct"}),
    }
    return BoBieuDo(ket_qua, dpi=dpi).ve(thu_muc_ra)
