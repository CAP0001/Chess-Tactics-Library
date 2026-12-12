document.addEventListener('DOMContentLoaded', () => {
    const body = document.body;
    const toggleBgBtn = document.getElementById('toggle-bg-visibility');
    const bgInput = document.getElementById('id_background');
    const resetBgBtn = document.getElementById('reset-bg-btn');

    // Восстанавливаем состояние видимости фона на всех страницах
    if (localStorage.getItem('hideCustomBg') === 'true') {
        body.classList.remove('has-custom-bg');
    }

    // Кнопка в шапке: включить / выключить пользовательский фон
    if (toggleBgBtn) {
        toggleBgBtn.addEventListener('click', () => {
            const isActive = body.classList.toggle('has-custom-bg');
            localStorage.setItem('hideCustomBg', (!isActive).toString());
        });
    }

    // Предпросмотр нового фона на странице профиля до нажатия "Сохранить"
    if (bgInput) {
        bgInput.addEventListener('change', function () {
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                reader.onload = function (e) {
                    document.documentElement.style.setProperty('--user-bg-image', `url('${e.target.result}')`);
                    body.classList.add('has-custom-bg');
                    localStorage.setItem('hideCustomBg', 'false');
                };
                reader.readAsDataURL(this.files[0]);
            }
        });
    }

    // Сброс выбранного файла в профиле
    if (resetBgBtn && bgInput) {
        resetBgBtn.addEventListener('click', () => {
            bgInput.value = '';
            document.documentElement.style.removeProperty('--user-bg-image');
            if (!getComputedStyle(document.documentElement).getPropertyValue('--user-bg-image').trim()) {
                body.classList.remove('has-custom-bg');
            }
        });
    }
});