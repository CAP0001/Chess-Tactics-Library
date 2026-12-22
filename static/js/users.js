document.addEventListener('DOMContentLoaded', () => {
    const modal = document.getElementById('userModal');
    const closeBtn = document.getElementById('closeModalBtn');
    const modalAvatar = document.getElementById('modalAvatar');
    const modalUsername = document.getElementById('modalUsername');
    const friendForm = document.getElementById('friendForm');
    const friendActionBtn = document.getElementById('friendActionBtn');
    const viewProfileBtn = document.getElementById('viewProfileBtn');
    const messageUserBtn = document.getElementById('messageUserBtn');
    const blockForm = document.getElementById('blockForm');
    const blockActionBtn = document.getElementById('blockActionBtn');

    if (modal) {
        document.querySelectorAll('.clickable-card').forEach(card => {
            card.addEventListener('click', () => {
                const id = card.dataset.id;
                const username = card.dataset.username;
                const avatar = card.dataset.avatar;
                const status = card.dataset.status;
                const isBlocked = card.dataset.blocked === '1';
                const profileUrl = card.dataset.profileUrl;
                const chatUrl = card.dataset.chatUrl;

                modalUsername.textContent = username;
                modalAvatar.src = avatar;

                if (viewProfileBtn && profileUrl) {
                    viewProfileBtn.href = profileUrl;
                }

                if (messageUserBtn) {
                    if (chatUrl && !isBlocked) {
                        messageUserBtn.href = chatUrl;
                        messageUserBtn.style.display = '';
                    } else {
                        messageUserBtn.href = '#';
                        messageUserBtn.style.display = 'none';
                    }
                }

                if (friendForm && friendActionBtn) {
                    if (isBlocked) {
                        friendForm.style.display = 'none';
                    } else {
                        friendForm.style.display = '';
                        if (status === 'friend') {
                            friendForm.action = `/users/remove-friend/${id}/`;
                            friendActionBtn.textContent = 'Удалить из друзей';
                            friendActionBtn.className = 'modal-btn btn-remove';
                        } else if (status === 'sent') {
                            friendForm.action = `/users/cancel-request/${id}/`;
                            friendActionBtn.textContent = 'Отменить заявку';
                            friendActionBtn.className = 'modal-btn btn-cancel';
                        } else {
                            friendForm.action = `/users/send-request/${id}/`;
                            friendActionBtn.textContent = 'Добавить в друзья';
                            friendActionBtn.className = 'modal-btn btn-add';
                        }
                    }
                }

                if (blockForm && blockActionBtn) {
                    blockForm.action = `/users/toggle-block/${id}/`;
                    blockActionBtn.textContent = isBlocked
                        ? 'Разблокировать пользователя'
                        : 'Заблокировать пользователя';
                    blockActionBtn.className = isBlocked
                        ? 'modal-btn btn-cancel'
                        : 'modal-btn btn-remove';
                }

                modal.style.display = 'flex';
            });
        });

        const closeModal = () => {
            modal.style.display = 'none';
        };

        closeBtn?.addEventListener('click', closeModal);

        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal();
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && modal.style.display === 'flex') {
                closeModal();
            }
        });
    }

    const refreshUnreadBadges = async () => {
        if (document.hidden) return;
        try {
            const res = await fetch('/chat/unread-counts/', { cache: 'no-store' });
            if (!res.ok) return;
            const data = await res.json();
            const counts = data.counts || {};

            document.querySelectorAll('.user-card[data-user-id]').forEach(card => {
                const uid = card.dataset.userId;
                const badge = card.querySelector('.unread-badge');
                if (!badge) return;

                const n = Number(counts[uid] || 0);
                if (n > 0) {
                    const prev = Number(badge.textContent || 0);
                    badge.textContent = n > 99 ? '99+' : String(n);
                    badge.hidden = false;
                    if (n !== prev) {
                        badge.style.animation = 'none';
                        badge.offsetHeight;
                        badge.style.animation = '';
                    }
                } else {
                    badge.textContent = '';
                    badge.hidden = true;
                }
            });
        } catch {
            // игнорируем кратковременные ошибки сети
        }
    };

    refreshUnreadBadges();
    setInterval(refreshUnreadBadges, 3000);
});
