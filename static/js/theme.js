document.addEventListener('DOMContentLoaded', () => {
    const themeBtn = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const favicon = document.getElementById('favicon');
    const body = document.body;

    if (!themeBtn || !themeIcon) return;

    const icons = {
        light: themeBtn.dataset.lightSrc || '/static/img/sun.png',
        dark: themeBtn.dataset.darkSrc || '/static/img/moon.png'
    };

    const favicons = {
        light: themeBtn.dataset.faviconLight || '/static/img/bishop_light.png',
        dark: themeBtn.dataset.faviconDark || '/static/img/bishop_dark.png'
    };

    const applyTheme = (theme) => {
        const isLight = theme === 'light';
        body.classList.toggle('light-theme', isLight);
        themeIcon.src = isLight ? icons.light : icons.dark;
        themeIcon.alt = isLight ? 'Светлая тема' : 'Тёмная тема';
        if (favicon) {
            favicon.href = isLight ? favicons.light : favicons.dark;
        }
        localStorage.setItem('theme', isLight ? 'light' : 'dark');
    };

    const savedTheme = localStorage.getItem('theme') === 'light' ? 'light' : 'dark';
    applyTheme(savedTheme);

    themeBtn.addEventListener('click', () => {
        const nextTheme = body.classList.contains('light-theme') ? 'dark' : 'light';
        applyTheme(nextTheme);
    });
});
