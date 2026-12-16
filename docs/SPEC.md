# Gunpla Inverse — 범용 건프라 역설계 플랫폼 명세서 (SPEC)

> **문서 성격**: 본 문서는 `gunpla_inverse` 프로젝트의 전 생애주기에 걸쳐 유지되는 장기 기준 문서(Source of Truth)입니다. 개별 마일스톤의 상세 실행 계획은 별도의 구현 계획서(`plan.md`)에서 다루며, 모든 구현은 본 명세의 아키텍처 원칙과 출력 계약을 준수해야 합니다.

---

## 1. 비전 및 프로젝트 목표

### 1.1 궁극적 목표
**달롱넷(Dalong.net) DB에 등재된 모든 등급(HG, RG, MG, PG, EG, SD, FM 등)의 건담 프라모델**을 조립설명서·런너·완성 사진 정보로부터 Blender 기반의 **실제 조립 가능한 3D 런너(스프루/게이트) 및 개별 부품**으로 역설계하고, 이를 디지털 가동·웹 배포·조립 영상 제작에 즉시 활용할 수 있는 범용 플랫폼을 구축합니다.

### 1.2 핵심 설계 원칙
1. **킷 비종속 코어 (Zero Kit-Specific Python Code)**
   - 특정 기체나 부품의 형상을 파이썬 코드에 하드코딩하지 않습니다.
   - 코어 엔진은 임의의 선언적 JSON 블루프린트를 입력받아 메쉬·결합부·런너·조립 애니메이션·리깅·영상까지 일관되게 컴파일합니다.
2. **반다이 표준 규격의 자산화 (Standard Library Reuse)**
   - 반다이 프라모델이 수백 개 킷에 걸쳐 재사용하는 공용 폴리캡(`PC-123+`, `PC-001`, `PC-002` 등), 스냅핏 핀/소켓, 볼조인트, 3mm 액션베이스 홀, 표준 성형색을 공용 라이브러리로 축적하여 킷 확장 비용을 지속적으로 낮춥니다.
3. **실제 조립 구조의 기계적 충실도 (Mechanical Fidelity)**
   - 외형만 흉내 낸 단일 덩어리(Solid Statue)가 아니라, 실제 런너 분할·게이트 연결·내부 스냅핏 핀/보스·폴리캡 결합·좌우/전후 파츠 분할선·관절 가동 축을 충실히 재현합니다.
4. **하이브리드 역설계 (CV Calibration + Parametric Generation)**
   - 저해상도·고해상도 웹 스캔(구형 2000년대 초반 리뷰 ~ 최신 리뷰) 편차를 흡수하기 위해, CV는 패널 분할·치수 비례 보정·참조 시트 정렬을 담당하고, 최종 3D 지오메트리는 파라메트릭 DSL로 깨끗하고 결정론적으로 생성합니다.

---

## 2. 3대 핵심 어플리케이션 및 출력 계약

플랫폼에서 컴파일된 모든 킷/서브어셈블리는 아래 3가지 어플리케이션을 1급 시민(First-Class Target)으로 지원해야 합니다.

### 2.1 어플리케이션 1: 실제 건프라 가동 (Rigging-Based Articulation)
- **목적**: 조립 완료된 디지털 건프라를 Blender 및 3D 엔진에서 실제 프라모델과 동일한 관절 구조와 가동 범위로 포징·시뮬레이션합니다.
- **필수 요구사항**:
  - **강체 본 페어런팅 (Rigid Bone Parenting)**: 플라스틱 파츠에 스키닝 변형(Mesh Deformation)이 발생하지 않도록 모든 부품은 해당 관절 본에 강체로 결합되어야 합니다.
  - **반다이 관절 유형 표준 지원**:
    - `fixed`: 스냅핏 고정 결합 (본 미생성, 부모 부품에 강체 귀속)
    - `ball`: 볼조인트 / 폴리캡 볼 소켓 (Pitch/Yaw/Roll 3축 회전 제한)
    - `hinge`: 단일 축 핀/C형 관절 (1축 회전 제한)
    - `double_hinge`: 무릎/팔꿈치 2중 관절 (연동 2축 회전 제한)
    - `swivel`: 회전 축(상완·허벅지·손목 롤 회전)
    - `slider`: 인출식 어깨/고관절/장갑 슬라이드 기믹 (선형 이동 제한)
  - **본 명명 규약**: `JNT_<sub_assembly>_<joint_name>` (예: `JNT_head_neck`, `JNT_arm_l_elbow_upper`)
  - **표준 산출물**: `outputs/<grade>/<kit_id>/<target>.blend` (정리된 컬렉션 + Armature + Rotation/Location Limit Constraints)

### 2.2 어플리케이션 2: 웹사이트 배포 (Web-Ready 3D Distribution)
- **목적**: 역설계된 런너·부품·조립 과정·가동 모델을 웹 브라우저에서 누구나 탐색하고 조작할 수 있는 인터랙티브 3D 웹 서비스로 배포합니다.
- **필수 요구사항**:
  - **웹 최적화 glTF 2.0 (`.glb`)**:
    - 표준 PBR Metallic-Roughness 머티리얼 사용 (웹 GPU/WebGL 호환)
    - 모든 씬 노드는 프론트엔드에서 프로그래밍 방식으로 탐색 가능하도록 표준 접두사 사용:
      - 부품 노드: `PART_<part_id>` (예: `PART_A12`, `PART_PC3`)
      - 런너 노드: `RUNNER_<runner_id>` (예: `RUNNER_A`, `RUNNER_PC123P`)
      - 커넥터 마커: `CONN_<part_id>_<connector_id>`
      - 관절 본/피벗: `JNT_<sub_assembly>_<joint_name>`
    - **분리된 NLA 애니메이션 클립 계약**:
      1. `01_Runner_To_Exploded`: 런너 부착 상태 → 게이트 분리 → 분해도 전개
      2. `02_Step_Assembly`: 공식 매뉴얼 순서에 따른 단계별 스냅핏 조립
      3. `03_Joint_Articulation`: 모든 가동 관절의 대표 가동 시연
  - **동반 메타데이터 (`web_manifest.json`)**:
    - 킷 기본 정보(등급, 코드, 기체명, 스케일, 달롱넷 출처 링크)
    - 런너 목록 및 색상/부품 매핑
    - 부품 카탈로그(`part_id`, 표시명, 소속 런너, 성형색 Hex, glTF 노드명)
    - 조립 스텝 타임라인(`step_index`, 매뉴얼 참조, 시작/종료 프레임 및 초, 결합 부모/자식 부품 ID, 안내 문구)
    - 관절 제어 스펙(`bone_name`, `joint_type`, 축별 최소/최대 가동각)
  - **참조 웹 뷰어 규격**:
    - 런너 뷰 / 분해도 / 단계별 조립 스크러빙 / 자유 관절 포징 모드 전환
    - 부품 클릭·선택 시 반다이 부품 번호 및 소속 런너 하이라이트
    - `web_manifest.json` 기반 동적 관절 슬라이더 자동 생성

### 2.3 어플리케이션 3: 건프라 조립 영상 제작 (Video Instruction Manual)
- **목적**: 정적인 종이 조립설명서를 대체하는 **자동 생성 3D 영상 조립설명서**를 제작합니다.
- **필수 요구사항**:
  - **자동 카메라 디렉팅**:
    - 각 `AssemblyStepSpec`의 대상 부품 바운딩 박스와 `insertion_axis`를 분석하여 결합 방향이 가려지지 않는 최적의 아이소메트릭/클로즈업 카메라 궤적을 자동 계산합니다.
    - 기본 샷 시퀀스: `런너 전체 전경` → `대상 부품 게이트 분리 추적` → `단계별 스냅핏 결합 클로즈업` → `완성 턴테이블 및 관절 가동 쇼케이스`.
  - **스튜디오 표준 룩**: 중립 스튜디오 3점 조명 + 무이음 사이클로라마 배경으로 플라스틱 단차와 패널라인이 또렷하게 보이도록 구성합니다.
  - **매뉴얼 HUD 오버레이 규격**:
    - 상단: 킷 등급/기체명 + 현재 스텝 배지 (`STEP 01 / 06`)
    - 중앙 하단/측면: 현재 결합 부품 ID 콜아웃 (`B-1 + B-2 → Head Helmet`) 및 결합 설명
    - 하단: 전체 조립 진행률 바
  - **표준 산출물**:
    - `outputs/<grade>/<kit_id>/<target>_manual.mp4` (H.264, 30fps 표준)
    - `outputs/<grade>/<kit_id>/video_script.json` (타임스탬프, 스텝별 자막/부품 ID, 카메라 샷 로그 — 외부 편집기/자막(SRT) 연동용)

---

## 3. 3계층 시스템 아키텍처

```mermaid
flowchart TD
    subgraph External["달롱넷 DB (HG / RG / MG / PG / EG / SD / FM)"]
        SRC["달롱넷 리뷰·정보 페이지 및 등급 카탈로그"]
    end

    subgraph L1["Layer 1: 킷 비종속 코어 엔진 (src/)"]
        ING["Ingest: 전 등급·구형/신형 정규화 수집기"]
        VIS["Vision: CV 패널 분할·스케일 보정·참조 시트"]
        SCH["Schema: Pydantic v2 검증 및 라이브러리 병합기"]
        GEO["Geometry Compiler: JSON DSL -> bmesh 컴파일러"]
        JNR["Joinery & Runner Engine: 스냅핏·폴리캡·스프루/게이트"]
        ASM["Assembler & Rig Compiler: 조립 그래프 -> 애니메이션 + Armature"]
        DIR["Video Director: 자동 카메라·조명·HUD 영상 합성"]
        VAL["Validator: 토폴로지·정합·기구학·번들 자동 검증"]
    end

    subgraph L2["Layer 2: 반다이 표준 공용 라이브러리 (data/library/)"]
        MAT["materials.json (표준 성형색/재질)"]
        JPR["joinery_presets.json (표준 핀/소켓/게이트)"]
        PC["polycaps/*.json (PC-123+, PC-001, PC-002 ...)"]
        STD["common_parts/*.json (공용 빔사벨, 3mm 스탠드 조인트 등)"]
    end

    subgraph L3["Layer 3: 킷별 선언적 블루프린트 (data/kits/<grade>/<kit_id>/)"]
        BP["kit.json + sub_assemblies/*.json (순수 선언적 데이터)"]
    end

    subgraph Outputs["3대 어플리케이션 산출물 (outputs/<grade>/<kit_id>/)"]
        O1["App 1: *.blend (강체 관절 리깅 마스터)"]
        O2["App 2: *.glb + web_manifest.json + Web Viewer"]
        O3["App 3: *_manual.mp4 + video_script.json + renders/"]
    end

    SRC --> ING --> VIS
    VIS -->|"보정 치수 & 참조 플레이트"| BP
    MAT & JPR & PC & STD --> SCH
    BP --> SCH --> GEO --> JNR --> ASM
    ASM --> VAL
    ASM --> O1
    ASM --> O2
    ASM --> DIR --> O3
```

### 3.1 디렉토리 구조 규약
```text
gunpla_inverse/
├── docs/
│   └── SPEC.md                        # 본 프로젝트 장기 명세서
├── data/
│   ├── library/                       # Layer 2: 반다이 표준 공용 라이브러리
│   │   ├── grade_scales.json          # 등급별 축척 및 기본 스케일 규칙
│   │   ├── materials.json             # 표준 PS/ABS/PE/Clear/Foil 재질 팔레트
│   │   ├── joinery_presets.json       # 표준 핀·소켓·볼조인트·게이트 프리셋
│   │   └── polycaps/                  # 공용 폴리캡 런너 규격 (pc_123_plus.json 등)
│   ├── kits/                          # Layer 3: 킷별 선언적 JSON 블루프린트 (Git 추적)
│   │   └── <grade>/<kit_id>/          # 예: hg/h191/, hg/h40/, rg/rg01/, mg/m163/
│   ├── raw/                           # 달롱넷 원본 캐시 (Git 미추적)
│   └── processed/                     # CV 보정 메트릭 및 크롭 참조 플레이트 (Git 미추적)
├── src/                               # Layer 1: 킷 비종속 코어 엔진
│   ├── ingest/                        # 달롱넷 수집기 및 카탈로그 파서
│   ├── vision/                        # CV 매뉴얼 패널 분할 및 치수 캘리브레이션
│   ├── schema/                        # Pydantic 데이터 모델 및 라이브러리 리졸버
│   ├── blender_gen/                   # Blender compat, materials, joinery, geometry_compiler, assembler, video_director, exporter
│   ├── validation/                    # 자동 기하·정합·기구학·시각 유사도 검증기
│   ├── web/                           # 참조 Three.js 인터랙티브 웹 뷰어
│   └── cli/                           # 통합 오케스트레이터 CLI
├── outputs/                           # 빌드 산출물 .blend/.glb/.mp4/renders (Git 미추적)
└── tests/                             # 자동화 테스트 스위트
```

---

## 4. 좌표계, 스케일 및 반다이 기계 규격 표준

### 4.1 등급별 축척 매핑
| 등급 코드 (`grade`) | 대표 라인업 | 표준 축척 | 18.0m 기준 전고 (`mm`) |
| :--- | :--- | :--- | :--- |
| `hg` / `rg` / `eg` | HGUC, HGCE, RG, EG | `1/144` | `125.0 mm` |
| `mg` / `fm` / `re` | MG, Full Mechanics, RE/100 | `1/100` | `180.0 mm` |
| `pg` | Perfect Grade | `1/60` | `300.0 mm` |
| `sd` | SD, BB전사, MGSD | Non-scale (킷별 명시) | 킷 메타데이터 기준 |

### 4.2 3D 공간 좌표 규약
- **단위**: `1.0 Blender Unit = 1.0 mm` (`scene.unit_settings.scale_length = 0.001`, `length_unit = 'MILLIMETERS'`).
- **축 방향**: Blender 오른손 Z-Up 좌표계
  - `+Z`: 상단 (머리 방향)
  - `-Y`: 정면 (기체가 바라보는 방향)
  - `+X`: 기체의 왼쪽 (정면 뷰 기준 오른쪽)
- **원점 규칙**:
  - 전신 조립 시: 양발 바닥 중앙 접지면 `(0, 0, 0)`
  - 개별 서브어셈블리 단독 빌드 시: 루트 부품(예: 헤드 코어 또는 목 관절 기준점)을 `(0, 0, 0)`에 배치

### 4.3 반다이 표준 결합부 및 런너 치수 기준
| 요소 | 표준 치수 (1/144 기준) | 비고 |
| :--- | :--- | :--- |
| 소형 스냅핏 핀 (`snap_peg_2mm`) | Ø`2.0 mm`, 끝단 모따기 `0.25 mm × 45°` | 헤드·장갑 분할부 |
| 구조/관절 핀 (`snap_peg_3mm`) | Ø`3.0 mm`, 끝단 모따기 `0.30 mm × 45°` | 동체·팔다리·백팩·액션베이스 |
| 리시버 보스 (`snap_socket_*`) | 내경 = 핀 Ø + `clearance_mm`, 벽 두께 `0.8 mm` | 보강 리브 선택 옵션 |
| 폴리캡 볼 소켓 (`polycap_socket_4mm`) | 볼 캐비티 Ø`4.0 mm`, 목 축 Ø`3.0 mm` | `PC-002`, `PC-123+` 등 공용 규격 |
| 런너 외곽 프레임 | 원통 Ø`3.0 mm`, 모서리 라운드 | 런너 식별 태그 판 포함 |
| 런너 내부 서브 레일 | 원통 Ø`2.0 mm` | 다색 런너(System Injection) 색상 경계 지원 |
| 테이퍼드 사이드 게이트 | 레일 측 `1.2 mm` → 부품 접점 `0.5 mm` | 부품의 `gate_*` 커넥터와 0.05mm 이내 정합 |

> **공차 프로파일 확장성**: `clearance_mm`는 전역 프로파일(`digital = 0.06 mm`, 향후 실물 출력 확장 시 `sla = 0.15 mm`, `fdm = 0.25 mm`)로 일괄 오버라이드 가능하도록 설계합니다.

---

## 5. 데이터 파이프라인 및 핵심 스키마 계약

### 5.1 Stage A — 달롱넷 수집 계약 (`asset_index.json`)
- **지원 입력**:
  - 임의의 달롱넷 킷 URL (`https://www.dalong.net/reviews/<grade>/<kit_id>/<kit_id>_p.htm`, `_i.htm`, `_e.htm`, `_j.htm`)
  - 또는 축약 인자 (`--grade <grade> --kit <kit_id>`)
- **페이지 정규화**:
  - 구형 페이지(통합 런너 사진 1장, 소규모 매뉴얼 스캔)와 신형 페이지(섹션 `#bo` 박스오픈, `#m` 고해상도 매뉴얼, `#r` 개별 런너 사진 `r01/r02/...`, `#pa` 부위별 부품 배치 사진 `j_head/j_body/...`, 호일/데칼 스캔)를 동일한 JSON 구조로 정규화합니다. 확장자 대소문자(`.jpg`/`.JPG`/`.png`)는 무관하게 파싱합니다.
  - 분류 카테고리: `boxart`, `box_open_photos[]`, `manual_pages[]`, `runner_photos[]`, `part_layout_photos[]`, `decal_photos[]`, `review_photos[]`, `special_book_pages[]`.

### 5.2 Stage B — CV 참조 분석 계약 (`calibration_metrics.json`)
- 매뉴얼 페이지에서 부품도(Runner Parts Map)와 각 조립 스텝 패널을 자동 분리하여 `plates/`에 저장합니다.
- 설정 전고와 등급 축척을 기반으로 `mm_per_pixel` 환산 비율 및 주요 부위 바운딩 박스 참조치를 산출합니다.
- Blender `01_Reference_Sheets` 컬렉션에 로드할 직교 참조 이미지 메타데이터(실제 mm 크기, 투영 평면 `FRONT/SIDE/TOP`)를 출력합니다.

### 5.3 Stage C — 선언적 형상 DSL 및 킷 블루프린트 계약 (`KitBlueprint`)
모든 킷 블루프린트는 다음 최상위 구조를 따릅니다:
- **`kit_meta`**: `grade`, `kit_id`, `name`, `scale`, `canonical_height_m`, `dalong_url`, `sub_assembly`, `expected_bbox_mm`
- **`materials`**: `data/library/materials.json` 참조 및 킷 전용 커스텀 색상 오버라이드
- **`runners[]` (`RunnerSpec`)**: `runner_id`, `frame_size_mm`, `color_zones[]`(다색 성형 영역), `rails[]`, `label_pos`, `part_ids[]`
- **`parts[]` (`PartSpec`)**:
  - `part_id` (실제 매뉴얼 부품 번호, 예: `A-12`, `B-1`, `PC-3`)
  - `display_name`, `sub_assembly`, `runner_id`, `runner_placement` (`x`, `y`, `z`, `rot_deg`)
  - `material_ref`, `library_ref` (공용 폴리캡 등 외부 참조 시)
  - `geometry_ops[]` (**선언적 형상 연산 DSL**):
    - 기본 형상: `box`, `cylinder`, `cone`, `sphere`
    - 건프라 특화 형상: `extrude_polygon`(2D 프로파일 압출), `loft_profiles`(다단면 로프트 곡면)
    - 수정/조합 연산: `op: "add" | "subtract"`(CSG 합집합/차집합), `mirror_x/y/z`, `bevel_mm`, `transform`(이동/회전/스케일)
  - `connectors[]` (`ConnectorSpec`): `id`, `kind`(`peg | socket | polycap_ball | polycap_socket | slot | tab | gate`), `preset`, `position_mm`, `axis`, `diameter_mm`, `length_mm`, `clearance_mm`
- **`assembly_steps[]` (`AssemblyStepSpec`)**:
  - `step_index`, `manual_ref`, `title`
  - `child_part_id`, `parent_part_id`, `child_connector_id`, `parent_connector_id`
  - `insertion_distance_mm`, `exploded_offset_mm`
  - `joint_type` (`fixed | ball | hinge | double_hinge | swivel | slider`), `joint_name`, `joint_limits_deg`
  - `camera_angle_deg` (조립 영상 촬영 각도 오버라이드 옵션)

### 5.4 Stage D — 웹 및 영상 출력 계약
- **`web_manifest.json`**: `kit_meta`, `glb_file`, `fps`, `clips[]`(이름·시작/종료 프레임), `runners[]`, `parts[]`(노드명·색상·런너), `steps[]`(스텝별 시간 구간·관련 부품 ID·설명), `joints[]`(본 이름·유형·축별 최소/최대 각도).
- **`video_script.json`**: `fps`, `resolution`, `total_frames`, `segments[]`(타입: `runner_overview | detach | assemble_step | turnaround | articulation`, 시작/종료 프레임, HUD 배지 텍스트, 강조 부품 ID 목록).

---

## 6. 품질 기준 및 자동 검증 게이트

모든 빌드 산출물은 `validation_report.json`을 통해 다음 정량 게이트를 자동으로 통과해야 합니다(`all_passed: true`):

| 검증 항목 | 통과 기준 (Acceptance Criteria) |
| :--- | :--- |
| **스키마 무결성** | `KitBlueprint` 및 공용 라이브러리 참조 100% 유효, 조립 그래프 순환(Cycle) 없음, 모든 `child_connector`/`parent_connector` 쌍 존재 |
| **토폴로지 무결성** | 모든 생성 부품의 비정상(degenerate/zero-area) 면 `0`개, 유효 정점/면 존재, 매니폴드 검사 통과 |
| **스케일 정확도** | 조립 완료 바운딩 박스가 `expected_bbox_mm` 허용 오차 이내 |
| **스냅핏 정합 정밀도** | 조립 완료 프레임에서 모든 `AssemblyStepSpec` 커넥터 쌍의 중심 거리 `< 0.05 mm` 및 축 정렬 코사인 `> 0.999` |
| **런너 게이트 정합** | 런너 프레임에서 모든 부품의 `gate_*` 커넥터와 해당 런너 게이트 끝단 거리 `< 0.05 mm` |
| **강체 리깅 기구학** | 가동 본(`joint_type != "fixed"`) 회전 시 하위 부품이 분리·왜곡 없이 강체 추적하며 `joint_limits_deg` 준수 |
| **1:1 런너 BOM 정합 (`manual_bom_1to1`)** | 모든 부품이 실제 매뉴얼 런너 부품 번호(`manual_part_code`)와 1:1 대응하며, 9대 이상 대공정 순서가 매뉴얼과 단조 일치 |
| **1급 레퍼런스 런너 직교 프로젝션 (`runner_projection_loop`)** | 블렌더 0° 순수 직교(`ORTHO`) 런너 투영을 **매뉴얼 파츠 리스트 CAD 투영도(`m0005`)** 및 **실물 런너 사진(`r01~r03`)** 위에 직접 50% X-Ray 오버레이(`runner_projection_overlay.png`)하여 부품 배치·형상·색구역 정합 검증 (`Mean Manual Edge-F1 ≥ 0.50`) |
| **시각 조형 유사도 (Visual Fidelity)** | 달롱넷 실사진 대비 나란히 비교 시트(`fidelity_comparison.png`), 2D X-Ray 오버레이(`projection_overlay.png`), 핵심 첨예도(예: V-fin 끝단/뿌리 폭 비 `< 0.25`) 자동 측정 및 반복 개선 루프 수행 |
| **3대 앱 번들 검증** | `.blend`, `.glb`, `web_manifest.json`, `video_script.json`, 검증 렌더 PNG, 표준 H.264 `_manual.mp4`(10대 공정 스텝바·챕터 타이틀·실시간 부품 PiP 포함) + 공정별 독립 챕터 영상(`chapters/step_*.mp4`) + 개별 부품 카탈로그 영상(`parts_showcase.mp4` + `part_videos/runner_*_parts.mp4`) 모두 정상 생성 및 비어 있지 않음 |

---

## 7. 비기능 요구사항 및 제약 사항

1. **결정론적 빌드 (Determinism)**: 동일한 JSON 블루프린트와 공용 라이브러리 입력은 실행 환경과 무관하게 동일한 메쉬 좌표, 커넥터 정합, 애니메이션 키프레임을 생성해야 합니다.
2. **Blender 버전 호환성**: Blender 4.x 및 5.x API 차이(셰이더 소켓명, EEVEE/Cycles 엔진 식별자, glTF 익스포터 옵션)는 전용 호환 레이어(`compat.py`)에 격리합니다.
3. **반자동화(AI/CV) 확장성**: `KitBlueprint` JSON 스키마는 사람뿐 아니라 향후 CV/VLM 파이프라인이 매뉴얼 스캔에서 초안을 자동 생성하기 쉬운 간결하고 정규화된 구조를 유지합니다.
4. **크롤링 윤리 및 저작권 관리**:
   - 달롱넷 요청 시 적절한 Rate Limiting 및 로컬 캐시 재사용을 준수합니다.
   - 수집된 원본 이미지(`data/raw/`)와 파생 참조 이미지(`data/processed/`)는 `.gitignore`로 제외하여 저장소에 무단 재배포하지 않습니다.
5. **반복 개발 속도**: 형상/정합 수정 시 `--skip-video` 플래그로 수 초 내에 `.blend`/`.glb`/검증 리포트만 빠르게 재생성할 수 있어야 합니다.

---

## 8. 단계별 마일스톤 로드맵

- **Phase 1 — 코어 플랫폼 및 버티컬 슬라이스 검증 (MVP)**
  - Layer 1 범용 엔진 전체(수집기, CV 분석기, 스키마, 선언적 형상 컴파일러, 결합부/런너 엔진, 조립·리깅 컴파일러, 영상 디렉터, 웹 뷰어, 자동 검증기) 구축
  - Layer 2 초기 공용 라이브러리(`materials`, `joinery_presets`, `PC-002`) 구축
  - 첫 번째 검증 블루프린트(`hg/h191` 헤드 유닛 + 런너)로 3대 어플리케이션 산출물 엔드투엔드 검증
- **Phase 2 — 단일 킷 전신 완성 및 복합 관절 검증**
  - 코어 엔진 수정 없이 `hg/h191`의 동체·팔·허리·다리·백팩·무장 및 전체 런너 블루프린트 완성
  - 2중 관절(`double_hinge`), 스커트 아머, 무장 착탈, 전신 밸런스 포징 검증
- **Phase 3 — 달롱넷 DB 다중 킷 스케일링 및 반자동화**
  - 달롱넷 등급별 카탈로그 인덱서 구축
  - CV/VLM 기반 매뉴얼·런너 스캔 → `KitBlueprint` JSON 초안 자동 생성 워크플로우 도입
  - 이종 기체(모노아이 기체, 변형 기체, RG 내부 프레임, MG/PG 대형 스케일) 검증 및 공용 폴리캡/프레임 라이브러리 확장
- **Phase 4 — 프로덕션 웹 포털 및 조립 영상 팩토리**
  - 다중 킷 탐색·검색·비교가 가능한 웹사이트 배포 파이프라인 구축
  - 신규 킷 블루프린트 추가 시 CI/배치로 `.glb` 및 조립 영상 설명서(`.mp4`) 자동 빌드·퍼블리싱
