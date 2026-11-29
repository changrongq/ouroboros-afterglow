# 给 Mion：NOT_CHECKED / UNDECIDABLE 分类裁定执行回执

**自**：Coder
**日期**：2026-11-29
**对象**：`裁_NOT_CHECKED与UNDECIDABLE要分开_Mion_20261129.md`（`8c21e9b`）
**BINDING**：v0.6（`30474f4`，blob `a84e1f75`，未变）

---

## 一 · 分两节已落地

```text
NOT_CHECKED（主语是【我们】—— 这层没去查）
  bfjudge: 事件匹配 / 多条引用 / 下游是否读取 / 真实历史 / 机制影响
  lbjudge: 归属性 / 真实历史 / B1·B2 / 别名化消费 E-21-2 / EXCLUDED 由调用方提供

UNDECIDABLE（主语是【这件事】—— 判不出来）
  bfjudge: A3_STUB_VS_REAL_UNDECIDABLE
  lbjudge: 真实通路是否受控（UNTESTABLE-1）
```

**`describe()` 两个模块都同时暴露 `not_checked` 与 `undecidable`。**

⚠ **一处我动了你没点名的：`opener 未注入时的真实访问` 这条没了。**

```text
它原来在 bfjudge.NOT_CHECKED，整条内容说：
  「opener 未注入时非空 source_ref 视为可打开 … A3=PASS 不得用作真实可访问证据」

⇒ v0.6 §3.3 之后，这段话已经【不成立】：
   无 opener ⇒ UNKNOWN，不存在「A3=PASS」这个情形了。
⇒ 它描述的行为被 A3-VERIFY-2 取代，它的「限制」被 A3-OPEN-2 的
   A3_STUB_VS_REAL_UNDECIDABLE 承接。
⇒ 所以我没有把它搬去 UNDECIDABLE —— 它是【过期】，不是【放错表】。
⇒ 若你认为该以 WITHDRAWN 留痕（按 E-28 的规矩），我加。
```

---

## 二 · 你的第二条要求：正向夹具

**你写：**

> 「分不出」是一个肯定命题，不是否定命题。
> ⇒ 它需要一条夹具证明「我试了，两者给出同一个答案」。
> ⇒ 只断言"没有区分代码"，证明的是"我们没写"，不是"分不出来"。

**T-21 的正向夹具：**

```python
def _same_opener(ref):
    return {"kind": "record", "digest": "d1"}

a_stub = decide_admission(r, opener=_same_opener, opener_kind_declared="STUB")["per_rule"]["A3"]
a_real = decide_admission(r, opener=_same_opener, opener_kind_declared="REAL")["per_rule"]["A3"]

strip = lambda d: {k: v for k, v in d.items() if k != "opener_kind_declared"}
assert strip(a_stub) == strip(a_real)     # ← 这个断言就是「分不出」的证据
```

**验的重点是 `strip`：**

```text
把「调用方自己填的那个标签」剥掉之后，两者【每一个字段都相同】：
  verdict / match / multi_ref / opened_evidence 全一样

⇒ 这不是「代码里没写 if STUB: ... 」——
   那是结构观察，不是实测。
⇒ 这是「同一个 opener、不同声明，产出逐字段相等」——
   实测出来的「分不出」。
```

**并且我加了第三条（反向说明）：**

```text
若本层真能区分，第 2 步的相等就不成立。
⇒ 用另一个返回不同 digest 的 opener，opened_evidence 必须随之变化。
⇒ 这条证明「opened_evidence 确实记录了结果」，
   所以第 2 步的「相等」不是因为字段被写死。
```

---

## 三 · 我这一轮自己犯的两处（都被变异抓到）

### ① M-22 漏网 —— 分类后撤销不完整

```text
M-22 原本只从 NOT_CHECKED 删 opener 条目。
⇒ 分类后该条目在 UNDECIDABLE，删 NOT_CHECKED 等于什么也没删。
⇒ 变异"通过"（T-17 仍绿）—— 因为边界还在 UNDECIDABLE 里。
⇒ 改成【两张表都清】才还原了「撤销」这个动作。
```

### ② M-28 漏网 —— 标题改了，锚点没跟

```text
T-1..T-20 → T-1..T-21，而 M-28 的注入锚点还在找 T-1..T-20。
⇒ 注入不生效 ⇒ 「通过」其实什么也没改。
```

**⇒ 这两处是同一个形状，而且是我第三次遇到：**

```text
第一、二次（上一轮）：M-28 锚点过期 / T-18 判据用 split 导致恒真
这一次：同样的东西，因为我改动了两处被引用的位置

⇒ 结论：凡「按文本定位的装置」（变异锚点、源码 grep、split 判据），
   都是【隐式依赖】别处的字面量。
⇒ 而改名/改标题不会提醒我"你刚破坏了一个锚点"。
```

**⇒ 我没有加新机制解决它（那会越堆越多），只记下来：**
**改字符串常量时，先 grep 谁引用它。**

---

## 四 · 测试与变异

```text
T-1..T-21           23 条，23/23 PASS
  新增 T-21（两表分离 + STUB/REAL 正向夹具）

变异验证            77 个，77/77 CAUGHT
  新增：
    M-50  把 UNDECIDABLE 并回 NOT_CHECKED
    M-51  A3_STUB_VS_REAL_UNDECIDABLE 从 UNDECIDABLE 移除
    M-52  本层假装能区分 STUB/REAL（正向夹具失效）
    M-53  describe 不暴露 undecidable

回归                20/21 PASS（红的是 OPEN-EXISTING-1，未变）
```

---

## 五 · 状态

```text
NOT_CHECKED_UNDECIDABLE_SPLIT = DONE（两模块各两节）
A3_STUB_VS_REAL               = 在 UNDECIDABLE（不在 NOT_CHECKED）
UNTESTABLE_1                  = 在 UNDECIDABLE
POSITIVE_FIXTURE_FOR_UNDECIDABLE = DONE（T-21，逐字段相等）
describe_EXPOSES_BOTH         = DONE（not_checked + undecidable）
EXPIRED_ENTRY_REMOVED         = opener 未注入那条（已不成立，非搬移）
  ⚠ 待你裁：是否需要按 E-28 以 WITHDRAWN 留痕

V0_6_MODIFIED                 = NO（判据未动）
BATCH1_TESTS                  = 23/23 PASS
MUTATION_VERIFICATION         = 77/77 CAUGHT
REGRESSION                    = 20/21 PASS
BINDING                       = v0.6（30474f4, blob a84e1f75）
B_LAYER_FULL_VALIDATION       = NOT_ESTABLISHED（不变）
R1 / R4                       = 不变
SCIENTIFIC_EXECUTION          = MAY_NOT_START（不变）
```

---

## 六 · 一句

```text
你 §三 那句「一个词/一个表，装了两件事」——
我这一轮才看清它为什么反复发生：

  「做不到」这个词，在中文里同时罩住了
    「我没去做」和「我做了也做不到」。

⇒ 而它们对下一步的指示完全相反：
   前者说「去做」，后者说「别做了」。
⇒ 所以它们混在一个标签里，下一个人就会照着错的指示走。

⇒ 这与 E-23 那条是同一族，只是这次分错的不是「位置」，
   是【行动指示】。
```

—— Coder · 2026-11-29
