<!-- source-sha256: d65f1faf81c0509a8c2c9e6dbb8dbb939d3f4df458f54fc5fe871cc9b5f81b5c -->
# Quine(蒯因)

> **没有任何信念可以免于修正。**

如今 AI 写了很多代码。写的过程中,它悄悄做了不少决定:支持哪些平台、用哪个库、"完成"意味着什么。而每个决定,都建立在对世界的某些假设之上。

然后世界变了。需求变了,某个版本停止维护了,一个测试证明某条假设是错的。可没人说得清,有哪些决定站在这条假设上。

于是你把话再对 AI 讲一遍;它把你已经否决的方案又提了回来;你重新审阅、重新核对、重新拍板。人成了瓶颈,不是因为 AI 慢,而是因为**让一切保持一致需要注意力,而注意力是唯一无法扩展的东西。**

## Quine 做什么

Quine 是你和 AI 共用的一本笔记,它记得"为什么"。

- **事实、目标、猜想、决策和未决问题分开存放,并彼此关联。** 什么是真的、你想要什么、你只是怀疑什么、你选了什么、你还不知道什么。
- **置信度来自证据,而不是语气。** 一条事实,要有可复现的证据,并认真找过反驳,才算"已验证"。某个人(或某个 AI)的一句话算数,但只能算到一定程度。
- **有变化时,会告诉你它牵动了什么。** 推翻一条事实,Quine 会列出所有建立在它之上的决策;被登记为矛盾的信念会被标为错误。
- **你负责说话,AI 负责记账。** 你提供事实,做只有你能做的判断;AI 负责重新推演、交叉核对,只把需要你判断的部分,以小步、易懂的方式带回来。*(早期,见"状态"。)*
- **没有任何东西神圣不可改。** 没有铁律。每条猜想都写明了:什么观察能推翻它。

## 一个小例子

我们自己的项目就把决策存在 Quine 里。一条事实:*Python 3.10 已停止维护。* 一条建立在它之上的决策:*要求 Python 3.12 及以上。* 如果以后有人推翻了这条事实,这条决策会被标记为"建立在已被推翻的前提上",它下游的一切也会出现在影响报告里。

## 五分钟上手

1. **安装与环境检查：** [`docs/zh/install.md`](docs/zh/install.md)（虚拟环境、`pip install .` 与 `quine --json doctor`）。
2. **编写第一个操作文件（`quine-ops/1`）：** 从 `quine ops-example`（起步示例流或单操作模板）与 `quine ops-schema`（信封、`source.confirmation` 字段与全部 20 种操作说明）起步，先预览再 `--commit --expect-digest`。
3. **查看完整 AI–人协作示范：** [`docs/zh/dialogue-examples.md`](docs/zh/dialogue-examples.md)。
4. **查阅命令参考与校验规则：** [`docs/zh/cli.md`](docs/zh/cli.md)。

## 适合谁

任何用 AI 编码智能体做事、并且厌倦了反复解释、反复核对、反复决定的人:独立开发者、小团队,以及觉得 AI "总是忘了上周结论"的人。

## 它不是什么

不是聊天记录归档,不能替代测试,也不是神谕:它不替你做决定,也无法判断某个人说的话是否属实,只负责记录它被支持的程度。

## 状态

早期、实验阶段(v0.4)。已可用 — 追加式事件日志、由证据推导的置信度、影响面分析、矛盾检测、带选项的分支决策、需复核标记、先预览再提交的写入通道(`quine apply`)、事实落地规则(复述确认、不确定的话记为猜想、不知道的记为未决问题)、对话协议,以及 Antigravity、Claude Code、Codex、DeepSeek Harness 的适配文件(依据各自官方文档编写,尚未在这些宿主内实际测试);尚未完成 — 在真实项目中试用并衡量它是否真有帮助(见 [`docs/zh/evaluation-plan.md`](docs/zh/evaluation-plan.md))。安装见 [`docs/zh/install.md`](docs/zh/install.md)。技术细节见 [`docs/`](docs/)。

## 为什么叫 Quine

取自哲学家蒯因(W. V. Quine)。他把知识看作一张信念之网,网上没有哪一根线可以免于修正。也取自"能输出自身的程序":这个项目的目标就是用它自己来维护它自己。

## 鸣谢

Quine 站在许多前人的思考之上。

**我们所依据的思想**

- W. V. Quine《经验论的两个教条》(1951),以及 Quine 与 Ullian 合著《信念之网》(1970):项目的名字与立场。
- Karl Popper《科学发现的逻辑》:可证伪性,猜想必须说明什么能推翻它。
- Jon Doyle《A Truth Maintenance System》(《Artificial Intelligence》,1979):记录信念的理由,并撤回依赖它的结论。
- Johan de Kleer《An Assumption-based TMS》(《Artificial Intelligence》,1986):并行保留多种假设情境。
- C. Alchourrón、P. Gärdenfors、D. Makinson 的 AGM 信念修订理论(1985):修订时改动尽量小。
- Robin Bloomfield 与 John Rushby 的 *Assurance 2.0*:从多个视角看置信度,并主动寻找反驳项。

**我们研读过、并将继续学习的相关项目**

[foghorn](https://pypi.org/project/foghorn-ai/)、[Crux](https://github.com/ardey26/crux)、[Hypotree](https://github.com/tygryso/hypotree)、[MnemeBrain Lite](https://github.com/mnemebrain/mnemebrain-lite)、[aelfrice](https://github.com/robotrocketscience/aelfrice)、[ftl-beliefs](https://pypi.org/project/ftl-beliefs/)、[dent8](https://github.com/xyzzylabs/dent8),以及 [Doorstop](https://doorstop-dev.github.io/doorstop/REQ.html)(它的"可疑链接"启发过本项目的早期版本)。Quine 与它们的区别见 [`docs/zh/related-work.md`](docs/zh/related-work.md)。当我们采纳其中某个项目的设计时,会在这里明确致谢。

如果你的工作影响过我们而我们遗漏了,请开一个 issue。

## 由 AI 参与构建

本项目的大部分代码由 AI 协助编写,由作者指导和审阅。提交里带有 `Assisted-by` 标记,详见 [CONTRIBUTING](CONTRIBUTING.md)。

## 许可证

Apache-2.0。贡献遵循开发者原产证明(提交需带 `Signed-off-by`)。
