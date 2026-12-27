# 求职者端 H5（任务 2/5 MVP）前端

React 18 + Vite 5（均为 MIT 协议），纯 CSS 移动端布局（375px 基准，
不另装重型移动端库），仅用 `fetch` 调用后端，无 axios。

## 屏幕流程

入口（`?source_channel=`）→ 告知同意页 → 对话页（7 项报名）
→ 政策回答卡 → 站点推荐卡 → 选时段 → 预约 → 结果页 → 个人信息自助。

每一屏顶部都有 AI 身份标识「本服务由 AI 提供 · 可随时转人工」。

## 本地状态

会话与进度保存在 localStorage（`clawhunt-task2-state-v1`）；断网时显示
离线横幅并每 5 秒重试，恢复后从服务端重新同步会话（服务端为准）。
撤回授权后清空 localStorage 与 sessionStorage。

## 语音输入

MVP 没有真实语音转文字：点麦克风按钮会明确提示回退文字输入，
不静默失败。

## 开发

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # 产物 dist/
npm run preview  # http://localhost:4173
```
