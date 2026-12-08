// Версия для слабовидящих (по мотивам ГОСТ Р 52872): крупный шрифт, контрастные
// цветовые схемы, отключение изображений и анимаций, увеличенный интервал.
// Включается кнопкой с «глазом» в шапке. Состояние — классы/атрибуты на <html>,
// всё оформление — в base.html (html.a11y ...).
//
// Настройки запоминаются в localStorage только при согласии на cookie
// (cookie_consent=1). Без согласия режим живёт до перезагрузки страницы: шапка
// не подменяется при AJAX-переходах, поэтому между страницами он сохраняется.
// Ранняя установка режима до отрисовки — инлайн-скрипт в <head> base.html.
(function () {
  'use strict';

  var KEY = 'kvant-a11y';
  var root = document.documentElement;
  var DEFAULTS = { on: false, size: '1', scheme: 'wb', img: 'on', spacing: '0' };

  function hasConsent() {
    return document.cookie.split('; ').indexOf('cookie_consent=1') !== -1;
  }

  function read() {
    var s = {};
    for (var k in DEFAULTS) s[k] = DEFAULTS[k];
    // Выбранные шрифт/цвет и т. п. помним, даже когда режим выключен.
    if (hasConsent()) {
      try {
        var saved = JSON.parse(localStorage.getItem(KEY) || 'null') || {};
        for (var j in DEFAULTS) if (saved[j] != null) s[j] = saved[j];
      } catch (e) { /* нет доступа */ }
    }
    s.on = root.classList.contains('a11y');
    ['size', 'scheme', 'img', 'spacing'].forEach(function (k) {
      var v = root.getAttribute('data-a11y-' + k);
      if (v) s[k] = v;
    });
    return s;
  }

  var state = read();

  function save() {
    if (!hasConsent()) return;
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* приватный режим */ }
  }

  function apply() {
    root.classList.toggle('a11y', state.on);
    ['size', 'scheme', 'img', 'spacing'].forEach(function (k) {
      if (state.on) root.setAttribute('data-a11y-' + k, state[k]);
      else root.removeAttribute('data-a11y-' + k);
    });

    var panel = document.getElementById('a11y-panel');
    if (panel) panel.classList.toggle('hidden', !state.on);
    document.querySelectorAll('[data-a11y-toggle]').forEach(function (b) {
      b.setAttribute('aria-pressed', state.on ? 'true' : 'false');
    });
    // Подсветка выбранных вариантов в панели.
    document.querySelectorAll('[data-a11y-set]').forEach(function (b) {
      var p = b.getAttribute('data-a11y-set').split(':');
      b.setAttribute('aria-pressed', state[p[0]] === p[1] ? 'true' : 'false');
    });
  }

  function set(patch) {
    for (var k in patch) state[k] = patch[k];
    apply();
    save();
  }

  document.addEventListener('click', function (e) {
    if (!e.target.closest) return;
    if (e.target.closest('[data-a11y-toggle]')) {
      set({ on: !state.on });
      if (state.on) {
        var first = document.querySelector('#a11y-panel [data-a11y-set]');
        if (first) first.focus({ preventScroll: true });
      }
      return;
    }
    if (e.target.closest('[data-a11y-off]')) {
      set({ on: false });
      var t = document.querySelector('[data-a11y-toggle]');
      if (t) t.focus({ preventScroll: true });
      return;
    }
    var opt = e.target.closest('[data-a11y-set]');
    if (opt) {
      var p = opt.getAttribute('data-a11y-set').split(':');
      var patch = {};
      patch[p[0]] = p[1];
      set(patch);
    }
  });

  // Согласие дали после того, как режим включили — запоминаем текущие настройки.
  document.addEventListener('cookie-consent', save);

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply);
  else apply();
})();
