# AI「全流程闭环」工具盘点（截至 2026 年 11 月）

> **调研口径**：需求 → 规格/设计 → 编码 → 评审 → 测试 → CI/CD → 发布 → 观测/日志 → 故障回溯 → 回流改进。
> **取证方式**：只写官方产品页/文档里能抓到的能力，抓不到的标「未验证」，不做推测补全。
> **环境说明**：本次 `web_search` 接口返回 401 不可用，改用官网/文档站直连抓取 + Bing 定向检索。产品清单以官方页面可见者为准，可能有遗漏；厂商宣称的数据（如"降噪 91%"）已标注为**厂商口径**。

---

## 一、一分钟结论

1. **"从需求到发布再到回溯"的全自动闭环，2026 年 11 月仍无人做到。** 真正跑起来的闭环只有两条路径：
   - **正向（工单发起）**：Ticket → 规格 → 编码 → 评审 → 部署 → 监控 → 回到 Ticket。代表 **Harness Cosmos（原 Augment Code）**，唯一把这条 loop 做成了产品主界面并默认事件触发。
   - **反向（线上信号发起）**：告警 → 调查 → 根因 → 修复 PR / 回滚 → **验证是否恢复** → 审计。代表 **Datadog Bits**。
2. **分水岭不是"能不能查日志"，而是"能不能带护栏写回生产 + 能不能验证修好了"。** 目前有产品级"自动开修复 PR"证据的仅三家：**Datadog、Grafana（preview）、GitLab（CI 维度）**。
3. **编码类工具里，唯一把"部署后验证"写进产品的是 Cursor Rollouts**：部署后 20 分钟/1 小时/1 天/3 天回查指标与日志，发现回归→指名可疑变更→自动开 issue→唤起 cloud agent 修；但**明确不自动合并、不回滚**。
4. **中国厂商：链路齐、私有化强、闭环弱。** 云效 / CodeArts / CODING 把"需求→发布"做齐了，但**没有一家把 APM、日志、告警接进模型上下文**——AI 到"部署成功"就断了，所以准确说是"半闭环"。
5. **市场已进入整合期，术语统一为 "Software Factory"**：Windsurf 并入 Cognition，Augment Code 被 Harness 收购，JetBrains 从 AI Assistant 转向 Air，Harness 的 AIDA 页面已下线改称 "Autonomous SDLC Platform"。竞争焦点从"补全代码"转为"**让环自己转**"。

---

## 二、先定义什么叫"闭环"（避免被营销词骗）

### 4 个硬指标

| # | 指标 | 说明 | 实际达标者 |
|---|---|---|---|
| 1 | **事件触发** | 由告警/工单/PR/CI 事件自动拉起，而非人打字提问 | Cosmos、Kiro Crew、Cursor Automations、Datadog automations |
| 2 | **跨系统上下文** | 同时读到需求、代码、流水线日志、运行日志/链路 | 平台型（GitLab/GitHub/云效）可以，单点工具不行 |
| 3 | **可执行动作** | 能开 PR、回滚、改 K8s、发消息，且有权限护栏 | Datadog（护栏覆盖才可一键）、Cosmos（沙箱 VM + 审批点） |
| 4 | **验证与回流** | 动作后确认"问题真的解决"，结论写回工单/知识库 | **仅 Datadog（Verify Resolution）、Cursor Rollouts** |

### 5 级成熟度（建议用它给每家定位）

| 等级 | 定义 | 代表 |
|---|---|---|
| **L0** | 对话式：能查、能答 | Bits Chat、Dynatrace Assist、ARMS Copilot |
| **L1** | 单点助手：生成代码/测试/摘要，人来执行 | 通义灵码、Comate、Trae、Copilot 补全 |
| **L2** | 单环自动化：issue→PR、告警→根因报告 | GitHub Copilot、GitLab Duo、Kiro、云效、CodeArts |
| **L3** | 跨环闭环：事件触发→动作→验证→回流，含护栏与审计 | **Cosmos、Datadog Bits**（Cursor 接近） |
| **L4** | 自主运维：无人值守 | **目前无人达到**，全行业在"监督式自主" |

> 采购时最重要的一句话：**要看它停在哪一级，而不是看它功能列表有多长。**

---

## 三、全球：平台型（正向，工单/需求发起）

| 产品 | 厂商 | 需求 | 规格 | 编码 | 评审 | 测试 | CI/CD | 发布 | 观测回溯 | 等级 | 来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Cosmos Software Factory** | Harness（收购 Augment Code） | ● Work Dispatcher 扫 ticket 分派 | ● Spec·Delegate | ● PR Author | ● Pair/Deep/Risk 三审 | ● Tester 端到端跑 + 回贴截图 | ● Harness 原生 | ● 审批/发布节点 | ◐ 同厂 AI SRE | **L3** | [harness.io](https://www.harness.io/products/cosmos-software-factory-agent) · [augmentcode.com](https://www.augmentcode.com/) |
| **GitHub Copilot**（cloud agent / Automations / Projects） | GitHub | ● issue 触发 + 置信度分诊 | ◐ Spec Kit（开源独立） | ● cloud agent / CLI / Autopilot | ● code review | ◐ automation 可复现 bug、跑测试 | ● CLI in Actions、Agentic Workflows | ◐ Actions + MCP | ◐ automation 可由监控触发，无部署后验证原语 | L2+ | [changelog 2026-10-28](https://github.blog/changelog/2026-10-28-github-copilot-app-universe-releases/) · [spec-kit](https://github.com/github/spec-kit) |
| **GitLab Duo Agent Platform** | GitLab | ● Planner / Workplan / Readiness | ◐ 先出多步计划 | ● Developer Flow（issue→MR） | ● Code Review / Security Review | ◐ SAST 误报与漏洞修复 | ● **Fix CI/CD Pipeline Flow**、CI Expert | ◐ | ◐ Security Analyst 分诊 + Orbit 图谱 | L2+ | [docs.gitlab.com](https://docs.gitlab.com/user/duo_agent_platform/) |
| **Kiro**（IDE/CLI/Web/Crew） | AWS | ● Specs requirements.md | ● design.md + Design-First | ● tasks.md 波次并行 | ● 每步独立 session 复核 | ● 属性测试 / bug-test 验证 | ● headless CLI in CI | ◐ publish-pr | ◐ Crew 盯 backlog/仓库/CI 触发 | L2+ | [kiro.dev](https://kiro.dev/) |
| **Cursor**（+ Bugbot / Rollouts / Origin） | Anysphere | ◐ Jira/Linear/Slack 集成 | ● Plan / Design Mode | ● Agent / CLI / 自托管 runtime | ● Bugbot、Security Agents | ◐ Builds 内验证 | ● headless CLI、Automations | ● Rollouts 部署跟踪 | **● 部署后 20m/1h/1d/3d 复检，回归→开 issue→起 agent** | **L3** | [cursor.com/docs/rollouts](https://cursor.com/docs/rollouts) |
| **Devin**（Windsurf 已并入） | Cognition | ◐ | ◐ | ● Cloud/CLI/Desktop + 自带浏览器 | ● Devin Review | ◐ | ◐ | 未验证 | 未验证 | L2 | [devin.ai](https://devin.ai/) |
| **OpenHands** | 开源 | ● Jira/Linear triage 模板 | ◐ | ● Agent Canvas | ● PR review automation | ◐ | ◐ | 未验证 | ◐ incident 模板收集日志+近期变更 | L2 | [openhands.dev](https://openhands.dev/) |
| **Qodo** | Qodo | ◐ requirements gap | ◐ Software Map 影响面 | ◐ | ● 多 agent 评审 + **跨仓评审** | ◐ | ◐ Toolbox 供 CI | ○ | ○ | L2 | [qodo.ai](https://www.qodo.ai/) |
| **JetBrains Air**（原 AI Assistant 线） | JetBrains | ◐ issue triage | ◐ | ● 多 agent（ACP/云端 run） | ● code-reviewer automation | ◐ | ◐ commit/merge 触发 | 未验证 | ○ | L2 | [jetbrains.com/air](https://www.jetbrains.com/air/) |
| **Tessl** | Tessl | ◐ | ● spec/skills | ◐ | ◐ | ◐ | ◐ | 未验证 | 未验证 | L1+ | [tessl.io](https://tessl.io/) |
| **Rovo / Rovo Dev** | Atlassian | 未验证（页面 JS 渲染） | | | | | | | | 未验证 | [atlassian.com](https://www.atlassian.com/software/rovo) |

图例：● 有产品化能力　◐ 部分/需拼装　○ 无

---

## 四、全球：运维/回溯侧（反向，线上信号发起）

| 产品 | 厂商 | 降噪 | 根因 | 变更关联 | 自动修复 PR | 验证闭环 | 复盘 | 来源 |
|---|---|---|---|---|---|---|---|---|
| **Bits AI**（Detection/Investigation/Remediation/Code） | Datadog | ● | ● | ● 部署事件+服务目录 | ● **不自动合并** | **● Verify Resolution** | ● | [docs](https://docs.datadoghq.com/bits_ai/) |
| **Dynatrace Intelligence** | Dynatrace | ● | ● 因果 AI + Smartscape | ● | ◐ 代码级建议，未见建 PR | ◐ | ● | [dynatrace.com](https://www.dynatrace.com/platform/artificial-intelligence/) |
| **Grafana**（Assistant + Investigations + Managed Sandboxes） | Grafana Labs | ● Watchers | ● 假设验证 | ● 含 deployments | ● Sandbox→PR（**preview**） | 部分 | 部分 | [grafana.com](https://grafana.com/products/cloud/investigations/) |
| **PagerDuty**（Signal Intelligence + Paige） | PagerDuty | ● 宣称降噪 91%\* | ● Probable Origins | ● | 部分：审批后执行回滚 | — | ● | [pagerduty.com](https://www.pagerduty.com/platform/ai-agents/sre/) |
| **Rootly AI** | Rootly | ● | ● challenger agents | ● | 部分 | — | ● | [rootly.com](https://rootly.com/ai) |
| **incident.io Investigations** | incident.io | 部分 | ● 对抗式验证 | ● | 交外部 coding agent（MCP） | 部分 | 部分 | [incident.io](https://incident.io/investigations) |
| **Resolve.ai** | Resolve.ai | ● 代 on-call | ● 因果时间线 | ● | ● 文档称可生成 PR | 部分 | 部分 | [docs.resolve.ai](https://docs.resolve.ai/about-resolve-ai) |
| **Traversal** | Traversal | ● | ● Causal Search | ● World Model | 部分 self-healing | 未验证 | 未验证 | [traversal.com](https://www.traversal.com/) |
| **Cleric** | Cleric | ● 宣称 58% 免工程师关闭\* | ● | ● 14 天变更验证 | ● 修复待评审 | 部分 | 未验证 | [cleric.ai](https://cleric.ai/) |
| **NeuBird** | NeuBird | ● | ● 宣称 94% / <5 分钟\* | ● | 部分：回滚待批准 | 未验证 | 未验证 | [neubird.ai](https://neubird.ai/) |
| **Harness AI SRE** | Harness | ● | ● | ● 同厂 CI/CD 天然关联 | 未验证 | 未验证 | 未验证 | [harness.io](https://www.harness.io/products/ai-sre) |
| **GitLab Duo**（CI 维度） | GitLab | — | ● 流水线失败 | 部分 MR diff | ● inline 建议或新建 MR | — | — | [docs](https://docs.gitlab.com/ci/pipelines/fix_pipeline/) |

\* 厂商口径，无第三方验证。

**Datadog Bits 的动作链值得单独看**，它解释了什么叫"真闭环"：

```
检测 → 调查 → 分诊（建 Jira / 开 incident / 呼叫 on-call）
     → 修复（回滚 K8s / 重启 EC2 / Bits Code 提 PR）
     → 盯 CI 日志修失败 → 验证是否恢复 → 审计（Action History：谁批准、用了哪条护栏）
```

它的三个"克制"反而是可上线的原因：**不自动合并**、基础设施动作必须被 **guardrail 覆盖**、有一键可查的 **Action History**。同时它也暴露了行业通病——**官方限制：不支持多仓库调查**。

---

## 五、中国厂商

| 产品 | 厂商 | 需求 | 编码 | 评审 | 测试 | CI/CD | 发布 | 观测回溯 | 等级 | 来源 |
|---|---|---|---|---|---|---|---|---|---|---|
| **云效 + 通义灵码** | 阿里云 | ● 项目协作 Projex | ● 编程智能体 / Lingma IDE | ● 智能评审 | ● Testhub | ● 流水线 Flow / VPC 构建 | ● AppStack | ◐ MCP 可拉失败流水线日志，无自有 APM | L2+ | [云效](https://www.aliyun.com/product/yunxiao) · [灵码](https://lingma.aliyun.com/) |
| **CodeArts（码道）** | 华为云 | ● SDD 规范驱动 | ● 码道智能体 | ◐ 7000+ 规则（规则非 AI） | 未验证 | ● 20+ 子服务 | ● | 未验证 | L2 | [huaweicloud.com](https://www.huaweicloud.com/product/codearts.html) |
| **CODING / CNB + CodeBuddy** | 腾讯云 | ● 项目协同 | ● 插件/IDE/CLI | ● 本地代码智能审查 | ◐ 生成单测 | ● 持续集成 | ● 一键部署 CloudBase / EdgeOne | ○ | L2 | [cloud.tencent.com](https://cloud.tencent.com/product/coding) · [copilot.tencent.com](https://copilot.tencent.com/) |
| **Trae** | 字节跳动 | ◐ 自然语言拆任务 | ● IDE/CLI/插件 | ● 内置 Review | ◐ | ◐ CLI 可进 CI | ○ | ○ | L1+ | [trae.cn](https://www.trae.cn/) |
| **文心快码 Comate** | 百度 | ○ | ● | 未验证 | ◐ | ○ | ○ | ○ | L1 | comate.baidu.com |
| **aiXcoder** | 硅心科技 | ● Requirement Agent | ● CodeAgent | ◐ | ● TestAgent | ◐ | ○ | ○ | L2 | aixcoder.com |
| **极狐 GitLab** | 极狐 | ● | ◐ | ● | ◐ | ● | ● | ◐ 漏洞闭环 | L2 | gitlab.cn |
| **思码逸 Merico** | 思码逸 | ◐ | ○ | ◐ | ◐ | ○ | ○ | ● 效能度量/BI | L1（度量层） | merico.cn |

**国内观测侧（补上"回溯"这段）：**

| 产品 | 厂商 | AI 能力 | 来源 |
|---|---|---|---|
| ARMS | 阿里云 | LLM 告警收敛、故障洞察、影响面分析、Copilot 自助探索 | [aliyun.com/product/arms](https://www.aliyun.com/product/arms) |
| 观测云 | 观测云 | "观测 AI 智能体团队（Agent Teams）" 7×24 在线 | [guance.com](https://www.guance.com/) |

> **国内断点非常明确**：云效已把 MCP 开放成 8 大类能力、让外部 AI 能操作流水线与测试，这是国内最接近"协议级打通"的一步；但**没有任何一家把 APM/日志/告警接进模型上下文**。所以国内现状是「需求→发布」基本打通、「发布→回溯」尚未开始。

---

## 六、2025–2026 的三条市场主线

1. **整合**：Windsurf → Cognition（windsurf.com 已跳转 devin.ai）；Augment Code → Harness（Cosmos 成为 Harness 的 "Software Factory Agent"）；Harness 自家 AIDA 页面下线，改称 "Autonomous SDLC Platform"；Kiro 吸收 Q Developer（官方有 "Migrating from Q Developer" 文档）。
2. **术语收敛**：Kiro Crew、Tessl、Augment Cosmos、Harness 统一用 "software factory / loops / skills" 表述——**大家都在卖"让环转起来"，不再卖"补全"**。
3. **责任边界写进产品**：Datadog 的 guardrail + Action History、Cosmos 的人工审批点、Cursor 明示"不 merge/revert"、GitLab 的 AI 审计事件与治理面板——**"AI 能做什么、谁批准"正在成为产品的一等公民**。

---

## 七、按"环"选型：每一环目前谁最强

| 环节 | 首选 | 备选 | 理由 |
|---|---|---|---|
| 需求 → 规格 | Kiro（requirements/design/tasks）、GitHub Spec Kit | 华为 SDD、Tessl | 只有这几家把"先写对规格"做成机制 |
| 编码代理 | GitHub Copilot（cloud agent/Projects）、Cursor | GitLab Developer Flow、Claude Code、Codex | 能读到 issue 与流水线，且可事件触发 |
| 代码评审 | Copilot code review、Qodo（含跨仓） | GitLab Code Review Flow、云效智能评审 | 见效最快、最易量化，风险最低 |
| 测试 | Datadog Bits（flaky test 修复）、Kiro（属性测试） | aiXcoder TestAgent | "会写测试"已普及，"会判定能否发布"还没有 |
| CI/CD | GitLab、Harness | 云效 Flow、腾讯 CNB | Harness 强在"部署+验证+回滚"一体 |
| 发布 | Harness Feature Management、Datadog Feature Flags | 云效 AppStack | 灰度/开关 = 可控爆炸半径 |
| 观测 → 回溯 | **Datadog Bits** | Dynatrace Intelligence、Grafana、Cursor Rollouts | 唯一做到"验证问题真的解决" |
| 自建/自托管 | Claude Code + MCP + OTel + Argo Rollouts | OpenHands | 可控可审计，但要自己焊环 |

---

## 八、五个真实缺口（也是机会）

1. **生产闭环缺失**：除 Datadog、Cursor Rollouts、Grafana（preview），多数产品的"观测"止于 CI 失败或 Jira 工单；**没有 canary 判定、没有自动回滚**这类原语。
2. **设计阶段最薄**：多数"设计"= 生成一份 Markdown，不校验既有架构约束、非功能需求与合规。
3. **"测试"普遍是"跑测试"而非"造测试"**：E2E/契约/性能/flaky 治理稀缺。
4. **跨仓/影响面推理弱**：仅 Qodo（Software Map / 跨仓评审）与 Augment 有明确产品；Datadog 官方写明不支持多仓调查。而真实故障几乎都跨服务。
5. **治理滞后于能力**：成本（AI Credits 计费）、审计、护栏、责任归属——自托管 + 审计可查的只有 GitLab、OpenHands、Devin Outposts 等少数。

---

## 九、选型建议（按你现在的处境）

- **已全栈 GitHub / GitLab**：先平台内加购，别引第三家。GitLab 的 Fix CI/CD Pipeline Flow、GitHub 的 Automations 都是零集成成本的闭环起点。
- **已用 Datadog / Dynatrace**：**从观测侧反向闭环，ROI 最高**。不改研发流程，先降 MTTR，再谈全流程。
- **最在意"线上问题自动修"**：Datadog（稳）或 Cursor Rollouts（轻，且能把"部署后回归"接进写代码的地方）。
- **要私有化 / 信创合规**：云效（专有云）、极狐 GitLab、aiXcoder、华为 CodeArts。需接受"观测侧闭环缺失"。
- **想自建**：Claude Code / OpenHands + MCP + OpenTelemetry + Argo Rollouts，把"事件触发"和"验证回流"自己写。成本可控，但要 6 个月以上工程投入。
- **只先试一件事**：从**代码评审**或**流水线失败自动修复**切入——最容易量化，最不容易出事。

---

## 十、接下来 6–12 个月盯三件事

1. **谁拿下"验证"**：从"能改代码"到"能证明改对了"（部署后验证、自动回滚、eval 体系）。这是当前最大的空白，也是预算最愿意付的点。
2. **并购继续**：CI/CD 厂商 + 编码 agent 的组合成为标准动作，下一个被买的可能是观测侧或需求侧。
3. **度量口径统一**：DORA + AI Impact 正在成为标配（Datadog 已做成产品），会倒逼所有工具证明自己真提效，而不是"生成了多少行"。

---

## 十一、主要来源

- Harness Cosmos：https://www.harness.io/products/cosmos-software-factory-agent
- Augment Code（并入 Harness）：https://www.augmentcode.com/
- GitHub Copilot app / Projects（2026-10-28）：https://github.blog/changelog/2026-10-28-github-copilot-app-universe-releases/
- GitHub Copilot 官方 changelog：https://github.blog/changelog/label/copilot/
- GitHub Spec Kit：https://github.com/github/spec-kit
- GitLab Duo Agent Platform：https://docs.gitlab.com/user/duo_agent_platform/
- Kiro：https://kiro.dev/
- Cursor Rollouts：https://cursor.com/docs/rollouts
- Qodo：https://www.qodo.ai/
- OpenHands：https://openhands.dev/
- Tessl：https://tessl.io/
- Datadog Bits AI：https://docs.datadoghq.com/bits_ai/ ｜ Bits Code：https://docs.datadoghq.com/bits_ai/bits_code/ ｜ Bits Remediation：https://docs.datadoghq.com/bits_ai/bits_remediation/
- Dynatrace Intelligence：https://www.dynatrace.com/platform/artificial-intelligence/
- Grafana Investigations：https://grafana.com/products/cloud/investigations/
- PagerDuty AI Agents：https://www.pagerduty.com/platform/ai-agents/sre/
- Rootly AI：https://rootly.com/ai
- incident.io Investigations：https://incident.io/investigations
- Resolve.ai：https://docs.resolve.ai/about-resolve-ai
- Traversal：https://www.traversal.com/
- Cleric：https://cleric.ai/
- NeuBird：https://neubird.ai/
- Harness AI SRE：https://www.harness.io/products/ai-sre
- 阿里云云效：https://www.aliyun.com/product/yunxiao ｜ 通义灵码：https://lingma.aliyun.com/ ｜ ARMS：https://www.aliyun.com/product/arms
- 华为云 CodeArts：https://www.huaweicloud.com/product/codearts.html
- 腾讯云 CODING：https://cloud.tencent.com/product/coding ｜ CodeBuddy：https://copilot.tencent.com/
- Trae：https://www.trae.cn/
- 观测云：https://www.guance.com/

> 凡标注「未验证」者，均为官网纯前端渲染或域名不可达、多次抓取未取到内容，未据推测填写。产品迭代极快（本文写作时 GitHub 每周发版），采购前请以官方最新文档为准。
