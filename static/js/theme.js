document.addEventListener('DOMContentLoaded', () => {
    const themeBtn = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');
    const body = document.body;

    if (!themeBtn || !themeIcon) return;

    const icons = {
        light: themeBtn.dataset.lightSrc || '/static/img/sun.png',
        dark: themeBtn.dataset.darkSrc || '/static/img/moon.png'
    };

    const applyTheme = (theme) => {
        const isLight = theme === 'light';
        body.classList.toggle('light-theme', isLight);
        themeIcon.src = isLight ? icons.light : icons.dark;
        themeIcon.alt = isLight ? 'Светлая тема' : 'Тёмная тема';
        localStorage.setItem('theme', isLight ? 'light' : 'dark');
    };

    const savedTheme = localStorage.getItem('theme') === 'light' ? 'light' : 'dark';
    applyTheme(savedTheme);

    themeBtn.addEventListener('click', () => {
        const nextTheme = body.classList.contains('light-theme') ? 'dark' : 'light';
        applyTheme(nextTheme);
    });
});
