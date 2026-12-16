const form = document.getElementById("registerForm");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = {
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
        fullName: document.getElementById("fullName").value
    };

    message.textContent = "Регистрация...";

    try {
        const response = await fetch("/api/v1/auth/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (!response.ok) {
            message.textContent =
                result.error?.message || "Ошибка регистрации";
            message.style.color = "red";
            return;
        }

        message.textContent = "Регистрация успешна!";
        message.style.color = "green";
        form.reset();

    } catch (error) {
        message.textContent = "Не удалось связаться с сервером";
        message.style.color = "red";
    }
});