import pandas as pd
from src.co_cau_dien_gdp.bieu_do import BoBieuDo


def test_ve_bieu_do_tao_png(tmp_path):
    annual = pd.DataFrame({
        "year": [2000, 2000, 2001, 2001],
        "source": ["hydro", "coal", "hydro", "coal"],
        "generation_twh": [5, 5, 6, 4],
        "ty_trong_pct": [50, 50, 60, 40],
    })
    seasonal = pd.DataFrame({
        "mua": ["Dong", "Dong", "Ha", "Ha"],
        "source": ["hydro", "coal", "hydro", "coal"],
        "generation_twh": [5, 5, 6, 4],
        "ty_trong_pct": [50, 50, 60, 40],
    })
    median = pd.DataFrame({
        "nhom_gdp": ["Q1", "Q2"],
        "trung_vi_tai_tao_pct": [20, 40],
    })
    paths = BoBieuDo({
        "co_cau_theo_nam": annual,
        "co_cau_theo_mua": seasonal,
        "trung_vi_theo_nhom_gdp": median,
    }).ve(tmp_path)
    assert len(paths) == 3
    assert all(p.exists() for p in paths)
