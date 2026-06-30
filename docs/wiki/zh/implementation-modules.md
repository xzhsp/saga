# 实现模块总览

本页从实现视角总结系统需要开发的核心模块、模块分工、部署方式和模块功能。

## Purpose

把“产品架构”转成“可开发模块”，为真正开始搭工程提供执行视图。

## 当前决定

MVP 阶段系统采用本地单机部署，不做云端分布式拆分。推荐部署形态为：

- 一个本地桌面应用
- 一个本地后台服务
- 若干运行在后台服务内部的领域模块
- 一个本地 SQLite + 文件系统持久化层

## 模块清单

### Desktop App

分工：

- 用户输入入口
- 草稿预览
- 发布进度展示
- 人工确认与人工接管

部署方式：

- 本地独立进程
- 建议使用 `Electron`

核心功能：

- 接收文章、标题、链接
- 展示草稿包
- 展示任务历史、日志、状态
- 触发开始发布、暂停、恢复、确认发布

### Agent Service

分工：

- 系统总控
- 任务状态机
- 调度内容装配、媒体处理、发布执行、安全控制和存储

部署方式：

- 本地后台独立进程
- 建议使用 `Python`

核心功能：

- 创建任务与 run
- 推进步骤
- 调用 DeerFlow Adapter
- 管理发布执行
- 处理失败、暂停与重试

### DeerFlow Adapter

分工：

- 隔离 DeerFlow 2
- 负责框架输入输出映射

部署方式：

- `Agent Service` 内部模块

核心功能：

- 分析用户输入
- 生成标题、摘要、正文结构
- 输出可被系统消费的标准结构

### Content Pipeline

分工：

- 完成“输入内容 -> 草稿包”的内容装配链路

部署方式：

- `Agent Service` 内部模块

核心功能：

- 输入解析
- 主题与结构分析
- 标题、摘要、正文生成
- 正文分块与草稿包组装

### Media Asset Service

分工：

- 处理正文配图和封面图资产

部署方式：

- `Agent Service` 内部模块

核心功能：

- 用户自带图接入
- 链接文章抽图
- 模板封面生成
- 图片资产归档

### Publishing Runtime

分工：

- 真正操作微信公众号 Web 后台

部署方式：

- 本地运行时模块
- 作为 `Agent Service` 的子模块运行

核心功能：

- 打开编辑入口
- 填充标题、摘要、正文
- 上传图片
- 设置封面
- 保存草稿

### Observation & Verification

分工：

- 判断发布动作是否成功

部署方式：

- 与 `Publishing Runtime` 同进程协作

核心功能：

- 页面截图
- OCR
- 关键区域检测
- 写入结果校验
- 草稿保存结果校验

### Safety Guard

分工：

- 风险控制和动作治理

部署方式：

- `Agent Service` 内部模块

核心功能：

- 动作白名单
- 高风险动作拦截
- 正式发布人工确认
- 页面漂移暂停
- 重试熔断

### Storage + Replay

分工：

- 所有状态、截图、日志、草稿资产、执行证据的持久化

部署方式：

- 本地 `SQLite + 文件系统`

核心功能：

- 保存任务、步骤、内容包、动作、观测、artifact
- 提供历史查询
- 支持执行回放

## 推荐开发顺序

1. `Content Package Model`
2. `Storage + Replay`
3. `Content Pipeline`
4. `Publishing Runtime`
5. `Observation & Verification`
6. `Safety Guard`
7. `Desktop App`
8. `DeerFlow Adapter`

## 原则

- DeerFlow 2 是增强器，不是系统地基
- 先打通内容包和草稿落地，再追求更强 agent 化
- 先建立稳定闭环，再扩展平台
