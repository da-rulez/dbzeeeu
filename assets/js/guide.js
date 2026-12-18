/* DBZee guide pages: the technique type filter. Everything else on these
   pages is static HTML (built by tools/build-site.py). */
(function () {
  var bar = document.getElementById('tech-filters');
  var grid = document.getElementById('tech-grid');
  if (!bar || !grid) return;
  bar.addEventListener('click', function (e) {
    var btn = e.target.closest('.wiki-chip');
    if (!btn) return;
    Array.prototype.forEach.call(bar.children, function (c) { c.classList.toggle('active', c === btn); });
    var want = btn.dataset.type;
    Array.prototype.forEach.call(grid.children, function (card) {
      card.style.display = (want === 'all' || card.dataset.type === want) ? '' : 'none';
    });
  });
})();
