# 브라더부동산 데이터랩

전주 상권·부동산 실무 기준 아카이브. GitHub Pages(사용자 사이트)로 배포되는 정적 사이트입니다.

- 라이브: https://tokyocoperation-sketch.github.io/
- 운영: 브라더부동산 공인중개사사무소 (위동경 대표 공인중개사, 등록번호 45111-2017-00169)
- 기준일: 2026-12-05

## 구조

```
index.html                     홈
about.html privacy.html
disclaimer.html contact.html   법적·안내 페이지
posts/<slug>/index.html        글 (3편)
category/<slug>/index.html     카테고리 4개
assets/css/site.css            스타일
assets/og/*.png                공유 미리보기 이미지
sitemap.xml robots.txt llms.txt ads.txt
```

## 글 추가

글은 `_build/`의 빌더로 생성합니다.

```
python3 _build/build.py
```

`_build/content.py`의 `POSTS` 목록에 글을 추가하고 빌더를 실행하면 HTML·sitemap·llms.txt가 함께 갱신됩니다. 빌더는 표준 라이브러리만 사용합니다.

## 배포

`main` 브랜치 루트가 그대로 GitHub Pages에 게시됩니다. 별도 빌드 단계는 없습니다.
