(() => {
    const panel = document.getElementById('cookie-preferences');
    const storageKey = 'kodee-cookie-choice-v1';
    let choice;
    let analyticsScript;
    let counterStarted = false;
    const counter = location.origin === 'https://kodee.kz' ? Number(panel.dataset.metrika) : 0;

    const viewport = window.visualViewport;
    let frame = 0;
    let visibleBottom;
    function placePanel() {
        if (panel.hidden) return;
        const bottom = viewport && viewport.scale === 1
            ? Math.floor(viewport.offsetTop + viewport.height)
            : null;
        if (visibleBottom === bottom) return;
        visibleBottom = bottom;
        panel.classList.toggle('is-viewport-positioned', bottom !== null);
        if (bottom !== null) panel.style.setProperty('--cookie-viewport-bottom', bottom + 'px');
    }

    function schedulePlacement() {
        if (panel.hidden || frame) return;
        frame = requestAnimationFrame(() => {
            frame = 0;
            placePanel();
        });
    }

    function reserveSpace() {
        const height = panel.hidden ? 0 : panel.offsetHeight;
        document.documentElement.style.setProperty('--cookie-panel-height', height + 'px');
    }

    function showPanel(visible) {
        panel.hidden = !visible;
        document.body.classList.toggle('cookie-panel-visible', visible);
        placePanel();
        reserveSpace();
    }

    viewport?.addEventListener('scroll', schedulePlacement, { passive: true });
    viewport?.addEventListener('resize', schedulePlacement);
    window.addEventListener('resize', () => {
        schedulePlacement();
        if (!panel.hidden && !('ResizeObserver' in window)) reserveSpace();
    });
    if ('ResizeObserver' in window) new ResizeObserver(reserveSpace).observe(panel);

    function readChoice() {
        try { return localStorage.getItem(storageKey); }
        catch (_) { return 'necessary'; }
    }

    function startAnalytics() {
        if (!counter || counterStarted) return;
        window.ym = window.ym || function () {
            (window.ym.a ||= []).push(arguments);
        };
        window.ym.l = Date.now();
        if (analyticsScript) {
            if (analyticsScript.dataset.loaded) analyticsScript.onload();
            return;
        }
        analyticsScript = document.createElement('script');
        analyticsScript.src = 'https://mc.yandex.ru/metrika/tag.js';
        analyticsScript.referrerPolicy = 'no-referrer';
        analyticsScript.onerror = () => {
            analyticsScript.remove();
            analyticsScript = null;
        };
        analyticsScript.onload = () => {
            analyticsScript.dataset.loaded = '1';
            if (choice === 'necessary' || readChoice() === 'necessary' || counterStarted ||
                typeof window.ym !== 'function') return;

            const page = new URL(location.origin);
            page.pathname = location.pathname;
            const query = new URLSearchParams(location.search);
            for (const key of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_id', 'utm_content', 'utm_term']) {
                if (query.has(key)) page.searchParams.set(key, query.get(key));
            }
            const referer = /^https?:\/\//i.test(document.referrer) ? new URL(document.referrer).origin : '';
            window.ym(counter, 'init', {
                defer: true, clickmap: false, trackLinks: false, webvisor: false,
                accurateTrackBounce: false, ecommerce: false, trackHash: false, sendTitle: false,
                disableYtm: true, url: page.href, referrer: referer,
            });
            counterStarted = true;
            window.ym(counter, 'hit', page.href, {referer});
        };
        document.head.append(analyticsScript);
    }

    function apply(next) {
        choice = next;
        if (next !== 'necessary') {
            startAnalytics();
        } else if (counterStarted) {
            const instance = window['yaCounter' + counter];
            if (typeof instance?.destruct === 'function') instance.destruct();
            else window.ym(counter, 'destruct');
            counterStarted = false;
        }
    }

    document.querySelectorAll('[data-cookie-settings]').forEach(button => {
        button.hidden = false;
        button.addEventListener('click', event => {
            event.preventDefault();
            showPanel(true);
            panel.querySelector('button').focus({ preventScroll: true });
        });
    });
    panel.querySelectorAll('[data-cookie-choice]').forEach(button => {
        button.addEventListener('click', () => {
            showPanel(false);
            try { localStorage.setItem(storageKey, button.dataset.cookieChoice); }
            catch (_) { apply('necessary'); return; }
            apply(button.dataset.cookieChoice);
        });
    });
    window.addEventListener('storage', event => {
        if (event.key === storageKey || event.key === null) apply(readChoice());
    });
    window.addEventListener('pageshow', event => {
        if (event.persisted) apply(readChoice());
    });
    apply(readChoice());
})();
