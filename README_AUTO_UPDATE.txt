[큐티인(cartersong/qtin-pwa) 매일 오전 6시 자동 업데이트 적용 가이드]

포함 파일:
- index.html                      : passages.json을 네트워크 우선(network-first)으로 불러오도록 업데이트된 본체
- sw.js                           : passages.json 캐시 고정을 방지하는 서비스 워커 (v2-2-auto)
- passages.json                   : 현재까지 확인된 본문 일정 데이터 (개역한글 포함, 미확인 날짜 추측 없음)
- manifest.json / icon.svg        : PWA 설치 설정 및 아이콘
- scripts/update_passages.py      : 공식 공개 페이지/RSS에서 확인된 날짜·범위만 안전하게 추가하는 스크립트
- .github/workflows/update-qtin.yml : 매일 오전 6시(KST, UTC 21:00) 자동 실행 워크플로우

적용 순서 (3분 완료):
1) GitHub 저장소(https://github.com/cartersong/qtin-pwa)에 압축을 푼 파일들을 같은 폴더 구조로 업로드합니다.
   - 루트: index.html, sw.js, passages.json, manifest.json, icon.svg
   - scripts/ 폴더: update_passages.py
   - .github/workflows/ 폴더: update-qtin.yml
   (웹 UI 업로드 시 .github/workflows 폴더가 안 보이면 'Add file → Create new file'로 경로에 `.github/workflows/update-qtin.yml`을 직접 입력해 붙여넣으세요.)

2) GitHub Actions 쓰기 권한을 켭니다.
   - 저장소 상단 `Settings` → 좌측 `Actions` → `General`
   - 하단 `Workflow permissions` → **`Read and write permissions`** 선택 → `Save`

3) 동작 테스트
   - 저장소 상단 `Actions` 탭 → `Update QTin Passages Daily` 클릭 → `Run workflow`로 수동 테스트!
   - 이후 매일 한국시간 오전 6시(UTC 21:00)마다 자동 실행되며, 새로운 확인 일정이 있을 때만 `passages.json`을 커밋합니다.
   - 사용자의 큐티 기록(`localStorage`: `qt_v2_creative_*`)은 전혀 건드리지 않습니다.
