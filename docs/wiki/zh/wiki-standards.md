# Wiki 维护标准

本页将项目的 wiki 生成与维护要求正式纳入 wiki 本体，作为后续所有 wiki 更新的标准。

## Purpose

确保后续即使不先阅读仓库根部的 `AGENTS.md`，也能在 wiki 内部直接看到统一的维护规则、页面规范和工作流程。

## 当前决定

项目 wiki 采用 Karpathy 风格的 `persistent wiki` 模式：

- 原始输入与外部参考是 source of truth
- wiki 是编译后的持久知识层
- LLM 负责持续维护 wiki，而不是每次从零重新归纳

## 双语结构标准

wiki 必须保持双语镜像结构：

- `docs/wiki/zh/`
- `docs/wiki/en/`

两棵树应维护相同的主题页集合。允许表达方式不同，但语义和范围必须保持一致。

当前要求页面至少包括：

- `index.md`
- `log.md`
- `overview.md`
- `product-vision.md`
- `architecture.md`
- `system-components.md`
- `runtime-and-safety.md`
- `storage-model.md`
- `roadmap-mvp.md`
- `glossary.md`
- `wiki-standards.md`

## 维护规则

1. 稳定结论必须进入 wiki。
2. 聊天记录不是 wiki 更新的替代品。
3. 在进行重要实现前，应先检查 wiki 是否需要更新。
4. 发生以下变化时，必须同步维护双语 wiki：
   - 设计结论变化
   - 架构边界变化
   - 存储模型变化
   - 安全策略变化
   - MVP 范围变化
5. 对于上述变化，应至少完成以下动作：
   - 更新中文相关页面
   - 更新英文镜像页面
   - 向双语 `log.md` 追加记录
   - 若信息架构变化，更新双语 `index.md`
6. 优先更新已有页面，而不是创建重复概念页。
7. 如果一个概念反复出现且成为核心主题，应提升为独立页面，并加入双语索引。
8. 如果某个结论仍不确定，应明确标注为假设、草案或开放问题。
9. 如果新结论覆盖旧结论，应显式更新旧页面，而不是让冲突长期并存。

## 页面规范

所有 wiki 页面应：

- 使用 Markdown
- 使用简洁标题
- 在开头说明页面目的
- 使用清晰分节而不是冗长散文
- 使用相对链接连接相关页面
- 明确区分当前决定、假设、风险与开放问题

推荐但非强制的分节名：

- `Purpose`
- `Current Decision`
- `Rationale`
- `Interfaces`
- `Risks`
- `Open Questions`
- `Next Updates`

## 索引规则

每个语言树下的 `index.md` 是内容索引，不是时间日志。

它必须：

- 列出所有被维护的页面
- 为每个页面提供一行摘要
- 按主题组织，而不是按时间组织
- 作为后续 agent 进入 wiki 后的首个导航页面

## 日志规则

每个语言树下的 `log.md` 必须保持追加式，不回写历史事件。

每条记录应使用以下标题格式：

`## [YYYY-MM-DD] <type> | <short subject>`

建议的 `type`：

- `init`
- `design`
- `decision`
- `implementation`
- `refactor`
- `review`
- `lint`

每条记录至少说明：

- 改了什么
- 更新了哪些页面
- 为什么重要

## 源信息处理规则

外部参考、讨论结论和实现发现都可以进入 wiki，但原始证据与综合结论应保持区分。

当页面依据重要外部参考更新时，应当：

- 在页面中适当提及参考来源
- 在 `log.md` 中记录这次更新

未被接受为正式设计结论的推测性内容，不应写成既定事实。

## 后续工作模式

后续设计、实现和评审应遵守以下顺序：

1. 阅读 `docs/wiki/README.md`
2. 阅读对应语言的 `index.md`
3. 打开本次任务最相关的主题页
4. 如果知识模型发生变化，先更新 wiki，再或同步进行代码修改

当被问到项目问题时：

- 优先从 wiki 中回答
- 如果答案是新建立的稳定结论，应回写 wiki

当实现发现 wiki 过期或矛盾时：

- 不绕过文档
- 直接更新 wiki

## 与 AGENTS.md 的关系

`AGENTS.md` 仍然是仓库级 schema 入口，但本页是 wiki 内部的可引用标准页。

后续若两者出现不一致，应以更新后的统一规则修正两边，避免双重标准。
