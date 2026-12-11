# CẨM NANG NGHIỆP VỤ & BÁO CÁO PHÂN TÍCH KINH DOANH THỜI TRANG
**Phiên bản:** 1.1 (Bản dịch ngôn ngữ Kinh doanh & Đời sống — Đã đối soát 100% với dữ liệu thực tế)  
**Tài liệu gốc:** `Fashion_Analysis_Master_Agent_Instruction_v1.0.md` (v1.1)

---

## PHẦN 0: NGUYÊN TẮC LÀM VIỆC CỐT LÕI (4 QUY TẮC VÀNG)

Trước khi bắt tay vào xây dựng hệ thống báo cáo, người làm dữ liệu phải tuân thủ tuyệt đối 4 nguyên tắc bất khả xâm phạm sau:

1. **Giữ nguyên hiện trạng sổ sách gốc:** Tuyệt đối không được tự ý sửa chữa, xóa dòng hay ghi đè lên 13 file dữ liệu gốc ban đầu (`CSV`). Mọi bước dọn dẹp, làm sạch số liệu đều phải thực hiện tự động ở bước trung gian khi nạp vào hệ thống báo cáo.
2. **Tuân thủ tuyệt đối các thống nhất của Ban Giám Đốc:** 
   - Chỉ tính doanh thu trên các đơn hàng thực sự phát sinh giao dịch xuất kho.
   - Tính tuổi đời khách hàng dựa trên **ngày đầu tiên họ mua hàng**, không tính theo ngày tạo tài khoản.
   - Không cộng phí giao hàng (`shipping_fee`) vào doanh thu bán quần áo.
   - Ẩn các chỉ số bị lỗi hoặc không đáng tin cậy (như tỷ lệ thoát trang web `bounce_rate`, cờ báo đặt hàng lại `reorder_flag`) khỏi các biểu đồ chính.
3. **Khớp số liệu 100% đến từng xu:** Mọi con số sau khi tính toán trên báo cáo phải khớp hoàn toàn với **Bảng Đáp Án Nghiệm Thu (Phần 6)**.
4. **Luồng tra cứu một chiều:** Dữ liệu chỉ được chảy theo một chiều từ "Sổ danh bạ" (Khách hàng, Sản phẩm, Vùng miền...) xuống "Sổ ghi chép giao dịch" (Đơn hàng, Trả hàng, Đánh giá...) để tránh việc các con số tự lọc chéo nhau gây sai lệch.

---

## PHẦN 1: BỐI CẢNH KINH DOANH & CÂU HỎI SỐNG CÒN

### 1.1. Bài toán lớn nhất của công ty (North Star Question)
Công ty đang đối mặt với một nghịch lý cực kỳ nghiêm trọng kéo dài nhiều năm:
> **Tại sao lượng người truy cập vào website tăng gần gấp đôi** (từ 6.8 triệu lượt năm 2013 lên 11.1 triệu lượt năm 2022), **nhưng tổng số đơn đặt hàng lại sụt giảm tới 58%** (từ đỉnh 82,622 đơn năm 2015 rơi xuống chỉ còn 34,525 đơn năm 2021)?  
> Đặc biệt, **năm 2019 là "cú sập" lớn nhất** khi số đơn bốc hơi từ 69,510 đơn xuống còn 41,601 đơn chỉ trong 1 năm, kéo tỷ lệ khách vào web chốt đơn rơi tự do từ **1.13% xuống 0.33%**.  
> **Câu hỏi đặt ra:** Đâu là thủ phạm chính (do giá bán, cắt khuyến mãi, kênh bán hàng, mẫu mã sản phẩm hay giao hàng chậm trễ) và chúng ta phải vặn "đòn bẩy" nào để cứu vãn tình thế?

### 1.2. Ai sẽ đọc báo cáo này và họ cần quyết định điều gì?
Bộ báo cáo gồm **8 trang chuyên biệt**, phục vụ trực tiếp cho 6 nhóm phòng ban:

| Phòng ban / Người dùng | Quyết định cần đưa ra | Điều họ quan tâm nhất | Trang báo cáo chính |
|---|---|---|---|
| **Ban Giám Đốc** | Giữ lại, rót thêm tiền hay cắt bỏ dòng sản phẩm/kênh bán nào? Đặt mục tiêu năm tới ra sao? | Doanh thu thực thu (`M04`), biên lãi gộp (`M07`), xu hướng tăng giảm qua các năm | **Trang 1: Tổng quan** |
| **Phòng Kinh doanh / Thương mại điện tử** | Định giá lại sản phẩm, nhập size/màu nào, tung gói khuyến mãi gì? | Doanh thu theo từng dòng hàng/kích cỡ/màu sắc, sức mua mỗi đơn (`AOV`), mức giá thực thu so với giá niêm yết (`M22`) | **Trang 2: Bán hàng**, **Trang 3: Khuyến mãi** |
| **Phòng Marketing** | Chia tiền quảng cáo vào kênh nào? Giữ hay bỏ mã giảm giá nào? | Tỷ lệ khách vào web mua hàng (`M61`), số đơn theo từng kênh, lượng khách mới so với khách cũ | **Trang 3, 4, 6** |
| **Phòng Vận hành & Chuỗi cung ứng** | Nhập thêm hàng khi nào, cam kết giao hàng mấy ngày, làm sao giảm đơn hủy/trả? | Tình trạng cháy hàng, số ngày hàng đủ bán (`Cover days`), thời gian đóng gói & giao hàng (`M26, M27`) | **Trang 5: Vận hành**, **Trang 7: Tồn kho** |
| **Chăm sóc khách hàng & Quản lý chất lượng** | Xử lý gốc rễ lý do khách trả hàng và chê sản phẩm (1–2 sao) | 5 lý do trả hàng, điểm đánh giá trung bình (`M40`), danh sách các mẫu quần áo bị chê nhiều nhất (`M41`) | **Trang 5: Vận hành & Trả hàng** |
| **Đội Dữ liệu & Kế hoạch tài chính** | Đảm bảo sổ sách khớp 100% và dự báo dòng tiền 1.5 năm tới | Đối chiếu sổ chi tiết với sổ cái (`sales.csv`), kiểm soát các đơn hàng bị lỗi ghi chép, dự báo 548 ngày tới (`M70`) | **Trang 8: Dự báo & Kiểm toán DL** |

---

## PHẦN 2: CÁCH TỔ CHỨC SỔ SÁCH & CÁC "LUẬT NGẦM" XỬ LÝ DỮ LIỆU

### 2.1. Hệ thống 19 cuốn sổ của công ty
Dữ liệu từ năm 2012 đến 2022 được chia làm 2 nhóm sổ rõ ràng:

* **9 Cuốn Sổ Danh Bạ (Lưu thông tin cố định để tra cứu):**
  1. **Lịch thời gian (`dim_date`):** Cuốn lịch trải dài từ đầu năm 2012 đến hết năm 2024 (để phục vụ cả việc dự báo tương lai).
  2. **Danh bạ Khách hàng (`md_customer`):** 121,930 hồ sơ khách hàng (Giới tính, độ tuổi, kênh biết đến công ty, ngày mua đơn đầu tiên).
  3. **Danh bạ Địa lý (`md_geography`):** 39,948 mã bưu điện (`zip`), thành phố, quận huyện và vùng miền (`East`, `Central`, `West`).
  4. **Danh mục Sản phẩm (`md_product`):** 2,412 mẫu quần áo (kèm dòng hàng, phân khúc, kích cỡ S/M/L/XL, 10 màu sắc, giá niêm yết và giá vốn).
  5. **Danh sách Khuyến mãi (`md_promotion`):** 50 chương trình giảm giá (giảm theo % hoặc giảm tiền mặt cố định).
  6. **Bảng Trạng thái đơn hàng (`md_order_status`):** Phân loại 6 trạng thái đơn (xem mục 2.2).
  7. **Danh sách Kênh (`md_channel`):** 6 kênh tiếp cận và bán hàng.
  8. **Phương thức thanh toán (`md_payment_method`):** 5 hình thức trả tiền.
  9. **Lý do trả hàng (`md_return_reason`):** 5 nguyên nhân khách hoàn trả đồ.

* **10 Cuốn Sổ Ghi Chép Giao Dịch Hàng Ngày:**
  1. **Sổ Đơn hàng tổng (`txn_sales_order`):** 646,945 đơn đặt hàng (bắt đầu từ ngày `04/07/2012` đến `31/12/2022`).
  2. **Sổ Chi tiết từng món trong đơn (`txn_sales_order_line`):** 714,669 dòng ghi rõ mỗi đơn mua những mã áo/quần nào, số lượng bao nhiêu, giảm giá bao nhiêu.
  3. **Sổ Thu tiền (`txn_payment`):** 646,945 giao dịch thanh toán của khách.
  4. **Sổ Vận chuyển (`txn_shipment`):** 566,067 phiếu giao hàng (ghi ngày xuất kho, ngày giao tới tay khách, phí ship).
  5. **Sổ Trả hàng (`txn_return`):** 39,939 phiếu khách trả lại hàng và số tiền công ty hoàn lại.
  6. **Sổ Đánh giá sản phẩm (`txn_review`):** 113,551 lượt khách chấm điểm (từ 1 đến 5 sao) và nhận xét.
  7. **Sổ Kiểm kho cuối tháng (`txn_inventory_snapshot`):** 60,247 bản ghi chốt tồn kho vào ngày cuối cùng hàng tháng (từ tháng 7/2012 đến tháng 12/2022).
  8. **Sổ Lượt truy cập Web (`txn_web_traffic_daily`):** 3,652 ngày ghi nhận lượng người vào xem web (bắt đầu từ `01/01/2013` đến `31/12/2022`).
  9. **Sổ Cái Doanh Thu Ngày (`stg_sales_daily`):** 3,833 ngày tổng hợp doanh thu và giá vốn (dùng để kế toán đối chiếu chéo).
  10. **Sổ Dự báo 548 ngày (`stg_sales_submission_template`):** Dự báo từ `01/01/2023` đến `01/07/2024` *(Hiện đang chờ bổ sung file này)*.

### 2.2. Quy định phân loại 6 Trạng thái Đơn hàng (Đơn nào được tính tiền?)
Không phải đơn nào khách đặt trên web cũng được tính vào Doanh thu thuần chính thức (`M04`). Hệ thống chia làm 3 nhóm rõ rệt:

| Trạng thái trên hệ thống | Ý nghĩa thực tế | Nhóm quy chuẩn | Có được tính vào Doanh thu thuần chuẩn (`M04`) không? |
|---|---|---|---|
| `delivered` | Đã giao thành công tới tay khách | **Hoàn tất / Đã xuất kho** | **CÓ** |
| `shipped` | Đã xuất kho, đang trên đường giao | **Hoàn tất / Đã xuất kho** | **CÓ** |
| `returned` | Đã giao nhưng khách trả lại hàng | **Hoàn tất / Đã xuất kho** | **CÓ** *(Tính doanh thu ban đầu rồi trừ đi tiền hoàn trả)* |
| `paid` | Khách đã trả tiền nhưng chưa xuất kho | Đang xử lý | **KHÔNG** |
| `created` | Mới bấm đặt đơn, chưa thanh toán | Đang xử lý | **KHÔNG** |
| `cancelled` | Đơn hàng đã bị hủy bỏ | Đã hủy | **KHÔNG** |

### 2.3. Giải thích 16 "Luật ngầm" xử lý các tình huống éo le trong dữ liệu (C1 – C16)
Để báo cáo không bị sai số hoặc hiểu nhầm, đội ngũ phân tích đã thiết lập các quy tắc xử lý thực tế sau:

1. **Xử lý lệch 4 xu tiền Giá vốn (`C3`):** Nếu lấy giá gốc của từng chiếc áo nhân với số lượng bán rồi cộng dồn cả 10 năm sẽ ra `14,163,450,519.13` đồng, bị lệch mất `0.04` đồng so với Sổ cái hàng ngày (`14,163,450,519.17`). Lý do là Sổ cái làm tròn tiền đến 2 chữ số thập phân vào cuối mỗi ngày. Vì vậy, khi đối chiếu sổ sách ở Trang 8, hệ thống sẽ **chốt và làm tròn tiền vốn theo từng ngày rồi mới cộng tổng** để khớp tuyệt đối 100%.
2. **Phân biệt 3 con số "Tỷ lệ trả hàng" tránh gây cãi nhau (`C4` & `C16`):**
   - **Tỷ lệ đơn bị trả trên số đơn khách đã nhận (`M15` = `6.54%`):** Chỉ xét những đơn hàng đã thực sự giao đến tay khách (`delivered` + `returned`), cứ 100 đơn khách nhận thì có 6.54 đơn bị gửi trả lại.
   - **Tỷ trọng đơn trả trên tổng mọi đơn đặt (`M15b` = `5.59%`):** Nếu tính trên toàn bộ 646,945 đơn (bao gồm cả đơn hủy, đơn chưa giao), thì đơn trả hàng chiếm 5.59%.
   - **Tỷ lệ món hàng bị trả theo từng Kích cỡ/Dòng đồ (`M25b` = `3.99%`):** Một đơn hàng có thể mua 3 cái áo (cỡ S, M, L), nhưng khách chỉ trả lại đúng 1 cái cỡ S. Nếu lấy tỷ lệ trả theo đơn (`M15`) gắn vào bảng phân tích Size áo thì cả cỡ M và L trong đơn đó cũng bị mang tiếng là "bị trả hàng". Do đó, ở Trang 5, khi soi xem Size nào hay bị trả, ta phải chia **số lượng chiếc áo bị trả cho tổng số lượng chiếc áo đã giao**.
3. **Cách tính Số ngày tồn kho không bị "ảo" (`C5`):** Trong kho có những mặt hàng bán chậm tới mức theo lý thuyết phải mất... `68,100 ngày` (hơn 186 năm!) mới bán hết, và có tới **38.6% số dòng ghi nhận lượng hàng tồn đủ bán trên 1 năm (365 ngày)**. Nếu tính trung bình cộng thông thường thì con số sẽ bị thổi phồng vô lý; còn nếu cắt bỏ các mặt hàng tồn trên 365 ngày thì lại làm mất gần 40% dữ liệu kho. Giải pháp chuẩn xác nhất là dùng **Số Trung Vị (`MEDIAN` = `240 ngày`)** — tức là xếp các mặt hàng từ tồn ít nhất đến tồn nhiều nhất rồi lấy con số ở chính giữa.
4. **Cảnh báo sớm về Tỷ lệ giao hàng đúng hẹn (`C6`):** Công ty đặt mục tiêu giao hàng từ lúc khách bấm đặt đến lúc nhận tối đa là **5 ngày**. Tuy nhiên, thực tế khâu đóng gói mất trung bình **1.5 ngày** + khâu vận chuyển mất **4.5 ngày** = **6 ngày**. Hệ quả là chỉ có **41.72%** đơn hàng đạt chuẩn giao nhanh trong 5 ngày.
5. **Cẩn trọng với dữ liệu năm 2012 (`C8` & `C12`):** Công ty bắt đầu ghi nhận đơn hàng đầu tiên vào ngày **04/07/2012** (chỉ có gần 6 tháng hoạt động trong năm 2012), và chỉ bắt đầu đo lường lượng truy cập Website từ ngày **01/01/2013**. Vì vậy:
   - Không so sánh tốc độ tăng trưởng năm 2013 so với 2012 vì năm 2012 không đủ 12 tháng.
   - Khi tính tỷ lệ chuyển đổi từ người xem web sang người đặt đơn (`M61`), chỉ đếm các đơn hàng từ năm 2013 trở đi.
6. **Chế độ Mặc định của Bộ lọc Trạng thái đơn (`C9`):** Trên thanh công cụ luôn để mặc định xem **"Tất cả trạng thái"** thay vì khóa cứng vào nhóm đơn hợp lệ. Lý do là vì bản thân các công thức tính tiền chuẩn (`M04, M05, M12...`) đã tự động chỉ lấy đơn hợp lệ bên trong nó rồi; việc để bộ lọc mở giúp các chỉ số khác như Tỷ lệ hủy đơn (`M14` = 9.19%) không bị biến thành số 0.
7. **Truy tìm mã khuyến mãi của hàng bị trả (`C10`):** Sổ trả hàng chỉ ghi *Mã đơn* và *Mã sản phẩm* bị trả chứ không ghi lúc mua khách dùng mã giảm giá nào. Để biết một chương trình khuyến mãi sau khi trừ đi hàng hoàn trả còn thực thu bao nhiêu, hệ thống sẽ tự động lấy cặp *(Mã đơn + Mã sản phẩm)* ở sổ trả hàng đối chiếu ngược sang sổ chi tiết đơn hàng để trừ tiền đúng vào mã khuyến mãi đó.
8. **Lọc khách hàng và giao vận theo từng Dòng sản phẩm (`C13`):** Khi Giám đốc bấm chọn riêng dòng đồ `"Streetwear"`, hệ thống sẽ đếm số khách hàng và thời gian giao hàng dựa trên những giỏ hàng thực sự có chứa món đồ `"Streetwear"`, giúp các chỉ số như *Số đơn trung bình mỗi khách (`M33`)* hay *Giá trị vòng đời khách hàng (`M34`)* phản ánh đúng thực tế của riêng ngành hàng đó.
9. **Không đếm trùng Khách mới và Khách cũ trong cùng một năm (`C14`):** Nếu năm 2013 có một vị khách mua đơn đầu tiên vào tháng 2 (được tính là *Khách mới*), sau đó tháng 8 họ quay lại mua tiếp (đơn thứ 2 là đơn *Khách quay lại*). Nếu đếm thông thường thì vị khách này xuất hiện ở cả 2 nhóm, làm tổng số khách Новый + Cũ (43,828) lớn hơn số khách thực tế có mua hàng trong năm (36,625). Quy tắc mới định nghĩa rõ: **Số khách cũ quay lại trong kỳ (`M31b`) = Tổng số khách có mua hàng (`M30`) trừ đi Số khách mới gia nhập trong kỳ đó (`M31`)**.
10. **Cách chia nhóm hàng bán chạy Pareto 80/20 (`C15`):** Trong tổng số 2,412 mẫu quần áo trong danh bạ, chỉ có **1,578 mẫu là thực sự có phát sinh doanh thu hợp lệ** (834 mẫu chưa bán được đơn hợp lệ nào). Khi vẽ biểu đồ Pareto ở Trang 2, chỉ xếp hạng từ 1 đến 1,578 cho các mẫu có bán được hàng và chia đều thành 20 bậc (mỗi bậc 5% số mẫu) để đường biểu đồ chạy mượt từ 0% lên đúng 100% doanh thu.
11. **Chỉ "bêu tên" sản phẩm bị đánh giá thấp khi có đủ 30 lượt nhận xét (`C16`):** Có tới 840 mẫu quần áo chỉ có lác đác vài lượt đánh giá. Để tránh việc một chiếc áo mới bán được 1 chiếc, vô tình bị 1 khách chấm 1 sao đã bị xếp vào danh sách "100% khách hàng chê trách", bảng xếp hạng sản phẩm tệ nhất ở Trang 5 sẽ **chỉ xét những mẫu đã có từ 30 lượt đánh giá trở lên**.

---

## PHẦN 3: TỪ ĐIỂN BỘ CHỈ SỐ ĐO LƯỜNG KINH DOANH (M01 – M70)

Dưới đây là ý nghĩa và cách tính đời thường của toàn bộ các con số xuất hiện trên báo cáo:

### Nhóm 1: Doanh thu & Lợi nhuận (`01_Revenue_Profit`)
* **`M01` — Doanh số gộp (Gross Sales = `16,430,476,585.53`):** Tổng giá trị hàng hóa bán ra tính theo đơn giá trên hóa đơn (Số lượng × Giá bán), bao gồm mọi trạng thái đơn và chưa trừ giảm giá.
* **`M02` — Tổng tiền giảm giá (Discount Amount = `749,607,320.10`):** Tổng số tiền đã chiết khấu cho khách qua các mã khuyến mãi.
* **`M03` — Doanh số sau giảm giá (Net Sales = `15,680,869,265.43`):** Bằng Doanh số gộp (`M01`) trừ đi Tiền giảm giá (`M02`). Con số này khớp 100% với tổng số tiền trong Sổ thanh toán (`payments.csv`).
* **`M24` — Tổng tiền hoàn trả (Refund Amount = `510,598,506.55`):** Tổng số tiền thực tế phải hoàn lại cho khách khi họ trả hàng.
* **`M04` — Doanh thu thuần chuẩn (Net Revenue = `13,210,795,006.44`):** **Chỉ số quan trọng số 1 của công ty.** Bằng tổng Doanh số sau giảm giá của riêng **3 nhóm đơn hợp lệ** (`delivered`, `shipped`, `returned` = `13,721,393,512.99`) trừ đi Tổng tiền hoàn trả (`M24`).
* **`M05` — Giá vốn hàng bán chuẩn (COGS = `12,392,176,655.41`):** Tổng chi phí giá gốc của các mặt hàng thuộc nhóm đơn hợp lệ. *(Ngoài ra có thêm chỉ số `M05_All COGS` = `14,163,450,519.17` tính giá vốn của toàn bộ mọi trạng thái đơn và làm tròn theo ngày để đối chiếu với Sổ cái ở Trang 8)*.
* **`M06` — Lợi nhuận gộp (Gross Profit = `818,618,351.03`):** Tiền lãi gộp thu về, bằng Doanh thu thuần chuẩn (`M04`) trừ Giá vốn chuẩn (`M05`).
* **`M07` — Biên lợi nhuận gộp (Gross Margin % = `6.20%`):** Lấy Lợi nhuận gộp (`M06`) chia cho Doanh thu thuần (`M04`). Cứ 100 đồng doanh thu thuần thì công ty giữ lại được 6.2 đồng tiền lãi gộp.
* **`M08` & `M08b` — Tốc độ tăng trưởng Doanh thu thuần theo Năm (YoY %) & theo Tháng (MoM %):** So sánh doanh thu kỳ này tăng hay giảm bao nhiêu phần trăm so với cùng kỳ năm ngoái hoặc tháng liền trước.

### Nhóm 2: Đơn hàng & Sức mua (`02_Orders`)
* **`M10` — Tổng số đơn đặt hàng (Total Orders = `646,945` đơn):** Đếm toàn bộ số đơn phát sinh trên hệ thống ở mọi trạng thái.
* **`M10b` — Số đơn hàng hợp lệ (Eligible Orders = `556,423` đơn):** Chỉ đếm những đơn thuộc 3 trạng thái đã xuất kho (`delivered`, `shipped`, `returned`).
* **`M11` & `M11b` — Tổng số lượng sản phẩm bán ra:** Tổng số chiếc quần/áo khách đặt ở mọi trạng thái (`M11`) và tính riêng trong các đơn hợp lệ (`M11b`).
* **`M12` — Giá trị đơn hàng trung bình chuẩn (AOV):** Trung bình một đơn hàng hợp lệ mang về bao nhiêu tiền doanh thu thuần (`= M04 / M10b`).
* **`M13` — Số món hàng trung bình mỗi đơn (UPT):** Trung bình một giỏ hàng của khách có bao nhiêu món đồ (`= M11 / M10`).
* **`M14` — Tỷ lệ hủy đơn (Cancellation Rate % = `9.19%`):** Số đơn bị hủy (`59,462` đơn) chia cho Tổng số đơn đặt (`646,945` đơn).
* **`M15` — Tỷ lệ đơn hoàn trả trên đơn đã giao (`6.54%`):** Số đơn bị trả lại (`36,142` đơn) chia cho tổng số đơn thực tế đã giao tới khách (`516,716` đơn giao thành công + `36,142` đơn trả = `552,858` đơn).
* **`M15b` — Tỷ trọng đơn trả trên tổng đơn (`5.59%`):** Số đơn bị trả lại (`36,142` đơn) chia cho toàn bộ `646,945` đơn trên hệ thống.

### Nhóm 3: Khuyến mãi & Giá bán (`03_Promotions_Pricing`)
* **`M20` — Tỷ lệ chiết khấu (Discount Rate % = `4.56%`):** Tổng tiền giảm giá (`M02`) chiếm bao nhiêu phần trăm so với Doanh số gộp (`M01`).
* **`M21` — Tỷ lệ dòng hàng có áp khuyến mãi (Promo Line Share % = `38.66%`):** Trong hơn 714 nghìn dòng hàng bán ra, có 38.66% dòng được khách áp dụng mã giảm giá.
* **`M22` — Tỷ lệ thực thu so với giá niêm yết (Price Realization % = `92.86%`):** So sánh giá bán thực tế trên hóa đơn với giá niêm yết gốc trên mác sản phẩm. Trung bình công ty đang bán thấp hơn giá mác khoảng 7.14%.
* **`M23` & `M23b` — Doanh số có khuyến mãi vs. Không khuyến mãi:** Tách doanh số (`M03`) thành 2 phần để xem doanh thu phụ thuộc vào hàng giảm giá hay hàng bán nguyên giá.

### Nhóm 4: Giao vận & Hoàn trả (`04_Fulfillment_Returns`)
* **`M25` — Tỷ lệ tiền hoàn trả (Refund Rate %):** Số tiền phải hoàn lại cho khách (`M24`) chiếm bao nhiêu phần trăm so với doanh số của các đơn đã giao.
* **`M25b` — Tỷ lệ sản phẩm bị trả lại (Unit Return Rate % = `3.99%`):** Tổng số lượng chiếc áo/quần bị khách gửi trả chia cho tổng số lượng chiếc đã giao tới tay khách.
* **`M26` — Thời gian chuẩn bị hàng trung bình (`1.50` ngày):** Số ngày tính từ lúc khách đặt đơn đến lúc kho đóng gói xong và bàn giao cho đơn vị vận chuyển.
* **`M27` — Thời gian vận chuyển trung bình (`4.50` ngày):** Số ngày hàng nằm trên xe vận chuyển cho đến khi giao thành công cho khách.
* **`M28` — Tỷ lệ giao hàng đúng cam kết 5 ngày (On-Time SLA % = `41.72%`):** Tỷ lệ các chuyến hàng có tổng thời gian (Chuẩn bị + Vận chuyển) từ 5 ngày trở xuống.

### Nhóm 5: Khách hàng (`05_Customers`)
* **`M30` — Tổng số khách hàng hoạt động (Active Customers = `87,280` khách):** Số lượng khách hàng thực tế có ít nhất 1 đơn hàng hợp lệ.
* **`M31` & `M31b` — Khách hàng mới (New) & Khách hàng cũ quay lại (Returning):** Phân loại dựa trên ngày đầu tiên khách mua hàng thành công trong đời.
* **`M32` — Tỷ lệ khách mua lặp lại (Repeat Purchase Rate % = `75.23%`):** Trong tổng số `90,246` khách từng đặt đơn, có `67,888` khách đặt từ 2 đơn trở lên.
* **`M33` — Số đơn trung bình mỗi khách (`7.17` đơn/khách):** Trung bình một người khách đặt mua 7.17 lần.
* **`M34` — Giá trị lợi nhuận mỗi khách hàng (Simple CLV):** Trung bình mỗi khách hàng hoạt động (`M30`) mang lại bao nhiêu tiền Lợi nhuận gộp (`M06`) cho công ty.

### Nhóm 6, 7, 8: Đánh giá, Tồn kho & Website
* **`M40` — Điểm đánh giá trung bình (`3.94` / 5 sao).**
* **`M41` — Tỷ lệ đánh giá thấp (`13.1%`):** Tỷ lệ các bài nhận xét chấm 1 sao hoặc 2 sao.
* **`M42` — Tỷ lệ đơn hàng có để lại đánh giá (Review Coverage Rate %).**
* **`M51` đến `M55` — Các chỉ số Tồn kho:** Tổng số ngày đứt hàng (`M51`), Tốc độ bán hết hàng trong kho (`M52 Sell-Through Rate`), Số ngày tồn kho dự trữ trung vị (`M53` = `240` ngày), Tỷ lệ đáp ứng đủ hàng (`M54 Fill Rate`), và Số lượng hàng tồn kho cuối kỳ (`M55 Ending Stock On Hand`).
* **`M60`, `M60b`, `M60c` — Chỉ số Website:** Tổng lượt phiên truy cập (`Sessions`), Số người xem duy nhất (`Unique Visitors`), Tổng số trang được mở xem (`Page Views`).
* **`M61` — Tỷ lệ chuyển đổi Website (Web Conversion Rate %):** Lấy Tổng số đơn đặt hàng (từ năm 2013) chia cho Tổng số phiên truy cập web (`M60`).
* **`M70` & `M70b` — Doanh thu & Giá vốn Thực tế nối tiếp Dự báo:** Ghép số liệu lịch sử (2012–2022) với 548 ngày dự báo tương lai (2023–2024).

---

## PHẦN 4: BẢN THIẾT KẾ CHI TIẾT 8 TRANG BÁO CÁO (GIAO DIỆN & CÁCH ĐỌC)

Toàn bộ 8 trang báo cáo được thiết kế trên màn hình chuẩn **Full HD (`1920 × 1080`)**, có chung một **Thanh điều hướng bên trái** và **6 Bộ lọc cố định ở mép trên cùng** (Chọn Năm, Quý, Dòng sản phẩm, Vùng miền, Kênh bán hàng, và Nhóm trạng thái đơn).

### Trang 1: Tổng quan Điều hành (`Executive Overview`)
* **Mục tiêu:** Giúp Ban Giám Đốc nắm bắt sức khỏe toàn công ty trong 5 giây và thấy rõ điểm gãy năm 2019.
* **Hàng thẻ chỉ số trên cùng:** Hiển thị 7 con số cốt lõi: Doanh thu thuần (`13.21 tỷ`), Biên lãi gộp (`6.20%`), Số đơn hợp lệ (`556.4 nghìn`), Sức mua mỗi đơn (`AOV`), Tỷ lệ hủy đơn (`9.19%`), Tỷ lệ trả đơn (`6.54%`) và Điểm đánh giá (`3.94 sao`).
* **4 Biểu đồ phân tích chính:**
  1. **Biểu đồ cột kết hợp đường (Trái trên):** Theo dõi Doanh thu thuần và tốc độ tăng trưởng qua từng tháng/năm.
  2. **Biểu đồ thanh ngang (Phải trên):** So sánh Doanh thu thuần và Biên lãi gộp giữa 4 dòng sản phẩm (`Streetwear`, `Casual`, `Outdoor`, `GenZ`).
  3. **Biểu đồ sự phân kỳ (Trái dưới):** Đặt cột Số lượng đơn hàng (giảm 58% từ 2015 đến 2021) cạnh đường Giá trị trung bình mỗi đơn (`AOV` - tăng đều) để thấy công ty đang mất khách/mất đơn chứ không phải khách mua ít tiền đi.
  4. **Biểu đồ vùng miền (Phải dưới):** Doanh thu theo 3 miền (`East`, `Central`, `West`) và 10 Thành phố lớn nhất.

### Trang 2: Bán hàng & Sản phẩm (`Sales & Merchandising`)
* **Mục tiêu:** Trả lời câu hỏi mẫu quần áo nào, màu gì, kích cỡ nào đang nuôi sống công ty hoặc đang làm lỗ vốn.
* **5 Biểu đồ chính:**
  1. **Bản đồ ô vuông (Treemap):** Tỷ trọng doanh thu của từng Dòng sản phẩm và Phân khúc nhỏ bên trong.
  2. **Đường cong Pareto (Quy tắc 80/20):** Chia 1,578 mã hàng có doanh thu thành từng nhóm 5% để xem bao nhiêu phần trăm mã hàng đầu bảng đang nắm giữ 80% doanh thu công ty.
  3. **Bảng nhiệt Kích cỡ × Màu sắc:** Kết hợp 4 size (`S, M, L, XL`) với 10 màu sắc để chỉ ra ô màu/size nào bán chạy nhất và lãi cao nhất.
  4. **Biểu đồ Thực thu giá (`M22`):** Xem dòng sản phẩm nào bán giữ giá tốt nhất (gần 100% giá mác nhất), dòng nào phải đại hạ giá mới bán được.
  5. **Bảng Vinh danh & Báo động:** Liệt kê 10 mã quần áo mang lại lợi nhuận gộp cao nhất và 10 mã có lợi nhuận thấp nhất toàn kỳ.

### Trang 3: Khuyến mãi & Định giá (`Promotions & Pricing`)
* **Mục tiêu:** Kiểm tra xem gần 39% đơn hàng có dùng mã giảm giá đang giúp kích cầu hay đang ăn cụt vốn.
* **Các nội dung hiển thị:**
  - 3 Thẻ chỉ số: Tỷ lệ giảm giá (`4.56%`), Tỷ lệ dòng đơn có khuyến mãi (`38.66%`), Tỷ lệ giá thực thu (`92.86%`).
  - Biểu đồ chấm/thanh so sánh trực tiếp 50 chương trình khuyến mãi: Mã nào đem về nhiều doanh số nhất và biên lợi nhuận còn lại là bao nhiêu.
  - Biểu đồ xu hướng giảm giá qua từng tháng/năm.
  - Biểu đồ so sánh 3 nhóm giỏ hàng: Không dùng mã giảm giá vs. Dùng 1 mã vs. Xếp chồng 2 mã cùng lúc (`206` dòng đơn).
  - Bảng tổng hợp hiệu quả theo hình thức giảm (Giảm theo % so với Giảm tiền mặt cố định).

### Trang 4: Phân tích Khách hàng (`Customer Analytics`)
* **Mục tiêu:** Xem ai đang mua hàng và liệu khách hàng có còn trung thành với thương hiệu sau năm 2019 hay không.
* **Các nội dung hiển thị:**
  - 4 Thẻ chỉ số: Khách hoạt động (`87,280`), Tỷ lệ mua lặp lại (`75.23%`), Số đơn trung bình/khách (`7.17`), Lợi nhuận trên mỗi khách (`CLV`).
  - Biểu đồ cột chồng: Lượng **Khách mới** so với **Khách cũ quay lại** qua từng năm.
  - Chân dung khách hàng theo Nhóm tuổi × Giới tính.
  - Đánh giá các Kênh thu hút khách hàng ban đầu (`acquisition_channel`): Kênh nào mang về những vị khách "chịu chi" và gắn bó lâu dài nhất.
  - **Bảng giữ chân khách hàng (Cohort Retention):** Theo dõi các nhóm khách mua lần đầu từ năm 2012, 2013... xem sau 1 năm, 2 năm, 5 năm còn bao nhiêu phần trăm ở lại.

### Trang 5: Vận hành, Giao nhận & Đổi trả (`Operations, Returns & CX`)
* **Mục tiêu:** Bắt bệnh khâu giao hàng trễ và tìm nguyên nhân gốc rễ khiến khách trả hàng hoặc chấm 1–2 sao.
* **Các nội dung hiển thị:**
  - 5 Thẻ chỉ số: Thời gian gói hàng (`1.5 ngày`), Thời gian giao (`4.5 ngày`), Tỷ lệ đúng hẹn 5 ngày (`41.72%`), Tổng tiền hoàn trả (`510.6 triệu`), Tỷ lệ đánh giá 1–2 sao (`13.1%`).
  - Biểu đồ phân bổ 6 trạng thái đơn hàng (`79.9%` giao thành công, `9.2%` hủy, `5.6%` trả hàng...).
  - Biểu đồ 5 lý do trả hàng: Giao trễ, Nhầm size, Hàng lỗi, Đổi ý, Không giống hình.
  - **Bảng ma trận Dòng hàng × Kích cỡ (dùng chỉ số `M25b`):** Chỉ đích danh dòng quần áo nào và size nào đang có tỷ lệ trả hàng cao bất thường do lỗi form dáng (`wrong_size`).
  - Danh sách các mẫu sản phẩm bị khách đánh giá tệ nhất (chỉ xét các mẫu có từ 30 lượt đánh giá trở lên).

### Trang 6: Phễu Marketing & Website (`Marketing & Web Funnel`)
* **Mục tiêu:** Lý giải nghịch lý "Khách vào xem web tăng gấp đôi nhưng đơn hàng giảm một nửa".
* **Các nội dung hiển thị:**
  - 4 Thẻ chỉ số Web: Tổng lượt truy cập (`Sessions`), Khách truy cập duy nhất, Số trang xem, và Tỷ lệ chuyển đổi chốt đơn (`M61`).
  - **Biểu đồ kết hợp Cột & Đường (2013–2022):** Cột Lượng truy cập web tăng dần đều đè lên Đường số lượng đơn hàng rớt mạnh từ năm 2019.
  - Biểu đồ đường Tỷ lệ chuyển đổi (`M61`) trượt dốc từ `1.13%` (2013) xuống `0.42%` (2019) và chạm đáy `0.31%–0.33%` (2021–2022).
  - Biểu đồ số lượng đơn hàng theo từng Kênh bán (`order_source`) và Thiết bị đặt hàng (`Máy tính`, `Điện thoại`, `Máy tính bảng`) qua các năm để xem kênh nào bị đứt gãy nặng nhất vào năm 2019.

### Trang 7: Chỉ báo Tồn kho (`Inventory Indicators`)
* **Mục tiêu:** Theo dõi sức khỏe kho hàng, tốc độ tiêu thụ và tình trạng đứt hàng vào cuối mỗi tháng.
* **Dải băng cảnh báo bắt buộc trên đầu trang:** *"Lưu ý: Dữ liệu tồn kho là chỉ báo xu hướng chốt vào ngày cuối tháng, hiện theo dõi 1,624 / 2,412 mẫu hàng (67.3% danh mục). Không lấy tổng lượng bán trong sổ kho để so sánh trực tiếp với sổ đơn hàng."*
* **Các nội dung hiển thị:**
  - 5 Thẻ chỉ số kho: Lượng tồn kho cuối kỳ (`M55`), Tỷ lệ đáp ứng đơn (`M54`), Tốc độ bán hết (`M52`), Số ngày đủ bán trung vị (`240 ngày`), Tổng số ngày cháy hàng (`M51`).
  - Biểu đồ xu hướng Tỷ lệ đáp ứng hàng và Tốc độ tiêu thụ qua các tháng.
  - Biểu đồ Số ngày tồn kho dự trữ (`M53 Median Cover Days`) theo từng Dòng hàng & Phân khúc.
  - Bảng danh sách các mẫu quần áo bị đứt hàng (hết sạch trong kho) nhiều ngày nhất.

### Trang 8: Dự báo & Kiểm toán Chất lượng Dữ liệu (`Forecast & Data Governance QA`)
* **Mục tiêu:** Đảm bảo tính minh bạch, chính xác tuyệt đối của số liệu và nhìn trước bức tranh 548 ngày tới.
* **Các nội dung hiển thị:**
  1. **Biểu đồ Dự báo (`M70`):** Nối liền mạch đường Doanh thu & Giá vốn lịch sử (2012–2022) với 548 ngày tương lai (`01/01/2023` → `01/07/2024`).
  2. **Bảng Kế toán Đối soát Tự động:** Đặt số liệu tính từ Sổ chi tiết đơn hàng nằm cạnh Sổ cái (`sales.csv`) và Sổ thu tiền (`payments.csv`), chứng minh **Chênh lệch = 0.00 đồng**.
  3. **Các thẻ cảnh báo ngoại lệ dữ liệu gốc:** Ghi nhận rõ có **564 đơn hàng** hợp lệ nhưng bị thiếu phiếu vận chuyển, **16 cặp sản phẩm** bị ghi trùng 2 dòng trong cùng 1 đơn, và **382 ngày** có tổng giá vốn lớn hơn doanh thu.
  4. **Bảng Từ điển Nghiệp vụ tóm tắt:** Giải thích ngắn gọn công thức từ `M01` đến `M70` ngay trên báo cáo để người xem tiện tra cứu.

---

## PHẦN 5: QUY TRÌNH 4 BƯỚC XÂY DỰNG HỆ THỐNG BÁO CÁO

Để biến 13 file dữ liệu thô thành bộ báo cáo hoàn chỉnh trên, quy trình triển khai được thực hiện qua 4 bước gọn gàng:

1. **Bước 1 — Chuẩn bị & Làm sạch Sổ sách:** Kết nối vào thư mục dữ liệu gốc, chuẩn hóa tên cột dễ hiểu, ép kiểu dữ liệu chuẩn xác (giữ mã bưu điện `zip` ở dạng chữ, mã đơn/khách/sản phẩm ở dạng số nguyên), và tắt chế độ tự động tạo lịch ngầm của phần mềm để báo cáo chạy nhẹ và nhanh.
2. **Bước 2 — Thiết lập Mạng lưới Liên kết:** Kẻ đúng 25 đường kết nối một chiều giữa 9 cuốn sổ danh bạ và 10 cuốn sổ giao dịch.
3. **Bước 3 — Lập trình Bộ công thức Tự động:** Đưa toàn bộ 70 công thức (`M01–M70`) vào hệ thống, chia sẵn vào 8 ngăn thư mục theo đúng chủ đề và định dạng sẵn dấu phẩy phân cách hàng nghìn, số thập phân và ký hiệu phần trăm (`%`).
4. **Bước 4 — Dựng Giao diện 8 Trang & Đồng bộ Bộ lọc:** Dàn trang theo kích thước chuẩn `1920 × 1080`, áp dụng tông màu hiện đại (`Fluent2`), gắn thanh menu chuyển trang và kiểm tra từng con số với Bảng nghiệm thu ở Phần 6.

---

## PHẦN 6: BẢNG ĐÁP ÁN NGHIỆM THU BẮT BUỘC (QA BENCHMARKS)

Khi mở báo cáo ở chế độ **Toàn bộ thời gian (2012–2022)** và không lọc riêng lẻ bất kỳ danh mục nào, các con số trên màn hình **bắt buộc phải khớp chính xác 100%** với bảng kiểm toán độc lập dưới đây:

| Hạng mục kiểm tra | Phạm vi tính toán | Con số Đáp án Chuẩn xác | Ý nghĩa & Nguồn đối chứng |
|---|---|---|---|
| **Quy mô Sổ giao dịch** | Toàn bộ dữ liệu | Đơn hàng: `646,945` \| Dòng chi tiết: `714,669` \| Thanh toán: `646,945` \| Giao vận: `566,067` \| Trả hàng: `39,939` \| Đánh giá: `113,551` \| Kiểm kho: `60,247` \| Ngày Web: `3,652` | Khớp 100% số dòng trong 13 file gốc |
| **`M01` Doanh số gộp** | Mọi trạng thái đơn | **`16,430,476,585.53`** | Khớp 100% tổng cột Doanh thu trong Sổ cái `sales.csv` (3,833 ngày) |
| **`M02` Tiền giảm giá** | Mọi trạng thái đơn | **`749,607,320.10`** | Chiếm `4.56%` Doanh số gộp |
| **`M03` Doanh số sau giảm giá** | Mọi trạng thái đơn | **`15,680,869,265.43`** | Khớp 100% tổng tiền thực thu trong Sổ thanh toán `payments.csv` |
| **`M05_All` Tổng Giá vốn** | Mọi trạng thái (làm tròn theo ngày) | **`14,163,450,519.17`** | Khớp 100% tổng cột Giá vốn trong Sổ cái `sales.csv` |
| **Chi tiết `M03` theo từng trạng thái đơn** | Từng trạng thái riêng biệt | Đã giao (`delivered`): **`12,518,175,957.20`** <br> Đã hủy (`cancelled`): **`1,447,013,637.43`** <br> Đã trả (`returned`): **`865,938,715.59`** <br> Đang giao (`shipped`): **`337,278,840.20`** <br> Đã trả tiền (`paid`): **`330,627,096.24`** <br> Mới tạo (`created`): **`181,835,018.77`** | Tổng 3 trạng thái hợp lệ (`delivered` + `shipped` + `returned`) = **`13,721,393,512.99`** |
| **`M24` Tiền hoàn trả** | Toàn bộ phiếu trả hàng | **`510,598,506.55`** | 100% phiếu trả hàng đều thuộc các đơn có trạng thái `returned` |
| **`M04` Doanh thu thuần (CHUẨN)** | Chỉ tính đơn hợp lệ | **`13,210,795,006.44`** | `= 13,721,393,512.99 − 510,598,506.55` |
| **`M05` Giá vốn hàng bán (CHUẨN)** | Chỉ tính đơn hợp lệ | **`12,392,176,655.41`** | Giá gốc của hàng Đã giao + Đang giao + Đã trả |
| **`M06` Lợi nhuận gộp (CHUẨN)** | Chỉ tính đơn hợp lệ | **`818,618,351.03`** | `= Doanh thu thuần (M04) − Giá vốn chuẩn (M05)` |
| **`M07` Biên lợi nhuận gộp (CHUẨN)** | Chỉ tính đơn hợp lệ | **`6.20%`** (`6.1966%`) | `= Lợi nhuận gộp (M06) / Doanh thu thuần (M04)` |
| **Hủy đơn & Trả hàng** | Toàn kỳ | Hủy đơn (`M14`): **`9.19%`** <br> Đơn trả / Đơn đã giao (`M15`): **`6.54%`** <br> Đơn trả / Tổng mọi đơn (`M15b`): **`5.59%`** <br> Món hàng trả / Món đã giao (`M25b`): **`3.99%`** | Đã kiểm chứng trên sổ đơn hàng và sổ trả hàng |
| **Khách hàng & Đánh giá** | Toàn kỳ | Khách hoạt động (`M30`): **`87,280`** <br> Tỷ lệ mua lại (`M32`): **`75.23%`** (`67,888 / 90,246` khách) <br> Số đơn/khách (`M33`): **`7.17`** <br> Điểm sao TB (`M40`): **`3.94`** \| Tỷ lệ 1–2 sao (`M41`): **`13.1%`** | Kiểm chứng hành vi mua sắm |
| **Khuyến mãi & Giá bán** | Toàn kỳ | Tỷ lệ giảm giá (`M20`): **`4.56%`** <br> Dòng đơn có KM (`M21`): **`38.66%`** <br> Thực thu so với giá mác (`M22`): **`92.86%`** <br> Dòng đơn áp chồng 2 mã KM: **`206` dòng** | Kiểm chứng chính sách giá |
| **Giao vận & Kho bãi** | Toàn kỳ | Gói hàng (`M26`): **`1.50` ngày** \| Giao hàng (`M27`): **`4.50` ngày** <br> Giao đúng hẹn <= 5 ngày (`M28`): **`41.72%`** <br> Độ phủ mẫu hàng trong kho: **`1,624` mẫu (`67.3%`)** <br> Số ngày tồn kho trung vị (`M53`): **`240` ngày** | Kiểm chứng chuỗi cung ứng |
| **Biến động Số đơn qua các năm (`M10`)** | Từng năm (2012–2022) | 2012: `32,051` \| 2013: `76,849` \| 2014: `80,645` \| **2015 (Đỉnh): `82,622`** \| 2016: `82,247` \| 2017: `76,010` \| **2018: `69,510` → 2019 (Điểm gãy): `41,601`** \| 2020: `34,881` \| **2021 (Đáy): `34,525`** \| 2022: `36,004` | Minh chứng cho Câu hỏi Sống còn ở Phần 1 |
| **Biến động Truy cập Web (`M60, M61`)** | Từng năm (2013–2022) | Lượt truy cập 2013: **`6,801,940`** → 2022: **`11,063,658`** <br> Tỷ lệ chuyển đổi (`M61`): **2013: `1.13%`** → 2019: `0.42%` → 2021: `0.31%` → **2022: `0.33%`** | Minh chứng sự sụt giảm hiệu quả chốt đơn trên Web |
| **Các ngoại lệ dữ liệu cần theo dõi** | Toàn bộ lịch sử | Đơn hợp lệ thiếu phiếu giao hàng: **`564` đơn** <br> Cặp *(Đơn hàng + Sản phẩm)* ghi trùng dòng: **`16` cặp** <br> Cặp trả hàng trùng mã đơn + mã SP: **`2` cặp** <br> Số ngày Giá vốn cao hơn Doanh thu: **`382` ngày** | Hiển thị công khai tại Trang 8 để kiểm soát chất lượng dữ liệu |