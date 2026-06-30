# 接口清单

本页定义 MVP 阶段关键模块之间的接口清单。

## Purpose

为后续代码实现提供明确接口边界，避免模块之间通过隐式约定耦合。

## 当前决定

接口按三层划分：

- Desktop App <-> Agent Service
- Agent Service 内部模块接口
- Publishing Runtime 动作接口

## Desktop App <-> Agent Service

### `POST /tasks`

作用：

- 创建一个内容到发布任务

请求示意：

```json
{
  "input_type": "article_text",
  "title_hint": "可选标题",
  "content": "正文内容",
  "source_url": null
}
```

返回示意：

```json
{
  "task_id": "task_001",
  "run_id": "run_001",
  "status": "created"
}
```

### `GET /tasks/{task_id}`

作用：

- 查询任务状态、草稿包状态和发布状态

### `POST /tasks/{task_id}/publish`

作用：

- 触发草稿落地流程

### `POST /tasks/{task_id}/pause`

作用：

- 暂停任务

### `POST /tasks/{task_id}/resume`

作用：

- 恢复任务

### `POST /tasks/{task_id}/confirm_publish`

作用：

- 在后续阶段用于显式确认正式发布

MVP 中该接口可以先保留为占位，不真正自动点击发布。

## Agent Service 内部接口

### `build_content_package(input_payload) -> ContentPackage`

作用：

- 将输入内容编译成统一内容包

### `collect_media_assets(input_payload, content_package) -> MediaAssetBundle`

作用：

- 处理用户图、抽图和模板封面

### `plan_publish_steps(content_package) -> list[PublishStep]`

作用：

- 生成公众号草稿落地步骤

### `execute_publish_step(step, context) -> ActionResult`

作用：

- 执行单个发布步骤

### `verify_publish_step(step, before_obs, after_obs) -> VerificationResult`

作用：

- 校验单步是否成功

## Publishing Runtime 动作接口

### `open_wechat_editor()`

打开公众号图文编辑页面。

### `fill_title(title: str)`

填充标题字段。

### `fill_summary(summary: str)`

填充摘要字段。

### `fill_body_blocks(blocks: list[BodyBlock])`

按结构化正文块填充内容。

### `upload_image(path: str) -> UploadedImage`

上传单张图片。

### `insert_image(uploaded_image, position_ref)`

把已上传图片插入正文指定位置。

### `set_cover(path: str)`

设置封面图。

### `save_draft()`

保存草稿。

### `capture_observation() -> Observation`

获取当前页面观测结果。

## 核心返回对象

### `ContentPackage`

至少包含：

- `title`
- `summary`
- `body_blocks`
- `images`
- `cover_image`
- `source_meta`
- `publishing_meta`

### `Observation`

至少包含：

- `screenshot_path`
- `page_url`
- `page_state`
- `ocr_text`
- `detected_regions`

### `VerificationResult`

至少包含：

- `status`
- `reason`
- `retryable`

建议 `status` 枚举：

- `success`
- `retryable_failure`
- `hard_failure`
- `needs_human_confirmation`

## 接口原则

- 接口先求稳定，再求丰富
- 模块之间传递结构化对象，不传递松散文本
- Publishing Runtime 不直接消费原始输入，只消费统一内容包或结构化动作
