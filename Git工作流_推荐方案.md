# Git 工作流 — 推荐方案

## 背景

本项目（`qq-farm-cdp-auto`）有定制修改（重启逻辑、最小化、CDP 点击等），这些修改不适合合入上游原版。

**目标**：既能跟进上游更新，又能保留自己的定制，互不影响。

---

## 方案一（推荐）：先 Fork，再重建 remote

### 核心思路

```
上游原版（upstream）
    ↓ fork
你的 Fork（origin）→ 推 my-modifications 分支（保留定制）
```

- **`main` 分支**：跟踪上游原版，不改动
- **`my-modifications` 分支**：存放你的定制修改
- 上游有更新时，先合入 `main`，再 cherry-pick 或 merge 到 `my-modifications`

---

## 完整流程

### 第 1 步：Fork 上游仓库

1. 打开上游仓库的 GitHub 页面（例如 `https://github.com/原作者/qq-farm-cdp-auto`）
2. 点击右上角 **Fork** 按钮
3. 等待 Fork 完成（会跳转到你的 Fork 页面，地址类似 `https://github.com/你的用户名/qq-farm-cdp-auto`）

---

### 第 2 步：本地仓库添加 Fork 为 remote

打开 PowerShell，进入项目目录：

```powershell
cd D:\QQFarm\qq-farm-cdp-auto

# 查看当前 remote
git remote -v

# 添加你的 Fork 为 origin（如果已有 origin 指向上游，先改名叫 upstream）
git remote rename origin upstream   # 仅当当前 origin 指向上游时才执行
git remote add origin https://github.com/你的用户名/qq-farm-cdp-auto.git

# 确认 remote 设置正确
git remote -v
# 应显示：
# origin    https://github.com/你的用户名/qq-farm-cdp-auto.git (fetch)
# origin    https://github.com/你的用户名/qq-farm-cdp-auto.git (push)
# upstream  https://github.com/原作者/qq-farm-cdp-auto.git (fetch)
# upstream  https://github.com/原作者/qq-farm-cdp-auto.git (push)
```

---

### 第 3 步：创建 `my-modifications` 分支并推送

```powershell
# 确保当前在 main 分支
git checkout main

# 创建并切换到 my-modifications 分支
git checkout -b my-modifications

# 推送分支到你的 Fork
git push -u origin my-modifications
```

---

### 第 4 步：后续定制修改都在 `my-modifications` 分支进行

```powershell
git checkout my-modifications

# 修改代码...
git add .
git commit -m "描述你的修改"
git push origin my-modifications
```

---

## 同步上游更新

当上游原版有更新时：

```powershell
# 获取上游更新
git fetch upstream

# 切换到 main 分支，合入上游更新
git checkout main
git merge upstream/main

# 推送到你的 Fork（更新 main 分支）
git push origin main

# 切换到 my-modifications，把上游更新合进来
git checkout my-modifications
git merge main

# 解决冲突（如果有）后推送
git push origin my-modifications
```

---

## 日常使用流程总结

| 场景 | 操作 |
|---|---|
| 开始新定制 | `git checkout my-modifications` |
| 提交定制修改 | `git add . && git commit -m "..." && git push origin my-modifications` |
| 上游有更新 | 见"同步上游更新"小节 |
| 换新电脑 | `git clone https://github.com/你的用户名/qq-farm-cdp-auto.git`，然后 `git checkout my-modifications` |

---

## 注意事项

1. **不要直接改 `main` 分支**：`main` 只用来跟踪上游原版
2. **每次同步上游后测试**：合入上游更新后，运行 `cycle_test.py` 确认定制逻辑未被破坏
3. **Fork 是公开的**：如果仓库是公开 Fork，你的定制代码也会公开。如需私有，需升级 GitHub 计划或在 GitLab/Gitee 上 Fork
4. **`.gitignore`**：确保 `data/`、`*.lnk`、`__pycache__/` 等本地文件已被忽略，避免误提交

---

## 方案二（备选）：不 Fork，仅本地分支

如果不想 Fork，也可以只在本地维护 `my-modifications` 分支，`main` 跟踪上游。缺点是换电脑时需要重新设置 remote，且代码只存在本地。

```powershell
# 本地创建分支
git checkout -b my-modifications

# 后续换电脑拉取
git clone https://github.com/原作者/qq-farm-cdp-auto.git
git checkout -b my-modifications origin/my-modifications  # 如果之前推送到过 origin
```

**推荐用方案一**（Fork），因为有备份、换电脑方便、能提 PR 回馈上游。

---

*文档创建时间：2026-07-02*
*适用项目：D:\QQFarm\qq-farm-cdp-auto*
