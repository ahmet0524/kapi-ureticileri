/* cihanpandoor.com statik site yardımcıları
 * 1) WordPress'in sayfaya göre verdiği "aktif menü" sınıflarını geri ekler.
 * 2) İletişim ve Teklif Al formlarını Web3Forms üzerinden gönderir
 *    (Contact Form 7 / Elfsight yerine; aynı görünüm sınıfları korunur).
 */
(function () {
  var path = location.pathname.replace(/\/?$/, '/');

  // ---- aktif menü
  document.querySelectorAll('li.menu-item > a[href]').forEach(function (a) {
    var href = a.getAttribute('href');
    if (!href || href.charAt(0) !== '/') return;
    if (href.replace(/\/?$/, '/') !== path) return;
    var li = a.parentElement;
    li.classList.add('current-menu-item', 'current_page_item');
    var p = li.parentElement && li.parentElement.closest('li.menu-item');
    while (p) {
      p.classList.add('current-menu-ancestor', 'current-menu-parent');
      p = p.parentElement && p.parentElement.closest('li.menu-item');
    }
  });

  // ---- formlar
  document.querySelectorAll('form.cp-static-form').forEach(function (form) {
    var out = form.querySelector('.wpcf7-response-output');
    var btn = form.querySelector('[type=submit]');
    function show(msg, ok) {
      if (!out) return;
      out.textContent = msg;
      out.setAttribute('aria-hidden', 'false');
      form.classList.remove('sent', 'invalid', 'failed');
      form.classList.add(ok ? 'sent' : 'invalid');
      out.style.display = 'block';
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.checkValidity()) {
        show(out ? out.dataset.err : 'Error', false);
        form.reportValidity();
        return;
      }
      var data = {};
      new FormData(form).forEach(function (v, k) { data[k] = v; });
      data.page = location.href;
      if (btn) btn.disabled = true;
      fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(data),
      })
        .then(function (r) { return r.json(); })
        .then(function (j) {
          if (j && j.success) {
            show(out ? out.dataset.ok : 'OK', true);
            form.reset();
            if (window.gtag) window.gtag('event', 'generate_lead', { form_name: form.dataset.formName || 'form' });
          } else {
            show((j && j.message) || (out ? out.dataset.err : 'Error'), false);
          }
        })
        .catch(function () { show(out ? out.dataset.err : 'Error', false); })
        .finally(function () { if (btn) btn.disabled = false; });
    });
  });
})();
