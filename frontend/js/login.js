// 登录页面会向本机 8000 端口的 FastAPI 发送请求。
const API_BASE_URL = "http://127.0.0.1:8000";

const loginForm = document.querySelector("#login-form");
const usernameInput = document.querySelector("#login-username");
const passwordInput = document.querySelector("#login-password");
const usernameError = document.querySelector("#login-username-error");
const passwordError = document.querySelector("#login-password-error");
const loginMessage = document.querySelector("#login-message");
const submitButton = loginForm.querySelector("button[type='submit']");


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
    loginMessage.textContent = message;
    loginMessage.className = `form-message ${type}`;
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


loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    clearFieldError(usernameInput, usernameError);
    clearFieldError(passwordInput, passwordError);
    loginMessage.textContent = "";
    loginMessage.className = "form-message";

    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    if (!username) {
        showFieldError(usernameInput, usernameError, "请输入用户名。");
        showFormMessage("登录信息尚未填写完整。", "error");
        return;
    }

    if (!password) {
        showFieldError(passwordInput, passwordError, "请输入密码。");
        showFormMessage("登录信息尚未填写完整。", "error");
        return;
    }

    submitButton.disabled = true;
    submitButton.textContent = "登录中...";

    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ username, password }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(getApiErrorMessage(data, "登录失败，请稍后重试。"));
        }

        localStorage.setItem("access_token", data.access_token);
        showFormMessage("登录成功，正在进入学习面板...", "success");
        window.location.href = "dashboard.html";
    } catch (error) {
        const message = error instanceof TypeError
            ? "无法连接服务器，请确认 FastAPI 已经启动。"
            : error.message;
        showFormMessage(message, "error");
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "登录";
    }
});


// 注册或登录过期后返回登录页时，显示对应提示。
const query = new URLSearchParams(window.location.search);
if (query.get("registered") === "1") {
    showFormMessage("注册成功，请使用新账号登录。", "success");
}
if (query.get("expired") === "1") {
    showFormMessage("登录已过期，请重新登录。", "error");
}


usernameInput.addEventListener("input", function () {
    clearFieldError(usernameInput, usernameError);
});

passwordInput.addEventListener("input", function () {
    clearFieldError(passwordInput, passwordError);
});
