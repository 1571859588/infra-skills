# 项目进展（PROGRESS）

本文件用于持续跟踪 Open Infra Skills 的整体进展：已完成的功能、待解决的问题
以及未来规划。它与 [`CHANGELOG.md`](CHANGELOG.md)（记录已发布、面向用户的变更）
互补，提供一份面向贡献者与维护者的、反映工程现状的"活文档"。

最后更新：2026-07-31

## 项目定位

一套可移植、以证据驱动的 AI 基础设施智能体（agent）技能库，覆盖 AI 系统的完整
生命周期：加速器适配、分布式训练、推理服务、算子/编译器、数据管线、可观测性、
基准测评与集群运维。

## 当前状态

- **成熟度**：早期开发阶段，但工程基座已成型（测试套件、CI、目录生成与校验均已就位）。
- **已发布技能**：3 个（分类 `accelerators` ×1、`training` ×1、`observability` ×1）。
- **校验流水线**：`validate_repo.py`（frontmatter、链接、敏感信息、行数、以及
  `catalog.json` 与磁盘技能的一致性检查）+ 确定性目录生成 `build_catalog.py`。
- **测试**：`tests/` 下纯标准库（零第三方依赖）的单元套件，覆盖 `repo_utils`、
  三个辅助脚本与 `validate_repo` 的 catalog 检查。
- **CI**：GitHub Actions `validate.yml` 在 PR 及推送到 `main` 时运行 `npm test`
  （含 Python 单元套件与仓库校验）。

## 已完成 / 可正常工作

- [x] 遵循开放的 Agent Skills 目录约定（仓库结构 `skills/<category>/<skill-name>/SKILL.md`）。
- [x] `optimize-musa-training` 技能，包含路由判定、护栏与"先测量、后优化"的工作流。
- [x] 该技能的五篇渐进式披露参考文档（环境预检、测量、优化手册、正确性与实验、S5000 案例）。
- [x] 三个确定性辅助脚本：`compute_mfu.py`、`summarize_steps.py`、`musa_env_report.py`。
- [x] OpenAI 智能体元数据（`agents/openai.yaml`）。
- [x] 确定性目录生成工具（`scripts/build_catalog.py`）。
- [x] 仓库校验工具（`scripts/validate_repo.py`），覆盖 frontmatter、链接、敏感信息、行数，
      以及 `catalog.json` 与磁盘技能的一致性（缺失/多余/重复条目、空描述、非法名称）。
- [x] Python 单元测试套件（`tests/test_repo_utils.py`、`test_compute_mfu.py`、
      `test_summarize_steps.py`、`test_validate_repo.py`、`test_compare_numerics.py`），
      无 MUSA 硬件依赖。
- [x] `catalog.json` 与磁盘技能的一致性校验（`validate_repo.py` 的 `check_catalog`）。
- [x] GitHub Actions CI 与 Issue/PR 模板。
- [x] 项目治理文档：`CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`SECURITY.md`、`AGENTS.md`。
- [x] **新技能 `validate-training-correctness`**（分类 `training`，硬件无关）：分层验证、
      公平 A/B、证据表模板、厂商交接与负结果日志；附 `compare_numerics.py` 数值对比工具。
- [x] **新技能 `measure-and-profile-training`**（分类 `observability`，硬件无关）：MFU/HFU
      定义与稳定计时协议、Roofline 瓶颈判定；复用 `optimize-musa-training` 的 `compute_mfu.py`。

## 待解决的问题 / 缺口

- [ ] `compute_mfu.py` 在 `main()` 与配置路径中对 `--devices < 1` 存在重复校验，且
      `devices` 在 per-device 作用域下实则不参与计算却在 global 作用域参与除法，
      存在语义混淆（footgun）。
- [ ] `summarize_steps.py` 未校验 `--global-batch` 是否为正数；非正取值会得到误导性
      的 `samples_per_second`。
- [ ] 目录工具除 `schema_version: 1` 外无 schema/版本迁移路径。
- [ ] 除仓库校验外，未配置覆盖/lint 工具（如 `ruff`、`flake8`）。
- [ ] 仅填充了一个分类；计划中的分类（distributed-training、inference-serving、
      compilers-kernels、data-storage、observability-benchmarking、cluster-operations）
      暂无技能。
- [ ] `catalog.json` 的 `path` 字段名与早期设想的 `dir`/`dir_path` 命名不一致，
      文档/校验需以 `build_catalog.py` 实际产出为准（已在校验器中兼容三种写法）。

## 贡献待办（Backlog）

按优先级排列、且不依赖专用硬件的仓库健康度工作：

1. **加固 `compute_mfu.py`**：移除重复的 `devices` 校验，明确 `devices` 在各作用域的
   语义，并补充 `--devices` 边界覆盖。
2. **加固 `summarize_steps.py`**：拒绝非正的 `--global-batch`。
3. **新增 lint/配置步骤**（如 `ruff`）以保持脚本风格一致。
4. **孵化下一个分类中的首个技能**，待有可维护的工作流后再行落地（见下方"新技能机会"）。
5. **为跨技能方法学建立独立技能**：将 `optimize-musa-training` 中"硬件无关"的部分
   （正确性与实验、测量与剖析的方法论）抽离为可移植技能，降低对单一加速器的耦合。

## 新技能机会（来自代码与文档审查）

审查 `optimize-musa-training` 的参考文档后发现，下列方法是**与硬件无关**且可跨组织复用的，
符合仓库"可移植、证据驱动"的定位。其中两项已落地（见"已完成"）：

- [x] **`validate-training-correctness`**（分类 `training`）：已落地。
- [x] **`measure-and-profile-training`**（分类 `observability`）：已落地。
- [ ] **`port-gpu-training`**（分类 `accelerators`）：将 CUDA→MUSA 迁移的护栏与版本特例
      泛化为"跨加速器迁移"技能，示例化而非硬编码单一目标平台；仍待落地。

> 落地原则：每个新技能必须自带 frontmatter 路由词、护栏、且 `description` ≥ 40 字符、
> `SKILL.md` ≤ 500 行、目录名与 `name` 一致，并通过 `validate_repo.py` 与单元套件。

## 未来规划

- 沿计划中的分类逐步扩充技能库，每次以可维护的一个技能为单位落地。
- 增加跨技能共享参考（如可移植的基准测评环境约定、负结果日志模板）。
- 考虑新增 `tests/fixtures` 目录，提供示例 run 目录，使技能可基于合成输入做端到端演练。
- 当目录达到稳定的多分类状态时，再制定发布流程。

## 如何更新本文件

每次有意义的变更后，请更新"最后更新"日期与对应小节。请将"已完成"项写成事实性、
过去时的表述；将"待解决问题"与"待办"写成可执行、带优先级的事项。
