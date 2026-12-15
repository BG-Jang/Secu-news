# 03. 반응형 덱 전환

## 현재 구조

`build_site.py`와 `build_hub.py`가 슬라이드를 430×932로 고정하고 화면에 맞춰 축소합니다.

| 위치 | 코드 |
|---|---|
| `build_site.py:222`, `build_hub.py:215` | `.slide{width:430px;height:932px;transform:translate(-50%,-50%) scale(var(--mb-scale,1))}` |
| `build_site.py:424-430`, `build_hub.py:330-337` | `fit()` — `Math.min(vw/430, vh/932)`로 `--mb-scale` 계산, resize·orientationchange 리스너 |
| `build_site.py:232-234`, `build_hub.py:227-229` | `.navzone`(폭 22%, 화면 높이 전체), `.botbar`(높이 52px) |

축소 결과 375×812에서 슬라이드 하단이 하단바에 가리고, 10~11px 라벨이 약 9px로 더 작아집니다.
호별 CSS가 각 덱 HTML에 들어 있어서, 셸에서 `#deck .slide`를 `!important`로 덮어야 지난 호에도 적용됩니다.

## 적용 방법

1. [responsive-deck.css](responsive-deck.css)의 내용을 빌더가 만드는 셸 `<style>`의 **맨 끝**(호별 CSS보다 뒤)에 넣는다.
2. `fit()` 함수와 resize·orientationchange 리스너를 지운다. 남겨도 `transform: none`이라 동작은 같지만 쓰이지 않는 코드다.
3. 빌더의 `.slide` 기본 규칙에서 `width:430px;height:932px`와 `transform: ... scale(...)`을 지운다.
4. `python3 build_hub.py issues/ -o index.html`로 다시 빌드한다.
5. 360×640, 375×812, 768×1024, 812×375에서 확인한다.

이 CSS는 2026-12-16 라이브 페이지에 주입해 위 네 크기에서 시험했습니다. 하단바 겹침과 어절 중간 줄바꿈은 없었고,
넘치는 슬라이드(2~8번)는 슬라이드 안에서 스크롤되며 스크롤 중 다음 장으로 넘어가지 않았습니다.

## 지시문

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

## 확인하지 못한 것

- 실기기 iOS Safari의 주소창 높이 변화와 노치 safe-area
- 홈·아카이브 화면(이 CSS는 덱 화면만 다룸)
