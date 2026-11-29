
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
});