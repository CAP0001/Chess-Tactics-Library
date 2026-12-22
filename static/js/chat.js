document.addEventListener('DOMContentLoaded', () => {
    const shell = document.querySelector('.tg-chat-shell');
    if (!shell) return;

    const myId = Number(shell.dataset.myId);
    const sendUrl = shell.dataset.sendUrl;
    const pollUrl = shell.dataset.pollUrl;

    const box = document.getElementById('chatMessages');
    const form = document.getElementById('chatForm');
    const input = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    const scrollBottomBtn = document.getElementById('scrollBottomBtn');
    const csrf = form?.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

    let lastId = Number(box?.querySelector('.tg-msg-row:last-of-type')?.dataset.id || 0);
    let isPolling = false;
    let isSending = false;

    const isNearBottom = () => {
        if (!box) return true;
        return box.scrollHeight - box.scrollTop - box.clientHeight < 120;
    };

    const scrollToBottom = (smooth = false) => {
        if (!box) return;
        box.scrollTo({
            top: box.scrollHeight,
            behavior: smooth ? 'smooth' : 'auto',
        });
        if (scrollBottomBtn) scrollBottomBtn.hidden = true;
    };

    const autoResize = () => {
        if (!input) return;
        input.style.height = 'auto';
        input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
    };

    const removeEmptyState = () => {
        document.getElementById('chatEmptyState')?.remove();
    };

    const appendMessage = (m, forceScroll = false) => {
        if (!box || !m || !m.id) return;
        const msgId = Number(m.id);
        if (box.querySelector(`.tg-msg-row[data-id="${msgId}"]`)) return;

        removeEmptyState();
        const shouldStick = forceScroll || isNearBottom();

        const row = document.createElement('div');
        const isOut = Number(m.sender_id) === myId;
        row.className = `tg-msg-row ${isOut ? 'is-out' : 'is-in'}`;
        row.dataset.id = String(msgId);

        const bubble = document.createElement('div');
        bubble.className = 'tg-bubble';

        const textEl = document.createElement('div');
        textEl.className = 'tg-bubble-text';
        textEl.textContent = m.text;

        const metaEl = document.createElement('div');
        metaEl.className = 'tg-bubble-meta';

        const timeEl = document.createElement('span');
        timeEl.className = 'tg-time';
        timeEl.textContent = m.created_at || '';
        metaEl.appendChild(timeEl);

        if (isOut) {
            const ticks = document.createElement('span');
            ticks.className = 'tg-ticks';
            ticks.textContent = '✓✓';
            metaEl.appendChild(ticks);
        }

        bubble.append(textEl, metaEl);
        row.appendChild(bubble);
        box.appendChild(row);

        lastId = Math.max(lastId, msgId);

        if (shouldStick) {
            requestAnimationFrame(() => scrollToBottom(true));
        } else if (scrollBottomBtn) {
            scrollBottomBtn.hidden = false;
        }
    };

    scrollToBottom(false);

    box?.addEventListener('scroll', () => {
        if (!scrollBottomBtn) return;
        scrollBottomBtn.hidden = isNearBottom();
    });

    scrollBottomBtn?.addEventListener('click', () => scrollToBottom(true));

    input?.addEventListener('input', autoResize);

    input?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            form?.requestSubmit();
        }
    });

    const submitMessage = async () => {
        if (!input || isSending) return;
        const text = input.value.trim();
        if (!text) return;

        isSending = true;
        if (sendBtn) sendBtn.disabled = true;

        const prevText = input.value;
        input.value = '';
        autoResize();

        try {
            const res = await fetch(sendUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrf,
                },
                body: JSON.stringify({ text }),
            });

            if (!res.ok) {
                input.value = prevText;
                autoResize();
                return;
            }

            const data = await res.json();
            appendMessage(data, true);
        } finally {
            isSending = false;
            if (sendBtn) sendBtn.disabled = false;
            input.focus();
        }
    };

    form?.addEventListener('submit', (e) => {
        e.preventDefault();
        submitMessage();
    });

    const poll = async () => {
        if (isPolling || document.hidden) return;
        isPolling = true;
        try {
            const sep = pollUrl.includes('?') ? '&' : '?';
            const res = await fetch(`${pollUrl}${sep}after_id=${lastId}`, {
                cache: 'no-store',
            });
            if (!res.ok) return;
            const data = await res.json();
            (data.messages || []).forEach((m) => appendMessage(m, false));
        } catch {
            // игнорируем кратковременный обрыв сети
        } finally {
            isPolling = false;
        }
    };

    const timer = setInterval(poll, 1200);
    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) poll();
    });
    window.addEventListener('beforeunload', () => clearInterval(timer));
    if (data.blocked_by_other || data.blocked_by_me) {
        window.location.reload();
        return;
    }
});
