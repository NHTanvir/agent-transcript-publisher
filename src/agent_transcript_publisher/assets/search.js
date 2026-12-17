(function () {
  var q = document.getElementById("q");
  var count = document.getElementById("count");
  var rounds = Array.prototype.slice.call(document.querySelectorAll(".round"));
  q.addEventListener("input", function () {
    var needle = q.value.trim().toLowerCase();
    var shown = 0;
    rounds.forEach(function (r) {
      var hit = !needle || r.textContent.toLowerCase().indexOf(needle) !== -1;
      r.classList.toggle("hide", !hit);
      if (hit) shown++;
      if (hit && needle) r.querySelectorAll("details").forEach(function (d) { if (d.textContent.toLowerCase().indexOf(needle) !== -1) d.open = true; });
    });
    count.textContent = needle ? shown + " of " + rounds.length + " turns match" : "";
  });
})();
