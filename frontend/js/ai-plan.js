// AI 计划页面通过 JWT 调用后端，不接触 DeepSeek API Key。
const API_BASE_URL = "http://127.0.0.1:8000";
const accessToken = localStorage.getItem("access_token");

const appShell = document.querySelector("#app-shell");
const menuToggle = document.querySelector("#menu-toggle");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const logoutButton = document.querySelector("#logout-button");
const headerUsername = document.querySelector("#header-username");
const headerAvatar = document.querySelector("#header-avatar");

const planForm = document.querySelector("#plan-form");
const goalInput = document.querySelector("#plan-goal");
const levelInput = document.querySelector("#plan-level");
const daysInput = document.querySelector("#plan-days");
const minutesInput = document.querySelector("#plan-minutes");
const startDateInput = document.querySelector("#plan-start-date");
const generateButton = document.querySelector("#generate-plan-button");
const savePlanButton = document.querySelector("#save-plan-button");
const formMessage = document.querySelector("#plan-form-message");
const savePlanMessage = document.querySelector("#save-plan-message");
const pageMessage = document.querySelector("#page-message");

const planEmpty = document.querySelector("#plan-empty");
const planLoading = document.querySelector("#plan-loading");
const planResult = document.querySelector("#plan-result");
const planTitle = document.querySelector("#plan-title");
const planGoal = document.querySelector("#plan-goal");
const planTaskCount = document.querySelector("#plan-task-count");
const planTaskList = document.querySelector("#plan-task-list");

let currentPlan = null;


function redirectToLogin(reason) {
    localStorage.removeItem("access_token");
    window.location.replace(`index.html?${reason}=1`);
}


function getToday() {
    const now = new Date();
    const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
    return localDate.toISOString().slice(0, 10);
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
        const error = new Error(typeof data.detail === "string" ? data.detail : "请求失败");
        error.status = response.status;
        throw error;
    }
    return data;
}


function createPlanTaskElement(task) {
    const item = document.createElement("article");
    item.className = "plan-day-card";

    const day = document.createElement("span");
    day.className = "plan-day-number";
    day.textContent = `Day ${task.day}`;

    const content = document.createElement("div");
    content.className = "plan-day-content";

    const title = document.createElement("h3");
    title.textContent = task.task_name;

    const description = document.createElement("p");
    description.textContent = task.description;

    const minutes = document.createElement("span");
    minutes.className = "plan-minutes";
    minutes.textContent = `预计 ${task.estimated_minutes} 分钟`;

    content.append(title, description);
    item.append(day, content, minutes);
    return item;
}


function renderPlan(plan) {
    currentPlan = plan;
    planTitle.textContent = plan.plan_title;
    planGoal.textContent = plan.goal;
    planTaskCount.textContent = `共 ${plan.tasks.length} 天`;
    planTaskList.replaceChildren();
    plan.tasks.forEach((task) => planTaskList.append(createPlanTaskElement(task)));
    planEmpty.hidden = true;
    planLoading.hidden = true;
    planResult.hidden = false;
    savePlanButton.hidden = false;
    savePlanMessage.textContent = "";
    savePlanMessage.className = "form-message";
}


planForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    formMessage.textContent = "";
    pageMessage.textContent = "";

    const goal = goalInput.value.trim();
    const currentLevel = levelInput.value.trim();
    const days = Number(daysInput.value);
    const dailyMinutes = Number(minutesInput.value);

    if (!goal) {
        formMessage.textContent = "请填写学习目标。";
        formMessage.className = "form-message error";
        goalInput.focus();
        return;
    }

    if (!currentLevel) {
        formMessage.textContent = "请填写当前基础水平。";
        formMessage.className = "form-message error";
        levelInput.focus();
        return;
    }

    if (!Number.isInteger(days) || days < 1 || days > 30) {
        formMessage.textContent = "学习天数必须是 1 到 30 的整数。";
        formMessage.className = "form-message error";
        daysInput.focus();
        return;
    }

    if (!Number.isInteger(dailyMinutes) || dailyMinutes < 15 || dailyMinutes > 720) {
        formMessage.textContent = "每日学习时间必须是 15 到 720 分钟。";
        formMessage.className = "form-message error";
        minutesInput.focus();
        return;
    }

    generateButton.disabled = true;
    generateButton.textContent = "正在生成...";
    planEmpty.hidden = true;
    planResult.hidden = true;
    savePlanButton.hidden = true;
    currentPlan = null;
    planLoading.hidden = false;
    planTaskCount.textContent = "生成中";

    try {
        const plan = await requestApi("/api/ai/plan", {
            method: "POST",
            body: JSON.stringify({
                goal,
                current_level: currentLevel,
                days,
                daily_minutes: dailyMinutes,
            }),
        });
        renderPlan(plan);
        formMessage.textContent = "学习计划生成成功。";
        formMessage.className = "form-message success";
    } catch (error) {
        planLoading.hidden = true;
        planEmpty.hidden = false;
        pageMessage.textContent = error instanceof TypeError
            ? "无法连接服务器，请确认 FastAPI 已经启动。"
            : error.message;
    } finally {
        generateButton.disabled = false;
        generateButton.textContent = "生成学习计划";
    }
});


async function saveCurrentPlan(allowDuplicates = false) {
    if (!currentPlan) {
        savePlanMessage.textContent = "请先生成学习计划。";
        savePlanMessage.className = "form-message error";
        return;
    }

    if (!startDateInput.value) {
        savePlanMessage.textContent = "请选择计划开始日期。";
        savePlanMessage.className = "form-message error";
        startDateInput.focus();
        return;
    }

    savePlanButton.disabled = true;
    savePlanButton.textContent = "正在保存...";
    savePlanMessage.textContent = "";
    savePlanMessage.className = "form-message";

    try {
        const result = await requestApi("/api/ai/plan/save", {
            method: "POST",
            body: JSON.stringify({
                ...currentPlan,
                start_date: startDateInput.value,
                allow_duplicates: allowDuplicates,
            }),
        });

        savePlanMessage.textContent = result.message;
        savePlanMessage.className = "form-message success";
        window.setTimeout(function () {
            window.location.href = "tasks.html";
        }, 900);
    } catch (error) {
        if (error.status === 409 && !allowDuplicates) {
            const shouldContinue = window.confirm(
                `${error.message}\n\n是否仍然再次保存这批任务？`
            );
            if (shouldContinue) {
                await saveCurrentPlan(true);
                return;
            }
        }

        savePlanMessage.textContent = error.message;
        savePlanMessage.className = "form-message error";
    } finally {
        savePlanButton.disabled = false;
        savePlanButton.textContent = "保存到学习任务";
    }
}


savePlanButton.addEventListener("click", function () {
    saveCurrentPlan(false);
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

    startDateInput.value = getToday();

    try {
        await loadUser();
    } catch (error) {
        pageMessage.textContent = error.message;
    }
}


initializePage();
