# Tu dien du lieu

## Nguon 1: san_luong_dien_thang.csv

| Cot | Kieu du lieu | Don vi / mien gia tri | Y nghia |
|---|---|---|---|
| country | chuoi | ten quoc gia | Ten quoc gia |
| iso3 | chuoi | ma ISO 3166-1 alpha-3 | Khoa quoc gia |
| date | ngay | YYYY-MM-DD | Thoi diem quan sat thang |
| source | chuoi | hydro, wind, solar, coal, gas, oil, fossil | Nguon phat dien |
| generation_twh | so thuc | TWh/thang | San luong dien trong thang |

## Nguon 2: gdp_ppp_nam.csv

| Cot | Kieu du lieu | Don vi / mien gia tri | Y nghia |
|---|---|---|---|
| country | chuoi | ten quoc gia | Ten quoc gia |
| iso3 | chuoi | ma ISO 3166-1 alpha-3 | Khoa quoc gia |
| year | so nguyen | 2000-2025 | Nam |
| gdp_per_capita_ppp_2021 | so thuc | don vi tien PPP gia co dinh 2021/người | GDP binh quan dau nguoi |

## Cot phat sinh

| Cot | Kieu | Y nghia |
|---|---|---|
| year | so nguyen | Nam trich tu date |
| month | so nguyen | Thang trich tu date |
| nhom_gdp | chuoi | Nhom tu phan vi GDP trung vi quoc gia trong ky |
| mua | chuoi | Mua theo ban cau; mac dinh Bac neu khong co cot hemisphere |

Luu y: can kiem tra don vi, dinh nghia san luong dien (gross/net), ma nguon, pham vi quoc gia va tinh day du thang cua nguon thuc te truoc khi phan tich.
