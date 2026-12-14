document.addEventListener('DOMContentLoaded', () => {
    const body = document.body;
    const toggleBgBtn = document.getElementById('toggle-bg-visibility');
    const bgInput = document.getElementById('id_background');
    const resetBgBtn = document.getElementById('reset-bg-btn');
    const clearCheckbox = document.querySelector('input[name="background-clear"]');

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

                    // Если ранее нажимали сброс, отменяем удаление файла на сервере
                    if (clearCheckbox) {
                        clearCheckbox.checked = false;
                    }
                };
                reader.readAsDataURL(this.files[0]);
            }
        });
    }

    // Сброс выбранного или уже сохранённого фона в профиле
    if (resetBgBtn) {
        resetBgBtn.addEventListener('click', () => {
            if (bgInput) {
                bgInput.value = '';
            }
            // Принудительно перекрываем переменную, даже если фон задан в <style> шаблона
            document.documentElement.style.setProperty('--user-bg-image', 'none');
            body.classList.remove('has-custom-bg');

            // Отмечаем чекбокс очистки Django, чтобы фон удалился при нажатии "Save Changes"
            if (clearCheckbox) {
                clearCheckbox.checked = true;
            }
        });
    }
});