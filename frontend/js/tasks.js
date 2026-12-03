// 学习任务页面通过 JWT 访问当前用户自己的任务接口。
const API_BASE_URL = "http://127.0.0.1:8000";
const accessToken = localStorage.getItem("access_token");

const appShell = document.querySelector("#app-shell");
const menuToggle = document.querySelector("#menu-toggle");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const logoutButton = document.querySelector("#logout-button");
const headerUsername = document.querySelector("#header-username");
const headerAvatar = document.querySelector("#header-avatar");

const taskForm = document.querySelector("#task-form");
const taskIdInput = document.querySelector("#task-id");
const taskNameInput = document.querySelector("#task-name");
const taskDescriptionInput = document.querySelector("#task-description");
const taskDateInput = document.querySelector("#task-date");
const taskStatusInput = document.querySelector("#task-status");
const editorTitle = document.querySelector("#editor-title");
const saveTaskButton = document.querySelector("#save-task-button");
const cancelEditButton = document.querySelector("#cancel-edit-button");
const newTaskButton = document.querySelector("#new-task-button");
const taskFormMessage = document.querySelector("#task-form-message");
const pageMessage = document.querySelector("#page-message");

const taskLoading = document.querySelector("#task-loading");
const taskList = document.querySelector("#task-list");
const taskEmpty = document.querySelector("#task-empty");
const taskTotal = document.querySelector("#task-total");
const taskDateFilterInput = document.querySelector("#task-date-filter");
const filterDateButton = document.querySelector("#filter-date-button");
const clearDateFilterButton = document.querySelector("#clear-date-filter");
const activeFilterLabel = document.querySelector("#active-filter-label");

let activeDateFilter = null;


function redirectToLogin(reason) {
    localStorage.removeItem("access_token");
    window.location.replace(`index.html?${reason}=1`);
}


function getToday() {
    const now = new Date();
    const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
    return localDate.toISOString().slice(0, 10);
}


function formatDate(dateText) {
    const date = new Date(`${dateText}T00:00:00`);
    return new Intl.DateTimeFormat("zh-CN", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
    }).format(date);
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

    if (response.status === 204) {
        return null;
    }

    const data = await response.json();
    if (!response.ok) {
        throw new Error(getApiErrorMessage(data, "请求失败，请稍后重试。"));
    }
    return data;
}


function createTaskElement(task) {
    const isCompleted = task.Status === "completed";
    const item = document.createElement("article");
    item.className = `task-item ${isCompleted ? "task-item-completed" : ""}`;
    item.dataset.taskId = String(task.TaskId);

    const status = document.createElement("span");
    status.className = `task-status ${isCompleted ? "task-status-completed" : "task-status-pending"}`;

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

    const meta = document.createElement("div");
    meta.className = "task-item-meta";

    const date = document.createElement("span");
    date.textContent = formatDate(task.TaskDate);

    const actions = document.createElement("div");
    actions.className = "task-item-actions";

    const toggleButton = document.createElement("button");
    toggleButton.className = "text-button text-button-success";
    toggleButton.type = "button";
    toggleButton.dataset.action = "toggle";
    toggleButton.textContent = isCompleted ? "取消完成" : "标记完成";

    const editButton = document.createElement("button");
    editButton.className = "text-button";
    editButton.type = "button";
    editButton.dataset.action = "edit";
    editButton.textContent = "修改";

    const deleteButton = document.createElement("button");
    deleteButton.className = "text-button text-button-danger";
    deleteButton.type = "button";
    deleteButton.dataset.action = "delete";
    deleteButton.textContent = "删除";

    actions.append(toggleButton, editButton, deleteButton);
    meta.append(date, actions);
    content.append(heading, description, meta);
    item.append(status, content);
    return item;
}


let currentTasks = [];


function renderTasks(tasks) {
    currentTasks = tasks;
    taskLoading.hidden = true;
    taskList.replaceChildren();
    taskTotal.textContent = `共 ${tasks.length} 项`;

    if (tasks.length === 0) {
        taskList.hidden = true;
        taskEmpty.hidden = false;
        return;
    }

    tasks.forEach((task) => taskList.append(createTaskElement(task)));
    taskEmpty.hidden = true;
    taskList.hidden = false;
}


async function loadTasks() {
    const params = new URLSearchParams();
    if (activeDateFilter) {
        params.set("task_date", activeDateFilter);
    }

    const query = params.toString();
    const tasks = await requestApi(`/api/tasks${query ? `?${query}` : ""}`);
    renderTasks(tasks);
}


function updateFilterLabel() {
    activeFilterLabel.textContent = activeDateFilter
        ? `当前：${activeDateFilter}`
        : "当前：全部任务";
}


async function loadUser() {
    const user = await requestApi("/api/auth/me");
    headerUsername.textContent = user.Username;
    headerAvatar.textContent = user.Username.charAt(0).toUpperCase();
}


function resetTaskForm() {
    taskForm.reset();
    taskIdInput.value = "";
    taskDateInput.value = getToday();
    taskStatusInput.value = "pending";
    editorTitle.textContent = "新建任务";
    saveTaskButton.textContent = "创建任务";
    cancelEditButton.hidden = true;
    taskFormMessage.textContent = "";
    taskFormMessage.className = "form-message";
}


function startEditing(task) {
    taskIdInput.value = task.TaskId;
    taskNameInput.value = task.TaskName;
    taskDescriptionInput.value = task.Description || "";
    taskDateInput.value = task.TaskDate;
    taskStatusInput.value = task.Status;
    editorTitle.textContent = "修改任务";
    saveTaskButton.textContent = "保存修改";
    cancelEditButton.hidden = false;
    taskFormMessage.textContent = "";
    taskFormMessage.className = "form-message";
    taskNameInput.focus();
}


function showTaskFormMessage(message, type) {
    taskFormMessage.textContent = message;
    taskFormMessage.className = `form-message ${type}`;
}


function showPageMessage(message, type = "error") {
    pageMessage.textContent = message;
    pageMessage.className = `dashboard-message ${type}`;
}


taskForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const taskName = taskNameInput.value.trim();
    const taskDate = taskDateInput.value;
    const taskId = taskIdInput.value;

    if (!taskName) {
        showTaskFormMessage("请输入任务名称。", "error");
        taskNameInput.focus();
        return;
    }

    if (!taskDate) {
        showTaskFormMessage("请选择任务日期。", "error");
        taskDateInput.focus();
        return;
    }

    const payload = {
        TaskName: taskName,
        Description: taskDescriptionInput.value.trim() || null,
        TaskDate: taskDate,
        Status: taskStatusInput.value,
    };

    saveTaskButton.disabled = true;
    showTaskFormMessage("正在保存...", "");

    try {
        if (taskId) {
            await requestApi(`/api/tasks/${taskId}`, {
                method: "PUT",
                body: JSON.stringify(payload),
            });
            showPageMessage("任务已更新。", "success");
        } else {
            await requestApi("/api/tasks", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showPageMessage("任务已创建。", "success");
        }

        resetTaskForm();
        await loadTasks();
    } catch (error) {
        showTaskFormMessage(error.message, "error");
    } finally {
        saveTaskButton.disabled = false;
    }
});


taskList.addEventListener("click", async function (event) {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }

    const taskItem = button.closest(".task-item");
    const taskId = Number(taskItem.dataset.taskId);
    const task = currentTasks.find((item) => item.TaskId === taskId);
    if (!task) {
        return;
    }

    if (button.dataset.action === "toggle") {
        const nextStatus = task.Status === "completed" ? "pending" : "completed";
        button.disabled = true;

        try {
            await requestApi(`/api/tasks/${taskId}/status`, {
                method: "PATCH",
                body: JSON.stringify({ Status: nextStatus }),
            });
            showPageMessage(
                nextStatus === "completed"
                    ? "任务已标记完成。"
                    : "任务已取消完成。",
                "success",
            );
            await loadTasks();
        } catch (error) {
            showPageMessage(error.message);
        } finally {
            button.disabled = false;
        }
        return;
    }

    if (button.dataset.action === "edit") {
        startEditing(task);
        return;
    }

    if (button.dataset.action === "delete") {
        const shouldDelete = window.confirm(`确定删除“${task.TaskName}”吗？`);
        if (!shouldDelete) {
            return;
        }

        button.disabled = true;
        try {
            await requestApi(`/api/tasks/${taskId}`, { method: "DELETE" });
            showPageMessage("任务已删除。", "success");
            if (taskIdInput.value === String(taskId)) {
                resetTaskForm();
            }
            await loadTasks();
        } catch (error) {
            showPageMessage(error.message);
        } finally {
            button.disabled = false;
        }
    }
});


newTaskButton.addEventListener("click", function () {
    resetTaskForm();
    taskNameInput.focus();
});

cancelEditButton.addEventListener("click", resetTaskForm);

filterDateButton.addEventListener("click", async function () {
    if (!taskDateFilterInput.value) {
        showPageMessage("请选择要查看的任务日期。");
        taskDateFilterInput.focus();
        return;
    }

    activeDateFilter = taskDateFilterInput.value;
    updateFilterLabel();
    await loadTasks();
});

clearDateFilterButton.addEventListener("click", async function () {
    activeDateFilter = null;
    updateFilterLabel();
    await loadTasks();
});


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

    resetTaskForm();
    taskDateFilterInput.value = getToday();
    updateFilterLabel();

    try {
        await Promise.all([loadUser(), loadTasks()]);
    } catch (error) {
        taskLoading.hidden = true;
        showPageMessage(
            error instanceof TypeError
                ? "无法连接服务器，请确认 FastAPI 已经启动。"
                : error.message,
        );
    }
}


initializePage();
