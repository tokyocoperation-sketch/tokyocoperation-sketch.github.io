/* 브라더부동산 데이터랩 — 읽기 진행바 · 목차 하이라이트 (의존성 없음) */
(function () {
  var bar = document.querySelector(".read-progress span");
  var article = document.querySelector(".article-wrap");
  var links = Array.prototype.slice.call(document.querySelectorAll(".toc a"));
  var targets = links.map(function (a) {
    return document.getElementById(a.getAttribute("href").slice(1));
  });
  if (!bar && !links.length) return;

  var ticking = false;
  function update() {
    ticking = false;
    var y = window.scrollY || window.pageYOffset;
    if (bar && article) {
      var top = article.getBoundingClientRect().top + y;
      var h = article.offsetHeight - window.innerHeight * 0.6;
      var pct = Math.max(0, Math.min(1, (y - top + 120) / Math.max(h, 1)));
      bar.style.transform = "scaleX(" + pct + ")";
    }
    if (links.length) {
      var current = 0;
      for (var i = 0; i < targets.length; i++) {
        if (targets[i] && targets[i].getBoundingClientRect().top < 140) current = i;
      }
      links.forEach(function (a, i) {
        a.classList.toggle("is-current", i === current);
      });
    }
  }
  function onScroll() {
    if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  update();
})();
