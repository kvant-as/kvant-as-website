// Согласие на cookie.
// Пока посетитель не нажал «Принять», сервер не сохраняет сессионную cookie
// (см. ConsentSessionInterface в website/__init__.py) и сам этот скрипт ничего не пишет
// в браузер. Отказ тоже нигде не запоминается — поэтому после полной перезагрузки
// баннер появится снова (при AJAX-переходах — нет, состояние живёт в памяти вкладки).
//
// Действия, которым cookie необходима (отправка форм — CSRF-защита, смена языка),
// без согласия не выполняются: показывается баннер с объяснением, а после «Принять»
// действие продолжается само.
// Скрипт подключён внутри <main>, а разметка баннера — в конце <body>, поэтому
// запускаемся, когда страница разобрана целиком.
function initCookieConsent() {
  'use strict';

  var NAME = 'cookie_consent';
  var banner = document.getElementById('cookie-banner');
  if (!banner) return;
  var reasonEl = banner.querySelector('[data-cookie-reason]');
  var pending = null;

  function hasConsent() {
    return document.cookie.split('; ').indexOf(NAME + '=1') !== -1;
  }

  function show(reason) {
    if (reason) {
      reasonEl.textContent = banner.getAttribute('data-reason-' + reason) || '';
      reasonEl.classList.remove('hidden');
    } else {
      reasonEl.classList.add('hidden');
    }
    var wasOpen = banner.classList.contains('is-open');
    banner.classList.remove('hidden');
    requestAnimationFrame(function () {
      banner.classList.add('is-open');
      if (wasOpen) { // уже открыт — «подталкиваем», чтобы заметили
        banner.classList.remove('is-attention');
        void banner.offsetWidth;
        banner.classList.add('is-attention');
      }
    });
    // Фокус переводим только когда баннер вызван действием посетителя, а не при загрузке.
    if (reason !== undefined) banner.querySelector('[data-cookie-accept]').focus({ preventScroll: true });
  }

  function hide() {
    banner.classList.remove('is-open');
    setTimeout(function () { if (!banner.classList.contains('is-open')) banner.classList.add('hidden'); }, 350);
  }

  // Токен CSRF на странице был выдан без сохранения сессии — он недействителен.
  // После согласия заново запрашиваем текущую страницу: сервер уже сохранит сессию,
  // и мы подставим свежий токен во все формы.
  function refreshCsrf() {
    if (!document.querySelector('input[name="csrf_token"], meta[name="csrf-token"]')) return Promise.resolve();
    return fetch(location.href, { credentials: 'same-origin', headers: { 'X-Requested-With': 'fetch' } })
      .then(function (r) { return r.text(); })
      .then(function (html) {
        var doc = new DOMParser().parseFromString(html, 'text/html');
        var meta = doc.querySelector('meta[name="csrf-token"]');
        if (!meta) return;
        var token = meta.getAttribute('content');
        var current = document.querySelector('meta[name="csrf-token"]');
        if (current) current.setAttribute('content', token);
        document.querySelectorAll('input[name="csrf_token"]').forEach(function (i) { i.value = token; });
      });
  }

  banner.querySelector('[data-cookie-accept]').addEventListener('click', function () {
    document.cookie = NAME + '=1; Max-Age=31536000; Path=/; SameSite=Lax' + (location.protocol === 'https:' ? '; Secure' : '');
    hide();
    document.dispatchEvent(new Event('cookie-consent'));
    var next = pending;
    pending = null;
    refreshCsrf().then(function () { if (next) next(); }, function () { if (next) next(); });
  });

  banner.querySelector('[data-cookie-decline]').addEventListener('click', function () {
    // Если согласие было дано раньше — отзываем; сессионную cookie сервер удалит сам
    // при следующем запросе (она HttpOnly, из JS её не стереть).
    document.cookie = NAME + '=; Max-Age=0; Path=/; SameSite=Lax';
    fetch('/', { method: 'HEAD', credentials: 'same-origin' }).catch(function () {});
    // Настройки версии для слабовидящих (static/js/a11y.js) тоже забываем.
    try { localStorage.removeItem('kvant-a11y'); } catch (err) { /* нет доступа */ }
    pending = null;
    hide();
  });

  // Отправка формы без согласия: останавливаем и объясняем.
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (hasConsent() || !form.querySelector('input[name="csrf_token"]')) return;
    e.preventDefault();
    pending = function () { form.submit(); };
    show('form');
  }, true);

  // Смена языка без согласия: выбор негде запомнить — тоже спрашиваем.
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="/lang/"]');
    if (!a || hasConsent()) return;
    e.preventDefault();
    pending = function () { location.href = a.href; };
    show('lang');
  }, true);

  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('[data-cookie-settings]')) show(null);
  });

  if (!hasConsent()) setTimeout(function () { show(); }, 600);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initCookieConsent);
else initCookieConsent();
