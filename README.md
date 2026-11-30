# Day 16 · Đề E · Chuyển nhãn từ nguồn ngoài

**Học viên:** Nguyễn Thái Dương · 2A202603207 · lớp L2A · **làm cá nhân** (đã được Lab Coach đồng ý)
**Bài toán:** chuyển nhãn box của COCO 2017 sang guideline đích tự định nghĩa `DAY16-TARGET v1` (`person`, `cyclist`, `car`). So sánh cách **chỉ đổi tên lớp** (baseline) với cách **ánh xạ theo guideline** (proposed). Đánh giá cả hình học box lẫn ý nghĩa nhãn.

| Thành phần | Vị trí |
| --- | --- |
| Cấu hình thử nghiệm | `submission.json` |
| Guideline đích | `guideline/target_guideline_v1.md` |
| Sổ nguồn và quyền | `data_manifest.csv` |
| Bảng ánh xạ lớp | `evidence/mapping.csv` |
| Nhãn baseline / proposed / kỳ vọng | `evidence/annotations.csv` |
| Ca biên (tự tạo + thật) và mã chốt | `edge_cases/` |
| Ảnh chồng box được phép chia sẻ | `evidence/overlays/` (ghi công: `ATTRIBUTION.md`) |
| Chỉ số, ablation, round-trip, COCO JSON cho CVAT | `outputs/` |
| Mã nguồn | `src/day16/`, `scripts/`, `tests/` |
| Đề bài gốc | `docs/DE_BAI_E_goc.md` |

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

**Phạm vi.** Dự án giả định cần nhãn box cho `person`, `cyclist`, `car` trong ảnh đường phố. Nguồn ngoài là COCO 2017. Tên lớp, cách vẽ box và tọa độ của COCO khác với guideline của dự án. Chỉ xét 6 lớp nguồn liên quan: `person`, `bicycle`, `motorcycle`, `car`, `truck`, `bus`.

**Giả thuyết.** Nếu chỉ đổi tên lớp thì vẫn ra đủ số box, nhưng nội dung sai ở các ca biên:
1. Vùng đám đông (`iscrowd`) bị biến thành đối tượng thường.
2. Người lái bị tách khỏi xe, trong khi `cyclist` cần một box bao cả người và xe.
3. Xe buýt và xe tải bị nhét vào `car`.
4. Box vượt biên ảnh do làm tròn.

Ánh xạ theo guideline sẽ khớp kết quả kỳ vọng của các ca biên nhiều hơn và không sinh lỗi hình học. Theo rubric, điểm không phụ thuộc vào việc proposed thắng hay thua. Mục tiêu là đo trung thực.

**Tài liệu đã đọc.**
- Lin và cộng sự, *Microsoft COCO: Common Objects in Context*, ECCV 2014, cùng trang mô tả định dạng dữ liệu COCO ([R19], [R25]). Box COCO là `[x, y, w, h]` số thực; `iscrowd=1` đánh dấu một nhóm đối tượng không tách được, và công cụ đánh giá của COCO bỏ qua vùng này thay vì tính là nền. Đây là căn cứ cho quy tắc G2.
- KITTI object devkit ([R13]): lớp `Cyclist` là người đi xe đạp kèm xe; vùng `DontCare` là vùng không gán nhãn, không tính là nền. Đây là căn cứ cho G4 và cách giữ vùng ignore.
- Tài liệu định dạng của CVAT ([R23], [R28]), dùng để xuất nhãn đích dạng COCO 1.0 và nhập thử.
- Slide Day 16 trang 32–34: đổi tọa độ và đổi tên lớp là hai việc khác nhau; cần kiểm tra cấu trúc, hình học, ý nghĩa và kiểm bằng mắt; không biến vùng chưa gán nhãn thành nền.

**Lý do chọn phương pháp.** Bài toán là quy tắc nghiệp vụ, không phải học máy. Vì vậy proposed là bộ quy tắc tất định, có phiên bản và có lý do cho từng quyết định. Phần duy nhất mang tính suy đoán là quy tắc hình học nhận người lái, và nó được đo riêng bằng ca biên và ablation.

### Dữ liệu và quyền sử dụng

- **Nguồn:** COCO 2017 val (`instances_val2017.json`). Lấy **100 ảnh** bằng `random.Random(16).sample` trong các ảnh có ít nhất một nhãn thuộc 6 lớp nguồn (`scripts/00_fetch_coco.py`). Không dùng FiftyOne, không cần GPU.
- **Ca biên tự tạo:** 16 nhãn trên 8 "ảnh" ảo kích thước 640×480 (`edge_cases/synthetic_cases.csv`). Chúng kiểm các ca hiếm gặp trong COCO: box vượt biên, tọa độ âm, box rộng 0 px, xe chở hai người, người đứng cạnh xe. Đây là dữ liệu tự tạo, không phải dữ liệu thật.
- **Chia tập:** không huấn luyện nên không có train/test. Baseline và proposed chạy trên **cùng toàn bộ nhãn đầu vào**. Ca biên thật được chọn **chỉ từ nhãn nguồn** bằng quy tắc cố định (`scripts/02_select_edge_cases.py`, tối đa 4 ca cho mỗi loại, seed 16). Kết quả kỳ vọng được **chốt trước** khi chạy bộ chuyển đổi (`edge_cases/LOCK.txt` + git commit).
- **Quyền dữ liệu:** nhãn COCO theo CC BY 4.0. Ảnh thuộc tác giả trên Flickr, mỗi ảnh một giấy phép, được ghi trong cột `license_ref` của manifest. Mục đích dùng: lab phi thương mại. Quy tắc chia sẻ ảnh chồng box (là bản phái sinh):

  | Giấy phép ảnh | `rights_status` | `share_allowed` |
  | --- | --- | --- |
  | CC BY, BY-SA, BY-NC, BY-NC-SA; tác phẩm Chính phủ Mỹ | allowed | yes (ghi công; SA chia sẻ cùng giấy phép) |
  | CC BY-ND, BY-NC-ND | allowed | **no** (không chia sẻ bản phái sinh) |
  | Flickr Commons "No known copyright restrictions" | allowed | review |
  | Không xác định | review → `excluded` | review |

  Ảnh gốc **không** được commit (`data/` nằm trong `.gitignore`). Chỉ ảnh chồng box của mẫu `share_allowed=yes` được đưa vào `evidence/overlays/`, kèm `ATTRIBUTION.md`.
- **Mô hình:** không dùng mô hình nào nên không có điều khoản trọng số cần kiểm.
- **Giới hạn:**
  - COCO là ảnh đời thường trên Flickr, không phải ảnh camera xe, nên có khác biệt miền (domain gap) với dữ liệu dự án.
  - Metadata COCO không có tên tác giả, nên phần ghi công chỉ dẫn link ảnh và giấy phép.
  - COCO không có mã cảnh hay chuyến (`group_id=unknown`).
  - Lớp `truck` của COCO không phân biệt pickup với xe tải nặng.

### Cài đặt và chạy lại

Môi trường: Python ≥ 3.10, chỉ cần `pillow` (và `pytest` để chạy test). Đã chạy trên Windows (PowerShell), cũng chạy được trên Linux, Codespaces hoặc Colab; không cần GPU. Phiên bản thực tế ghi trong `outputs/env.txt`.

```bash
python -m pip install -r requirements.txt
python scripts/env_info.py                            # ghi phiên bản Python/thư viện -> outputs/env.txt
python -m pytest -q                                   # unit test + chạy thử toàn bộ pipeline trên dữ liệu giả lập
python scripts/00_fetch_coco.py --n 100 --seed 16     # tải nhãn COCO val (~241 MB, một lần) + 100 ảnh
python scripts/01_build_manifest.py                   # data_manifest.csv
python scripts/02_select_edge_cases.py                # chọn ca biên thật + ảnh xem trong work/review/
python scripts/02b_fill_expected.py                   # điền kết quả kỳ vọng từng ca (xem docs/HUONG_DAN_DIEN_KY_VONG.md)
python scripts/03_lock_expected.py                    # chốt kỳ vọng, rồi git commit ngay
python scripts/04_convert.py                          # evidence/annotations.csv, mapping.csv, outputs/proposed_coco.json
python scripts/05_evaluate.py                         # chỉ số + ablation, tự chèn vào README
python scripts/06_overlays.py                         # ảnh chồng box
python scripts/07_validate_submission.py              # tự kiểm bài nộp theo README đề E
```

**Bước chạy lại khi demo:** `python scripts/04_convert.py` rồi `python scripts/05_evaluate.py`. Kết quả tất định, nên bảng số liệu phải giống hệt bảng bên dưới. Nếu sửa một ô trong `edge_cases/expected_real.csv`, bước 04 sẽ dừng vì mã băm khác `LOCK.txt`; đó là bằng chứng kỳ vọng không bị chỉnh theo kết quả.

### Đối chứng và kết quả

- **Đối chứng:** baseline chỉ đổi tên lớp theo bảng tên gần nhất, làm tròn tọa độ và không cắt biên.
- **Điều kiện so sánh:** cùng lô nhãn đầu vào, cùng kết quả kỳ vọng đã chốt, cùng dung sai ±1 px.
- **Đơn vị đếm:** nhãn (annotation).
- **Ca khớp kỳ vọng:** `status`, `target_class` và `ignore` trùng hoàn toàn; tọa độ lệch không quá 1 px (hoặc cả hai cùng không có box).
- **Kết quả kỳ vọng** là nhãn đúng theo guideline mà người xem xác định từ ảnh. `review` chỉ dùng khi chính người xem cũng không kết luận được. Ca lệch được tách làm hai loại: *chuyển sang review* (an toàn, tốn công người xem) và *ra nhãn sai* (nguy hiểm hơn).

<!-- AUTO-RESULTS:START -->
_(Chưa chạy. `scripts/05_evaluate.py` sẽ tự điền phần này.)_
<!-- AUTO-RESULTS:END -->

### Phân tích lỗi và bước tiếp theo

**Giới hạn đã biết (ca tự tạo `syn-ann-10`, loại `dung-canh-xe`).** Một người đứng cạnh chiếc xe đạp đang đỗ, box người chạm phần xe khoảng 12,5% diện tích xe. Quy tắc hình học không biết người có đang lái hay không, nên proposed đưa nhãn sang `review`. Kỳ vọng theo guideline là `person`. Baseline tình cờ đúng ở ca này. Nguyên nhân: chỉ dựa vào chồng lấn box thì không suy ra được quan hệ "đang ngồi trên xe". Hướng xử lý:
1. Thêm điều kiện về vị trí hông hoặc chân so với yên xe, dùng keypoint của COCO.
2. Để người xem xử lý hàng `review`, chỉ tốn công cho ca không chắc.
3. Đo tỷ lệ `review` thực sự là `person` trên các ca thật để chỉnh ngưỡng (phiên bản v2, không sửa v1).

**Ca thật lệch kỳ vọng.** TODO: sau khi chạy, chọn ít nhất một dòng trong danh sách "Các ca proposed lệch kỳ vọng" ở trên. Mở ảnh `evidence/overlays/case_*` tương ứng, rồi viết 3–4 câu: chuyện gì xảy ra, quy tắc nào gây ra, sửa thế nào.

**Bước tiếp theo:**
- Nhập `outputs/proposed_coco.json` vào CVAT để kiểm thêm bằng mắt.
- Chuyển vùng ignore sang thuộc tính riêng nếu công cụ đánh giá của dự án hỗ trợ.
- Tách `truck` bằng tỷ lệ kích thước box hoặc nhờ người gán lại.
- Thêm KITTI (có `DontCare`, `Van`, `Person_sitting`) làm nguồn thứ hai.

### Demo và đóng góp

- **Đóng góp:** làm cá nhân. Nguyễn Thái Dương làm toàn bộ: guideline v1, bộ chuyển đổi, chọn và điền kết quả kỳ vọng cho ca biên, kiểm quyền dữ liệu, đánh giá và báo cáo. Có dùng coding agent hỗ trợ viết mã; mọi quy tắc và phép đo được học viên tự giải thích khi demo.
- **Bước demo:** chạy lại `04_convert.py` + `05_evaluate.py`; mở `evidence/overlays/case_nguoi-lai_syn-ann-07_syn-04.jpg` để so baseline với proposed; giải thích ca sai `syn-ann-10`.
- **Thử thách bổ sung:**
  - ablation bỏ từng quy tắc (bảng trong phần kết quả);
  - kiểm tra chuyển đổi hai chiều xyxy ↔ COCO ↔ YOLO (`outputs/roundtrip.json`);
  - xuất COCO JSON để nhập CVAT. TODO: nếu đã nhập thử vào CVAT, thêm ảnh chụp màn hình vào `evidence/` và ghi một dòng kết quả ở đây.
