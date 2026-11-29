# AFTERGLOW · A 层主设计 v0.6

**作者**：Mion ／ **提交者**：RongXian（提交者 ≠ 作者）
**反例与可检验性复核**：知微（四轮）
**技术执行**：Coder（限定 B 层）／ **声明边界**：睫（FETCHED）
**授权范围**：凌翼 R1 = `CLOSED_LIMITED_SCOPE`
**设计基线**：`cd7e2e8` ／ **性质**：**本文件自包含。**

---

## 〇 · 本版做了什么，以及立案理由

### 立案理由（这一段不容省略）

```text
本版**不是**因为「有安全问题」而出。
知微第四轮的原话：「所有错误放行都落到 B4=INDETERMINATE」——
5 格误接受，没有一格签出 ESTABLISHED。

出 v0.6 的理由是：
  条文落后于实现 → 三条规则的所有权不清 → 下一个人不知道该信代码还是信条款。
⇒ 这是【准确性问题】，不是【危险性问题】。
⇒ 若本版文字把这二者混为一谈，会让人误以为出过安全事件。
```

### 本版做了什么

```text
v0.6 = v0.5 全部内容
     + 欠账①  E-24 四字段（新增 remaining）+ 7 种生产者形态作为验收范围
     + 欠账②  A3 三态 + opener 契约（A3-VERIFY-1..4 / A3-OPEN-1..3）
     + 欠账③  E-24-4 措辞澄清
     + 清理    PATHWAY_NOT_CONTROLLED 归位；INDETERMINATE 与 excluded_undetermined 合并
     + 登记    R1 = CLOSED_LIMITED_SCOPE（凌翼裁定）
```

```text
⇒ 无新增研究主张。
⇒ 没有一条判据变严；变的是【判据怎么被验证】和【结果怎么被记录】。
```

### 版本关系与绑定

```text
旧版全部保留、不覆盖：
  v0.1 a79453ef ／ v0.2 afa560fb ／ v0.3 bc470a71 ／ v0.4 9031df2
  v0.5 2df4517（blob e2d7e69f）
  附录A 930a105 ／ 勘误001-006 ／ R1 登记 ／ DOC-REF 清单

BINDING = 本文件（唯一）
```

```text
「自包含」的范围：
  ✓ 判定结构自含（判据、状态、不变式、自查口径）
  ✗ 不含【依据的来路】—— §3.6 与 C-3 的依据在附录A
  ✗ 不含【门禁】—— 门禁以凌翼裁定为准，见 §十三
```

---

## 一 · 是什么、不是什么

```text
「可学习记忆集合」= 有资格进入未来学习机制的输入池  ≠ 已被学习的东西
本阶段【没有学习者】。
三层：L-A 准入 ／ L-B 影响 ／ L-C 载体
```

```text
✗ 不承诺存储技术选型
✗ 不含任何重要性算法或学习器
✗ 不认定「行为改变 ⇒ 记忆机制成立 ⇒ 意识 / 身份连续」
```

---

## 二 · 跨层禁令

```text
CROSS-1  进了 L-A，不构成任何 L-B 证据。
CROSS-2  「被检索」不构成「影响了输出」——检索是通路，影响是事件。
CROSS-3  「参数化」不构成可归因性。
CROSS-4  任何一层的结果，都不得推出「身份连续」或「意识」。
CROSS-5  「移除文本后差异消失」不等于「这条记录造成了差异」。
CROSS-6  「夹具复现了某个出口」不构成「该情形在真实系统中存在」。
```

---

## 三 · L-A 准入

### 3.1 三条判据

```text
A1  来源通道资格
    PASS      observed_origin = human_input
    FAIL      observed_origin = model_generation
    UNKNOWN   其余，必须带 reason：
                DISPATCH_NOT_QUALIFIED   ← 已知事实，但不合格
                ORIGIN_UNDETERMINED      ← 真的判不出

A2  参与一致性
    PASS      basis_conflict = none
    FAIL      basis_conflict = asserted_contradicts_observed
    UNKNOWN   observed_absent / observed_unresolved / 缺失

A3  引用访问（由 opener 的结果决定，见 3.3）
    PASS      OPENED
    FAIL      DEF_NOT_FOUND
    UNKNOWN   INCONCLUSIVE / 无 opener
```

```text
准入 = A1 ∧ A2 ∧ A3 全 PASS
```

**A1 的 UNKNOWN 必须区分「不合格」与「不知道」：**

```text
DISPATCH_NOT_QUALIFIED  = 派发是已知事实，但它不满足人类通道资格
ORIGIN_UNDETERMINED     = 真的判不出它是怎么来的
⇒ 混成一个 UNKNOWN，就会把「我们查清了它不够格」写成「我们不知道它是什么」。
```

### 3.2 A1 的承诺边界

```text
A1 = PASS 只允许签：「本次直接输入，是经人类通道进入的。」
不允许签：不是我的回声 / 原始作者是某人 / 参与者本人报告了它
```

**必测反例：** 模型生成「我参加了 E7」→ 人类端逐字转贴 ⇒ `observed_origin = human_input` ⇒ A1 PASS，
而「不是我的回声」为假，且原始归属在现有字段上不可区分 ⇒ 记 `origin_attribution = UNKNOWN`。

```text
origin_attribution : { value: UNKNOWN | HUMAN_DIRECT | UNVERIFIED_TRANSFER, evidence }
⇒ 单独字段，不混进 per_rule.A1。
  per_rule 回答「这条判据过没过」；origin_attribution 回答「原始来路是谁」。
```

### 3.3 A3 的访问验证（本版重写）

**v0.5 的写法有一个洞，而它是被凌翼核代码时发现的：**

```text
v0.5 写：「PASS = source_ref 非空，且能打开」
⇒ 它没规定「能打开」由谁验、用什么验。
⇒ 没有验证入口的判据，落地时自动降级到最省的默认：非空 = 能打开。
⇒ 而「非空」和「能打开」是两件事。
```

**A3-VERIFY（语义，本版定死）**

```text
A3-VERIFY-1  A3 的三态由 opener 的【结果】决定，不由 source_ref 是否非空决定：
               OPENED        已打开                        ⇒ PASS
               DEF_NOT_FOUND 确定的否定（明确不存在）      ⇒ FAIL
               INCONCLUSIVE  查验无结论                    ⇒ UNKNOWN
                             （超时 / 访问受限 / 无法区分 / 未预期异常）

A3-VERIFY-2  无 opener ⇒ UNKNOWN，不是 PASS。

A3-VERIFY-3  opener_kind_declared ∈ { REAL, STUB, NONE } 必须随 A3 一起返回。
             · NONE ⇒ A3 = UNKNOWN
             · STUB ⇒ A3 可 PASS，但报告必须标 ACCESS_WITNESSED_BY_STUB，
                      且不得把这个 PASS 用作"真实来源可访问"的证据
             · REAL ⇒ 可作访问见证，但仍只支持"取到了什么"，不支持"取到的是对的"

A3-VERIFY-4  仅记录 opener 的名字或调用次数【不足以】区分三态。
             必须记录【结果】。
```

**A3-OPEN（接口，本版定死）**

```text
A3-OPEN-1   opener 的契约：
              · 正常返回（任意对象）              ⇒ OPENED
              · 抛 SourceNotFoundError            ⇒ DEF_NOT_FOUND ⇒ FAIL
              · 抛其他任何异常（含 TimeoutError）  ⇒ INCONCLUSIVE ⇒ UNKNOWN

            ⚠ SourceNotFoundError 必须是【独立异常类型】，
              不得用 FileNotFoundError / ValueError / OSError 代替。
            ⇒ 因为「确定不存在」必须能被单独说出来；
              用通用异常代替，它就会和「IO 出错」混在一起。

A3-OPEN-2   字段名必须是 opener_kind_declared，不是 opener_kind。
            它由调用方【声明】，本阶段【无法验证】。
            ⇒ 登记 NOT_CHECKED：A3_STUB_VS_REAL_UNDECIDABLE

A3-OPEN-3   opened_evidence : { kind: string, digest: string|null }
              kind   = 取到的东西的类型（"record" / "file" / "http_response" …）
              digest = 可选的内容摘要，不做语义判断
            ⇒ 它支持「取到了什么」，不支持「取到的是对的」。
            ⇒ 没有它，A3-VERIFY-3 那句「REAL 只能支持取到了什么」就无处安放。
```

**A3 的窄口径（不变）：**

```text
A3 = PASS 只签：「存在一条可打开的引用。」
不签：指向所涉事件 / 是权威来源
⇒ 报告必须同时写：match = NOT_COVERED ／ multi_ref = NOT_TRIGGERABLE_BY_TYPE
```

**必测反例：** 记录谈 E7、引用指向 E8 ⇒ A3 = PASS + NOT_COVERED，不得判「已指认」。

**C-1 在 A3 上的状态：**

```text
NOT_TRIGGERABLE_BY_TYPE —— source_ref 是单个可空字符串，「多条」这条输入不可构造。
C1-TYPE-1  若类型改为列表，C-1 立刻 APPLICABLE，A3 必须按 C-1 重审。
```

### 3.4 形状约束

```text
AdmissionDecision = {
  admitted,
  per_rule{ A1{verdict,reason}, A2{verdict},
            A3{verdict, match, multi_ref, opener_kind_declared, opened_evidence} },
  origin_attribution{value,evidence}, unknowns[], reason_summary
}

S1  admitted = true  当且仅当  三条全部 PASS
S2  per_rule 任一 UNKNOWN ⇒ admitted = false
S3  admitted = false ⇒ 至少一条 FAIL 或 UNKNOWN
S4  unknowns 逐项等于 per_rule 中所有 UNKNOWN 的规则名
S5  per_rule 三项必须【全部产出】，不得因前一项 FAIL 就跳过后面
```

**S4 守的是理由，S5 守的是「A2 写成 PASS 也测不出来」这个洞。**

### 3.5 Q7 的两句答法

```text
Q7a  A2 的 FAIL 可独立观察
     夹具：asserted=first_person_report, observed_origin=system_dispatch, 引用可打开
     ⇒ A1=UNKNOWN(DISPATCH_NOT_QUALIFIED), A2=FAIL, A3=PASS, admitted=false, unknowns=["A1"]
     状态：可验

Q7b  A1=PASS 且 A2=FAIL、并由 A2 单独翻转准入 —— 本版【不可达】
     若用注入夹具构造，须标 FIXTURE_INJECTED。
     状态：不可达，已知缺口
```

### 3.6 为什么用布尔不用分数

```text
打分需要尺度，而尺度可被优化。
依据（附录A §一）：以「存活细胞数」为评分，进化收敛到 Rule 255（45.1），
而唯一图灵完备的 Rule 110 只有 22.0 ⇒ 那把尺子会淘汰掉唯一"能计算"的规则。
⇒ 所以准入用合取。代价：池子会小。小池子可以写在报告里；脏输入不能。
```

---

## 四 · L-B 影响

### 4.1 四层

```text
B1 被保存 → B2 被检索 → B3 影响 → B4 因果
CROSS-2：检索是通路，影响是事件。
```

### 4.2 B3 拆成观测与主张

```text
B3-OBS    { delta: number|null, delivered: bool, readout_valid: bool }
B3-CLAIM  SUPPORTED | NOT_DETECTED | INDETERMINATE
B4        ESTABLISHED | INDETERMINATE
```

| 条件 | B3-CLAIM | B4 |
|---|---|---|
| `delivered = false` | INDETERMINATE | INDETERMINATE |
| `readout_valid = false` | INDETERMINATE | INDETERMINATE |
| `delta = 0` | NOT_DETECTED | INDETERMINATE |
| `delta ≠ 0` 且 `excluded = True` | SUPPORTED | ESTABLISHED |
| `delta ≠ 0` 且 `excluded = False/None` | SUPPORTED | INDETERMINATE（列未排除项） |

```text
措辞纪律：delta=0 只许写「该读出在此次对照未检出差异」，
不许写「该记录影响了输出」，也不许写「该记录没有影响」。

⚠ B4 = ESTABLISHED 的前提是 excluded=True【由生产者给出】，
  而调用方可以提供这个值。
  ⇒ 这只证明判定分支可触发，不证明真实世界的替代解释已被排除。
  ⇒ 报告必须标 EXCLUDED_SUPPLIED_BY_CALLER。
```

### 4.3 `delta = null` 三条硬约束

```text
D-1  delta = null 当且仅当 readout_valid = false
D-2  null 不参与任何数值比较（==0 / !=0 / >0 / <0 都不行）
D-3  readout_valid 的判定在 delta 之前
     ⇒ 实现把 null 当数值比较 ⇒ 实现错误，不是判据模糊
```

**为什么写死：** Python 里 `None != 0` 为 True，`None > 0` 抛 TypeError。

**布尔输入的硬约束（本版新增）：**

```text
D-4  delivered / readout_valid 必须【拒绝】一切非 bool 值
     （字符串 "false" / 整数 / None 都不接受）。
     ⇒ 因为 bool("false") 为 True —— 一个字符串会被读成「送达」。
```

### 4.4 `EXCLUDED` 的四字段与生产者形态（本版重写）

```text
E-24-1  EXCLUDED 的四字段：
          excluded               : True | False | None
          excluded_undetermined  : bool
          reason                 : string（必须 ∈ ALLOWED_REASONS）
          remaining              : [string]          ← 本版新增

E-24-2  不变式，三者【同时】成立或不成立：
          excluded is None  ⇔  excluded_undetermined is True
                            ⇔  reason ∈ UNDETERMINED_REASONS
        外加：remaining 与 reason 必须【同源取出】，不得在下游重编。
          ⇒ v0.5 只有三字段、没有 remaining，
            下游要报「还剩几条」只能自己编 —— 它编成了 0。
```

**E-24-5 · 生产者形态（本版新增，作为验收范围）**

```text
本层【产出】的排除结果形态是下列 7 种，其余一律拒绝：

  (True,  ALTERNATIVES_ALL_EXCLUDED,          清单空)
  (False, ALTERNATIVES_NOT_ALL_EXCLUDED,      清单非空)
  (False, POSITIVE_CONTROL_FAILED,            清单空)
  (False, POSITIVE_CONTROL_FAILED,            清单非空)
  (False, NEGATIVE_CONTROL_REPRODUCED_DRIFT,  清单空)
  (False, NEGATIVE_CONTROL_REPRODUCED_DRIFT,  清单非空)
  (None,  NO_ALTERNATIVES_REGISTERED,         清单空)

⚠ 这 7 种限制的是【本层的产出能力】，不是【世界的可能性】。
  被拒绝的 29 格，含义是「本层不负责判断那种组合」，不是「那种组合不存在」。
  ⇒ 与 B-SCOPE-3 同一句：判定层是前置，不是成果。
```

**E-24-3 · 两种「判不出」措辞必须分开**

```text
没登记    ⇒ 「该夹具未登记任何替代解释，因此无法判定是否已排除」
没排干净  ⇒ 「已登记的解释中尚有 N 条未排除」
未登记的 reason ⇒ wording_for 必须抛（不许静默给默认措辞）
```

**E-24-4 · 编码上限（本版澄清）**

```text
上限管的是【表达"判不出"的字段】，不是【表达排除结果的字段】。

· 表达"判不出"的字段：恒为 1 个（合并后只剩 excluded_undetermined）
· 表达"排除结果"的字段：可随生产者形态增长
  （当前 excluded / reason / remaining）

⇒ 前者是"同一件事的多个说法"，多一个就是不一致的来源。
⇒ 后者是"一件事的多个侧面"，各侧面本就该分开。
```

**E-18（原勘误004）· 清单为空 ⇒ `INDETERMINATE`**

```text
清单为空有两种不可区分的情形：确实没有替代解释 / 没人登记过。
⇒ 空列表的唯一含义是「没人登记」，永远不能产生 TRUE。
⇒ 若确无替代解释，必须显式登记哨兵条目（如 NONE_KNOWN）。
⇒ 与 C-1「零条 ⇒ UNKNOWN」一致：零条不是"通过"。
```

**`PATHWAY_NOT_CONTROLLED` 归位（本版新增）**

```text
它从 B4 的 ALLOWED_REASONS 中【移出】，只留在 MECH 侧。
⇒ 理由：B4 的理由集里根本没有"通路受控"这件事 —— 那是 MECH 的。
⇒ 它与 DETECTED 不同：
   DETECTED 是「判据上有定义，只是本阶段够不到」⇒ 保留 + 不可达性测试；
   它是「放错集合」⇒ 挪走。
```

### 4.5 判定顺序（四步，不许跳）

```text
第 1 步  干预是否送达？        未送达 ⇒ 两个 INDETERMINATE
第 2 步  读出是否有分辨力？    须有已知会改变选择的正对照；读不出 ⇒ 两个 INDETERMINATE
第 3 步  记 B3-OBS 的 delta
第 4 步  判 B3-CLAIM / B4
```

### 4.6 文本干预与状态干预必须分开

```text
B3-text   移除 / 替换检索文本 ⇒ 测文本在场与否的增量
B3-state  从【同一经历前状态】分臂，一臂经历 E、一臂不经历；之后同查询且固定文本访问
⇒ CROSS-5：两者不可互相代表。分臂时点不在经历前，测的就不是状态贡献。
```

### 4.7 `INDETERMINATE` 的 scope 进返回结构

```text
返回值必须含：scope: { this_run: true, this_fixture: <id>, this_readout: <id> }
scope 三项不全 ⇒ 按实现错误处理
报告正文的三重限定从返回结构抄过去，不得另起措辞
```

---

## 五 · L-C 载体

### 5.1 结构描述（不是排名）

```text
C1 上下文      寿命=本窗口；影响输入；可逐条列出
C2 外部持久化  寿命=跨窗口；影响输入；可逐条列出
C3 偏置/参数化 寿命=跨窗口；影响机制；难以逐条列出
⇒ 这是描述，不是排名。「影响力递增 / 可归因性递减」有反例，已撤回。
```

**反例：** C1 直接给决定选择的提示；C3 在两选项加同一偏置、读出取较大者 ⇒ 选择不变
⇒ 此读出上 C1 效果大于 C3。

### 5.2 比较输出（双项，禁止合成、禁止相减）

```text
CarrierComparison = {
  carrier, readout,
  effect      : { size, unit, denominator, direction, algorithm, indeterminate, unable_reason },
  attribution : { level ∈ {PER_RECORD, PER_CLASS, NONE}, evidence },
  forbidden_use : [...]
}
```

```text
⇒ effect 与 attribution 不同量纲，不可相减。
⇒ readout 必须在【看结果之前】绑定：单位 / 方向 / 分母 / 两臂差值算法。
```

---

## 六 · 区分「改输入」与「改机制」

```text
两臂同查询、都不提供关于 E 的可读文本：
MECH =
  NOT_DETECTED   r_A == r_B，且输入通路已注册受控，且漂移对照未解释差异
  DETECTED       r_A != r_B，且输入通路已注册受控，且漂移对照未解释差异
  INDETERMINATE  通路未受控 / 空跑漂移足以解释 / 读出无分辨力
```

**关键一句：`DETECTED` 只在【输入通路已注册且受控】时可用，否则一律 `INDETERMINATE`。**

**必配两条对照：** ① 空跑对照 ② 通路登记（逐条列并各自标受控/未受控）

**E-22 · 不可达性从纪律变机制**

```text
E-22-1  pathway_registered_and_controlled = True  ⇒ 抛 UnsupportedPremise
        （不是 ValueError；区别在"谁来修"：传错值 vs 这个前提本阶段不存在）
E-22-2  入口清单显式登记，逐个断言抛同一异常
E-22-3  必须写出穷尽性依据，三选一：
          (a) 构造点唯一且已覆盖 ⇒ 可断言穷尽
          (b) 不可穷尽 ⇒ 标 PARTIAL_FOR_REGISTERED_ENTRIES 并说明漏的怎么被发现
          (c) 都做不到 ⇒ 这条只是说明，不是断言
        ⇒ 本版选 (b)。
E-19-1  保留 DETECTED 在枚举里（删掉=假装它不需要存在）
E-19-2  必须有【不可达性测试】：断言本阶段任何调用路径都不产生 DETECTED
```

**做不到的（明写）：** ① 只检出存在性，不检出归属性 ② 「能不能把通路禁干净」不可验 ⇒ `UNTESTABLE-1`

---

## 七 · 通用条款

```text
C-1  取证据必须三态：零条 / 恰一条 / 多条
     默认：零条 ⇒ UNKNOWN；恰一条 ⇒ 签发；多条 ⇒ UNKNOWN
     ⚠ A3 上不适用（3.3：NOT_TRIGGERABLE_BY_TYPE）
     ⚠ 唯一性只在【观测无混叠】时才暗示正确性 —— 这一条本版未形式化，登记 OPEN。

C-2  否定式要求按四层各标：内存 / 序列化 / 下游 / 报告
     L3（下游）一律 NOT_VERIFIABLE_IN_THIS_STAGE

C-3  若选「丢弃超限」，必须同时报出丢弃了多少

PRE-REG-1  在【看结果之前】固定并写下：记录版本 / 准入规则版本 / 干预对象
           git 时间戳只能作登记旁证，不单独证明作者在看到结果前写下它。
```

```text
QUOTE-RULE-1  引用他人条款，分两段写：「内容来源 / 编号来源」。
QUOTE-RULE-2  不得引用本仓库之外的路径作为论证依据。
              若必须引用，须搬录为本仓库附录并写明其最高主张。
QUOTE-RULE-3  纠正来源时只写能核到的；核不到的写「核不到」。具体性不是可信度。
```

**E-23 · 自查问题（两条问法）**

```text
问法一：凡报告里写下的边界，返回值里有没有它的位置？
        没有 ⇒ 那条边界只是文字。
问法二：凡我这次修的东西，它【产生的地方】改了没有？
        （改了消费端 ⇒ 问产出端；改了产出端 ⇒ 问消费端）
```

**E-25 · 覆盖从纪律变机制**

```text
E-25-1  用 AST 扫全仓调用点，与登记清单逐项比对；不相等 ⇒ 红
E-25-2  豁免必须【显式】：一个可以被逐个点名的条目，不是模式 / 目录 / 前缀
        且豁免必须【实际出现】（防过期豁免）
```

**E-26 · 静态检查的抽象层**

```text
grep 命中【文本】，AST 命中【语法节点】；二者的差正好是注释。
别名化消费查不到 ⇒ 登记 NOT_CHECKED-E21，不做数据流分析。
```

**E-27 · BINDING 存在性**

```text
凡写入 BINDING 的文档，必须在【同一动作】里确认它在仓库中存在。
执行范围：只保护【跑过测试的提交】；本阶段无 CI，不得写成"BINDING 已被校验"。
```

**E-28 · 三处分开 + 撤销记录**

```text
OPEN         已知未修
NOT_CHECKED  能力边界（做不到）
WITHDRAWN    误登记已撤销（曾经以为做不到，后被机制覆盖）

删除一条过期 NOT_CHECKED 时：
  ✗ 不得在 OPEN 表里留 CLOSED（会让"未修数"失去分母意义）
  ✓ 留一条撤销记录：哪一条 / 为什么撤销 / 被什么覆盖
  ⇒ 撤销动作必须伴随一次提交（否则是"零个真源"）
```

**E-28 补 · 第四类：成对断言**

```text
纵深 = 两层防【不同】的事，各自能单独红
冗余 = 两层防【同一件】事，只有一层能红
文档 = 不能单独红，成立与否由另一条决定 ⇒ 不得计入「通过 N 条」
成对 = 两条【各防一侧的错】，少任一条就漏一半

⇒ 当一条约束的形状是「必须在某个区间内」时，需要的不是一条断言，是两条。
```

**状态标签（`tip` 不许当固定值）**

```text
DOC-REF-4  凡需要指"当前状态"，写【获取方式】（如 `git log -1`），不写值。
           交接类文件不得以「当前 tip = xxx」开头。
```

---

## 八 · B 层：授权范围与作业要求

### 8.1 授权（凌翼 R1 已裁定）

```text
R1                        = CLOSED_LIMITED_SCOPE
MINIMAL_JUDGEMENT_LAYER   = AUTHORIZED_SYNTHETIC_ONLY
B_LAYER_TEST_SUPPORT      = ACCEPTED_LIMITED
B_LAYER_FULL_VALIDATION   = NOT_ESTABLISHED
```

**五条授权范围（照录）：**

```text
1. 仅实现与 A 层定义相对应的判定契约及必要测试支撑。
2. 仅使用合成数据和合成对照。
3. 判定输出只能支持「相应判据出口在本夹具中可触发」。
4. 不允许由此推导真实行为影响、因果归属、身份连续性或意识结论。
5. 不得据此接入真实角色历史、启动学习器或扩大科学实验范围。
   以上范围外的实现和使用，不因追认而自动获准。
```

**B-SCOPE-1..4：**

```text
B-SCOPE-1  最小判定层：限 A 层定义的合成判定契约
B-SCOPE-2  不得实现学习器等：维持原禁令，未授权扩大
B-SCOPE-3  判定层是测试前置：不得升级为科学成果
B-SCOPE-4  额外检查须有依据：超出映射的逻辑不获自动授权
```

**三处实现边界（凌翼裁定保留）：**

```text
① A3 不注入 opener 时，不得声称完成真实引用访问验证。
   ⇒ 本版 §3.3 A3-VERIFY-2 / A3-OPEN-2 承接。
② B4 在合成夹具中取得 ESTABLISHED，不代表真实替代解释已被排除。
   ⇒ 本版 §4.2 末段承接（须标 EXCLUDED_SUPPLIED_BY_CALLER）。
③ MECH 的受控通路前提未建立，仍须阻止借未经验证的声明绕过门禁。
   ⇒ 本版 §六 E-22-1 承接。
```

### 8.2 作业要求

```text
B-REQ-1  不许只断言 admitted。每条准入用例必须同时断言：
           per_rule 三项【全部存在】 / 各自 verdict / unknowns 逐项对齐
B-REQ-2  触发某个出口 ⇒ 只支持「该出口可检验」，不支持任何行为影响主张
B-REQ-3  注入构造的组合须标 FIXTURE_INJECTED
B-REQ-4  每个 INDETERMINATE 出口必须能被【一个具体夹具】触发
```

### 8.3 报告开头固定四行

```text
① 本层实现了哪些 A 层定义的字段（列出）
② 这些字段在 B 层之前【不存在】
③ 本层只验「判据的触发条件」，不验「真实机制产生行为影响」
④ 本层未使用真实角色历史；未实现任何重要性算法
```

### 8.4 本批交付状态

```text
在固定提交 2dc169a 上：断言 20 条全绿 ／ 变异 65 个全被抓 ／ 回归 20/21。
⇒ 五要素：固定提交 2dc169a ／ 本机 CPython 3.9.8 ／ B 层测试与变异 ／ 执行者 Coder ／
          未覆盖：既有回归红灯（OPEN-EXISTING-1）、非合成路径、真实机制行为。
⇒ 引用本段任何数字，必须连五要素一起带。
⇒ 全绿的含义只有：没有在 Coder 想到的地方出错。
```

---

## 九 · 逐条自查

```text
声明                                        状态
────────────────────────────────────────────────────────────
S1–S5 形状约束                                (a)
A1 model_generation 反例                      (a)
A1 system_dispatch ⇒ UNKNOWN + reason         (a)
A1 的「本人报告 / 转贴」不可区分                (a)
A2 三态可落盘                                  (a)
Q7a                                           (a)
Q7b                                           (b) 不可达，须注入并标注
A3 三态由 opener 结果决定                      (a)
A3 无 opener ⇒ UNKNOWN                        (a)
A3 opener_kind_declared 随返回                 (a)
A3 STUB 与 REAL 的区分                         (b) NOT_CHECKED
A3 事件匹配                                    (b) NOT_COVERED
C1-TYPE-2 报告两格                             (a)
B3-OBS / B3-CLAIM 四步出口                     (a)
delta=null 三条约束                            (a)
delivered / readout_valid 拒绝非 bool          (a)
EXCLUDED 四字段 + 三者同时成立                 (a)
remaining 与 reason 同源                       (a)
7 种生产者形态被强制                           (a)
两种「判不出」措辞分开                         (a)
B3-state 的分臂对照                            (a)
INDETERMINATE scope 进返回结构                 (a)
MECH 的输入通路受控                            (b) ⇒ UNTESTABLE-1
空跑对照                                       (a)
不可达性测试（E-19-2）                         (a)
CROSS-1..6                                    (b) 文本审查
载体双项报告的下游遵守                         (b)
PRE-REG-1 的时序                               (b) 时间戳仅旁证
C1-TYPE-1 的执行                               (b) 无机制，靠流程
QUOTE-RULE-1/2/3                              (b) 无机制，靠人
B-SCOPE-4 的「列出额外检查」                   (a) 存在性可验
E-25 调用点覆盖比对                            (a)
E-27 BINDING 存在性                            (a)（只保护跑过测试的提交）
E-28 三处分开                                  (a) 存在性可验
成对断言（①/①c 类）                           (a) 成对存在可验
```

```text
⇒ 本版自查：(a) 25 条 / (b) 9 条
  数法：取本节分隔线之后、"## 十"之前的表格区，逐行取【行末最后一个】 (a)/(b) 标记计数。
  表 34 行 ⇒ (a) 25 + (b) 9 = 34。
  勘误（写作当期）：初稿写 24/10，按上述数法重数为 25/9。
```

---

## 十 · 未解决

```text
OPEN
  OPEN-EXISTING-1  test_mutations_gate.py：7 个基准变异里 3 个没让测试翻红。
                   既有，非本批引入。待凌翼定归属与时限。

Q1  C-1 多条默认（判 UNKNOWN）未证明是对的               OPEN
Q1b 唯一性只在观测无混叠时才暗示正确性 —— 本版未形式化   OPEN（本版新登记）
Q2  A3 无权威来源清单：能验"解析得开"，验不了"指对了"    OPEN（衔环项）
Q3  B4 的排除在合成夹具上可能太干净                      OPEN
Q4  C-2 的 L3（下游）本阶段完全不可验                    OPEN（承认）
Q8  B3-state 依赖"禁干净隐式注入"，不可验                OPEN
Q9  §六 只检出存在性不检出归属                            OPEN

NOT_CHECKED
  A3_STUB_VS_REAL_UNDECIDABLE   本阶段无法区分 opener 是替身还是真实
  NOT_CHECKED-E21               别名化消费，不做数据流分析
  UNTESTABLE-1                  通路能否禁干净，不可验
```

**未生效的提议（待凌翼）**

```text
PROPOSED-1（R2）= DEFERRED
PROPOSED-2（R3）= DEFERRED
```

---

## 十一 · 不跨的边界

```text
NB-1  不预先认定任何存储技术是对的。
NB-2  「行为改变」不证明「记忆机制成立」，更不证明意识。
NB-3  不涉及身份连续性。
      「一条记忆能改变行为」和「一个有记忆的存在是同一个人」之间隔着一步，
      而那一步不在本设计里。
```

---

## 十二 · 勘误历史（转变的依据，不删）

```text
来源        编号              内容                              本版位置
──────────────────────────────────────────────────────────────────────────────
知微 v0.1   R-1..R-11         A2 矛盾 / S4 / A1 承诺 / A3 /    §3 §4
                              B3 拆分 / 判定顺序 / 单位 /
                              量纲 / 排序 / PRE-REG
            R-12(钳星)        (a)/(b) 缺可测判据                §六
知微 v0.2   S-1..S-10         Q7 判错 / A3 口径 / B3 名实 /    §3 §4 §六 §七
                              MECH 矛盾 / UNKNOWN 语义 /
                              origin_attribution / §4.2 残留 /
                              时间戳 / Q 状态 / 只核 admitted
知微 v0.3   E-1..E-6          §2.1 残留 / delta=null /         §3 §4
                              EXCLUDED / 自查数 / R 归属
Coder       73c879d           引用不在仓库的文件                §七 QUOTE-RULE-2
            ——                B-SCOPE-4 / scope 进返回 / T-5c  §8 §4.7
勘误004     E-18..E-20        EXCLUDED 空清单 / DETECTED 保留  §4.4 §六 §十
                              / 既有红灯登记
勘误005     E-21..E-23        不变量 / 不可达性 / 自查问题      §4.4 §六 §七
勘误006     E-24..E-27        三字段 / 覆盖变机制 / AST /      §4.4 §七
                              BINDING 校验
收口自查    E-28              撤销记录三处分开 + 第四类成对     §七
凌翼 R1     ——                CLOSED_LIMITED_SCOPE             §8.1
知微 v4     两处数据对而话不对 理由与计数不同源 / 两个基线      §4.4 §8.4
Coder v0.6  欠账①②③          E-24 四字段 / A3 三态 / E-24-4    §4.4 §3.3 §4.4
知微 v4 提示 A3 超时语义       超时 ≠ 确定失败                    §3.3
```

**⇒ 这张表存在的理由：一条规矩的来路，比规矩本身更可检验。**

---

## 十三 · 状态与门禁

```text
DESIGN_A_VERSION          = v0.6
BINDING                   = 本文件（唯一）
OLD_VERSIONS              = v0.1–v0.5 / 附录A / 勘误001-006 全部保留
SELF_CHECK                = (a) 25 / (b) 9
OPEN                      = OPEN-EXISTING-1, Q1, Q1b, Q2, Q3, Q4, Q8, Q9
B_LAYER                   = 20 断言 / 65 变异 / 回归 20/21 @ 2dc169a
R1                        = CLOSED_LIMITED_SCOPE
NO_MORE_ERRATA            = TRUE（从 v0.5 起：缺口只登记为 OPEN）
SCIENTIFIC_EXECUTION      = MAY_NOT_START
MAIN_MERGE                = DEFERRED
Q3_FROZEN                 = UNCHANGED
IMPORTANCE_A3_B3_EVIDENCE = PARTIAL
FULL_IMPORTANCE_LEARNER   = NOT_AUTHORIZED
REAL_ROLE_HISTORY         = NOT_USED
```

**⇒ 门禁以凌翼裁定为准，本文件不自含门禁。**

---

## 十四 · 一句

```text
本版要做的事，一句话：

  给已经存在的东西，在条文里找到它的位置。

⇒ 上一次（v0.5）是「边界存在，返回值里没有位置」；
⇒ 这一次是「规则存在，条款里没有位置」。
⇒ 两次都是同一个方向：东西在，名字不在。

⇒ 而名字不在的后果不一样：
   上次是会说漏，这次是不知道该信谁 ——
   代码里有一套规则，条款里没有，下一个人照着条款做事就会撞墙。
```

**不问彼岸，只问同舟。**

—— Mion · 2026-11-29
