# QQ 农场小程序重启功能 — 集成文档

## 功能概述

在网页控制台添加「小程序重启间隔」配置，自动化启动后按设定时间自动执行 `cycle_test.py` 关闭并重新打开小程序。

## 改动文件

### `src/auto-farm-manager.js`
- 新增 `require('child_process')` 和 `require('path')`
- Config 新增 `autoFarmRestartIntervalMin` 字段（分钟，0=禁用，默认0）
- 新增状态字段：`restartTimer`, `nextRestartAt`, `lastRestartAt`, `restartCount`, `restartBusy`, `restartError`
- 新增方法：
  - `_getPythonExe()` — 查找 Python 可执行文件路径
  - `_clearRestartTimer()` — 清除重启定时器
  - `_scheduleRestart()` — 设置下一次重启定时器
  - `_doRestartCycle()` — 执行 Python 脚本关闭+重启小程序
  - `triggerManualRestart()` — 手动触发重启（供 API 调用）
- `start()` 调用 `_scheduleRestart()`
- `stop()` 调用 `_clearRestartTimer()`
- `updateConfig()` 当 interval 变化时重新调度
- `getState()` 返回 `restartState` 对象

### `src/gateway.js`
- `FARM_CONFIG_DEFAULT` 新增 `autoFarmRestartIntervalMin: 0`
- POST `/api/auto-farm` 新增 `action: "restart"` 处理

### `public/index.html`
- 自动化面板新增「小程序重启间隔(分钟)」输入框 (`#autoRestartIntervalMin`)
- 状态栏新增 `#txtRestartState` 显示重启状态
- 操作栏新增「立即重启小程序」按钮 (`#btnManualRestart`)

### `public/scripts/app.js`
- 新增 UI 元素引用 `autoRestartIntervalMin`, `txtRestartState`, `btnManualRestart`
- 保存配置时携带 `autoFarmRestartIntervalMin`
- `renderAutoFarmState()` 显示重启状态（下次重启时间、累计次数等）
- `btnManualRestart` 点击 → `POST /api/auto-farm { action: "restart" }`

## 依赖

`cycle_test.py` 必须存在于项目根目录（与 `package.json` 同级）。

## API

```
POST /api/auto-farm
Body: { "action": "restart" }
```

## 流程

```
用户设置间隔(分钟) → 保存配置 → start()
                                   ↓
                          _scheduleRestart()
                                   ↓
                           setTimeout(N 分钟)
                                   ↓
                           _doRestartCycle()
                                   ↓
                        execFile(python, cycle_test.py)
                                   ↓
                          窗口关闭 → 等待10秒 → 启动快捷方式
                                   ↓
                           _scheduleRestart() (重新调度)
```
