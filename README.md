# Gunpla Inverse — 범용 건프라 역설계 플랫폼

달롱넷(Dalong.net)의 조립설명서·런너·부품·완성 사진 정보를 바탕으로, 모든 등급(HG/RG/MG/PG/EG/SD)의 건프라를 Blender에서 **실제 런너·스냅핏 부품·관절 리깅·웹 3D 번들·조립 영상 설명서**로 역설계·생성하는 범용 플랫폼입니다.

전체 장기 아키텍처와 데이터 계약은 [docs/SPEC.md](docs/SPEC.md)를 참고하세요.

## 3계층 구조
- **Layer 1 (`src/`)**: 킷 비종속(Kit-Agnostic) 코어 엔진 (수집기, CV 보정, Pydantic 스키마, 선언적 형상 DSL 컴파일러, 결합부/런너 엔진, 조립·리깅·영상 디렉터, 웹 뷰어, 자동 검증기)
- **Layer 2 (`data/library/`)**: 반다이 표준 공용 라이브러리 (`grade_scales.json`, `materials.json`, `joinery_presets.json`, `polycaps/pc_002.json` 등)
- **Layer 3 (`data/kits/<grade>/<kit_id>/`)**: 킷별 선언적 JSON 블루프린트 (예: `data/kits/hg/h191/head.json`)

## 빠른 시작

### 1. 전체 파이프라인 실행 (수집 → CV 보정 → Blender 빌드 → 검증)
```powershell
python -m src.cli.build_kit --url https://www.dalong.net/reviews/hg/h191/h191_i.htm --sub-assembly head
```

빠른 형상 반복 확인 시 영상 렌더링 생략:
```powershell
python -m src.cli.build_kit --grade hg --kit h191 --sub-assembly head --skip-video
```

### 2. 인터랙티브 웹 뷰어 확인
```powershell
python -m http.server 8000
```
브라우저에서 아래 주소 접속:
`http://localhost:8000/src/web/viewer.html?kit=hg/h191&sub=head`

### 3. 자동 테스트 실행
```powershell
pytest tests/test_pipeline.py -v
```
