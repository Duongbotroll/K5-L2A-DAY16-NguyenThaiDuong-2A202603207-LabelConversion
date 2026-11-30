# Guideline nhãn đích DAY16-TARGET v1

Bộ dữ liệu đích (giả định của đề E): phát hiện người và phương tiện trong ảnh RGB góc nhìn đường phố, nhãn **box 2D**.
Guideline này do học viên tự định nghĩa cho PoC, lấy cảm hứng từ slide Day 16 (trang 32–34, 59) và cách KITTI xử lý `Cyclist`/`DontCare`.
Mọi thay đổi quy tắc phải tăng phiên bản (v1 → v2) và ghi vào `evidence/mapping.csv`.

## 1. Định dạng tọa độ

- `xyxy_pixel`: `x1, y1, x2, y2` là số nguyên pixel (trái, trên, phải, dưới), gốc (0,0) ở góc trên trái.
- Hợp lệ khi `0 ≤ x1 < x2 ≤ width` và `0 ≤ y1 < y2 ≤ height` (`width`, `height` là kích thước ảnh).
- Quy đổi từ COCO `[x, y, w, h]` (số thực): `x1 = floor(x)`, `y1 = floor(y)`, `x2 = ceil(x + w)`, `y2 = ceil(y + h)`, sau đó **cắt về biên ảnh**. Làm tròn ra ngoài để box không bao giờ nhỏ hơn vật thật.
- Dung sai khi đối chiếu với kết quả kỳ vọng: **±1 pixel** (`tolerance_px = 1`).

## 2. Lớp đích

| Lớp đích | Định nghĩa |
| --- | --- |
| `person` | Người đi bộ, đứng hoặc ngồi, **không** điều khiển hay ngồi trên xe hai bánh. |
| `cyclist` | Một xe hai bánh (xe đạp hoặc xe máy) **có người ngồi trên**. Một box duy nhất bao cả xe và mọi người ngồi trên xe. |
| `car` | Ô tô con: sedan, SUV, hatchback, van nhỏ. |

Ngoài phạm vi v1 (không gán nhãn): xe buýt, xe tải nặng, xe hai bánh không có người.

## 3. Quy tắc

| Mã | Quy tắc |
| --- | --- |
| G1 | Box theo **phần nhìn thấy**. Vật bị mép ảnh cắt thì box dừng ở mép (được phép chạm mép), không ngoại suy phần bị cắt. |
| G2 | Vùng **đám đông** không tách được từng cá thể (COCO `iscrowd=1`): giữ box, đặt `ignore=true`, lớp là lớp của đám đông. **Không** coi là nền. |
| G3 | Đối tượng có box cao **dưới 10 px** sau khi quy đổi: giữ box, `ignore=true` (quá nhỏ để gán ổn định). |
| G4 | `cyclist`: box là **hợp (union)** của box xe và box các người ngồi trên xe. Box người lái **không** xuất riêng thành `person`. |
| G5 | Người đứng cạnh hoặc dắt xe vẫn là `person`. Nếu chỉ dựa vào hình học mà không chắc → `review` để người xem lại. |
| G6 | COCO `truck` gộp cả pickup (thuộc `car`) và xe tải nặng (ngoài phạm vi). Nguồn không phân biệt → `review`. |
| G7 | Box rỗng hoặc nằm hoàn toàn ngoài ảnh sau khi cắt về biên → `blocked`, ghi lý do. |
| G8 | Xe buýt ngoài phạm vi v1 → `blocked`. Xe hai bánh không có người → `blocked`. Đám đông xe hai bánh → `review`. |

## 4. Trạng thái chuyển đổi

- `converted`: đã có nhãn đích (có thể kèm `ignore=true`).
- `blocked`: không đưa vào bộ đích; để trống tọa độ khi không có box áp dụng và luôn ghi `reason`.
- `review`: chưa đủ thông tin; giữ tọa độ gốc đã quy đổi, để trống `target_class`, chờ người xem.

Không xóa thầm lặng nhãn nào: mọi nhãn nguồn thuộc 6 lớp trong phạm vi đều có một dòng trạng thái.

## 5. Quy tắc nhận người lái (dùng trong cách đề xuất, có thể sai)

Một `person` (không phải đám đông) là người ngồi trên xe hai bánh `b` khi **cả ba** điều kiện đều đúng:

1. `diện tích giao(person, b) / diện tích(b) ≥ 0,30`;
2. tâm ngang của box người nằm trong khoảng `[b.x1, b.x2]`;
3. cạnh trên box người cao hơn cạnh trên box xe (`person.y1 < b.y1`).

Nếu một người thỏa điều kiện với nhiều xe thì gán vào xe có tỷ lệ giao lớn nhất. Người có tỷ lệ giao với xe trong khoảng `[0,05; 0,30)` mà không được gán → `review` (G5).
Đây là quy tắc hình học thuần túy nên có giới hạn. Các ca biên trong `edge_cases/` dùng để đo xem nó sai ở đâu.
