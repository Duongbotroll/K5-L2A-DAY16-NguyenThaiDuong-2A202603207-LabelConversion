# Hướng dẫn điền kết quả kỳ vọng cho ca biên thật

File: `edge_cases/expected_real.csv`. Mỗi dòng là một nhãn nguồn được chọn làm ca biên. Ảnh để xem nằm ở cột `review_image` (thư mục `work/review/`).
Box đang xét màu **hồng, nét đậm**. Các nhãn nguồn khác trong ảnh màu xám, kèm mã `ann-…` để tiện tính box hợp.

**Nguyên tắc:** kết quả kỳ vọng là **nhãn đúng** theo guideline, dựa trên **những gì bạn nhìn thấy trong ảnh** và theo `guideline/target_guideline_v1.md`, **không** theo những gì bạn đoán code sẽ ra.
Cách dễ nhất: chạy `python scripts/02b_fill_expected.py`. Script tự mở ảnh, hỏi từng câu và tự ghi CSV. Nếu sửa CSV bằng tay, đừng mở bằng Excel (dễ đổi dấu phân cách); hãy dùng VS Code.
Điền xong thì chạy `python scripts/03_lock_expected.py` rồi git commit **trước** khi chạy bước 04.

| Cột | Cách điền |
| --- | --- |
| `exp_status` | `converted`, `blocked` hoặc `review` |
| `exp_target_class` | `person`, `cyclist` hoặc `car` khi `converted`; để trống khi `blocked`/`review` |
| `exp_ignore` | `true` cho vùng đám đông (G2) hoặc box cao dưới 10 px (G3); còn lại `false` |
| `exp_x1..exp_y2` | Số nguyên pixel. Box bình thường: làm tròn các cột `src_*` (lệch 1 px vẫn được tính khớp). `cyclist`: lấy min/max của box xe và box người ngồi trên xe. `blocked`: để trống cả 4 ô. `review`: giữ box nguồn đã làm tròn. |
| `exp_note` | Một câu giải thích, ví dụ "người dắt xe, không ngồi trên xe -> person (G5)" |

Gợi ý theo loại ca:

- `crowd`: đám đông người/xe → lớp tương ứng + `ignore=true`. Đám đông xe hai bánh → `review` + `ignore=true`.
- `nguoi-xe2banh`: nhìn ảnh xem người **có ngồi trên xe** không. Có → `blocked` (đã gộp vào cyclist). Không (đi bộ, dắt xe, đứng cạnh) → `person`. Ảnh không đủ rõ để kết luận → `review`.
- `xe-2-banh`: có người ngồi trên → `cyclist` với box hợp xe + người. Không có người → `blocked`.
- `xe-tai`: pickup cỡ ô tô con → `car`. Xe tải nặng → `blocked`. Không nhìn rõ → `review`.
  Lưu ý: ở ca này, người xem nhìn ảnh có thể ra `car`/`blocked`, còn bộ chuyển đổi luôn ra `review` (G6). Lệch như vậy được đếm là "chuyển sang review", không phải "ra nhãn sai".
- `xe-buyt`: `blocked`.
- `sat-mep`: giữ box đến mép ảnh, xét lớp như bình thường.
- `nho`: box cao dưới 10 px → `ignore=true`.

Nếu một ca bị chọn nhầm (nhãn nguồn của COCO sai rõ ràng), vẫn điền theo cái đúng nhìn thấy và ghi `exp_note` "nhãn nguồn sai: …". Đó là một phát hiện tốt cho báo cáo.
