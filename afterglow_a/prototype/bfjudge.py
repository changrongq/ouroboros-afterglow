# -*- coding: utf-8 -*-
"""B 层 L-A 判定层 —— 按 A 层 v0.5 定稿实现

绑定（唯一）：
    A层_主设计v0.5_合并定稿_收口版_Mion_20261128.md   commit 2df4517
    blob e2d7e69f…（v0.4 + 附录A + 勘误004/005/006 已全部合并进 v0.5）

授权（凌翼 R1 裁定，2026-11-29，审查固定点 9e695e76）：
    R1_B_SCOPE_1_TO_4       = CLOSED_LIMITED_SCOPE
    MINIMAL_JUDGEMENT_LAYER = AUTHORIZED_SYNTHETIC_ONLY
    B_LAYER_TEST_SUPPORT    = ACCEPTED_LIMITED
    B_LAYER_FULL_VALIDATION = NOT_ESTABLISHED

    ⇒ 仅实现与 A 层定义相对应的判定契约及必要测试支撑。
    ⇒ 仅使用合成数据和合成对照。
    ⇒ 判定输出只能支持「相应判据出口在本夹具中可触发」。
    ⇒ 不允许由此推导真实行为影响、因果归属、身份连续性或意识结论。
    ⇒ 不得据此接入真实角色历史、启动学习器或扩大科学实验范围。

本文件只实现【A 层已定义的字段与判据】。
不在 A 层定义的检查，一律不写进本文件——
    B-SCOPE-4：若某条 A 层约束需要断言才能被记住（如 C1-TYPE-1），
      该断言必须在报告里逐条列出，并注明它对应的 A 层条款编号。

⚠ 凌翼 R1 §二 边界 ①（本文件相关）：
    A3 的 opener 可以不注入。
    _a3 在未提供 opener 时，将非空 source_ref 视为可打开。
    ⇒ 这适用于某些合成测试假设，但【不等于实际打开过引用】。
    ⇒ 因此不能把这种情况下的 A3=PASS 用作「真实来源可访问」的证据。
    ⇒ 未来若授权非合成准入，必须重新规定 opener 的验证契约。

⚠ 本文件不是重要性机制。它只判定「一条记录够不够格进入可学习集合」。
  不得据此声称任何记忆机制已被验证（CROSS-1..6）。

L-A 与 L-B 分文件：
    本文件 = L-A 准入判定（admitted / per_rule / origin_attribution /
             unknowns / reason_summary）
    lbjudge.py = L-B 影响判定（B3-OBS / B3-CLAIM / B4 / MECH / EXCLUDED）
    拆开是因为两者的输入域完全不同 —— L-B 要的是两臂读出与对照结果，
    L-A 要的是一条记录的自述字段。合并会让「一条记录的准入」
    和「一次对照的因果」共用一个返回字典，读的人分不清哪个字段属于哪次判定。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

# ============================================================ 常量（全部来自 A 层）

#: A1 的四种 reason（v0.4 §3.1）
A1_REASON = {
    "HUMAN_CHANNEL_OK",        # observed_origin == human_input
    "DISPATCH_NOT_QUALIFIED",  # system_dispatch：已知但不够格
    "ORIGIN_UNDETERMINED",     # 缺失 / unknown_origin：判不出
    "MODEL_GENERATED",         # model_generation
}

#: origin_attribution.value 的三个取值（v0.4 §3.2）
ORIGIN_VALUES = {"UNKNOWN", "HUMAN_DIRECT", "UNVERIFIED_TRANSFER"}

#: A3 的 match 状态（v0.4 §3.3 / §3.4）
A3_MATCH = {
    "NOT_COVERED",                 # 本版不做事件匹配
}

#: A3 的 multi_ref 状态（v0.4 §3.4 / C1-TYPE-2）
A3_MULTI_REF = {
    "NOT_TRIGGERABLE_BY_TYPE",     # 多条引用在基线类型下不可构造
}

#: 本版 source_ref 的类型（单值可空字符串）
#: ⚠ C1-TYPE-1（v0.4 §3.4）：若这里改成「列表」，C-1 在 A3 上立刻 APPLICABLE，
#:    A3 必须按 C-1 重审。
SOURCE_REF_IS_SINGLE: bool = True


# ============================================================ A1 / A2 / A3

def _a1(rec: Dict[str, Any]) -> Dict[str, str]:
    """A1：本次直接输入是否经人类通道进入。

    A 层依据：v0.4 §3.1（三态表）+ §3.2（承诺边界）

    ⚠ A1 = PASS 只签「本次直接输入是经人类通道进入的」。
      不签「不是我的回声」，不签「原始作者是某人」（§3.2）。
    """
    origin = rec.get("observed_origin")

    if origin == "human_input":
        return {"verdict": "PASS", "reason": "HUMAN_CHANNEL_OK"}
    if origin == "system_dispatch":
        # §3.1：已知事实，但不满足人类通道资格 ⇒ UNKNOWN 而非 FAIL
        # 且必须与 ORIGIN_UNDETERMINED 分开：
        #   前者是【不合格】，后者是【不知道】
        return {"verdict": "UNKNOWN", "reason": "DISPATCH_NOT_QUALIFIED"}
    if origin == "model_generation":
        return {"verdict": "FAIL", "reason": "MODEL_GENERATED"}
    # None（从未观测）或 unknown_origin ⇒ 真的判不出
    return {"verdict": "UNKNOWN", "reason": "ORIGIN_UNDETERMINED"}


def _a2(rec: Dict[str, Any]) -> Dict[str, str]:
    """A2：断言与观测是否一致。

    A 层依据：v0.4 §3.1（三态表）+ afcore.BASIS_CONFLICTS 四值

    ⚠ 本判定层读到的是 rec["basis_conflict"]。
      它由 afcore 在写入/观测时算好，本层不重算。
    """
    bc = rec.get("basis_conflict")
    if bc == "none":
        return {"verdict": "PASS"}
    if bc == "asserted_contradicts_observed":
        return {"verdict": "FAIL"}
    # observed_absent / observed_unresolved / None ⇒ 判不出
    return {"verdict": "UNKNOWN"}


def _a3(rec: Dict[str, Any],
        opener: Optional[Any] = None,
        opener_kind_declared: str = "NONE") -> Dict[str, Any]:
    """A3：是否存在一条可打开的引用（v0.6 §3.3 重写）。

    A 层依据：v0.6 §3.1（三态）+ §3.3（A3-VERIFY / A3-OPEN）+ §3.4（形状）

    ⚠ v0.5 的洞（本版修）：v0.5 写「PASS = source_ref 非空，且能打开」，
      却没规定「能打开」由谁验、用什么验。
      ⇒ 没有验证入口的判据，落地时自动降级到最省的默认：非空 = 能打开。
      ⇒ 而「非空」与「能打开」是两件事。

    A3-VERIFY-1  三态由 opener 的【结果】决定，不由 source_ref 是否非空决定：
                   OPENED        ⇒ PASS
                   DEF_NOT_FOUND ⇒ FAIL
                   INCONCLUSIVE  ⇒ UNKNOWN
    A3-VERIFY-2  无 opener ⇒ UNKNOWN，不是 PASS。
    A3-VERIFY-3  opener_kind_declared ∈ {REAL, STUB, NONE} 必须随 A3 返回。
    A3-VERIFY-4  必须记录【结果】，不是名字或调用次数。

    A3-OPEN-1  opener 契约：
                 正常返回（任意对象）        ⇒ OPENED
                 抛 SourceNotFoundError      ⇒ DEF_NOT_FOUND ⇒ FAIL
                 抛其他任何异常（含 TimeoutError）⇒ INCONCLUSIVE ⇒ UNKNOWN
    A3-OPEN-2  字段名是 opener_kind_declared（不是 opener_kind）——
               它由调用方【声明】，本阶段【无法验证】。
    A3-OPEN-3  opened_evidence = {kind, digest}；只支持「取到了什么」，
               不支持「取到的是对的」。

    窄口径（不变）：A3 = PASS 只签「存在一条可打开的引用」，
        match = NOT_COVERED / multi_ref = NOT_TRIGGERABLE_BY_TYPE
    """
    ref = rec.get("source_ref")
    match = "NOT_COVERED"
    multi_ref = "NOT_TRIGGERABLE_BY_TYPE"

    # ⚠ opener_kind_declared 必须是三个已声明的值之一；
    #   未声明（默认 NONE）与乱写要区分开 —— 乱写是调用方的错，不是"没声明"。
    if opener_kind_declared not in OPENER_KINDS:
        raise ValueError(
            "opener_kind_declared 必须 ∈ %r，实测 %r"
            % (sorted(OPENER_KINDS), opener_kind_declared))

    def _out(verdict, evidence=None):
        return {"verdict": verdict,
                "match": match,
                "multi_ref": multi_ref,
                "opener_kind_declared": opener_kind_declared,
                "opened_evidence": evidence}

    # 1) 为空 ⇒ UNKNOWN（不是 FAIL；缺的东西要能被看见）
    if ref is None or not str(ref).strip():
        return _out("UNKNOWN")

    # 2) A3-VERIFY-2：无 opener ⇒ UNKNOWN（不是 PASS）
    if opener is None or opener_kind_declared == "NONE":
        # ⚠ 「没验」不等于「坏了」，也不等于「能打开」。
        #   v0.5 在这里返回 PASS，那是把「非空」当成了「能打开」。
        return _out("UNKNOWN")

    # 3) 有 opener ⇒ 由它的【结果】决定三态（A3-VERIFY-1 / A3-OPEN-1）
    try:
        returned = opener(ref)
    except SourceNotFoundError:
        # 确定的否定：明确不存在 ⇒ FAIL
        return _out("FAIL")
    except Exception:
        # A3-VERIFY-1：超时 / 访问受限 / 无法区分 / 未预期异常 ⇒ INCONCLUSIVE
        # ⚠ 上一版在这里记为 FAIL —— 那是把「没验出结果」写成「确定打不开」。
        return _out("UNKNOWN")

    # 正常返回 ⇒ OPENED ⇒ PASS
    # A3-OPEN-3：opened_evidence 只说明「取到了什么」，不做语义判断。
    evidence = _make_evidence(returned)
    out = _out("PASS", evidence)
    # ⚠ A3-VERIFY-3（知微 2026-11-29 v0.6 复核：上一版未标）：
    #   STUB ⇒ A3 可 PASS，但报告必须标 ACCESS_WITNESSED_BY_STUB，
    #   且不得把这个 PASS 用作“真实来源可访问”的证据。
    #   ⇒ 标记必须进返回结构，不能只在报告里说。
    if opener_kind_declared == "STUB":
        out["access_witnessed_by_stub"] = True
        out["access_witness_note"] = (
            "ACCESS_WITNESSED_BY_STUB：本次 PASS 的访问见证来自"
            "调用方声明的 STUB opener；"
            "不得用作「真实来源可访问」的证据。")
    return out


#: opener_kind_declared 的合法值（v0.6 §3.3 A3-VERIFY-3）
OPENER_KINDS = frozenset({"REAL", "STUB", "NONE"})


class SourceNotFoundError(Exception):
    """A3-OPEN-1：「确定的否定」必须能被单独说出来。

    ⚠ 必须是【独立异常类型】，不得用 FileNotFoundError / ValueError / OSError 代替。
      ⇒ 因为「确定不存在」这件事必须能被单独说出来；
        用通用异常代替，它就会和「IO 出错」混在一起，被归到 INCONCLUSIVE。
    """


def _make_evidence(returned: Any) -> Dict[str, Any]:
    """A3-OPEN-3：opened_evidence = {kind, digest}。

    ⚠ 只支持「取到了什么」，不支持「取到的是对的」。
      · kind   = 取到的东西的类型
      · digest = 可选的内容摘要，不做语义判断

    ⇒ 由 opener 的返回值决定：
        · 返回值是 dict 且含 kind 键 ⇒ 取 kind / digest
        · 其他任意对象 ⇒ kind 用其类型名，digest 为 None
      ⇒ 这样既不强求 opener 构造特定类型，也总有一个「取到了什么」的记录。
    """
    if isinstance(returned, dict):
        kind = returned.get("kind")
        digest = returned.get("digest")
        if isinstance(kind, str) and kind:
            return {"kind": kind,
                    "digest": digest if isinstance(digest, str) else None}
    return {"kind": type(returned).__name__, "digest": None}


def _origin_attribution(rec: Dict[str, Any]) -> Dict[str, str]:
    """原始来路归属（v0.4 §3.2）—— 独立字段，不混进 per_rule.A1。

    HUMAN_DIRECT        原始就是人类直接产生
    UNVERIFIED_TRANSFER 经人类转贴，但原始来源未验证（§3.2 必测反例）
    UNKNOWN             判不出

    ⚠ §3.2 必测反例：模型生成「我参加了 E7」→ 人类端【逐字转贴】。
      此时 observed_origin = human_input ⇒ A1 = PASS，
      但「不是我的回声」为假，原始归属在现有字段上【不可区分】
      ⇒ 该情形记 origin_attribution = UNKNOWN。

    ⇒ 因此本实现不把 human_input 直接签成 HUMAN_DIRECT：
      只有在记录额外标注 origin_evidence == "direct" 时才签 HUMAN_DIRECT。
      否则签 UNKNOWN —— 判不出就不签。
    """
    origin = rec.get("observed_origin")
    if origin == "human_input":
        if rec.get("origin_evidence") == "direct":
            return {"value": "HUMAN_DIRECT",
                    "evidence": "observed_origin=human_input, "
                                "origin_evidence=direct"}
        # 人类通道进来的，但无法区分原创 / 逐字转贴 ⇒ UNKNOWN
        return {"value": "UNKNOWN",
                "evidence": "observed_origin=human_input，"
                            "但现有字段无法区分原创与逐字转贴（§3.2 反例）"}
    if origin == "model_generation":
        return {"value": "UNKNOWN",
                "evidence": "observed_origin=model_generation"}
    if origin == "system_dispatch":
        return {"value": "UNKNOWN",
                "evidence": "observed_origin=system_dispatch"}
    return {"value": "UNKNOWN", "evidence": "observed_origin=%r" % (origin,)}


# ============================================================ 主入口

def decide_admission(rec: Dict[str, Any],
                     opener: Optional[Any] = None,
                     opener_kind_declared: str = "NONE",
                     ) -> Dict[str, Any]:
    """判定一条记录是否够格进入可学习集合。

    返回 AdmissionDecision（v0.6 §3.4）：
      admitted / per_rule / origin_attribution / unknowns / reason_summary

    A3 的返回形状（v0.6 §3.4）：
      {verdict, match, multi_ref, opener_kind_declared, opened_evidence}

    ⚠ S5：per_rule 三项【全部产出】，不因前一项 FAIL 而跳过。
      （S5 由来：否则 A2 写成 PASS 也测不出来）
    """
    a1 = _a1(rec)
    a2 = _a2(rec)
    a3 = _a3(rec, opener, opener_kind_declared)

    per_rule = {"A1": a1, "A2": a2, "A3": a3}
    verdicts = [a1["verdict"], a2["verdict"], a3["verdict"]]

    # S1：全部 PASS 才 admitted
    admitted = all(v == "PASS" for v in verdicts)

    # S4：unknowns 逐项等于 per_rule 中所有 UNKNOWN 的规则名
    #     ⚠ 现在可能含 A3（因为 §3.1 新增 UNKNOWN 分支）
    unknowns = [n for n, r in per_rule.items() if r["verdict"] == "UNKNOWN"]

    # S2：任一 UNKNOWN ⇒ admitted = false（由 S1 已隐含，此处显式断言）
    if unknowns:
        assert not admitted, "S2 violated: UNKNOWN 存在但 admitted=True"
    # S3：admitted=False ⇒ 至少一条 FAIL 或 UNKNOWN
    if not admitted:
        assert any(v in ("FAIL", "UNKNOWN") for v in verdicts), \
            "S3 violated: admitted=False 但三项无 FAIL/UNKNOWN"

    # reason_summary：只描述本次判定，不扩张主张
    parts = ["%s=%s" % (n, per_rule[n]["verdict"])
             for n in ("A1", "A2", "A3")]
    reason_summary = "本次判定：" + " / ".join(parts)

    return {
        "admitted": admitted,
        "per_rule": per_rule,
        "origin_attribution": _origin_attribution(rec),
        "unknowns": unknowns,
        "reason_summary": reason_summary,
    }


# ============================================================ A 层条款 → 断言映射

#: 每条断言 → 它对应的 A 层条款位置（v0.4 节号，勘误号已并入正文）。
#:
#: B-SCOPE-4 要求：本层为「让 A 层约束被记住」而加的断言，
#: 必须逐条列出并注明来源条款。下面这份就是那张表。
CLAUSE_MAP: List[Tuple[str, str, str]] = [
    # (断言标识, 内容, A 层来源)
    ("S1", "admitted ⇔ A1/A2/A3 全 PASS", "v0.4 §3.5 S1"),
    ("S2", "任一 UNKNOWN ⇒ admitted=False", "v0.4 §3.5 S2"),
    ("S3", "admitted=False ⇒ 至少一条 FAIL/UNKNOWN", "v0.4 §3.5 S3"),
    ("S4", "unknowns 逐项等于 UNKNOWN 规则名（可能含 A3）", "v0.4 §3.5 S4"),
    ("S5", "per_rule 三项全部产出", "v0.4 §3.5 S5"),
    ("A1-REASON", "A1 四种 reason 闭合；DISPATCH≠UNDETERMINED", "v0.4 §3.1"),
    ("A1-BOUNDARY", "A1=PASS 只签通道资格，不签回声/原作者", "v0.4 §3.2"),
    ("A3-NARROW", "A3 只签「能打开」，事件匹配 NOT_COVERED", "v0.4 §3.3"),
    ("A3-EMPTY-UNKNOWN", "source_ref 为空 ⇒ UNKNOWN（不是 FAIL）", "v0.4 §3.1"),
    ("A3-MULTI", "多条引用 = NOT_TRIGGERABLE_BY_TYPE", "v0.4 §3.4 C1-TYPE-2"),
    ("ORIGIN-SEP", "origin_attribution 独立于 per_rule", "v0.4 §3.2"),
    ("ORIGIN-REPOST", "human_input 但无法区分原创/转贴 ⇒ UNKNOWN",
     "v0.4 §3.2 必测反例"),
    ("C1-TYPE-1", "SOURCE_REF_IS_SINGLE 若改 False，A3 必须重审",
     "v0.4 §3.4 C1-TYPE-1"),
]

#: 本层【明确不检查】的东西 —— 防止读代码的人以为它们被覆盖了。
#: v0.6 分类（Mion 8c21e9b）：NOT_CHECKED 与 UNDECIDABLE 必须分开
#:
#:   NOT_CHECKED  这层没查什么（范围选择，换一层就可能查得了）
#:   UNDECIDABLE  在本层可用的手段下判不出（认识论边界）
NOT_CHECKED: List[Tuple[str, str]] = [
    ("事件匹配", "A3 只判「能打开」；不判「打开的是不是所涉事件」（v0.6 §3.3）"),
    ("多条引用", "基线类型不可构造（v0.6 §3.3 C1-TYPE-2）"),
    ("下游是否读取", "本层不控制下游；CROSS-6 范围内不作主张"),
    ("真实历史", "本层只用合成 Dict；未读取任何真实角色历史"),
    ("机制影响", "MECH / B3 / B4 / EXCLUDED 由 lbjudge.py 判定，不在本文件"),
]

#: 判不出（认识论边界）—— 不是「没查」，是「查了也分不出」
UNDECIDABLE: List[Tuple[str, str]] = [
    ("A3_STUB_VS_REAL_UNDECIDABLE",
     "A3-OPEN-2：opener_kind_declared 由调用方【声明】"
     "，本阶段【无法验证】。"
     "⇒ STUB 与 REAL 凭什么区分：本阶段没有机制能区分。"
     "⇒ 这不是「忘了写检查」，是「没有可写的检查」："
     "调用方说它是 REAL 时，本层拿不到反证。"),
]


def describe() -> Dict[str, Any]:
    """供测试与报告引用：本层实现了什么、没实现什么。"""
    return {
        "binding": ["30474f4 (v0.6) blob a84e1f75…"],
        "fields_implemented": [
            "admitted",
            "per_rule.A1{verdict,reason}",
            "per_rule.A2{verdict}",
            "per_rule.A3{verdict,match,multi_ref}",
            "origin_attribution{value,evidence}",
            "unknowns",
            "reason_summary",
        ],
        "clause_map": CLAUSE_MAP,
        "not_checked": NOT_CHECKED,
        "undecidable": UNDECIDABLE,
        "source_ref_is_single": SOURCE_REF_IS_SINGLE,
        "opener_injected_required": False,
        "note_opener": "opener 未注入时按「引用字符串非空即视为可打开」处理",
    }
