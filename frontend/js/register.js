// 注册页面会向本机 8000 端口的 FastAPI 发送请求。
const API_BASE_URL = "http://127.0.0.1:8000";

const registerForm = document.querySelector("#register-form");
const usernameInput = document.querySelector("#register-username");
const passwordInput = document.querySelector("#register-password");
const confirmInput = document.querySelector("#register-confirm-password");
const usernameError = document.querySelector("#register-username-error");
const passwordError = document.querySelector("#register-password-error");
const confirmError = document.querySelector("#register-confirm-error");
const registerMessage = document.querySelector("#register-message");
const submitButton = registerForm.querySelector("button[type='submit']");


function showFieldError(input, errorElement, message) {
    input.classList.add("input-invalid");
    input.setAttribute("aria-invalid", "true");
    errorElement.textContent = message;
    input.focus();
}


function clearFieldError(input, errorElement) {
    input.classList.remove("input-invalid");
    input.removeAttribute("aria-invalid");
    errorElement.textContent = "";
}


function showFormMessage(message, type) {
    registerMessage.textContent = message;
    registerMessage.className = `form-message ${type}`;
}


function getApiErrorMessage(data, fallback) {
    if (typeof data.detail === "string") {
        return data.detail;
    }

    if (Array.isArray(data.detail)) {
        return data.detail.map((item) => item.msg).join("；");
    }

    return fallback;
}


registerForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    clearFieldError(usernameInput, usernameError);
    clearFieldError(passwordInput, passwordError);
    clearFieldError(confirmInput, confirmError);
    registerMessage.textContent = "";
    registerMessage.className = "form-message";

    const username = usernameInput.value.trim();
    const password = passwordInput.value;
    const confirmPassword = confirmInput.value;

    if (username.length < 3 || username.length > 20) {
        showFieldError(usernameInput, usernameError, "用户名长度应为 3 到 20 个字符。");
        return;
    }

    if (!/^[A-Za-z0-9_]+$/.test(username)) {
        showFieldError(usernameInput, usernameError, "用户名只能包含字母、数字和下划线。");
        return;
    }

    if (password.length < 6) {
        showFieldError(passwordInput, passwordError, "密码至少需要 6 个字符。");
        return;
    }

    if (password !== confirmPassword) {
        showFieldError(confirmInput, confirmError, "两次输入的密码不一致。");
        return;
    }

    submitButton.disabled = true;
    submitButton.textContent = "注册中...";

    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ username, password }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(getApiErrorMessage(data, "注册失败，请稍后重试。"));
        }

        showFormMessage("注册成功，正在返回登录页面...", "success");
        window.setTimeout(function () {
            window.location.href = "index.html?registered=1";
        }, 900);
    } catch (error) {
        const message = error instanceof TypeError
            ? "无法连接服务器，请确认 FastAPI 已经启动。"
            : error.message;
        showFormMessage(message, "error");
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "注册";
    }
});


usernameInput.addEventListener("input", function () {
    clearFieldError(usernameInput, usernameError);
});

passwordInput.addEventListener("input", function () {
    clearFieldError(passwordInput, passwordError);
});

confirmInput.addEventListener("input", function () {
    clearFieldError(confirmInput, confirmError);
});
