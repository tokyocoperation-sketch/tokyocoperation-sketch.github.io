# -*- coding: utf-8 -*-
"""브라더부동산 데이터랩 정적 사이트 빌더.

사용법(저장소 루트에서):
    python3 _build/build.py     # _build/content.py 기준으로 저장소 루트에 HTML 생성
"""
import hashlib
import html
import json
import os
import re
import shutil
from datetime import date
from urllib.parse import quote

from content import SITE, CATEGORIES, POSTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = SITE["base"]

def _css_version():
    h = hashlib.md5()
    for rel in (("assets", "css", "site.css"), ("assets", "js", "site.js")):
        try:
            with open(os.path.join(ROOT, *rel), "rb") as f:
                h.update(f.read())
        except OSError:
            pass
    return h.hexdigest()[:6]


CSS_V = _css_version()

CAT_BY_SLUG = {c["slug"]: c for c in CATEGORIES}
POST_BY_SLUG = {p["slug"]: p for p in POSTS}


# ----------------------------------------------------------------- 유틸
def u(path):
    """사이트 내부 경로 → root-relative URL."""
    return path


def esc(s):
    return html.escape(s, quote=False)


def esc_attr(s):
    return html.escape(s, quote=True)


def href(url):
    return quote(url, safe=":/?&=#%")


def write(rel_path, text):
    full = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def plain(text):
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def reading_minutes(post):
    chars = len(plain(post["description"]))
    for b in post["sections"]:
        for key in ("text", "html", "caption", "note"):
            if b.get(key):
                chars += len(plain(b[key]))
        for item in b.get("items", []):
            chars += len(plain(item))
        if b.get("head"):
            chars += sum(len(plain(h)) for h in b["head"])
        for row in b.get("rows", []):
            chars += sum(len(plain(c)) for c in row)
    for f in post.get("faq", []):
        chars += len(plain(f["q"])) + len(plain(f["a"]))
    return max(3, round(chars / 500))


def post_url(post):
    return f"{BASE}/posts/{post['slug']}/"


def cat_url(cat):
    return f"{BASE}/category/{cat['slug']}/"


# ----------------------------------------------------------------- 공통 조각
def header(active):
    nav = [("all", "/", "전체")]
    nav += [(c["slug"], f"/category/{c['slug']}/", c["name"]) for c in CATEGORIES]
    nav += [("about", "/about.html", "소개")]
    items = []
    for key, url, label in nav:
        cls = ' class="is-active"' if key == active else ""
        aria = ' aria-current="page"' if key == active else ""
        items.append(f'<a href="{u(url)}"{cls}{aria}>{esc(label)}</a>')
    return f"""
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="/" aria-label="브라더부동산 데이터랩 홈">
      <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
      <span class="brand-text"><span class="brand-name">브라더부동산 <b>데이터랩</b></span><span class="brand-en">JEONJU REAL ESTATE DATA LAB</span></span>
    </a>
    <nav class="catnav" aria-label="카테고리">
      <div class="catnav-inner">{''.join(items)}</div>
    </nav>
  </div>
</header>
"""


def footer():
    return f"""
<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="footer-col footer-about">
      <a class="footer-brand" href="/"><span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>브라더부동산 데이터랩</a>
      <p>전주 상권과 부동산 실무를 공개 통계와 현장 확인으로 정리합니다. 매물 소개는 네이버 블로그에서, 기준과 데이터는 이곳에서 다룹니다.</p>
    </div>
    <div class="footer-col footer-info">
      <dl>
        <div><dt>사무소</dt><dd>브라더부동산 공인중개사사무소</dd></div>
        <div><dt>대표</dt><dd>공인중개사 위동경</dd></div>
        <div><dt>등록번호</dt><dd>{esc(SITE['reg_no'])}</dd></div>
        <div><dt>주소</dt><dd>{esc(SITE['address'])}</dd></div>
        <div><dt>연락처</dt><dd><a href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a></dd></div>
      </dl>
    </div>
    <div class="footer-col footer-links">
      <a href="/about.html">소개</a>
      <a href="/privacy.html">개인정보처리방침</a>
      <a href="/disclaimer.html">면책조항</a>
      <a href="/contact.html">문의하기</a>
    </div>
  </div>
  <div class="wrap footer-bottom">
    <p>© {SITE['since']} 브라더부동산. 이 사이트의 글은 기준일 현재 공개 자료와 현장 확인을 바탕으로 작성한 일반 정보이며, 개별 사안에 대한 법률·세무·인허가 자문이 아닙니다.</p>
  </div>
</footer>
"""


def real_estate_agent_ld():
    return {
        "@type": "RealEstateAgent",
        "@id": f"{BASE}/#organization",
        "name": SITE["office"],
        "url": f"{BASE}/",
        "telephone": "+82-10-6722-9366",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "전주객사3길 89",
            "addressLocality": "전주시 완산구",
            "addressRegion": "전라북도",
            "addressCountry": "KR",
        },
        "founder": {"@type": "Person", "name": SITE["author"], "jobTitle": SITE["author_title"]},
        "areaServed": {"@type": "City", "name": "전주시"},
        "identifier": {
            "@type": "PropertyValue",
            "name": "중개사무소 등록번호",
            "value": SITE["reg_no"],
        },
        "sameAs": [SITE["naver_blog"], SITE["homepage"]],
    }


def page_shell(title, description, canonical, body, active, jsonld, og_image, og_type="website"):
    ld = json.dumps(jsonld, ensure_ascii=False, indent=2)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc_attr(description)}">
<link rel="canonical" href="{href(canonical)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="위동경">
<meta name="theme-color" content="#0F2744">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="브라더부동산 데이터랩">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc_attr(title)}">
<meta property="og:description" content="{esc_attr(description)}">
<meta property="og:url" content="{href(canonical)}">
<meta property="og:image" content="{href(og_image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc_attr(title)}">
<meta name="twitter:description" content="{esc_attr(description)}">
<meta name="twitter:image" content="{href(og_image)}">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="/assets/css/site.css?v={CSS_V}">
<script type="application/ld+json">
{ld}
</script>
</head>
<body>
<a class="skip-link" href="#main">본문 바로가기</a>
{header(active)}
<main id="main">
{body}
</main>
{footer()}
<script src="/assets/js/site.js?v={CSS_V}" defer></script>
</body>
</html>
"""


# ----------------------------------------------------------------- 블록 렌더
def render_blocks(sections):
    out = []
    for b in sections:
        t = b["type"]
        if t == "h2":
            text = b["text"]
            if text.startswith("Q. "):
                out.append(f'<h2 id="{esc_attr(b["id"])}"><span class="q-mark" aria-hidden="true">Q</span><span class="sr-only">Q. </span>{esc(text[3:])}</h2>')
            else:
                out.append(f'<h2 id="{esc_attr(b["id"])}">{esc(text)}</h2>')
        elif t == "h3":
            out.append(f"<h3>{esc(b['text'])}</h3>")
        elif t == "p":
            out.append(f'<p>{b["html"]}</p>')
        elif t == "answer":
            out.append(
                '<div class="answer">'
                '<span class="answer-label">한 줄 결론</span>'
                f'<p>{b["html"]}</p></div>'
            )
        elif t == "note":
            out.append(f'<aside class="note"><span class="note-label">참고</span><p>{b["html"]}</p></aside>')
        elif t == "table":
            cols = b["head"]
            head = "".join(f"<th scope=\"col\">{esc(h)}</th>" for h in cols)
            rows = []
            for row in b["rows"]:
                cells = "".join(
                    f'<td data-label="{esc_attr(cols[i] if i < len(cols) else "")}">{esc(c)}</td>'
                    for i, c in enumerate(row)
                )
                rows.append(f"<tr>{cells}</tr>")
            note = ""
            if b.get("note"):
                note = f'<p class="table-note">{esc(b["note"])}</p>'
            stack = " table-stack" if len(cols) >= 3 else ""
            if len(cols) >= 3 and cols[0] != "순서":
                stack += " table-headrow"
            multi = " class=\"multi\"" if len(cols) >= 3 else ""
            out.append(
                f'<figure class="table-block{stack}">'
                f'<figcaption>{esc(b["caption"])}</figcaption>'
                f'<div class="table-scroll"><table{multi}>'
                f'<thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody>'
                "</table></div>"
                f"{note}</figure>"
            )
        elif t == "checklist":
            items = "".join(f"<li>{esc(i)}</li>" for i in b["items"])
            out.append(
                '<div class="checklist">'
                f'<p class="checklist-title">{esc(b["title"])}</p>'
                f'<ul>{items}</ul></div>'
            )
        elif t == "steps":
            items = "".join(f"<li>{i}</li>" for i in b["items"])
            out.append(
                '<div class="steps">'
                f'<p class="steps-title">{esc(b["title"])}</p>'
                f'<ol>{items}</ol></div>'
            )
        elif t == "figure":
            dims = ""
            if b.get("w") and b.get("h"):
                dims = f' width="{int(b["w"])}" height="{int(b["h"])}"'
            alt = b.get("alt") or plain(b.get("caption", ""))
            out.append(
                '<figure class="post-figure">'
                f'<img src="{href(b["src"])}" alt="{esc_attr(alt)}" loading="lazy" decoding="async"'
                f'{dims} style="width:100%; height:auto;">'
                f'<figcaption>{b.get("caption", "")}</figcaption></figure>'
            )
        elif t == "list":
            items = "".join(f"<li>{i}</li>" for i in b["items"])
            out.append(f'<ul class="plain-list">{items}</ul>')
        else:
            raise ValueError(f"unknown block type: {t}")
    return "\n".join(out)


def render_faq(faq):
    parts = []
    for item in faq:
        parts.append(
            '<details class="faq-item">'
            f'<summary>{esc(item["q"])}</summary>'
            f'<div class="faq-answer"><p>{esc(item["a"])}</p></div>'
            "</details>"
        )
    return "\n".join(parts)


def render_sources(sources):
    items = []
    for s in sources:
        items.append(
            f'<li><a href="{href(s["url"])}" rel="nofollow noopener" target="_blank">{esc(s["label"])}</a>'
            f' <span class="src-note">{esc(s["note"])}</span></li>'
        )
    return "\n".join(items)


def cta_box(title, body):
    return f"""
<section class="cta" aria-label="상담 안내">
  <div class="cta-copy">
    <p class="cta-eyebrow">실매물 · 상담</p>
    <h2>{esc(title)}</h2>
    <p>{esc(body)}</p>
  </div>
  <div class="cta-actions">
    <a class="btn btn-primary" href="{href(SITE['naver_blog'])}" target="_blank" rel="noopener">네이버 블로그 brother_investment</a>
    <a class="btn btn-ghost" href="{href(SITE['homepage'])}" target="_blank" rel="noopener">{esc(SITE['homepage_label'])}</a>
    <a class="btn btn-ghost" href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a>
  </div>
</section>
"""


# ----------------------------------------------------------------- 카드
def stat_html(post, cls="card-stat"):
    st = post.get("stat")
    if not st:
        return ""
    return (f'<div class="{cls}"><span class="stat-num">{esc(st["value"])}<small>{esc(st["unit"])}</small></span>'
            f'<span class="stat-label">{esc(st["label"])}</span></div>')


def post_card(post, featured=False):
    cat = CAT_BY_SLUG[post["category"]]
    cls = "post-card is-featured" if featured else "post-card"
    return f"""
<article class="{cls}" data-cat="{cat['slug']}">
  <a class="post-card-link" href="/posts/{post['slug']}/">
    <span class="badge">{esc(cat['name'])}</span>
    <h3>{esc(post['card_title'])}</h3>
    <p>{esc(post['description'])}</p>
    {stat_html(post)}
    <span class="card-meta"><span>기준일 {SITE['updated']}</span><span>약 {reading_minutes(post)}분</span><span class="card-go" aria-hidden="true">읽기 →</span></span>
  </a>
</article>
"""


def category_card(cat):
    posts = [p for p in POSTS if p["category"] == cat["slug"]]
    count = f"글 {len(posts)}편" if posts else "준비 중"
    return f"""
<a class="cat-card" data-cat="{cat['slug']}" href="/category/{cat['slug']}/">
  <span class="cat-card-count">{count}</span>
  <h3>{esc(cat['name'])}</h3>
  <p>{esc(cat['desc'])}</p>
  <span class="cat-card-more">{'글 보기' if posts else '준비 중인 주제 보기'} →</span>
</a>
"""


# ----------------------------------------------------------------- 홈
def build_home():
    latest = sorted(POSTS, key=lambda p: p["updated"] if p.get("updated") else "", reverse=True)[:3]
    body = f"""
<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow">JEONJU · 상권 · 임대차 · 인허가</p>
      <h1>전주의 상권과 부동산 실무를,<br class="br-wide"> <em>기준</em>으로 읽습니다.</h1>
      <p class="hero-lead">공표 통계와 현장에서 확인한 조건을 함께 놓고, 계약 전에 판단해야 할 기준을 정리합니다. 글마다 기준일과 출처를 밝히고, 의뢰인의 이름과 정확한 지번은 쓰지 않습니다.</p>
      <div class="hero-actions">
        <a class="btn btn-light" href="#latest">최신 리포트 보기</a>
        <a class="btn btn-ghost" href="/about.html">데이터랩 소개</a>
      </div>
      <p class="hero-meta">기준일 {SITE['updated']} · {esc(SITE['author'])} {esc(SITE['author_title'])} · <span class="nowrap">등록번호 {esc(SITE['reg_no'])}</span></p>
    </div>
    <aside class="hero-board" aria-label="이번 기준일 주요 수치">
      <div class="board-head"><span>KEY NUMBERS</span><span>기준일 {SITE['updated']}</span></div>
      {''.join(f'<a class="board-row" href="/posts/{p["slug"]}/">{stat_html(p, "board-stat")}<span class="board-cat">{esc(CAT_BY_SLUG[p["category"]]["name"])} →</span></a>' for p in latest if p.get("stat"))}
      <p class="board-foot">수치는 각 글의 출처 원문 기준입니다.</p>
    </aside>
  </div>
</section>

<section class="principle-band" aria-label="운영 원칙">
  <div class="wrap principle-grid">
    <div class="principle"><span>01</span><p><strong>기준일을 밝힙니다</strong>모든 글에 기준일을 적고, 법령·통계의 시행 시점을 함께 표시합니다.</p></div>
    <div class="principle"><span>02</span><p><strong>출처를 남깁니다</strong>공표 통계와 법령 원문을 링크로 연결하고, 현장 판단은 그렇게 표시합니다.</p></div>
    <div class="principle"><span>03</span><p><strong>비식별 원칙</strong>의뢰인의 실명과 정확한 지번 없이 사례를 일반화합니다.</p></div>
  </div>
</section>

<section class="section" id="latest">
  <div class="wrap">
    <div class="section-head">
      <h2>최신 리포트</h2>
      <p>기준일 {SITE['updated']} · 글 {len(POSTS)}편</p>
    </div>
    <div class="post-grid post-grid-home">
      {''.join(post_card(p, featured=(i == 0)) for i, p in enumerate(latest))}
    </div>
  </div>
</section>

<section class="section section-alt">
  <div class="wrap">
    <div class="section-head">
      <h2>카테고리</h2>
      <p>상권·실무·인허가·주거, 네 개의 기준</p>
    </div>
    <div class="cat-grid">
      {''.join(category_card(c) for c in CATEGORIES)}
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap author-strip">
    <div class="author-copy">
      <p class="eyebrow">만드는 사람</p>
      <h2>전주에서 상가와 건물을 직접 중개합니다.</h2>
      <p>브라더부동산은 전주 구도심과 신시가지의 상가·점포 양도양수, 상가 임대차, 건물·주택 매매, 숙박업 인허가를 직접 수행하는 공인중개사사무소입니다. 이 사이트에는 매물 소개 대신, 계약 전에 확인해야 할 기준과 공개 데이터를 쌓습니다.</p>
      <p class="author-links"><a href="/about.html">소개와 운영 원칙 →</a></p>
    </div>
    <dl class="author-facts">
      <div><dt>사무소</dt><dd>{esc(SITE['office'])}</dd></div>
      <div><dt>대표</dt><dd>{esc(SITE['author'])} {esc(SITE['author_title'])}</dd></div>
      <div><dt>등록번호</dt><dd>{esc(SITE['reg_no'])}</dd></div>
      <div><dt>주소</dt><dd>{esc(SITE['address'])}</dd></div>
      <div><dt>연락처</dt><dd><a href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a></dd></div>
    </dl>
  </div>
</section>

<div class="wrap">
{cta_box("내 조건과 비교해 보시겠어요?", "글의 기준을 실제 매물에 대입해 보려면 최신 매물과 상담이 필요합니다. 네이버 블로그와 사무실 전화로 문의하실 수 있습니다.")}
</div>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{BASE}/#website",
                "url": f"{BASE}/",
                "name": "브라더부동산 데이터랩",
                "description": SITE["description"],
                "inLanguage": "ko-KR",
                "publisher": {"@id": f"{BASE}/#organization"},
            },
            real_estate_agent_ld(),
        ],
    }
    write(
        "index.html",
        page_shell(
            "브라더부동산 데이터랩 | 전주 상권·부동산 실무 기준",
            SITE["description"],
            f"{BASE}/",
            body,
            "all",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


# ----------------------------------------------------------------- 글
def build_post(post):
    cat = CAT_BY_SLUG[post["category"]]
    mins = reading_minutes(post)
    summary_items = "".join(f"<li>{esc(s)}</li>" for s in post["summary"])
    related = [POST_BY_SLUG[s] for s in post.get("related", []) if s in POST_BY_SLUG]
    related_html = "".join(post_card(p) for p in related)
    toc_items = "".join(
        f'<li><a href="#{esc_attr(b["id"])}">{esc(b["text"][3:] if b["text"].startswith("Q. ") else b["text"])}</a></li>'
        for b in post["sections"] if b["type"] == "h2"
    )
    body = f"""
<div class="read-progress" aria-hidden="true"><span></span></div>
<article class="article" data-cat="{cat['slug']}">
  <header class="article-hero">
    <div class="wrap article-hero-inner">
      <nav class="breadcrumb" aria-label="현재 위치">
        <a href="/">홈</a><span>/</span><a href="/category/{cat['slug']}/">{esc(cat['name'])}</a>
      </nav>
      <span class="badge">{esc(cat['name'])}</span>
      <h1>{esc(post['title'])}</h1>
      <p class="article-meta">
        <span>기준일 {SITE['updated']}</span>
        <span class="dot">·</span>
        <span>{esc(SITE['office'])} {esc(SITE['author'])} {esc(SITE['author_title'])}</span>
        <span class="dot">·</span>
        <span>약 {mins}분</span>
      </p>
      {stat_html(post, "hero-stat")}
    </div>
  </header>
  <div class="wrap article-layout">
  <aside class="toc" aria-label="목차">
    <p class="toc-title">이 글의 목차</p>
    <ol>
      <li><a href="#summary">핵심 요약</a></li>
      {toc_items}
      <li><a href="#faq">자주 묻는 질문</a></li>
      <li><a href="#sources">출처와 기준</a></li>
    </ol>
  </aside>
  <div class="article-wrap">

    <section class="summary" id="summary" aria-label="핵심 요약">
      <p class="summary-title">핵심 요약 <span>30초 브리핑</span></p>
      <ul>{summary_items}</ul>
    </section>

    <div class="article-body">
      {render_blocks(post['sections'])}
    </div>

    <section class="faq" id="faq" aria-label="자주 묻는 질문">
      <h2>자주 묻는 질문</h2>
      {render_faq(post['faq'])}
    </section>

    <section class="sources" id="sources" aria-label="출처">
      <h2>출처와 기준</h2>
      <ul>{render_sources(post['sources'])}</ul>
      <p class="sources-note">링크는 작성 기준일 현재 공개된 원문입니다. 법령과 통계는 개정될 수 있으므로, 실제 계약·신고 전에는 관할 기관과 최신 원문을 확인하세요.</p>
    </section>

    {cta_box("이 글의 기준으로 내 조건을 비교해 보세요", "전주 상가·숙박업·주거 조건은 건물과 시점에 따라 달라집니다. 최신 매물과 상담은 네이버 블로그와 사무실 전화로 연결됩니다.")}

    <section class="related" aria-label="관련 글">
      <h2>관련 글</h2>
      <div class="post-grid post-grid-2">{related_html}</div>
    </section>

    <p class="article-disclaimer">이 글은 작성 기준일의 공개 자료와 현장 확인을 바탕으로 한 일반 정보이며, 특정 거래나 사안에 대한 법률·세무·인허가 자문이 아닙니다. 의뢰인의 실명과 정확한 지번은 사용하지 않았습니다.</p>
  </div>
  </div>
</article>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "@id": post_url(post) + "#article",
                "headline": post["title"],
                "description": post["description"],
                "datePublished": SITE["updated"],
                "dateModified": SITE["updated"],
                "inLanguage": "ko-KR",
                "author": {
                    "@type": "Person",
                    "name": SITE["author"],
                    "jobTitle": SITE["author_title"],
                    "worksFor": {"@id": f"{BASE}/#organization"},
                },
                "publisher": {"@id": f"{BASE}/#organization"},
                "mainEntityOfPage": {"@type": "WebPage", "@id": post_url(post)},
                "image": f"{BASE}/assets/og/{post['slug']}.png",
                "articleSection": cat["name"],
            },
            {
                "@type": "FAQPage",
                "@id": post_url(post) + "#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": f["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                    }
                    for f in post["faq"]
                ],
            },
            real_estate_agent_ld(),
        ],
    }
    path = f"posts/{post['slug']}/index.html"
    write(
        path,
        page_shell(
            f"{post['title']} | 브라더부동산 데이터랩",
            post["description"],
            post_url(post),
            body,
            post["category"],
            jsonld,
            f"{BASE}/assets/og/{post['slug']}.png",
            og_type="article",
        ),
    )


# ----------------------------------------------------------------- 카테고리
def build_category(cat):
    posts = [p for p in POSTS if p["category"] == cat["slug"]]
    if posts:
        listing = f'<div class="post-grid">{"".join(post_card(p) for p in posts)}</div>'
    else:
        planned = "".join(f"<li>{esc(x)}</li>" for x in cat.get("planned", []))
        listing = f"""
<div class="empty-state">
  <span class="empty-badge">준비 중</span>
  <h2>첫 글을 준비하고 있습니다.</h2>
  <p>{esc(cat['intro'])} 순차적으로 올리겠습니다.</p>
  <ul class="planned-list">{planned}</ul>
  <p class="empty-note">새 글이 올라오면 <a href="/">최신 리포트</a>에 표시됩니다.</p>
</div>
"""
    body = f"""
<section class="page-head" data-cat="{cat['slug']}">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="현재 위치"><a href="/">홈</a><span>/</span><span>{esc(cat['name'])}</span></nav>
    <h1>{esc(cat['name'])}</h1>
    <p class="page-lead">{esc(cat['intro'])}</p>
    <p class="page-meta">기준일 {SITE['updated']} · 글 {len(posts)}편</p>
  </div>
</section>
<section class="section" data-cat="{cat['slug']}">
  <div class="wrap">
    {listing}
  </div>
</section>
<div class="wrap">
{cta_box("궁금한 조건이 있으시면", "상권·임대차·인허가 조건은 개별 건물에서 달라집니다. 최신 매물과 상담은 네이버 블로그와 사무실 전화로 연결됩니다.")}
</div>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": cat["name"],
        "description": cat["intro"],
        "url": cat_url(cat),
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": f"{BASE}/#website"},
        "publisher": {"@id": f"{BASE}/#organization"},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": post_url(p), "name": p["title"]}
                for i, p in enumerate(posts)
            ],
        },
    }
    write(
        f"category/{cat['slug']}/index.html",
        page_shell(
            f"{cat['name']} | 브라더부동산 데이터랩",
            f"{cat['desc']} {cat['intro']}",
            cat_url(cat),
            body,
            cat["slug"],
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


# ----------------------------------------------------------------- 정적 페이지
def build_about():
    body = f"""
<section class="page-head">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="현재 위치"><a href="/">홈</a><span>/</span><span>소개</span></nav>
    <h1>전주에서 상가와 건물을 직접 중개합니다.</h1>
    <p class="page-lead">브라더부동산 데이터랩은 브라더부동산 공인중개사사무소가 운영하는 기준·데이터 아카이브입니다. 매물 홍보가 아니라, 계약 전에 확인해야 할 조건과 근거를 남기는 곳입니다.</p>
  </div>
</section>
<section class="section">
  <div class="wrap prose">
    <h2>무엇을 하는 사무소인가</h2>
    <p>브라더부동산은 전주 구도심(객사·객리단길·고사동·다가동 일대)과 신시가지, 전북대 생활권을 중심으로 상가·점포 양도양수, 상가 임대차, 건물·주택 매매, 숙박업 인허가 실무를 직접 수행합니다. 중개에서 끝내지 않고 계약서 검토, 구청 인허가, 실거래 신고, 공과금 정산까지 같은 사람이 확인합니다.</p>
    <h2>이 사이트의 운영 원칙</h2>
    <ol class="principle-list">
      <li><strong>기준일</strong> — 모든 글에 기준일을 표시합니다. 법령과 통계는 시행일·공표 시점이 지나면 달라지므로, 글마다 그 시점을 밝힙니다.</li>
      <li><strong>출처</strong> — 공표 통계와 법령 원문은 링크로 연결합니다. 통계가 아닌 현장 판단은 ‘현장 확인’이라고 표시해 구분합니다.</li>
      <li><strong>비식별</strong> — 의뢰인의 실명, 상호, 정확한 지번은 쓰지 않습니다. 사례는 권역과 조건 단위로 일반화합니다.</li>
      <li><strong>분리</strong> — 매물 소개와 현장 사진은 네이버 블로그(<span class="nowrap">brother_investment</span>)에서 다룹니다. 이 사이트는 기준과 데이터만 다룹니다.</li>
      <li><strong>균형</strong> — 임대인과 임차인 어느 한쪽에 유리하게 쓰지 않습니다. 양쪽이 같은 기준으로 판단할 수 있게 씁니다.</li>
    </ol>
    <h2>업무 범위</h2>
    <ul class="plain-list">
      <li>상가·점포 양도양수(권리금), 임대차 계약 중개와 특약 검토</li>
      <li>건물·주택·상가 매매, 임대 수익형 부동산 분석</li>
      <li>숙박업·한옥체험업·게스트하우스 인허가와 용도변경 실무</li>
      <li>구청 인허가, 실거래 신고, 공과금 정산</li>
    </ul>
    <h2>사무소 정보</h2>
    <div class="info-table">
      <dl>
        <div><dt>사무소명</dt><dd>{esc(SITE['office'])}</dd></div>
        <div><dt>대표</dt><dd>{esc(SITE['author'])} {esc(SITE['author_title'])}</dd></div>
        <div><dt>등록번호</dt><dd>{esc(SITE['reg_no'])}</dd></div>
        <div><dt>주소</dt><dd>{esc(SITE['address'])}</dd></div>
        <div><dt>주차</dt><dd>사무실 뒷편 치평주차장 이용</dd></div>
        <div><dt>연락처</dt><dd><a href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a></dd></div>
      </dl>
    </div>
  </div>
</section>
<div class="wrap">
{cta_box("상담이 필요하시면", "방문 전에 전화로 시간을 정해 주시면, 확인할 서류와 조건을 미리 준비해 두겠습니다.")}
</div>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "AboutPage",
                "@id": f"{BASE}/about.html",
                "url": f"{BASE}/about.html",
                "name": "브라더부동산 데이터랩 소개",
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": f"{BASE}/#website"},
                "about": {"@id": f"{BASE}/#organization"},
            },
            real_estate_agent_ld(),
        ],
    }
    write(
        "about.html",
        page_shell(
            "소개 | 브라더부동산 데이터랩",
            "브라더부동산 공인중개사사무소가 운영하는 전주 상권·부동산 기준 아카이브입니다. 기준일·출처·비식별 원칙과 업무 범위, 사무소 정보를 안내합니다.",
            f"{BASE}/about.html",
            body,
            "about",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


def build_privacy():
    body = f"""
<section class="page-head">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="현재 위치"><a href="/">홈</a><span>/</span><span>개인정보처리방침</span></nav>
    <h1>개인정보처리방침</h1>
    <p class="page-meta">시행일 {SITE['updated']}</p>
  </div>
</section>
<section class="section">
  <div class="wrap prose">
    <p>브라더부동산 공인중개사사무소(이하 “사무소”)는 브라더부동산 데이터랩(이하 “사이트”)을 운영하며, 이용자의 개인정보를 소중히 다룹니다. 이 방침은 사이트에서 어떤 정보가 처리되는지 알리기 위해 작성했습니다.</p>

    <h2>1. 수집하는 정보</h2>
    <p>사이트는 회원가입, 댓글, 검색 기록 저장 기능을 운영하지 않습니다. 따라서 사이트 자체적으로 이름·연락처·주민등록번호 등을 입력받아 저장하는 절차가 없습니다.</p>
    <p>다만 이용자가 전화, 문자, 네이버 블로그, 홈페이지를 통해 상담을 요청하는 경우, 응대를 위해 이름·연락처·상담 내용 등 이용자가 직접 제공한 정보를 받을 수 있습니다.</p>

    <h2>2. 이용 목적</h2>
    <ul class="plain-list">
      <li>상담 응대와 매물·계약 관련 안내</li>
      <li>문의 내용의 확인과 후속 연락</li>
      <li>법령상 의무 이행(중개대상물 확인·설명, 실거래 신고 등)</li>
    </ul>

    <h2>3. 보유 기간</h2>
    <p>상담 과정에서 제공받은 정보는 상담 목적이 달성되면 지체 없이 파기합니다. 다만 관련 법령에 따라 보존이 필요한 경우(예: 부동산 거래 관련 장부·계약서)에는 해당 기간 동안 보관합니다.</p>

    <h2>4. 제3자 제공</h2>
    <p>이용자의 동의 없이 개인정보를 제3자에게 제공하지 않습니다. 다만 법령에 따라 수사기관 등이 적법한 절차로 요구하는 경우는 예외로 합니다.</p>

    <h2>5. 쿠키와 맞춤형 광고</h2>
    <p>사이트는 Google AdSense 등 제3자 광고 서비스를 사용할 수 있습니다. 이 경우 Google을 포함한 제3자 광고 사업자는 이용자의 이전 방문 기록을 바탕으로 광고를 표시하기 위해 쿠키를 사용할 수 있습니다.</p>
    <ul class="plain-list">
      <li>Google은 광고 게재를 위해 쿠키를 사용하며, 이를 통해 사이트 및 다른 사이트 방문 기록에 기반한 맞춤형 광고가 표시될 수 있습니다.</li>
      <li>이용자는 <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google 광고 설정</a>에서 맞춤형 광고를 사용 중지할 수 있습니다.</li>
      <li>제3자 광고 사업자의 쿠키 사용을 한 번에 거부하려면 <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">aboutads.info</a>를 이용할 수 있습니다.</li>
      <li>브라우저 설정에서 쿠키 저장을 거부할 수 있으며, 이 경우 일부 화면이 정상적으로 보이지 않을 수 있습니다.</li>
    </ul>

    <h2>6. 접속 기록과 호스팅</h2>
    <p>사이트는 GitHub Pages로 운영됩니다. 호스팅 사업자인 GitHub는 서비스 운영 과정에서 접속 IP, 브라우저 정보 등 기술적 로그를 처리할 수 있습니다. 이는 GitHub의 개인정보처리방침을 따릅니다.</p>

    <h2>7. 이용자의 권리</h2>
    <p>이용자는 자신의 개인정보에 대한 열람·정정·삭제를 요청할 수 있습니다. 요청은 아래 문의처로 연락 주시면 지체 없이 처리합니다.</p>

    <h2>8. 문의처</h2>
    <div class="info-table">
      <dl>
        <div><dt>사무소</dt><dd>{esc(SITE['office'])}</dd></div>
        <div><dt>대표</dt><dd>{esc(SITE['author'])} {esc(SITE['author_title'])}</dd></div>
        <div><dt>주소</dt><dd>{esc(SITE['address'])}</dd></div>
        <div><dt>연락처</dt><dd><a href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a></dd></div>
      </dl>
    </div>

    <h2>9. 방침의 변경</h2>
    <p>이 방침이 바뀌면 이 페이지에 변경 내용과 시행일을 표시합니다.</p>
  </div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "개인정보처리방침",
        "url": f"{BASE}/privacy.html",
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": f"{BASE}/#website"},
    }
    write(
        "privacy.html",
        page_shell(
            "개인정보처리방침 | 브라더부동산 데이터랩",
            "브라더부동산 데이터랩의 개인정보처리방침. 수집 정보, 이용 목적, 쿠키와 Google AdSense 맞춤형 광고 안내, 문의처를 안내합니다.",
            f"{BASE}/privacy.html",
            body,
            "",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


def build_disclaimer():
    body = f"""
<section class="page-head">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="현재 위치"><a href="/">홈</a><span>/</span><span>면책조항</span></nav>
    <h1>면책조항</h1>
    <p class="page-meta">기준일 {SITE['updated']}</p>
  </div>
</section>
<section class="section">
  <div class="wrap prose">
    <h2>1. 정보의 성격</h2>
    <p>이 사이트의 모든 글은 일반적인 정보 제공을 목적으로 합니다. 특정 거래, 특정 건물, 특정 사안에 대한 법률·세무·인허가 자문이 아니며, 개별 사안은 반드시 변호사·세무사·건축사·관할 행정기관의 확인을 거쳐 판단해야 합니다.</p>

    <h2>2. 기준일</h2>
    <p>각 글에는 작성 기준일을 표시합니다. 법령, 조례, 고시, 통계는 개정·변경될 수 있으므로, 실제 계약·신고·투자 전에는 기준일 이후의 변경 여부를 확인해야 합니다. 사이트는 기준일 이후 발생한 변경을 즉시 반영하지 못할 수 있습니다.</p>

    <h2>3. 통계와 시세</h2>
    <p>인용한 임대료·공실률·권리금 통계는 조사기관이 표본을 대상으로 산출한 추정치입니다. 개별 점포의 실제 조건과 다를 수 있고, 표본이 적은 상권은 분기별 변동이 큽니다. 사이트는 이 수치를 특정 거래의 가격 근거로 제시하지 않습니다.</p>

    <h2>4. 현장 판단</h2>
    <p>‘현장 확인’으로 표시한 내용은 운영자가 중개 과정에서 관찰한 경향이며, 공표된 통계나 법적 판단이 아닙니다. 같은 권역에서도 건물·층·업종에 따라 결과가 달라집니다.</p>

    <h2>5. 비식별 처리</h2>
    <p>사례는 의뢰인의 실명, 상호, 정확한 지번을 제외하고 권역·조건 단위로 일반화했습니다. 따라서 글의 사례를 특정 건물로 특정할 수 없으며, 특정 매물의 조건을 보장하지 않습니다.</p>

    <h2>6. 광고</h2>
    <p>사이트에는 Google AdSense 등 제3자 광고가 게재될 수 있습니다. 광고 내용은 광고 사업자와 광고주가 결정하며, 사이트 운영자는 광고 상품을 보증하지 않습니다. 광고와 정보 글은 구분해 표시합니다.</p>

    <h2>7. 책임의 한계</h2>
    <p>사이트의 정보를 이용해 내린 판단과 그 결과에 대한 책임은 이용자에게 있습니다. 사이트 운영자는 정보의 정확성·완전성을 위해 노력하지만, 이를 근거로 한 거래의 결과에 대해 법적 책임을 지지 않습니다.</p>

    <h2>8. 문의</h2>
    <p>내용의 오류나 정정 요청은 <a href="/contact.html">문의하기</a> 또는 {esc(SITE['phone'])}로 알려 주시면 확인하겠습니다.</p>
  </div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "면책조항",
        "url": f"{BASE}/disclaimer.html",
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": f"{BASE}/#website"},
    }
    write(
        "disclaimer.html",
        page_shell(
            "면책조항 | 브라더부동산 데이터랩",
            "브라더부동산 데이터랩의 면책조항입니다. 정보의 성격과 기준일, 통계·시세의 한계, 현장 판단의 의미, 광고 고지와 책임의 한계를 안내합니다.",
            f"{BASE}/disclaimer.html",
            body,
            "",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


def build_contact():
    body = f"""
<section class="page-head">
  <div class="wrap">
    <nav class="breadcrumb" aria-label="현재 위치"><a href="/">홈</a><span>/</span><span>문의하기</span></nav>
    <h1>문의하기</h1>
    <p class="page-lead">상가·건물·주거 조건, 인허가 절차, 이 사이트의 내용 정정까지 전화와 블로그로 문의하실 수 있습니다.</p>
  </div>
</section>
<section class="section">
  <div class="wrap contact-grid">
    <div class="contact-card">
      <h2>전화 상담</h2>
      <p class="contact-big"><a href="tel:{SITE['phone_link']}">{esc(SITE['phone'])}</a></p>
      <p>현장 이동이 잦아 부재중일 수 있습니다. 문자로 성함과 문의 요지를 남겨 주시면 순서대로 연락드립니다.</p>
    </div>
    <div class="contact-card">
      <h2>매물·현장 사진</h2>
      <p class="contact-big"><a href="{href(SITE['naver_blog'])}" target="_blank" rel="noopener">네이버 블로그</a></p>
      <p>현재 등록된 매물의 사진과 조건은 <span class="nowrap">brother_investment</span> 블로그에서 확인하실 수 있습니다.</p>
    </div>
    <div class="contact-card">
      <h2>홈페이지</h2>
      <p class="contact-big"><a href="{href(SITE['homepage'])}" target="_blank" rel="noopener">{esc(SITE['homepage_label'])}</a></p>
      <p>등록 매물 전체와 사무소 안내는 홈페이지에서 확인하실 수 있습니다.</p>
    </div>
    <div class="contact-card">
      <h2>방문 상담</h2>
      <p class="contact-big contact-address">{esc(SITE['address'])}</p>
      <p>사무실 뒷편 치평주차장을 이용하실 수 있습니다. 방문 전에 전화로 시간을 정해 주시면 확인할 서류를 준비해 두겠습니다.</p>
    </div>
  </div>
</section>
<section class="section section-alt">
  <div class="wrap prose">
    <h2>상담 전에 준비하시면 좋은 것</h2>
    <ul class="plain-list">
      <li>관심 상가·건물의 주소(동 단위까지)와 매물번호</li>
      <li>희망 업종과 필요한 시설(급배수·전력·주차)</li>
      <li>보증금·월세 예산과 희망 입주 시기</li>
      <li>숙박업·인허가 문의라면 건축물대장 용도와 건물 연면적</li>
    </ul>
    <p>이 사이트는 상담 예약 폼을 운영하지 않습니다. 개인정보는 상담 목적 범위에서만 사용하며, 자세한 내용은 <a href="/privacy.html">개인정보처리방침</a>에 있습니다.</p>
  </div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        "name": "문의하기",
        "url": f"{BASE}/contact.html",
        "inLanguage": "ko-KR",
        "isPartOf": {"@id": f"{BASE}/#website"},
        "about": {"@id": f"{BASE}/#organization"},
    }
    write(
        "contact.html",
        page_shell(
            "문의하기 | 브라더부동산 데이터랩",
            "브라더부동산 데이터랩 문의 안내. 전화 010-6722-9366, 네이버 블로그 brother_investment, 브라더부동산.com, 사무실 방문 상담.",
            f"{BASE}/contact.html",
            body,
            "",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


def build_404():
    body = """
<section class="page-head">
  <div class="wrap">
    <p class="eyebrow">404</p>
    <h1>페이지를 찾을 수 없습니다.</h1>
    <p class="page-lead">주소가 바뀌었거나 글이 이동했습니다. 홈에서 최신 리포트를 확인하시거나 카테고리로 이동해 주세요.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="/">홈으로</a>
      <a class="btn btn-outline" href="/category/market/">전주 상권 리포트</a>
    </div>
  </div>
</section>
"""
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "페이지를 찾을 수 없습니다",
        "url": f"{BASE}/404.html",
    }
    write(
        "404.html",
        page_shell(
            "페이지를 찾을 수 없습니다 | 브라더부동산 데이터랩",
            "요청한 페이지를 찾을 수 없습니다.",
            f"{BASE}/404.html",
            body,
            "",
            jsonld,
            f"{BASE}/assets/og/default.png",
        ),
    )


# ----------------------------------------------------------------- SEO 파일
def build_seo():
    urls = [f"{BASE}/", f"{BASE}/about.html", f"{BASE}/privacy.html", f"{BASE}/disclaimer.html", f"{BASE}/contact.html"]
    urls += [cat_url(c) for c in CATEGORIES]
    urls += [post_url(p) for p in POSTS]
    entries = "\n".join(
        f"  <url>\n    <loc>{html.escape(x)}</loc>\n    <lastmod>{SITE['updated']}</lastmod>\n    <changefreq>{'weekly' if x == BASE + '/' else 'monthly'}</changefreq>\n    <priority>{'1.0' if x == BASE + '/' else ('0.8' if '/posts/' in x else '0.6')}</priority>\n  </url>"
        for x in urls
    )
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries}
</urlset>
"""
    write("sitemap.xml", sitemap)

    robots = f"""User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Googlebot-Image
Allow: /

User-agent: Mediapartners-Google
Allow: /

User-agent: Yeti
Allow: /

Sitemap: {BASE}/sitemap.xml
"""
    write("robots.txt", robots)

    post_lines = "\n".join(
        f"- [{p['title']}]({post_url(p)}): {p['description']}" for p in POSTS
    )
    cat_lines = "\n".join(f"- [{c['name']}]({cat_url(c)}): {c['desc']}" for c in CATEGORIES)
    llms = f"""# 브라더부동산 데이터랩

> 전주 상권·부동산 실무 기준 아카이브. 공표 통계와 법령 원문, 현장 확인을 함께 제시하며 글마다 기준일을 표시한다. 운영: {SITE['office']} ({SITE['author']} {SITE['author_title']}, 중개사무소 등록번호 {SITE['reg_no']}).

## 사이트 성격
- 지역: 대한민국 전라북도 전주시 및 인근(완주·익산·군산)
- 주제: 상가 임대차·양도양수(권리금), 상권 임대료·공실률, 숙박업·한옥체험업 인허가, 실거주 주거 기준
- 원칙: 모든 글에 기준일 표기, 공표 통계·법령 출처 링크, 의뢰인 실명·정확한 지번 비노출
- 매물 소개와 현장 사진은 네이버 블로그({SITE['naver_blog']})에서 다루며, 이 사이트는 기준·데이터만 다룬다.

## 카테고리
{cat_lines}

## 글 목록
{post_lines}
- [소개]({BASE}/about.html): 운영 원칙과 업무 범위, 사무소 정보
- [개인정보처리방침]({BASE}/privacy.html)
- [면책조항]({BASE}/disclaimer.html)
- [문의하기]({BASE}/contact.html)

## 인용 시
- 인용할 때 글의 기준일과 출처를 함께 표시해 주세요.
- 통계 수치는 원 조사기관(한국부동산원, 중소벤처기업부)의 정의와 한계를 함께 밝혀 주세요.
- 이 사이트의 글은 일반 정보이며 개별 사안의 법률·세무·인허가 자문이 아닙니다.

## 연락
- 전화: {SITE['phone']}
- 주소: {SITE['address']}
"""
    write("llms.txt", llms)

    ads = """# Google AdSense 승인 후 아래 두 줄의 주석을 풀고, pub- 뒤에 발급받은 게시자 ID를 넣으세요.
# (예: google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0)
#
# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0
#
# f08c47fec0942fa0 은 Google의 고정 인증 기관 ID이므로 그대로 두면 됩니다.
# ads.txt 는 사이트 루트(https://tokyocoperation-sketch.github.io/ads.txt)에 있어야 합니다.
"""
    write("ads.txt", ads)

    write(".nojekyll", "")

    readme = f"""# 브라더부동산 데이터랩

전주 상권·부동산 실무 기준 아카이브. GitHub Pages(사용자 사이트)로 배포되는 정적 사이트입니다.

- 라이브: {BASE}/
- 운영: {SITE['office']} ({SITE['author']} {SITE['author_title']}, 등록번호 {SITE['reg_no']})
- 기준일: {SITE['updated']}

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
"""
    write("README.md", readme)


# ----------------------------------------------------------------- 실행
def main():
    if os.path.isdir(ROOT):
        # 생성물만 지우고 재생성 (assets/img, og 는 보존)
        for name in ("index.html", "about.html", "privacy.html", "disclaimer.html", "contact.html", "404.html",
                     "posts", "category", "sitemap.xml", "robots.txt", "llms.txt", "ads.txt", "README.md", ".nojekyll"):
            path = os.path.join(ROOT, name)
            if os.path.isdir(path):
                shutil.rmtree(path)
            elif os.path.exists(path):
                os.remove(path)
    os.makedirs(ROOT, exist_ok=True)

    build_home()
    for p in POSTS:
        build_post(p)
    for c in CATEGORIES:
        build_category(c)
    build_about()
    build_privacy()
    build_disclaimer()
    build_contact()
    build_404()
    build_seo()
    print(f"built → {ROOT}")


if __name__ == "__main__":
    main()
