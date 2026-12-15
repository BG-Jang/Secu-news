# agent-guide — 덱 제작 agent용 모바일 UX/UI 지시문

세로형 덱(issues/*_portrait.html)과 허브(index.html)를 만드는 agent에게 전달할 규칙 모음입니다.
2026-12-16 호(`#/2026-12-16-issue/1`)를 375×812 모바일 화면에서 점검한 결과를 바탕으로 작성했습니다.

## 파일

| 파일 | 내용 | agent에 넣는 위치 |
|---|---|---|
| [01-mobile-ux-rules.md](01-mobile-ux-rules.md) | 레이아웃·한글 타이포·내비게이션·밀도·접근성 규칙 20개 | 덱 제작 system prompt |
| [02-content-overflow.md](02-content-overflow.md) | 내용이 넘칠 때 처리 순서와 예산값 | 덱 제작 system prompt |
| [03-responsive-deck.md](03-responsive-deck.md) | 430×932 고정 캔버스 → 반응형 전환 규칙과 빌더 수정 위치 | 빌더(build_site.py, build_hub.py) 수정 작업 |
| [../deck-responsive.css](../deck-responsive.css) | 반응형 오버라이드 CSS (지난 호까지 덮어씀) | 빌더가 자동 삽입 (적용 완료) |

## 우선순위

1. **P0** 하단바가 본문을 가림 / 하단바 요소 겹침 / 한글 어절 중간 줄바꿈 / 표지 3단 수치 칸 → `03` + `deck-responsive.css`로 해결 (빌더 적용 완료)
2. **P1** 모노 폰트+자간이 붙은 한글 라벨, 전체 화면 탭 영역, 작은 터치 타깃, 약한 진행 표시 → `01`
3. **P2** 슬라이드 본문 밀도, 단일 HTML 크기(약 1.8MB), alt 누락 → `01`, `02`

## 점검 범위

- 확인함: 360×640, 375×812, 768×1024, 812×375(가로) — 브라우저 에뮬레이션
- 확인 안 함: 실기기 iOS Safari(주소창 높이 변화, 노치), 다크 모드, 숏폼 화면
