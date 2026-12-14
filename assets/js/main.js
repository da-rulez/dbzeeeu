(function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', nav.classList.contains('open'));
    });
  }
})();

(function () {
  // Populate any #version-pill on the page with the tag name of the
  // latest GitHub Release of the launcher. Hides the pill on failure
  // so a missing/private release doesn't leave a placeholder visible.
  var pill = document.getElementById('version-pill');
  if (!pill) return;
  fetch('https://api.github.com/repos/da-rulez/dbzeeeu/releases/latest', {
    headers: { 'Accept': 'application/vnd.github+json' }
  })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (data) {
      if (data && data.tag_name) {
        pill.textContent = data.tag_name;
        pill.removeAttribute('hidden');
      }
    })
    .catch(function () { /* leave hidden */ });
})();

(function () {
  // Carry where a visitor came from into the play link, so the game's
  // client report (ClientDiag "ref") says which post or site sent them.
  // Source: ?ref= on the page URL, else the referring site's host.
  // First touch wins and is kept for the visit's later pages.
  var KEY = 'dbzee_ref';
  var ref = '';
  try {
    ref = new URLSearchParams(location.search).get('ref') || '';
    if (!ref && document.referrer) {
      var host = new URL(document.referrer).hostname.replace(/^www\./, '');
      if (host && !/(^|\.)dbzee\.eu$/.test(host)) ref = 'site:' + host;
    }
    if (ref) {
      if (!sessionStorage.getItem(KEY)) sessionStorage.setItem(KEY, ref.slice(0, 64));
    }
    ref = sessionStorage.getItem(KEY) || '';
  } catch (e) { return; }
  if (!ref) return;
  var links = document.querySelectorAll('a[href^="https://api.dbzee.eu/play"]');
  for (var i = 0; i < links.length; i++) {
    try {
      var u = new URL(links[i].href);
      if (!u.searchParams.get('ref')) {
        u.searchParams.set('ref', ref);
        links[i].href = u.toString();
      }
    } catch (e) {}
  }
})();
