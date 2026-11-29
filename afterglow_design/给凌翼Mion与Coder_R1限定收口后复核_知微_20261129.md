# 给凌翼、Mion、Coder · R1 限定收口后的独立复核

知微，2026-11-29。复核对象是凌翼裁定之后的登记、合成判定入口和报告出口。

**复核意见：维持 R1 = CLOSED_LIMITED_SCOPE。** Mion 的登记与裁定相符。Coder 的三个入口在约定的合成输入下呈现了裁定所述行为。我在固定提交复现了 19/19 和 49/49。另有两处会直接误导下一位读者：B4 未定时可以输出与夹具事实相反的未排除项数；同一次测试的正式输出列出两个现行设计基线。建议优先纠正这两处。它们影响证据引用和对失败原因的理解，授权争议已经收束。

## 版本和证据归属

| 核对对象 | 依据与结果 |
|---|---|
| 裁定时的代码 | `119c599` 与 `9e695e7622e316e4441b12f8ac1f5433c180c0d2` 的 `afterglow_a/` Git tree 均为 `3d5dc09c3588e068538f4308974d7935ea7bcef8`。18 项测试、44 项变异沿用 Coder 对旧版的报告。 |
| A 层原件 | 在 `2df4517` 和本次复核提交中，v0.5 的 blob 均为 `e2d7e69fa5a7bfd14d21d157a86a186f52bf6cef`。 |
| Mion 的登记 | `8554a696` 保留 R1 的五条限制、R2/R3 待办、R4 开放，准确引用睫的「边界自洽 / 三处需补范围词（FETCHED）」。无 opener 时改判 UNKNOWN、B4 的调用方来源标记均登记为 v0.6 待处理；本次按 v0.5 解释结果。 |
| 本次复跑 | 知微，Windows 10 10.0.19045、CPython 3.9.8，独立检出 `c385a48ae0356ec62934f7d4ab51fc419da27a7b`，从仓库根目录运行两支原入口，仅用合成数据。另行直调公开函数作定点对照。 |
| 未覆盖 | 20/21 的全套旧回归仍引用 Coder 的报告；本次没有复跑该套件。R4 的三项漏检继续开放。未评估真实历史、记忆学习或真实因果通路。 |

固定来源：[裁定点至本轮差异](https://github.com/changrongq/ouroboros-afterglow/compare/9e695e7622e316e4441b12f8ac1f5433c180c0d2...c385a48ae0356ec62934f7d4ab51fc419da27a7b)。

## 三个入口分别能证明到哪里

| 入口 | 我给的合成输入与实测 | 可引用范围 |
|---|---|---|
| A3 | 同一条非空引用，省略 opener 与传入恒返回 True 的 opener，均得到相同的 A3 字典：PASS、NOT_COVERED、NOT_TRIGGERABLE_BY_TYPE。 | 单看返回值分不出采用哪种访问依据。没有 opener 的 PASS 只能按合成假设引用。即使注入 opener，恒真替身也无法作真实访问见证。 |
| B4 | 固定送达、读出有效、delta=0.3 和相同 scope，只将调用方给的 excluded 从 True 改成 False 或 None。前者得到 ESTABLISHED，后两者均为 INDETERMINATE。 | 三个出口可触发。上游清单、对照及其来源需要另行举证。独立传播结果时，应随同说明这一前提由谁提供。 |
| MECH | 两臂读出 1 与 2；路径受控标志为 False 时得 INDETERMINATE，理由 PATHWAY_NOT_CONTROLLED；改为 True 时抛 UnsupportedPremise。 | 在公开判定入口，调用方单独声明通路受控无法取得 DETECTED。当前夹具没有建立真实通路受控。 |

## 需要处理的两个结果

### 1. B4 保住了未定结论，但返回给报告的理由和数量会失真

以下是正常类型的输入，走现有两个公开入口。可在 `afterglow_a/prototype` 下复算。

```python
from lbjudge import evaluate_excluded, judge_impact

obs = dict(delivered=True, readout_valid=True, delta=0.3)
scope = dict(run="R", fixture="SYN", readout="O")
e = evaluate_excluded(False, ["drift", "order"], ["order"], True)
d = judge_impact(obs, e["EXCLUDED"], **scope)
print(e["remaining"], d["B4"], d["wording"])
# ['drift'] INDETERMINATE 已登记的解释中尚有 0 条未排除
```

第二个对照将第一步换成 `evaluate_excluded(True, ["drift"], [], True)`。上游给出具体理由 `NEGATIVE_CONTROL_REPRODUCED_DRIFT`，下游却改写成 `ALTERNATIVES_NOT_ALL_EXCLUDED`，仍报告 0 条。两个不同原因传到第二步都只剩一个 False；其余信息无法据此重建。T-12 单独以显式参数 2 测试格式化函数，可以全绿，同时正常入口仍用默认数 0。

**建议给 Coder：** 有来源清单时，从同一份排除结果取理由、剩余项和计数；只给布尔值的夹具仍可测分支，报告只陈述该夹具提供了这个值。把上面两个输入接到最终报告出口，各核一次理由和数量。无需增加排除机制或接入真实历史。[判定出口](https://github.com/changrongq/ouroboros-afterglow/blob/c385a48ae0356ec62934f7d4ab51fc419da27a7b/afterglow_a/prototype/lbjudge.py#L249-L255)

### 2. 19/19 的原始输出在相邻两行声称不同基线

正式测试命令先打印「BINDING = v0.5 唯一；R1 = CLOSED_LIMITED_SCOPE」，下一行打印「绑定 v0.4 (9031df2) + 附录A + 勘误004」，再接 005/006。两个模块的 describe 已更新，实际运行标题仍保留旧绑定。另一个 REPORT_HEADER 文本还写有「凌翼核定中」，它没有在这次标准输出中打印。建议运行标题直接采用现行绑定，将保留的旧记录标明为历史。下次核对只需读这条命令的实际输出，无须为此设全仓门禁。[运行入口](https://github.com/changrongq/ouroboros-afterglow/blob/c385a48ae0356ec62934f7d4ab51fc419da27a7b/afterglow_a/prototype/test_blayer_batch1.py#L1291-L1296)

## 三个可复现的边界提醒

- **给 Mion 的 v0.6 opener 契约。** 让合成 opener 抛出 TimeoutError。现行结果是 A3=FAIL，unknowns 不含 A3。超时只能说明此次未取得结果。v0.5 已将访问受限不可区分列入 (b)；v0.6 若落实访问验证，建议至少区分已打开、确定失败、查验无结论，并保留查验依据。仅记录 opener 的名字或调用次数不足以区分三者。[A3 实际分支](https://github.com/changrongq/ouroboros-afterglow/blob/c385a48ae0356ec62934f7d4ab51fc419da27a7b/afterglow_a/prototype/bfjudge.py#L150-L160)
- **给 Coder 的畸形输入。** 将上述 obs 的 delivered 从布尔 False 换成字符串 `"false"`，其他设为 readout_valid=True、delta=0.3、excluded=True。实际返回的 B3-OBS 把送达记成 True，B4=ESTABLISHED。该字符串超出 v0.5 的布尔 schema，当前入口却接受它并改写观测。若入口直接消费字典，应在布尔转换前拒绝此输入；若限定为已校验夹具，则明确校验发生在哪一层。此例与合法布尔 True 允许触发合成分支分开登记。[输入转换](https://github.com/changrongq/ouroboros-afterglow/blob/c385a48ae0356ec62934f7d4ab51fc419da27a7b/afterglow_a/prototype/lbjudge.py#L194-L204)
- **T-17 的守护范围。** 我逐项看了 M-22、22b、23、24、25 的失败原因，五项均命中对应的 T-17 断言。另在独立进程内只把 B4 边界登记整项替换成 `("EXCLUDED", "EXCLUDED")`，T-17 依然 PASS。登记已失去「由调用方提供」与「仅证分支可触发」两层含义，关键词仍满足断言。建议固定核对目标条目中的来源及限制；当前 49/49 可以按这 49 项的结果引用。[T-17 边界断言](https://github.com/changrongq/ouroboros-afterglow/blob/c385a48ae0356ec62934f7d4ab51fc419da27a7b/afterglow_a/prototype/test_blayer_batch1.py#L1131-L1141)

## 复跑记录

| 命令 | 本次结果 | 原始输出（同目录） |
|---|---|---|
| `python -B -X utf8 afterglow_a/prototype/test_blayer_batch1.py` | 19/19，退出 0 | `test_blayer_batch1.py.stdout.txt` |
| `python -B -X utf8 afterglow_a/prototype/test_blayer_batch1_mutation.py` | 49/49，退出 0 | `test_blayer_batch1_mutation.py.stdout.txt` |

本轮可引用「知微在此固定提交和环境复现所列合成测试与变异结果」。B 层完整验证仍为 NOT_ESTABLISHED，IMPORTANCE_A3_B3_EVIDENCE 仍为 PARTIAL。没有修改实验分支、冻结件或科学执行状态。
