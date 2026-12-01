# Day 16 · Đề E · Chuyển nhãn từ nguồn ngoài

**Học viên:** Nguyễn Thái Dương · 2A202603207 · lớp L2A · **làm cá nhân** 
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
- Tài liệu định dạng của CVAT ([R23], [R28]), dùng làm căn cứ để xuất nhãn đích dạng COCO 1.0 (`outputs/proposed_coco.json`).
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
Lô đầu vào: **515 nhãn nguồn** (100 ảnh COCO + ca tự tạo). Ca biên có kết quả kỳ vọng: **28 ca thật + 16 ca tự tạo**. Đơn vị đếm: nhãn (annotation). Dung sai tọa độ ±1 px.

**Trạng thái chuyển nhãn**

| Cách | converted | trong đó ignore | blocked | review | Tổng |
| --- | --- | --- | --- | --- | --- |
| Baseline (chỉ đổi tên lớp) | 515 | 0 | 0 | 0 | 515 |
| Proposed (guideline v1) | 460 | 23 | 38 | 17 | 515 |

**Lớp đích sau khi chuyển (converted)**

| Cách | person | cyclist | car | khác |
| --- | --- | --- | --- | --- |
| Baseline | 399 | 17 | 99 | 0 |
| Proposed | 387 | 5 | 68 | 0 |

**Lỗi box (kiểm tra hình học trên mọi dòng)**

| Cách | Số dòng lỗi | box_rong | ngoai_bien_anh |
| --- | --- | --- | --- |
| Baseline | 4/515 (0.8%) | 1 | 3 |
| Proposed | 0/515 (0.0%) | 0 | 0 |

**Tỷ lệ ca biên khớp kết quả kỳ vọng**

| Loại ca | Baseline | Proposed |
| --- | --- | --- |
| box-rong | 0/1 (0.0%) | 1/1 (100.0%) |
| cho-hai-nguoi | 0/3 (0.0%) | 3/3 (100.0%) |
| crowd | 0/5 (0.0%) | 5/5 (100.0%) |
| dung-canh-xe | 1/2 (50.0%) | 1/2 (50.0%) |
| ngoai-anh | 0/1 (0.0%) | 1/1 (100.0%) |
| nguoi-lai | 0/2 (0.0%) | 2/2 (100.0%) |
| nguoi-xe2banh | 2/4 (50.0%) | 1/4 (25.0%) |
| nho | 0/5 (0.0%) | 4/5 (80.0%) |
| sat-mep | 5/5 (100.0%) | 5/5 (100.0%) |
| toa-do-am | 0/1 (0.0%) | 1/1 (100.0%) |
| toa-do-le | 1/1 (100.0%) | 1/1 (100.0%) |
| vuot-bien | 0/1 (0.0%) | 1/1 (100.0%) |
| xe-2-banh | 0/4 (0.0%) | 4/4 (100.0%) |
| xe-buyt | 0/5 (0.0%) | 5/5 (100.0%) |
| xe-tai | 0/4 (0.0%) | 1/4 (25.0%) |
| **Tổng** | **9/44 (20.5%)** | **36/44 (81.8%)** |
| Lệch do chuyển sang review (để người xem) | 0 | 5 |
| Lệch do ra nhãn sai | 35 | 3 |

Chênh lệch: +61.4 điểm phần trăm (proposed − baseline).

**Ablation – bỏ từng quy tắc của proposed (thử thách bổ sung)**

| Cấu hình | Ca biên khớp |
| --- | --- |
| full | 36/44 (81.8%) |
| without_clip | 34/44 (77.3%) |
| without_crowd | 31/44 (70.5%) |
| without_tiny | 32/44 (72.7%) |
| without_rider | 28/44 (63.6%) |
| without_truck_bus | 30/44 (68.2%) |

**Kiểm tra hai chiều** (xyxy → COCO → xyxy; xyxy → YOLO → xyxy): 477 box, lỗi COCO 0, lỗi YOLO >1px 0.

**Các ca proposed lệch kỳ vọng** (dùng cho phần phân tích lỗi)

- [SAI] `ann-190818` (nguoi-xe2banh, coco-000000050145): status: blocked ≠ converted; target_class: ∅ ≠ person; thiếu box
- [chuyển review] `ann-201781` (nguoi-xe2banh, coco-000000065350): status: review ≠ converted; target_class: ∅ ≠ person
- [chuyển review] `ann-396321` (xe-tai, coco-000000184324): status: review ≠ blocked; có box nhưng kỳ vọng không có box
- [SAI] `ann-1236007` (nguoi-xe2banh, coco-000000184324): ignore: false ≠ true
- [chuyển review] `ann-2052814` (xe-tai, coco-000000255917): status: review ≠ converted; target_class: ∅ ≠ car; ignore: false ≠ true
- [chuyển review] `ann-1369721` (xe-tai, coco-000000477227): status: review ≠ blocked; có box nhưng kỳ vọng không có box
- [SAI] `ann-497052` (nho, coco-000000562818): ignore: false ≠ true
- [chuyển review] `syn-ann-10` (dung-canh-xe, syn-05): status: review ≠ converted; target_class: ∅ ≠ person

**Ví dụ baseline lệch kỳ vọng** (tối đa 8)

- `ann-1794201` (xe-buyt): status: converted ≠ blocked; target_class: car ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-1335681` (xe-2-banh): status: converted ≠ blocked; target_class: cyclist ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-1767412` (xe-2-banh): status: converted ≠ blocked; target_class: cyclist ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-900100182923` (crowd): ignore: false ≠ true
- `ann-128370` (xe-2-banh): status: converted ≠ blocked; target_class: cyclist ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-267019` (xe-2-banh): status: converted ≠ blocked; target_class: cyclist ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-396321` (xe-tai): status: converted ≠ blocked; target_class: car ≠ ∅; có box nhưng kỳ vọng không có box
- `ann-1236007` (nguoi-xe2banh): ignore: false ≠ true

Ảnh chồng box: `evidence/overlays/` (chỉ ảnh có `share_allowed=yes`). Số liệu đầy đủ: `outputs/metrics.json`.
<!-- AUTO-RESULTS:END -->

### Phân tích lỗi và bước tiếp theo

**Giới hạn đã biết (ca tự tạo `syn-ann-10`, loại `dung-canh-xe`).** Một người đứng cạnh chiếc xe đạp đang đỗ, box người chạm phần xe khoảng 12,5% diện tích xe. Quy tắc hình học không biết người có đang lái hay không, nên proposed đưa nhãn sang `review`. Kỳ vọng theo guideline là `person`. Baseline tình cờ đúng ở ca này. Nguyên nhân: chỉ dựa vào chồng lấn box thì không suy ra được quan hệ "đang ngồi trên xe". Hướng xử lý:
1. Thêm điều kiện về vị trí hông hoặc chân so với yên xe, dùng keypoint của COCO.
2. Để người xem xử lý hàng `review`, chỉ tốn công cho ca không chắc.
3. Đo tỷ lệ `review` thực sự là `person` trên các ca thật để chỉnh ngưỡng (phiên bản v2, không sửa v1).

**Tổng quan ca lệch.** Proposed khớp 36/44 ca biên (baseline 9/44). Có 8 ca proposed lệch kỳ vọng: 5 ca *chuyển sang review* và 3 ca *ra nhãn sai*.
- 5 ca review là lỗi an toàn nhưng tốn công người xem. Gồm 3 xe `truck` (`ann-396321`, `ann-1369721`, `ann-2052814`): người xem nhìn ảnh phân biệt được xe tải nặng hay pickup, còn bộ chuyển đổi chỉ đọc nhãn nguồn nên luôn chuyển `review` (G6). Thêm 2 ca người có box chồng lên xe hai bánh mà không ngồi trên xe: người trượt ván `ann-201781` và ca tự tạo `syn-ann-10` (G5).
- 3 ca ra nhãn sai được phân tích dưới đây.

**Ca sai 1: `ann-190818` (loại `nguoi-xe2banh`, ảnh `coco-000000050145`).** Ảnh chụp một người đàn ông đứng thẳng, chân chạm đất, một tay giữ chiếc xe đạp. Người xem xác định đây là `person` (G5). Proposed lại coi là người lái: nhãn bị đưa sang `blocked` và gộp vào box `cyclist` của xe đạp. Hậu quả là mất một nhãn `person` đúng và sinh thêm một `cyclist` sai; baseline tình cờ đúng ở ca này. Nguyên nhân: quy tắc người lái (mục 5 của guideline) thuần hình học, mà người đứng sát và giữ xe thỏa cả ba điều kiện (phủ ≥30% box xe, tâm nằm trong bề ngang xe, đầu cao hơn xe). Đây là lỗi tự tin, nguy hiểm hơn `review`. Hướng sửa v2: dùng keypoint COCO để xét hông và chân so với yên xe; khi chân chạm đất cạnh bánh xe thì chuyển `review` thay vì gộp. Ảnh chồng box của ca này không đưa vào repo vì ảnh gốc theo giấy phép ND; bản xem riêng nằm ở `work/overlays_private/`.

**Ca sai 2: `ann-497052` (loại `nho`, ảnh `coco-000000562818`, người trượt tuyết ở xa).** Box nguồn cao dưới 10 px nên kỳ vọng là `ignore=true` (G3), nhưng proposed để `ignore=false`. Nguyên nhân: ngưỡng G3 được so *sau* bước quy đổi tọa độ làm tròn ra ngoài (floor/ceil), nên box cao khoảng 9 px bị nới thành 10–11 px và vượt ngưỡng. Đây là lỗi do hai quy tắc tương tác, không lộ ra khi test từng quy tắc riêng lẻ. Hướng sửa v2: so ngưỡng trên chiều cao gốc `h` của nhãn nguồn, hoặc ghi rõ trong guideline rằng ngưỡng áp cho box sau làm tròn.

**Ca sai 3: `ann-1236007`, lỗi nằm ở chính bộ kỳ vọng.** Người đứng sau dãy xe đạp ở Paris cao khoảng 57 px và không phải đám đông, nhưng kỳ vọng lại ghi `ignore=true` do người chấm gõ nhầm khi điền. Ca `ann-2052814` cũng bị ghi nhầm `ignore=true` theo cách tương tự. Vì kỳ vọng đã được chốt (`edge_cases/LOCK.txt`, commit `73a3911`) trước khi chạy so sánh, hai ca này được giữ nguyên, không sửa sau khi xem kết quả. Nếu bỏ lỗi điền ở `ann-1236007`, proposed đạt 37/44. Bài học: bộ kỳ vọng cũng cần một người thứ hai kiểm tra chéo trước khi chốt.

**Bước tiếp theo:**
- Nhập `outputs/proposed_coco.json` vào CVAT để kiểm thêm bằng mắt.
- Chuyển vùng ignore sang thuộc tính riêng nếu công cụ đánh giá của dự án hỗ trợ.
- Tách `truck` bằng tỷ lệ kích thước box hoặc nhờ người gán lại.
- Thêm KITTI (có `DontCare`, `Van`, `Person_sitting`) làm nguồn thứ hai.

### Demo và đóng góp

- **Đóng góp:** làm cá nhân. Nguyễn Thái Dương làm toàn bộ: guideline v1, bộ chuyển đổi, chọn và điền kết quả kỳ vọng cho ca biên, kiểm quyền dữ liệu, đánh giá và báo cáo. Có dùng coding agent hỗ trợ viết mã; mọi quy tắc và phép đo được học viên tự giải thích khi demo.
- **Bước demo:** chạy lại `04_convert.py` + `05_evaluate.py` (số liệu phải giống hệt); mở `evidence/overlays/case_nguoi-lai_syn-ann-07_syn-04.jpg` để so baseline với proposed; giải thích ca sai thật `ann-190818` (quy tắc người lái bị đánh lừa; chỉ mô tả bằng lời vì ảnh gốc giấy phép ND) và lỗi tương tác giữa làm tròn và ngưỡng G3 ở `ann-497052`.
- **Thử thách bổ sung:**
  - ablation bỏ từng quy tắc (bảng trong phần kết quả): quy tắc người lái đóng góp nhiều nhất (bỏ đi còn 28/44), sau đó là truck/bus (30/44), crowd (31/44), box nhỏ (32/44) và cắt biên (34/44); mọi quy tắc đều có ích;
  - kiểm tra chuyển đổi hai chiều xyxy ↔ COCO ↔ YOLO (`outputs/roundtrip.json`);
  - xuất COCO JSON (`outputs/proposed_coco.json`) để nhập CVAT; chưa nhập thử trong buổi lab.