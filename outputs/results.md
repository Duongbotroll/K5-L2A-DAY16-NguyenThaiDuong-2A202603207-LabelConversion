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
