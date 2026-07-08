# 提交清单（发给 HR 前）

## 1. 在 GitHub 建仓库并推送

1. 打开 https://github.com/new  
2. Repository name 建议：`app-review-insights`  
3. 选 **Public**（方便业务提前 Review）  
4. **不要**勾选 “Add a README”（本地已有）  
5. 创建后，在本机执行：

```powershell
cd e:\ai44\ai44\app-review-insights

# 可选：把本仓库作者改成你的真名（只作用于本仓库，不改全局 git config）
git config user.name "你的名字"
git config user.email "你的邮箱@example.com"

git remote add origin https://github.com/你的用户名/app-review-insights.git
git branch -M main
git push -u origin main
```

若 `remote already exists`：

```powershell
git remote set-url origin https://github.com/你的用户名/app-review-insights.git
git push -u origin main
```

## 2. 当前 commit 历史（展示实现过程）

```
bec69b3 feat: Streamlit UI with stage progress and review traceability
cfb006f feat: analysis pipeline for issues, PRD, and traceable test cases
c421ce9 feat: collect and clean US App Store reviews via iTunes RSS
07a8abb chore: bootstrap standalone homework project docs and deps
```

## 3. 推送前自检

```powershell
cd e:\ai44\ai44\app-review-insights
pip install -r requirements.txt
streamlit run app.py
```

- [ ] Demo mode 能跑通  
- [ ] 能看到 Raw / Issues / PRD / Test Cases / Traceability  
- [ ] README 运行说明正确  
- [ ] 仓库里没有 `.env`（只有 `.env.example`）

## 4. 发给 HR 的文案（复制修改）

```
您好，

Homework 已完成并提交，GitHub 链接如下：

https://github.com/你的用户名/app-review-insights

项目说明：
- 基于真实美区 App Store 评论（Apple iTunes RSS，非页面爬取）
- 完整流程：采集 → 清理 → 分类分析 → PRD/多版本规划 → 可追溯测试用例
- Streamlit 可本地运行；Demo mode 无需 API Key（内置约 497 条美区真实评论缓存）

本地运行：
  pip install -r requirements.txt
  streamlit run app.py

姓名：XXX
希望面试日期：X月X日（周四/周五）

谢谢！
```

**请至少在现场面试前 1 天发送。**

## 5. 不要做的事

- ❌ 向 `retro-labs/app-review-insights` 提 Pull Request  
- ❌ 提交含真实 API Key 的 `.env`  
- ❌ 伪造评论数据
