[큐티인 PWA 배포 안내]

포함 파일:
- index.html      : 큐티인 앱 본체 (service worker 등록 포함)
- manifest.json   : Android / 모바일 홈 화면 설치 설정 (display: standalone)
- sw.js           : 오프라인 캐시 및 안드로이드 PWA 설치 지원 서비스 워커
- icon.svg        : 앱 아이콘 (192x192 / 512x512 공용)

1) Netlify Drop으로 1분 배포
- https://app.netlify.com/drop 접속
- 압축을 푼 폴더(index.html, manifest.json, sw.js, icon.svg 포함)를 그대로 드래그 앤 드롭
- 생성된 HTTPS 주소로 안드로이드 Chrome/삼성 인터넷에서 접속
- 메뉴(⋮) → '홈 화면에 추가' / '앱 설치' 실행 → 주소창 없는 전체 화면 앱으로 실행

2) GitHub Pages 배포
- 새 저장소(Repository) 생성 후 4개 파일을 루트에 업로드
- Settings → Pages → Branch: main / (root) → Save
- 발급된 https://<아이디>.github.io/<저장소명>/ 주소로 접속 후 '홈 화면에 추가'
