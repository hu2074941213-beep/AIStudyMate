# GitHub 上传说明

这份文档是项目维护者自己的操作说明，不属于项目功能介绍，因此不放在主 README 中。

## 1. 创建远程仓库

在 GitHub 创建一个空仓库：

- 仓库名建议：`AIStudyMate`
- 不要勾选自动创建 README
- 不要勾选自动创建 `.gitignore`
- 不要勾选自动创建 License

## 2. 配置提交身份

```powershell
cd F:\chatgpt\proincodex\AIStudyMate
git config user.name "你的 GitHub 名字"
git config user.email "你的 GitHub 邮箱"
git commit --amend --reset-author --no-edit
```

## 3. 添加远程仓库

```powershell
git remote add origin https://github.com/<你的用户名>/AIStudyMate.git
git branch -M main
```

如果已经存在远程地址，先查看：

```powershell
git remote -v
```

## 4. 推送

```powershell
git push -u origin main
```

如果 Git Credential Manager 弹出 GitHub 登录窗口，需要由仓库所有者本人在本机完成认证。

## 5. 推送前安全检查

```powershell
git status
git ls-files | Select-String -Pattern "(^|/)\.env$|\.venv|__pycache__|\.log$|\.mdf$|\.ldf$|\.bak$"
```

第二条命令应没有输出。

确认以下内容不会被提交：

- `backend/.env`
- DeepSeek API Key
- JWT Secret
- SQL Server 数据文件
- `.venv`
- 日志
- 缓存

