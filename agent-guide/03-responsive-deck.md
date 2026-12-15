# 03. 반응형 덱 전환

## 적용 상태 (2026-12-16 적용 완료)

빌더 두 개를 반응형으로 바꿨습니다.

| 변경 | 내용 |
|---|---|
| `.slide` 기본 규칙 | 430×932 고정 + `transform: scale` → `inset:0; width:100%; max-width:600px; height:100%` |
| `fit()` 함수 | 삭제 (`--mb-scale` 계산, resize·orientationchange 리스너 포함) |
| `<style id="rspcss">` | `#daycss` 바로 뒤에 추가. 빌드 시 루트의 [deck-responsive.css](../deck-responsive.css) 내용을 넣음 |

호별 CSS가 각 덱 HTML에 들어 있어서 `#rspcss`가 `#daycss` 뒤에서 `#deck .slide`를 덮습니다. 그래서 지난 호도 다시 만들 필요가 없습니다.
반응형 규칙을 바꾸려면 `deck-responsive.css`만 고치고 `python3 build_site.py issues/ -o index.html`로 다시 빌드합니다.

### 검증 (로컬 빌드)

- 360×640: 100개 호, 875장 전부 가로 넘침 없음. 815장은 세로로 넘쳐 슬라이드 안에서 스크롤됨
  (원래 932px 높이용 내용이라 예상된 결과. 가장 긴 것은 2026-11-05 아침판 9장, 892px 초과 → 02-content-overflow.md 대상)
- 375×812, 1280×800: 최신 호와 2026-08-15 호 화면 확인, 방향키 이동 정상
- 확인 안 함: 실기기 iOS Safari, 숏폼 화면

## 새 덱 제작 시 지시문


```md
## 반응형 덱 (고정 캔버스 금지)
1. 슬라이드에 고정 px 크기(예: 430×932)와 transform: scale 축소를 쓰지 마라.
   .slide 는 width:100%; max-width:600px; height:100dvh; margin:0 auto; 로 만든다.
2. 여백은 clamp()와 safe-area로 지정한다.
   상단: calc(env(safe-area-inset-top) + clamp(20px, 4.5dvh, 44px))
   하단: calc(하단바 높이 + env(safe-area-inset-bottom) + 16px)
   좌우: clamp(18px, 5.5vw, 40px)
3. 넘치는 내용은 overflow-y:auto 로 슬라이드 안에서 스크롤한다. overflow:hidden 금지.
4. 글자 크기는 clamp()로 지정한다. 제목 clamp(26px, 8.2vw, 38px),
   본문 clamp(15px, 4.1vw, 17px), 보조·출처 12.5px 이상.
5. 핵심 수치 묶음은 grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)) 로 배치한다.
   좁은 화면에서 자동으로 1열이 된다.
6. 하단바는 grid(auto 1fr auto) 3영역, 불투명 배경, 높이에 safe-area 포함.
   380px 이하에서는 날짜 라벨을 숨긴다.
7. 한글 텍스트에는 word-break: keep-all; overflow-wrap: anywhere; 를 적용하고,
   모노 폰트와 letter-spacing 은 영문 라벨에만 쓴다.
8. 가로 모드(max-height:500px)에서는 상단 여백과 제목 크기를 줄인다.
9. 출력 전 360×640, 375×812, 768×1024, 812×375에서 확인한다:
   하단바 겹침 없음, 어절 중간 줄바꿈 없음, 12px 미만 글자 없음.
```
