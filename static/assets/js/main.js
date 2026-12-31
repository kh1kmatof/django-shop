(function () {
    const root = document.documentElement;
    const text = document.body.dataset;

    function esc(value) {
        const el = document.createElement('div');
        el.textContent = value;
        return el.innerHTML.replace(/"/g, '&quot;');
    }

    function getCSRFToken() {
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        if (match) return decodeURIComponent(match[1]);
        const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        return input ? input.value : '';
    }

    async function post(url, fields = {}) {
        const body = new FormData();
        Object.entries(fields).forEach(([key, value]) => body.append(key, value));
        const res = await fetch(url, {
            method: 'POST',
            headers: { 'X-CSRFToken': getCSRFToken(), 'X-Requested-With': 'XMLHttpRequest' },
            body,
        });
        return res.json();
    }

    function hideToast(el, delay) {
        setTimeout(() => {
            el.style.opacity = '0';
            setTimeout(() => el.remove(), 260);
        }, delay);
    }

    function showToast(message, isError = false) {
        const el = document.createElement('div');
        el.className = isError ? 'toast error' : 'toast';
        el.textContent = message;
        document.getElementById('toast-stack').appendChild(el);
        hideToast(el, 3200);
    }

    function updateBadge(name, count) {
        document.querySelectorAll(`[data-badge="${name}"]`).forEach((el) => {
            el.textContent = count;
            el.classList.toggle('is-zero', count <= 0);
        });
    }

    // Brings every cart element on the page in line with the server's answer.
    function renderCart(data) {
        const items = new Map(data.items.map((item) => [String(item.id), item]));
        updateBadge('cart', data.cart_count);

        document.querySelectorAll('[data-cart-control]').forEach((control) => {
            const quantity = items.get(control.dataset.cartControl)?.quantity || 0;
            control.classList.toggle('in-cart', quantity > 0);
            control.querySelector('[data-quantity]').textContent = quantity;
            control.querySelector('[data-cart-step="inc"]').disabled = quantity >= Number(control.dataset.max);
        });

        if (!document.querySelector('[data-cart-page]')) return;
        if (items.size === 0) return location.reload();
        document.querySelectorAll('[data-cart-row]').forEach((row) => {
            const item = items.get(row.dataset.cartRow);
            if (item) row.querySelector('[data-cart-subtotal]').textContent = item.subtotal;
            else row.remove();
        });
        document.querySelectorAll('[data-cart-total]').forEach((el) => { el.textContent = data.formatted_total; });
        document.querySelectorAll('[data-cart-count]').forEach((el) => { el.textContent = data.cart_count; });
    }

    const authDialog = document.getElementById('auth-dialog');
    function askToSignIn(next) {
        if (!authDialog) return;
        authDialog.querySelectorAll('[data-auth-link]').forEach((link) => {
            link.search = `?next=${encodeURIComponent(next)}`;
        });
        authDialog.showModal();
    }
    authDialog?.addEventListener('click', (e) => {
        if (e.target === authDialog || e.target.closest('[data-close-dialog]')) authDialog.close();
    });

    document.getElementById('theme-toggle')?.addEventListener('click', () => {
        const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
        root.dataset.theme = next;
        localStorage.setItem('shopflow_theme', next);
    });

    const menuBtn = document.getElementById('mobile-menu-btn');
    menuBtn?.addEventListener('click', () => {
        const open = document.getElementById('cat-nav').classList.toggle('mobile-open');
        menuBtn.setAttribute('aria-expanded', open);
    });

    const filters = document.getElementById('filter-panel');
    if (filters && window.matchMedia('(max-width: 900px)').matches) filters.open = false;

    document.addEventListener('click', (e) => {
        document.querySelectorAll('details.lang[open]').forEach((menu) => {
            if (!menu.contains(e.target)) menu.open = false;
        });
    });

    // The cart lives in the session, so requests go one at a time or they overwrite each other.
    let queue = Promise.resolve();
    function sendCart(url, fields) {
        const request = queue.then(() => post(url, fields));
        queue = request.catch(() => {});
        return request.then((data) => {
            if (data.login_required) askToSignIn(location.pathname + location.search);
            else if (!data.ok) showToast(data.message || text.error, true);
            else renderCart(data);
        });
    }

    async function stepCart(btn) {
        const id = btn.closest('[data-cart-control]').dataset.cartControl;
        const step = btn.dataset.cartStep;
        if (step === 'add') await sendCart(`/cart/add/${id}/`, { quantity: 1 });
        else await sendCart(`/cart/update/${id}/`, { action: step });
    }

    const removeFromCart = (btn) => sendCart(`/cart/remove/${btn.dataset.cartRemove}/`);

    function requireLogin(btn) {
        askToSignIn(btn.getAttribute('href') || location.pathname + location.search);
    }

    async function toggleWish(btn) {
        const id = btn.dataset.wishToggle;
        const data = await post(`/wishlist/toggle/${id}/`);
        if (!data.ok) return;
        document.querySelectorAll(`[data-wish-toggle="${id}"]`).forEach((b) => b.classList.toggle('liked', data.in_wishlist));
        updateBadge('wish', data.wishlist_count);
        showToast(data.message);
    }

    const actions = [
        ['[data-login-required]', requireLogin],
        ['[data-cart-step]', stepCart],
        ['[data-cart-remove]', removeFromCart],
        ['[data-wish-toggle]', toggleWish],
    ];
    document.addEventListener('click', async (e) => {
        for (const [selector, handler] of actions) {
            const btn = e.target.closest(selector);
            if (!btn) continue;
            e.preventDefault();
            try { await handler(btn); } catch { showToast(text.error, true); }
            return;
        }
    });

    document.querySelectorAll('form[data-confirm]').forEach((form) => {
        form.addEventListener('submit', (e) => { if (!window.confirm(form.dataset.confirm)) e.preventDefault(); });
    });

    const searchInput = document.getElementById('live-search-input');
    const searchDropdown = document.getElementById('live-search-dropdown');
    if (searchInput && searchDropdown) {
        let timer = null;
        searchInput.addEventListener('input', () => {
            const q = searchInput.value.trim();
            clearTimeout(timer);
            if (q.length < 2) { searchDropdown.classList.remove('open'); return; }
            timer = setTimeout(async () => {
                try {
                    const res = await fetch(`/api/search/?q=${encodeURIComponent(q)}`);
                    const { results } = await res.json();
                    searchDropdown.innerHTML = results.length ? results.map((r) => `
                        <a href="${r.url}" class="search-result-item">
                            ${r.image ? `<img src="${esc(r.image)}" alt="">` : ''}
                            <span>
                                <span class="search-result-name">${esc(r.name)}</span>
                                <span class="search-result-price">${r.price} ${esc(text.currency)}</span>
                            </span>
                        </a>`).join('') : `<div class="search-empty">${esc(text.notFound)}</div>`;
                    searchDropdown.classList.add('open');
                } catch { searchDropdown.classList.remove('open'); }
            }, 250);
        });
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.search')) searchDropdown.classList.remove('open');
        });
    }

    const stars = document.querySelectorAll('.star-btn');
    const ratingInput = document.getElementById('review-rating-input');
    stars.forEach((btn) => btn.addEventListener('click', () => {
        ratingInput.value = btn.dataset.star;
        stars.forEach((b) => b.classList.toggle('active', b.dataset.star <= btn.dataset.star));
    }));

    // Pages restored by the Back button would show old cart quantities.
    window.addEventListener('pageshow', (e) => { if (e.persisted) location.reload(); });

    document.querySelectorAll('.flash-toast').forEach((el) => hideToast(el, 4500));
})();
