# Từ điển dữ liệu – Dự án cơ cấu sản lượng điện và GDP

## 1. Mục đích

Từ điển dữ liệu mô tả tên, kiểu dữ liệu, ý nghĩa và đơn vị đo của các thuộc tính trong ba bộ dữ liệu được sử dụng trong dự án:

1. Ember Monthly.
2. Ember Yearly.
3. World Bank GDP per capita, PPP.

Tài liệu giúp thống nhất cách hiểu dữ liệu, hỗ trợ khảo sát chất lượng, tiền xử lý và kết hợp các bộ dữ liệu.

---

## 2. Ember Monthly

**Mô tả:** Bộ dữ liệu ghi nhận sản lượng điện, tỷ trọng sản lượng điện và lượng phát thải theo nguồn điện, quốc gia/khu vực và tháng.

- Kích thước: **93.995 dòng × 23 cột**.
- Thời gian: **2010-01 đến 2026-11**.
- Không phát hiện dòng trùng lặp hoàn toàn.
- Khóa khảo sát `(ISO 3 code, Date, Electricity source)`: không phát hiện trùng.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị |
|---|---|---|---|
| `Area` | String | Tên quốc gia hoặc khu vực được ghi nhận | — |
| `ISO 3 code` | String | Mã quốc gia gồm 3 ký tự theo ISO 3166-1 alpha-3 | — |
| `Date` | String | Thời điểm ghi nhận dữ liệu theo tháng | YYYY-MM-DD |
| `Area type` | String | Loại khu vực: quốc gia/nền kinh tế hoặc khu vực tổng hợp | — |
| `Electricity source` | String | Nguồn điện hoặc nhóm nguồn điện được thống kê | — |
| `Is aggregated source` | Boolean | Cho biết nguồn điện có phải nhóm nguồn tổng hợp hay không | True/False |
| `Generation (TWh)` | Float | Sản lượng điện được tạo ra từ nguồn điện tương ứng | TWh |
| `Generation YoY change (TWh)` | Float | Mức thay đổi sản lượng điện so với cùng kỳ năm trước | TWh |
| `Generation YoY change (%)` | Float | Tỷ lệ thay đổi sản lượng điện so với cùng kỳ năm trước | % |
| `Share of generation (%)` | Float | Tỷ trọng sản lượng của nguồn điện trong tổng sản lượng điện | % |
| `Share of generation YoY change (% points)` | Float | Mức thay đổi tỷ trọng sản lượng điện so với cùng kỳ năm trước | Điểm phần trăm |
| `Emissions (MtCO2e)` | Float | Lượng phát thải khí nhà kính từ sản xuất điện | MtCO2e |
| `Emissions YoY change (MtCO2e)` | Float | Mức thay đổi lượng phát thải so với cùng kỳ năm trước | MtCO2e |
| `Emissions YoY change (%)` | Float | Tỷ lệ thay đổi lượng phát thải so với cùng kỳ năm trước | % |
| `Share of emissions (%)` | Float | Tỷ trọng phát thải của nguồn điện trong tổng phát thải | % |
| `Emissions intensity (gCO2e/kWh)` | Float | Cường độ phát thải trên mỗi kWh điện | gCO2e/kWh |
| `Continent` | String | Châu lục mà quốc gia thuộc về | — |
| `Ember region` | String | Khu vực địa lý theo phân loại của Ember | — |
| `EU member` | Boolean | Cho biết quốc gia có thuộc Liên minh châu Âu hay không | True/False |
| `OECD member` | Boolean | Cho biết quốc gia có thuộc OECD hay không | True/False |
| `G20 member` | Boolean | Cho biết quốc gia có thuộc G20 hay không | True/False |
| `G7 member` | Boolean | Cho biết quốc gia có thuộc G7 hay không | True/False |
| `ASEAN member` | Boolean | Cho biết quốc gia có thuộc ASEAN hay không | True/False |

### 2.1. Đặc điểm chất lượng dữ liệu

- `ISO 3 code`, `Continent` và `Ember region` cùng thiếu **2.882 giá trị (3,07%)**. Theo kết quả khảo sát, số dòng thiếu này trùng với số bản ghi có `Area type = Region`.
- Các trường thay đổi so với cùng kỳ năm trước có dữ liệu thiếu. Cần xem xét khả năng không có dữ liệu kỳ trước hoặc không đủ cơ sở tính toán.
- Không phát hiện dòng trùng lặp hoàn toàn và không phát hiện trùng theo khóa `(ISO 3 code, Date, Electricity source)`.
- Có các giá trị nhỏ hơn 0 hoặc rất lớn ở một số chỉ tiêu. Không nên tự động xem chúng là lỗi; cần kiểm tra ngữ cảnh và định nghĩa của nguồn dữ liệu.

---

## 3. Ember Yearly

**Mô tả:** Bộ dữ liệu có cấu trúc tương tự Ember Monthly nhưng ghi nhận dữ liệu theo năm.

- Kích thước: **27.541 dòng × 23 cột**.
- Thời gian: **1985–2025**, gồm 41 năm.
- Không phát hiện dòng trùng lặp hoàn toàn.
- Khóa khảo sát `(ISO 3 code, Year, Electricity source)`: không phát hiện trùng.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị |
|---|---|---|---|
| `Area` | String | Tên quốc gia hoặc khu vực được ghi nhận | — |
| `ISO 3 code` | String | Mã quốc gia gồm 3 ký tự theo ISO 3166-1 alpha-3 | — |
| `Year` | Integer | Năm ghi nhận dữ liệu | Năm |
| `Area type` | String | Loại khu vực: quốc gia/nền kinh tế hoặc khu vực tổng hợp | — |
| `Electricity source` | String | Nguồn điện hoặc nhóm nguồn điện được thống kê | — |
| `Is aggregated source` | Boolean | Cho biết nguồn điện có phải nhóm nguồn tổng hợp hay không | True/False |
| `Generation (TWh)` | Float | Sản lượng điện được tạo ra từ nguồn điện tương ứng | TWh |
| `Generation YoY change (TWh)` | Float | Mức thay đổi sản lượng điện so với năm trước | TWh |
| `Generation YoY change (%)` | Float | Tỷ lệ thay đổi sản lượng điện so với năm trước | % |
| `Share of generation (%)` | Float | Tỷ trọng sản lượng của nguồn điện trong tổng sản lượng điện | % |
| `Share of generation YoY change (% points)` | Float | Mức thay đổi tỷ trọng sản lượng điện so với năm trước | Điểm phần trăm |
| `Emissions (MtCO2e)` | Float | Lượng phát thải khí nhà kính từ sản xuất điện | MtCO2e |
| `Emissions YoY change (MtCO2e)` | Float | Mức thay đổi lượng phát thải so với năm trước | MtCO2e |
| `Emissions YoY change (%)` | Float | Tỷ lệ thay đổi lượng phát thải so với năm trước | % |
| `Share of emissions (%)` | Float | Tỷ trọng phát thải của nguồn điện trong tổng phát thải | % |
| `Emissions intensity (gCO2e/kWh)` | Float | Cường độ phát thải trên mỗi kWh điện | gCO2e/kWh |
| `Continent` | String | Châu lục mà quốc gia thuộc về | — |
| `Ember region` | String | Khu vực địa lý theo phân loại của Ember | — |
| `EU member` | Boolean | Cho biết quốc gia có thuộc Liên minh châu Âu hay không | True/False |
| `OECD member` | Boolean | Cho biết quốc gia có thuộc OECD hay không | True/False |
| `G20 member` | Boolean | Cho biết quốc gia có thuộc G20 hay không | True/False |
| `G7 member` | Boolean | Cho biết quốc gia có thuộc G7 hay không | True/False |
| `ASEAN member` | Boolean | Cho biết quốc gia có thuộc ASEAN hay không | True/False |

### 3.1. Đặc điểm chất lượng dữ liệu

- `ISO 3 code`, `Continent` và `Ember region` cùng thiếu **572 giá trị (2,08%)**. Theo kết quả khảo sát, số dòng thiếu này trùng với số bản ghi có `Area type = Region`.
- `Emissions YoY change (%)` thiếu **9.060 giá trị (32,90%)**; `Emissions intensity (gCO2e/kWh)` thiếu **6.708 giá trị (24,36%)**.
- Các trường thay đổi so với năm trước có dữ liệu thiếu; cần xem xét khả năng không có dữ liệu của năm liền trước.
- Không phát hiện dòng trùng lặp hoàn toàn và không phát hiện trùng theo khóa `(ISO 3 code, Year, Electricity source)`.
- Có một số giá trị âm hoặc rất lớn ở các chỉ tiêu sản lượng, tỷ trọng và thay đổi phần trăm. Cần kiểm tra ngữ cảnh trước khi xử lý.

---

## 4. World Bank GDP

**Mô tả:** Bộ dữ liệu ghi nhận GDP bình quân đầu người theo sức mua tương đương (PPP), với chỉ số `NY.GDP.PCAP.PP.KD`: GDP per capita, PPP (constant 2021 international $).

- Kích thước: **6.916 dòng × 10 cột**.
- Thời gian: **2000–2025**.
- Có **567 giá trị `value` bị thiếu (8,20%)**.
- Có **130 giá trị `countryiso3code` bị thiếu (1,88%)**.
- `unit` và `obs_status` thiếu toàn bộ giá trị trong dữ liệu được khảo sát.

| Tên cột | Kiểu dữ liệu | Ý nghĩa | Đơn vị |
|---|---|---|---|
| `country_id` | String | Mã định danh quốc gia hoặc nền kinh tế trong hệ thống World Bank | — |
| `country_name` | String | Tên quốc gia hoặc nền kinh tế | — |
| `countryiso3code` | String | Mã quốc gia gồm 3 ký tự theo ISO 3166-1 alpha-3 | — |
| `indicator_id` | String | Mã định danh chỉ số kinh tế được thống kê | — |
| `indicator_name` | String | Tên đầy đủ của chỉ số kinh tế | — |
| `date` | Integer | Năm ghi nhận dữ liệu | Năm |
| `value` | Float | Giá trị GDP bình quân đầu người theo sức mua tương đương | International dollar (giá cố định 2021) |
| `unit` | Float | Trường đơn vị đo do API World Bank cung cấp | Không có giá trị trong dữ liệu khảo sát |
| `obs_status` | Float | Trường trạng thái quan sát do API World Bank cung cấp | Không có giá trị trong dữ liệu khảo sát |
| `decimal` | Integer | Thông tin về số chữ số thập phân của chỉ số | Số chữ số |

### 4.1. Đặc điểm chất lượng dữ liệu

- `value` thiếu **567 dòng (8,20%)**.
- `countryiso3code` thiếu **130 dòng (1,88%)**. Đây là trường định danh quan trọng khi ghép dữ liệu World Bank với Ember ở cấp quốc gia.
- `unit` và `obs_status` thiếu **6.916 dòng (100%)** trong dữ liệu khảo sát; hai trường này không cung cấp thông tin hữu ích cho phân tích hiện tại.
- Không phát hiện dòng trùng lặp hoàn toàn.
- Khi kiểm tra khóa `(countryiso3code, indicator_id, date)` trên dữ liệu ban đầu, có **104 dòng bị đánh dấu trùng**. Sau khi chuẩn hóa chuỗi rỗng hoặc chỉ chứa khoảng trắng trong `countryiso3code` thành giá trị thiếu, số dòng bị đánh dấu trùng là **130**. Các dòng trùng khóa sau chuẩn hóa đều có `countryiso3code` bị thiếu; không phát hiện khóa trùng có mã ISO3 hợp lệ.
- Khi ghép với Ember ở cấp quốc gia, cần loại bỏ các bản ghi thiếu `countryiso3code`. Cũng cần xử lý các bản ghi thiếu `value` tùy theo yêu cầu phân tích.

---

## 5. Lưu ý khi sử dụng dữ liệu

1. **Phân biệt quốc gia và khu vực:** `Area type` cho biết bản ghi thuộc quốc gia/nền kinh tế hay khu vực tổng hợp. Nếu phân tích ở cấp quốc gia, cần lọc `Country or economy`.
2. **Phân biệt nguồn thành phần và nguồn tổng hợp:** `Is aggregated source` cho biết nguồn điện có phải nhóm tổng hợp hay không. Không cộng các nhóm như `Total generation`, `Renewables`, `Fossil` với các nguồn thành phần tương ứng vì có thể dẫn đến tính trùng.
3. **Không nhầm tỷ trọng với sản lượng:** `Generation (TWh)` là sản lượng điện; `Share of generation (%)` là tỷ trọng trong tổng sản lượng điện.
4. **Kiểm tra giá trị bất thường:** Giá trị âm hoặc rất lớn không mặc nhiên là lỗi. Cần đối chiếu định nghĩa chỉ tiêu và bối cảnh trước khi loại bỏ hoặc điều chỉnh.
5. **Xử lý giá trị thiếu có căn cứ:** Không nên thay thế mọi giá trị thiếu bằng 0. Cần phân biệt trường hợp không có dữ liệu, không áp dụng và không đủ cơ sở tính toán.
6. **Dữ liệu tháng và năm:** Ember Monthly phù hợp với phân tích biến động theo tháng; Ember Yearly phù hợp hơn cho việc ghép với World Bank theo năm. Không cộng trực tiếp các tỷ lệ phần trăm theo tháng để tạo tỷ lệ năm.

