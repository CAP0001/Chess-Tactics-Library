document.addEventListener('DOMContentLoaded', () => {
    // Сброс конкретного поля
    document.querySelectorAll('.reset-color-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const input = document.getElementById(btn.dataset.target);
            if (!input) return;

            input.value = input.dataset.default;
            input.dispatchEvent(new Event('input', { bubbles: true }));
        });
    });

    // Сброс всех полей сразу (если используете общую кнопку)
    const resetAllBtn = document.getElementById('reset-all-colors-btn');
    if (resetAllBtn) {
        resetAllBtn.addEventListener('click', () => {
            document.querySelectorAll('.color-picker-controls input[type="color"]').forEach(input => {
                if (input.dataset.default) {
                    input.value = input.dataset.default;
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                }
            });
        });
    }

    // Синхронизация ссылок на иконках Lichess и Chess.com с вводом пользователя
    const bindings = [
        ['id_lichess', 'lichess-site-link'],
        ['id_chesscom', 'chesscom-site-link'],
    ];

    bindings.forEach(([inputId, linkId]) => {
        const input = document.getElementById(inputId);
        const link = document.getElementById(linkId);
        if (!input || !link) return;

        const fallback = link.dataset.defaultUrl;
        const sync = () => {
            const val = input.value.trim();
            if (!val) {
                link.href = fallback;
                return;
            }
            link.href = /^https?:\/\//i.test(val) ? val : `https://${val}`;
        };

        input.addEventListener('input', sync);
        sync();
    });

    // Выпадающее меню выбора титула по клику на Member / активный титул
    const wrapper = document.getElementById('title-dropdown-wrapper');
    const trigger = document.getElementById('title-trigger');
    const menu = document.getElementById('title-dropdown-menu');
    const hiddenInput = document.getElementById('id_active_title');
    const labelEl = document.getElementById('active-title-label');

    if (wrapper && trigger && menu && hiddenInput && labelEl) {
        const closeMenu = () => {
            menu.classList.remove('is-open');
            trigger.setAttribute('aria-expanded', 'false');
        };

        trigger.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = menu.classList.toggle('is-open');
            trigger.setAttribute('aria-expanded', String(isOpen));
        });

        menu.querySelectorAll('button.title-option').forEach(option => {
            option.addEventListener('click', () => {
                const value = option.dataset.value || '';
                const text = option.dataset.label || 'Member';
                const cssClass = option.dataset.cssClass || '';

                hiddenInput.value = value;

                if (value) {
                    labelEl.textContent = text;
                    labelEl.className = `status-badge ${cssClass} status-badge--bold`.trim();
                } else {
                    labelEl.textContent = text;
                    labelEl.className = 'status-default';
                }

                menu.querySelectorAll('button.title-option').forEach(btn => {
                    btn.classList.toggle('is-selected', btn === option);
                });

                closeMenu();
            });
        });

        document.addEventListener('click', (e) => {
            if (!wrapper.contains(e.target)) {
                closeMenu();
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                closeMenu();
            }
        });
    }
});
