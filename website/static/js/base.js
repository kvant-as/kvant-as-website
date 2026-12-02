// Общий JS сайта: мобильное меню, анимации при прокрутке и AJAX-переходы между страницами.
// Всё, что зависит от содержимого страницы, вызывается через initPage(root) — и при первой
// загрузке, и после каждого AJAX-перехода.
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Мобильное меню ---------- */
  var menuBtn = document.getElementById('mobile-menu-toggle');
  var menu = document.getElementById('mobile-menu');

  function closeMenu() {
    if (!menuBtn || !menu) return;
    menu.classList.add('hidden');
    menuBtn.setAttribute('aria-expanded', 'false');
    document.getElementById('icon-burger').classList.remove('hidden');
    document.getElementById('icon-close').classList.add('hidden');
  }
  function openMenu() {
    menu.classList.remove('hidden');
    menuBtn.setAttribute('aria-expanded', 'true');
    document.getElementById('icon-burger').classList.add('hidden');
    document.getElementById('icon-close').classList.remove('hidden');
  }
  if (menuBtn && menu) {
    menuBtn.addEventListener('click', function () {
      if (menuBtn.getAttribute('aria-expanded') === 'true') closeMenu(); else openMenu();
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMenu(); });
    window.matchMedia('(min-width: 768px)').addEventListener('change', function (e) {
      if (e.matches) closeMenu();
    });
  }
  function closeDropdowns() {
    document.querySelectorAll('header details[open]').forEach(function (d) { d.removeAttribute('open'); });
  }

  /* ---------- Появление блоков при прокрутке ---------- */
  var revealObserver = 'IntersectionObserver' in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-visible');
      revealObserver.unobserve(entry.target);
      entry.target.querySelectorAll('[data-counter]').forEach(runCounter);
    });
  // threshold 0: блок появляется, как только его верх заходит на экран (с отступом 8% снизу).
  // Порог в долях высоты (например 0.12) не годится: у высокой секции — каталога проектов —
  // 12% её высоты больше видимой части экрана, и она не появлялась без прокрутки.
  }, { threshold: 0, rootMargin: '0px 0px -8% 0px' }) : null;

  function initReveal(root) {
    // Секции без data-reveal тоже анимируем — так новые страницы получают эффект без правок шаблона.
    root.querySelectorAll('section:not([data-reveal])').forEach(function (s) {
      if (!s.querySelector('[data-reveal]')) s.setAttribute('data-reveal', '');
    });
    // Карточки в сетках без явного stagger-item появляются «веером».
    root.querySelectorAll('[data-reveal] .grid').forEach(function (grid) {
      var i = 0;
      Array.prototype.forEach.call(grid.children, function (child) {
        if (child.classList.contains('stagger-item') || child.tagName === 'SCRIPT') return;
        child.classList.add('stagger-item');
        child.style.setProperty('--stagger-delay', Math.min(i++, 8) * 0.07 + 's');
      });
    });
    var targets = root.querySelectorAll('[data-reveal]:not(.is-visible)');
    targets.forEach(function (el) {
      if (revealObserver && !reduceMotion) revealObserver.observe(el);
      else {
        el.classList.add('is-visible');
        el.querySelectorAll('[data-counter]').forEach(runCounter);
      }
    });
  }

  /* ---------- Счётчики: «30+» досчитывает от 0 до 30, суффикс сохраняется ---------- */
  function runCounter(el) {
    if (el.dataset.counted) return;
    el.dataset.counted = '1';
    var match = el.textContent.trim().match(/^(\D*)(\d+)(.*)$/);
    if (!match || reduceMotion) return;
    var prefix = match[1], target = parseInt(match[2], 10), suffix = match[3];
    var start = null, duration = 1400;
    function step(ts) {
      if (start === null) start = ts;
      var p = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = prefix + Math.round(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(step);
    }
    el.textContent = prefix + '0' + suffix;
    requestAnimationFrame(step);
  }

  /* ---------- Параллакс, прогресс прокрутки, тень шапки ---------- */
  var parallaxEls = [];
  var progressBar = document.getElementById('scroll-progress');
  var header = document.querySelector('header');
  var ticking = false;

  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      ticking = false;
      var y = window.scrollY;
      var max = document.documentElement.scrollHeight - window.innerHeight;
      if (progressBar) progressBar.style.transform = 'scaleX(' + (max > 0 ? y / max : 0) + ')';
      if (header) header.classList.toggle('is-scrolled', y > 8);
      if (reduceMotion) return;
      parallaxEls.forEach(function (el) {
        var speed = parseFloat(el.getAttribute('data-parallax')) || 0.2;
        // Свойство translate складывается с transform, поэтому не ломает animate-drift и hover-эффекты.
        el.style.translate = '0 ' + (y * speed).toFixed(1) + 'px';
      });
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);

  /* ---------- Скелетоны: пока грузятся данные из БД и картинки ---------- */
  function sk(cls, style) {
    return '<div class="skeleton ' + (cls || '') + '"' + (style ? ' style="' + style + '"' : '') + '></div>';
  }
  function skHeader() {
    return '<section class="max-w-6xl mx-auto px-6 pt-16 pb-12 md:pt-20 md:pb-16">' +
      sk('h-3 mb-6', 'width:7rem') + sk('h-10 sm:h-12 mb-3', 'width:min(34rem,90%)') +
      sk('h-10 sm:h-12', 'width:min(22rem,65%)') + '</section>';
  }
  function skRepeat(n, html) { var out = ''; for (var i = 0; i < n; i++) out += html; return out; }
  function skTextLines(n) {
    var out = '';
    for (var i = 0; i < n; i++) out += sk('h-3.5 mb-3', 'width:' + (i === n - 1 ? 60 : 92 - (i % 3) * 6) + '%');
    return out;
  }

  // Каркас для страниц, которые собираются из БД: каталог проектов, новости, вакансии,
  // карточки проекта/новости и главная (избранные проекты + последняя новость).
  function skeletonFor(path) {
    var wrap = function (inner) { return '<section class="max-w-6xl mx-auto px-6 pb-24">' + inner + '</section>'; };
    var detail = '<section class="max-w-6xl mx-auto px-6 pt-16 pb-10 md:pt-20">' + sk('h-3 mb-8', 'width:8rem') +
      sk('h-3 mb-4', 'width:5rem') + sk('h-10 sm:h-12 mb-4', 'width:min(36rem,90%)') + sk('h-5', 'width:min(26rem,70%)') +
      '</section>' + wrap(sk('aspect-[16/9] mb-12') + '<div class="max-w-3xl">' + skTextLines(7) + '</div>');

    if (/^\/(projects|news)\/[^/]+\/?$/.test(path)) return detail;
    if (/^\/projects\/?$/.test(path)) {
      return skHeader() +
        '<section class="max-w-6xl mx-auto px-6 pb-10"><div class="flex gap-8 border-b border-white/10 pb-4">' +
        skRepeat(4, sk('h-3', 'width:5rem')) + '</div></section>' +
        wrap('<div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">' +
          skRepeat(6, '<div class="relative aspect-[4/5] border border-white/10">' + sk('absolute inset-0') +
            '<div class="absolute left-6 right-6 bottom-6">' + sk('h-2.5 mb-3 bg-white/10', 'width:5rem') + sk('h-5', 'width:70%') + '</div></div>') +
          '</div>');
    }
    if (/^\/news\/?$/.test(path)) {
      return skHeader() + wrap('<div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">' +
        skRepeat(6, '<div class="border border-white/10">' + sk('aspect-[16/9]') +
          '<div class="p-6">' + sk('h-3 mb-4', 'width:6rem') + sk('h-5 mb-3', 'width:85%') + skTextLines(2) + '</div></div>') +
        '</div>');
    }
    if (/^\/jobs\/?$/.test(path)) {
      return skHeader() + wrap('<div class="grid sm:grid-cols-2 gap-px bg-white/10 border border-white/10">' +
        skRepeat(4, '<div class="bg-ink p-8">' + sk('h-6 mb-5', 'width:60%') + skTextLines(3) + '</div>') + '</div>');
    }
    if (path === '/') {
      return '<section class="max-w-6xl mx-auto px-6 pt-20 pb-16 md:pt-28 md:pb-20">' + sk('h-3 mb-6', 'width:8rem') +
        sk('h-12 md:h-14 mb-3', 'width:min(40rem,90%)') + sk('h-12 md:h-14 mb-3', 'width:min(30rem,75%)') +
        sk('h-12 md:h-14 mb-8', 'width:min(36rem,85%)') + '<div class="max-w-xl">' + skTextLines(3) + '</div>' +
        '<div class="mt-10 flex gap-4">' + sk('h-12 rounded-full', 'width:11rem') + sk('h-12 rounded-full', 'width:10rem') + '</div></section>' +
        wrap('<div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">' + skRepeat(3, sk('aspect-[4/5] border border-white/10')) + '</div>');
    }
    return null; // статичные страницы грузятся мгновенно — каркас не нужен
  }

  // Картинки из БД (обложки, фото проектов): пока файл не загрузился, на его месте
  // переливается скелетон, затем фото плавно проявляется.
  function initImageSkeletons(root) {
    root.querySelectorAll('img').forEach(function (img) {
      if (img.dataset.skeleton || img.closest('header, footer')) return;
      img.dataset.skeleton = '1';
      // Файла нет на диске — прячем картинку, чтобы не было иконки «битое фото» с подписью.
      var hideBroken = function () { img.style.visibility = 'hidden'; };
      if (img.complete) { // уже загружена (или битая — тогда скелетон не нужен)
        if (!img.naturalWidth) hideBroken();
        return;
      }
      var box = img.parentElement;
      img.classList.add('img-fade', 'img-pending');
      box.classList.add('skeleton-box');
      var done = function () {
        img.classList.remove('img-pending');
        box.classList.remove('skeleton-box');
      };
      img.addEventListener('load', done, { once: true });
      img.addEventListener('error', function () { done(); hideBroken(); }, { once: true });
    });
  }

  function initPage(root) {
    parallaxEls = Array.prototype.slice.call(document.querySelectorAll('[data-parallax]'));
    initImageSkeletons(root);
    initReveal(root);
    markActiveNav();
    onScroll();
  }

  function markActiveNav() {
    var path = location.pathname;
    document.querySelectorAll('header a[href]').forEach(function (a) {
      var href = a.getAttribute('href');
      var active = href === path || (href !== '/' && href.charAt(0) === '/' && path.indexOf(href + '/') === 0);
      a.classList.toggle('is-active', active);
      if (active) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
  }

  /* ---------- AJAX-переходы между страницами ---------- */
  var pageRoot = document.getElementById('page-root');
  var loader = document.getElementById('page-loader');
  var cache = {};
  var currentRequest = 0;

  function isAjaxLink(a, e) {
    if (!a || !pageRoot || !window.fetch || !window.history.pushState) return false;
    if (e && (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return false;
    if (a.target && a.target !== '_self') return false;
    if (a.hasAttribute('download') || a.hasAttribute('data-no-ajax')) return false;
    var url = new URL(a.href, location.href);
    if (url.origin !== location.origin) return false;
    if (/^\/(admin|static|lang|login|logout)(\/|$)/.test(url.pathname)) return false;
    if (/\.\w{2,5}$/.test(url.pathname)) return false; // ссылки на файлы
    // Якорь на этой же странице — пусть браузер просто прокрутит.
    if (url.pathname === location.pathname && url.search === location.search && url.hash) return false;
    return true;
  }

  function fetchPage(url) {
    var entry = cache[url];
    if (entry && Date.now() - entry.time < 30000) return entry.promise;
    var promise = fetch(url, { headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin' })
      .then(function (res) {
        var type = res.headers.get('content-type') || '';
        if (type.indexOf('text/html') === -1) throw new Error('not html');
        return res.text().then(function (html) { return { html: html, url: res.url }; });
      });
    cache[url] = { promise: promise, time: Date.now() };
    promise.catch(function () { delete cache[url]; });
    return promise;
  }

  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  function runScripts(root) {
    root.querySelectorAll('script').forEach(function (old) {
      var s = document.createElement('script');
      Array.prototype.forEach.call(old.attributes, function (attr) { s.setAttribute(attr.name, attr.value); });
      s.textContent = old.textContent;
      old.parentNode.replaceChild(s, old);
    });
  }

  function navigate(href, push) {
    var id = ++currentRequest;
    closeMenu();
    closeDropdowns();
    // При переходе вперёд запоминаем прокрутку текущей страницы, чтобы «Назад» вернул туда же.
    // При «Назад/Вперёд» location уже указывает на целевую страницу — берём её сохранённую позицию.
    var savedY = (!push && history.state && history.state.scrollY) || 0;
    if (push) history.replaceState({ ajax: true, scrollY: window.scrollY }, '', location.href);

    if (loader) loader.classList.add('is-loading');
    pageRoot.classList.add('is-leaving');

    // Если страница с данными из БД не успела загрузиться, пока старая гаснет, —
    // показываем её «скелет», чтобы было видно, что идёт загрузка.
    var pagePromise = fetchPage(href);
    var settled = false;
    pagePromise.then(function () { settled = true; }, function () { settled = true; });
    var skeleton = skeletonFor(new URL(href, location.href).pathname);
    var leaving = wait(reduceMotion ? 0 : 220).then(function () {
      if (settled || !skeleton || id !== currentRequest) return;
      pageRoot.innerHTML = skeleton;
      pageRoot.setAttribute('aria-busy', 'true');
      pageRoot.classList.remove('is-leaving');
      window.scrollTo({ top: 0, behavior: 'instant' });
    });

    return Promise.all([pagePromise, leaving]).then(function (results) {
      pageRoot.removeAttribute('aria-busy');
      if (id !== currentRequest) return;
      var page = results[0];
      var doc = new DOMParser().parseFromString(page.html, 'text/html');
      var newRoot = doc.getElementById('page-root');
      if (!newRoot) { location.href = href; return; }

      var finalUrl = new URL(page.url || href, location.href);
      finalUrl.hash = new URL(href, location.href).hash;
      if (push) history.pushState({ ajax: true, scrollY: 0 }, '', finalUrl.href);
      lastPage = location.pathname + location.search;

      document.title = doc.title;
      var csrfNew = doc.querySelector('meta[name="csrf-token"]');
      var csrfOld = document.querySelector('meta[name="csrf-token"]');
      if (csrfNew && csrfOld) csrfOld.setAttribute('content', csrfNew.getAttribute('content'));

      pageRoot.innerHTML = newRoot.innerHTML;
      runScripts(pageRoot);

      var target = finalUrl.hash && document.getElementById(decodeURIComponent(finalUrl.hash.slice(1)));
      window.scrollTo({ top: target ? target.getBoundingClientRect().top + window.scrollY - 80 : savedY, behavior: 'instant' });

      initPage(pageRoot);
      pageRoot.classList.remove('is-leaving');
      pageRoot.classList.add('is-entering');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { pageRoot.classList.remove('is-entering'); });
      });
    }).catch(function () {
      if (id === currentRequest) location.href = href;
    }).then(function () {
      if (id === currentRequest && loader) loader.classList.remove('is-loading');
    });
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!isAjaxLink(a, e)) return;
    e.preventDefault();
    var href = new URL(a.href, location.href).href;
    if (href === location.href) { window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
    navigate(href, true);
  });

  // Предзагрузка при наведении — к клику страница обычно уже скачана.
  document.addEventListener('mouseover', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (a && isAjaxLink(a) && a.href !== location.href) fetchPage(new URL(a.href, location.href).href).catch(function () {});
  });

  var lastPage = location.pathname + location.search;
  window.addEventListener('popstate', function () {
    var page = location.pathname + location.search;
    if (page === lastPage) return; // изменился только #якорь — перезагружать нечего
    navigate(location.href, false);
  });

  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  history.replaceState({ ajax: true, scrollY: window.scrollY }, '', location.href);

  initPage(document);
})();
