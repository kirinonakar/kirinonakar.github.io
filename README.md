# GitHub Pages Test Site

이 저장소는 GitHub Pages를 위한 테스트 웹 페이지입니다. 프리미엄 디자인과 반응형 레이아웃이 적용되어 있습니다.

## 🚀 배포 방법

1. 이 저장소를 GitHub에 업로드합니다.
2. 저장소의 **Settings** 탭으로 이동합니다.
3. 왼쪽 메뉴에서 **Pages**를 클릭합니다.
4. **Build and deployment** 섹션의 **Source**가 `Deploy from a branch`로 되어 있는지 확인합니다.
5. **Branch**를 `main` (또는 해당 브랜치)와 `/ (root)`로 설정하고 **Save**를 누릅니다.
6. 잠시 후 배포된 URL이 상단에 나타납니다!

## ✨ 주요 기능

- **모던 디자인**: 유리질감(Glassmorphism)과 다크 모드 테마.
- **Featured Repositories**: `kirinonakar`님의 주요 공개 저장소 실시간 소개 섹션.
- **반응형**: 모바일과 데스크톱 모두 최적화.
- **인터랙티브**: 마우스 이동에 따른 배경 그래디언트 애니메이션.
- **SEO 최적화**: 기본적인 메타 태그 포함.

## 🛠 기술 스택

- HTML5
- CSS3 (Vanilla CSS)
- JavaScript (Vanilla JS)
- Google Fonts (Inter, Outfit)

## 🌐 다국어(영어/한국어/일본어/중국어) 빌드

홈페이지는 공통 HTML 템플릿과 언어별 JSON만 수정하면 언어별 HTML이 자동 생성됩니다.

```plaintext
site.json              공통 데이터(프로젝트/저장소 링크, 배지, 레이아웃·출력 경로)
locales/en.json        영어 문자열
locales/ko.json        한국어 문자열
locales/ja.json        일본어 문자열
locales/zh-CN.json     중국어 문자열
templates/index.html   다크(클래식) 레이아웃 템플릿
templates/light.html   라이트 테마 레이아웃 템플릿
templates/alt.html     포트폴리오(alt) 레이아웃 템플릿
build.py               빌드 스크립트 (Python 표준 라이브러리만 사용)
```

- **문구 수정**: 해당 언어의 `locales/<code>.json`만 편집합니다.
- **프로젝트 추가**: `site.json`의 `sections`에 항목을 추가하고, 모든 `locales/*.json`에
  `apps.<id>` 또는 `repos.<id>`의 `title`, `desc`를 추가합니다. (키가 하나라도 빠지면 빌드가 실패합니다.)
- **빌드**: `python build.py` 실행 → 3개 레이아웃 × 4개 언어, 총 12개 HTML 갱신
  (`index.html`, `index_light.html`, `index_alt.html` + `ko/`, `ja/`, `zh-CN/`).
- **자동 빌드**: `.github/workflows/build-i18n.yml`이 `site.json`, `locales/`, `templates/`, `build.py` 변경 시
  GitHub Actions에서 빌드해 결과 HTML을 자동 커밋합니다.
- **자동 언어 선택**: 루트 `index.html`이 `navigator.languages`를 확인해 `ko`/`ja`/`zh` 사용자를 해당 폴더로 이동합니다.
  상단 언어 전환기로 수동 변경한 값은 `localStorage`(`kirinonakar-lang`)에 저장되어 이후 우선 적용됩니다.
- **SEO**: 각 페이지에 `canonical`과 `hreflang` 대체 링크(en/ko/ja/zh-CN/x-default)가 포함됩니다.
