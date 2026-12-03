// AI 建议页面只调用自己的 FastAPI，不接触 DeepSeek API Key。
const API_BASE_URL = "http://127.0.0.1:8000";
const accessToken = localStorage.getItem("access_token");

const appShell = document.querySelector("#app-shell");
const menuToggle = document.querySelector("#menu-toggle");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const logoutButton = document.querySelector("#logout-button");
const headerUsername = document.querySelector("#header-username");
const headerAvatar = document.querySelector("#header-avatar");

const adviceForm = document.querySelector("#advice-form");
const situationInput = document.querySelector("#learning-situation");
const generateButton = document.querySelector("#generate-advice-button");
const formMessage = document.querySelector("#advice-form-message");
const pageMessage = document.querySelector("#page-message");

const adviceStatus = document.querySelector("#advice-status");
const adviceEmpty = document.querySelector("#advice-empty");
const adviceLoading = document.querySelector("#advice-loading");
const adviceResult = document.querySelector("#advice-result");
const adviceSummary = document.querySelector("#advice-summary");
const adviceProblems = document.querySelector("#advice-problems");
const adviceSuggestions = document.querySelector("#advice-suggestions");
const adviceEncouragement = document.querySelector("#advice-encouragement");


function redirectToLogin(reason) {
    localStorage.removeItem("access_token");
    window.location.replace(`index.html?${reason}=1`);
}


async function requestApi(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers: {
            Authorization: `Bearer ${accessToken}`,
            ...(options.body ? { "Content-Type": "application/json" } : {}),
            ...(options.headers || {}),
        },
    });

    if (response.status === 401) {
        redirectToLogin("expired");
        throw new Error("登录已过期");
    }

    const data = await response.json();
    if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "请求失败");
    }
    return data;
}


function renderTextList(container, items) {
    container.replaceChildren();
    items.forEach((item) => {
        const listItem = document.createElement("li");
        listItem.textContent = item;
        container.append(listItem);
    });
}


function renderAdvice(advice) {
    adviceSummary.textContent = advice.summary;
    renderTextList(adviceProblems, advice.problems);
    renderTextList(adviceSuggestions, advice.suggestions);
    adviceEncouragement.textContent = advice.encouragement;
    adviceEmpty.hidden = true;
    adviceLoading.hidden = true;
    adviceResult.hidden = false;
    adviceStatus.textContent = "分析完成";
}


adviceForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    formMessage.textContent = "";
    pageMessage.textContent = "";

    const learningSituation = situationInput.value.trim();
    if (learningSituation.length < 5) {
        formMessage.textContent = "请至少填写 5 个字符的学习情况。";
        formMessage.className = "form-message error";
        situationInput.focus();
        return;
    }

    generateButton.disabled = true;
    generateButton.textContent = "正在分析...";
    adviceEmpty.hidden = true;
    adviceResult.hidden = true;
    adviceLoading.hidden = false;
    adviceStatus.textContent = "分析中";

    try {
        const advice = await requestApi("/api/ai/advice", {
            method: "POST",
            body: JSON.stringify({ learning_situation: learningSituation }),
        });
        renderAdvice(advice);
        formMessage.textContent = "学习建议生成成功。";
        formMessage.className = "form-message success";
    } catch (error) {
        adviceLoading.hidden = true;
        adviceEmpty.hidden = false;
        adviceStatus.textContent = "生成失败";
        pageMessage.textContent = error instanceof TypeError
            ? "无法连接服务器，请确认 FastAPI 已经启动。"
            : error.message;
    } finally {
        generateButton.disabled = false;
        generateButton.textContent = "生成学习建议";
    }
});


async function loadUser() {
    const user = await requestApi("/api/auth/me");
    headerUsername.textContent = user.Username;
    headerAvatar.textContent = user.Username.charAt(0).toUpperCase();
}


function setSidebarOpen(isOpen) {
    appShell.classList.toggle("sidebar-open", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute("aria-label", isOpen ? "关闭导航菜单" : "打开导航菜单");
}


menuToggle.addEventListener("click", function () {
    setSidebarOpen(!appShell.classList.contains("sidebar-open"));
});

sidebarBackdrop.addEventListener("click", function () {
    setSidebarOpen(false);
});

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
        setSidebarOpen(false);
    }
});

logoutButton.addEventListener("click", function () {
    localStorage.removeItem("access_token");
    window.location.replace("index.html");
});


async function initializePage() {
    if (!accessToken) {
        redirectToLogin("expired");
        return;
    }

    try {
        await loadUser();
    } catch (error) {
        pageMessage.textContent = error.message;
    }
}


initializePage();
