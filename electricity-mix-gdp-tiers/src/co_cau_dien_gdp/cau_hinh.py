"""cau hinh"""
from pathlib import Path
import yaml


def doc_cau_hinh(duong_dan):
    """
    Doc noi dung file cau_hinh.yaml.

    Args:
        duong_dan: Duong dan den file YAML.

    Returns:
        Dictionary chua thong tin cau hinh.
    """
    duong_dan = Path(duong_dan)

    if not duong_dan.exists():
        raise FileNotFoundError(
            f"Khong tim thay file cau hinh: {duong_dan}"
        )

    with open(duong_dan, "r", encoding="utf-8") as file:
        cau_hinh = yaml.safe_load(file)

    if not isinstance(cau_hinh, dict):
        raise ValueError("File cau hinh khong hop le.")

    return cau_hinh


def kiem_tra_cau_hinh(cau_hinh):
    """
    Kiem tra cac thong so can thiet trong cau hinh.
    """
    cac_muc_bat_buoc = [
        "du_lieu",
        "ket_qua",
        "tham_so",
        "du_an"
    ]

    for muc in cac_muc_bat_buoc:
        if muc not in cau_hinh:
            raise ValueError(
                f"Thieu muc cau hinh: {muc}"
            )

    if not 0 < cau_hinh["tham_so"]["test_size"] < 1:
        raise ValueError("test_size phai nam trong khoang (0, 1).")

    return True
