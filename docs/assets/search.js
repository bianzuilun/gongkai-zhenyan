(function () {
  var base = document.body.getAttribute("data-base") || "";
  var input = document.querySelector(".search input");
  var box = document.querySelector(".results");
  if (!input || !box) return;
  var items = [];

  fetch(base + "assets/index.json")
    .then(function (r) { return r.json(); })
    .then(function (data) { items = data; });

  function norm(s) {
    return Array.from((s || "").toLowerCase().normalize("NFKC"), function (char) {
      return window.traditionalToSimplified[char] || char;
    }).join("").replace(/\s+/g, "");
  }

  function render(list) {
    if (!list.length) {
      box.hidden = false;
      box.innerHTML = '<div class="empty">没有对上的咒或佛菩萨</div>';
      return;
    }
    box.hidden = false;
    box.innerHTML = list.map(function (it) {
      return '<a href="' + base + it.url + '"><span class="k">' + it.kind +
        '</span>' + it.title + '</a>';
    }).join("");
  }

  input.addEventListener("input", function () {
    var q = norm(input.value);
    if (!q) {
      box.hidden = true;
      box.innerHTML = "";
      return;
    }
    render(items.filter(function (it) {
      return norm(it.blob).indexOf(q) !== -1;
    }).slice(0, 8));
  });

  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
      var first = box.querySelector("a");
      if (first) window.location = first.href;
    }
    if (e.key === "Escape") {
      box.hidden = true;
    }
  });

  document.addEventListener("click", function (e) {
    if (!e.target.closest(".search")) box.hidden = true;
  });
})();
