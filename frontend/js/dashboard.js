// Dashboard 通过 JWT 获取用户信息和今天的真实任务统计。
const API_BASE_URL = "http://127.0.0.1:8000";
const accessToken = localStorage.getItem("access_token");

const appShell = document.querySelector("#app-shell");
const menuToggle = document.querySelector("#menu-toggle");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const logoutButton = document.querySelector("#logout-button");
const dashboardMessage = document.querySelector("#dashboard-message");

const headerUsername = document.querySelector("#header-username");
const headerAvatar = document.querySelector("#header-avatar");
const dashboardUsername = document.querySelector("#dashboard-username");
const dashboardDate = document.querySelector("#dashboard-date");
const sidebarDate = document.querySelector("#sidebar-date");

const statTotal = document.querySelector("#stat-total");
const statCompleted = document.querySelector("#stat-completed");
const statPending = document.querySelector("#stat-pending");
const taskCountLabel = document.querySelector("#task-count-label");
const taskLoading = document.querySelector("#task-loading");
const taskList = document.querySelector("#task-list");
const taskEmpty = document.querySelector("#task-empty");


function redirectToLogin(reason) {
    localStorage.removeItem("access_token");
    window.location.replace(`index.html?${reason}=1`);
}


async function fetchWithAuth(path) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        headers: {
            Authorization: `Bearer ${accessToken}`,
        },
    });

    const data = await response.json();

    if (response.status === 401) {
        redirectToLogin("expired");
        throw new Error("登录已过期");
    }

    if (!response.ok) {
        throw new Error(data.detail || "请求失败");
    }

    return data;
}


function formatDate(dateText) {
    const date = new Date(`${dateText}T00:00:00`);
    return new Intl.DateTimeFormat("zh-CN", {
        month: "long",
        day: "numeric",
        weekday: "long",
    }).format(date);
}


function formatDateShort(dateText) {
    const date = new Date(`${dateText}T00:00:00`);
    return new Intl.DateTimeFormat("zh-CN", {
        month: "2-digit",
        day: "2-digit",
    }).format(date);
}


function createTaskElement(task) {
    const isCompleted = task.Status.toLowerCase() === "completed";
    const item = document.createElement("article");
    item.className = "task-item";

    const status = document.createElement("span");
    status.className = `task-status ${isCompleted ? "task-status-completed" : "task-status-pending"}`;
    status.setAttribute("aria-label", isCompleted ? "已完成" : "未完成");

    const content = document.createElement("div");
    content.className = "task-item-content";

    const heading = document.createElement("div");
    heading.className = "task-item-heading";

    const title = document.createElement("h3");
    title.textContent = task.TaskName;

    const badge = document.createElement("span");
    badge.className = `task-badge ${isCompleted ? "task-badge-completed" : "task-badge-pending"}`;
    badge.textContent = isCompleted ? "已完成" : "未完成";

    heading.append(title, badge);

    const description = document.createElement("p");
    description.textContent = task.Description || "暂无任务说明";

    content.append(heading, description);
    item.append(status, content);
    return item;
}


function renderSummary(summary) {
    const { stats, tasks, date } = summary;

    statTotal.textContent = stats.total;
    statCompleted.textContent = stats.completed;
    statPending.textContent = stats.pending;
    taskCountLabel.textContent = `共 ${stats.total} 项`;
    dashboardDate.textContent = formatDate(date);
    sidebarDate.textContent = formatDateShort(date);

    taskLoading.hidden = true;
    taskList.replaceChildren();

    if (tasks.length === 0) {
        taskEmpty.hidden = false;
        taskList.hidden = true;
        return;
    }

    tasks.forEach((task) => {
        taskList.append(createTaskElement(task));
    });

    taskEmpty.hidden = true;
    taskList.hidden = false;
}


async function loadDashboard() {
    if (!accessToken) {
        redirectToLogin("expired");
        return;
    }

    try {
        const [user, summary] = await Promise.all([
            fetchWithAuth("/api/auth/me"),
            fetchWithAuth("/api/dashboard/summary"),
        ]);

        headerUsername.textContent = user.Username;
        headerAvatar.textContent = user.Username.charAt(0).toUpperCase();
        dashboardUsername.textContent = user.Username;
        renderSummary(summary);
    } catch (error) {
        taskLoading.hidden = true;
        dashboardMessage.textContent = error instanceof TypeError
            ? "无法连接服务器，请确认 FastAPI 已经启动。"
            : error.message;
    }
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


loadDashboard();
