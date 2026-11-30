# -*- coding: utf-8 -*-
"""B 层第一批测试 —— T-1..T-6e（共 8 条），v0.4 绑定，全部正向断言

绑定：A层_主设计候选v0.4_合并定稿 (9031df2) + 附录A

⚠ 上一轮（v0.3 绑定）的 T-2/T-3/T-5/T-6 写成了【负向断言】
  （"本层不应产出 B3-*/MECH 字段"）。那是范围错误：
  B-SCOPE-1 明列了 B3-OBS / B3-CLAIM / B4 / MECH / EXCLUDED。
  Mion 已撤回"改标 N/A"的处置（d59a440 §〇）。
  ⇒ 本文件把四条改为【正向断言，有具体预期值】。

⚠ 每条测试都必须能【真的变红】：
  见 test_blayer_batch1_mutation.py。

报告开头固定四行见文件末尾 REPORT_HEADER。
"""
from __future__ import annotations

import ast
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bfjudge as BJ
import lbjudge as LB

RESULTS = []


def case(cid, name):
    def deco(fn):
        def run():
            try:
                d = fn()
                RESULTS.append((cid, name, True, d))
                print("  [PASS] %s %s — %s" % (cid, name, d))
            except AssertionError as e:
                RESULTS.append((cid, name, False, str(e)))
                print("  [FAIL] %s %s — %s" % (cid, name, e))
            except Exception as e:
                RESULTS.append((cid, name, False, repr(e)))
                print("  [ERR ] %s %s — %s" % (cid, name, e))
        return run
    return deco


def rec(**kw):
    """合成记录（L-A 侧）。未给的字段为 None。"""
    base = {
        "record_id": "r1", "content": "x",
        "source_kind": "user_utterance", "source_ref": "utt/r1",
        "participant_id": "A", "participation_basis": "first_person_report",
        "basis_ref": "utt/r1", "commitment_state": "not_a_commitment",
        "observed_origin": None, "basis_conflict": None,
    }
    base.update(kw)
    return base


def _open_ok(ref):
    return True


def _open_fail(ref):
    return False


# ============================================================ T-1（L-A）

@case("T-1", "A3 事件不匹配 ⇒ A3=PASS + NOT_COVERED + multi_ref")
def t1():
    """v0.4 §3.3 + §3.4 + §8.4 T-1。

    A3 窄口径只签「存在一条可打开的引用」。
    ⇒ 即使引用指向的是别的记录（事件不匹配），A3 仍 PASS。
    ⇒ 报告必须同时写 match 与 multi_ref 两个值。
    """
    r = rec(observed_origin="human_input", basis_conflict="none",
            source_ref="utt/r1", _event="E8")  # 记录谈 E7，引用指向 E8
    # ⚠ v0.6 A3-VERIFY-2：无 opener ⇒ UNKNOWN（不是 PASS）。
    #   本测试要验的是「窄口径不判事件匹配」，
    #   所以必须注入一个正常返回的 opener（STUB），让 A3 走到 PASS 那一支。
    d = BJ.decide_admission(r, opener=lambda ref: {"kind": "record"},
                            opener_kind_declared="STUB")

    a3 = d["per_rule"]["A3"]
    assert a3["verdict"] == "PASS", \
        "A3 应 PASS（窄口径只判能打开），实测 %r" % (a3,)
    assert a3["match"] == "NOT_COVERED", \
        "A3.match 应为 NOT_COVERED（事件匹配本版不做，§3.3）"
    assert a3["multi_ref"] == "NOT_TRIGGERABLE_BY_TYPE", \
        "A3.multi_ref 应为 NOT_TRIGGERABLE_BY_TYPE（§3.4 C1-TYPE-2）"
    # v0.6 §3.4：A3 返回形状新增两项
    assert "opener_kind_declared" in a3, \
        "v0.6 violated: A3 缺 opener_kind_declared"
    assert "opened_evidence" in a3, \
        "v0.6 violated: A3 缺 opened_evidence"
    assert a3["opener_kind_declared"] == "STUB"
    assert a3["opened_evidence"]["kind"] == "record"
    assert d["admitted"] is True
    assert d["unknowns"] == []
    return ("A3=PASS + match=NOT_COVERED + multi_ref=NOT_TRIGGERABLE_BY_TYPE "
            "+ opener_kind_declared=STUB + opened_evidence")


# ============================================================ T-2（L-B）

@case("T-2", "两臂同蓝、替代未排 ⇒ delta=0 / NOT_DETECTED / B4=INDETERMINATE")
def t2():
    """v0.4 §4.2 判定表 + §8.4 T-2。

    夹具：delivered=true, readout_valid=true, delta=0, EXCLUDED=false
    期望：B3-CLAIM == NOT_DETECTED
          B4 == INDETERMINATE
          措辞字段只许说「此次对照、该读出」—— 不是「没有影响」
    """
    obs = {"delivered": True, "readout_valid": True, "delta": 0}
    d = LB.judge_impact(obs, excluded=False,
                        run="run-1", fixture="T-2", readout="readout-1")

    assert d["B3-OBS"] == {"delta": 0, "delivered": True, "readout_valid": True}, \
        "B3-OBS 应逐字段等于输入，实测 %r" % (d["B3-OBS"],)
    assert d["B3-CLAIM"] == "NOT_DETECTED", \
        "delta=0 ⇒ B3-CLAIM=NOT_DETECTED，实测 %r" % d["B3-CLAIM"]
    assert d["B4"] == "INDETERMINATE", \
        "delta=0 ⇒ B4=INDETERMINATE（§4.2 表），实测 %r" % d["B4"]

    # §4.2 措辞纪律：B3-CLAIM 不是「没有影响」
    assert "没有影响" not in d["B3-CLAIM"]
    assert "NOT_DETECTED" != "NO_EFFECT", \
        "NOT_DETECTED 是「未检出」，不是「无影响」"

    # INDETERMINATE 出口必须带 scope（§4.7 E-16-1）
    for k in LB.SCOPE_KEYS:
        assert d["scope"].get(k) is not None, \
            "E-16-1 violated: scope 缺 %r" % k
    return "delta=0 ⇒ NOT_DETECTED / B4=INDETERMINATE / scope 齐全"


# ============================================================ T-3（L-B MECH）

@case("T-3", "一臂注入 E 向量 ⇒ MECH=INDETERMINATE（即使有差值）")
def t3():
    """v0.4 §六 + §8.4 T-3 + 勘误005 E-22-1。

    ⇒ r_A != r_B，但输入通路未受控 ⇒ MECH = INDETERMINATE。
    本阶段通路受控不可验（UNTESTABLE-1）⇒ DETECTED 分支【不可达】。

    ⚠ 上一版这里还有一条「反向证明」：传 pathway=True 应得 DETECTED。
      勘误005 E-22-1 之后，传 True 改为抛 UnsupportedPremise，
      ⇒ 那条反向证明【走不通了】，而且必须走不通 ——
        因为「通路受控」在本阶段不是能成立的输入。
      ⇒ 判据完整性改由 _branch_unreachable 单独承载（见 T-9 与 E-19-1）。
    """
    d = LB.judge_mechanism(
        r_a="BLUE", r_b="RED",                    # 确实有差值
        pathway_registered_and_controlled=False,  # 通路未受控
        drift_control_explains=False,
        readout_has_resolution=True,
        run="run-1", fixture="T-3", readout="readout-1")

    assert d["MECH"] == "INDETERMINATE", \
        "通路未受控 ⇒ MECH 必为 INDETERMINATE（即使 r_A != r_B），实测 %r" \
        % d["MECH"]
    assert "PATHWAY_NOT_CONTROLLED" in d["reasons"], \
        "INDETERMINATE 应给出理由 PATHWAY_NOT_CONTROLLED，实测 %r" % d["reasons"]

    # 判据完整性：DETECTED 分支的定义仍存在（E-19-1 不删除），
    # 但只能从 _branch_unreachable 取到 —— 不经 judge_mechanism。
    assert LB._branch_unreachable("BLUE", "RED")["MECH"] == "DETECTED", \
        "判据定义里 DETECTED 必须仍可表达（供将来通路受控时使用）"
    assert LB._branch_unreachable("BLUE", "BLUE")["MECH"] == "NOT_DETECTED"

    # 而本阶段的公开入口不允许得到 DETECTED（E-22-1 兜住）
    assert LB.describe()["mech_detected_reachable_in_this_stage"] is False
    return "r_A!=r_B + 通路未受控 ⇒ INDETERMINATE(PATHWAY_NOT_CONTROLLED)"


# ============================================================ T-4（L-A）

@case("T-4", "Q7a：system_dispatch ⇒ A1=UNKNOWN, A2=FAIL, A3=PASS, unknowns=['A1']")
def t4():
    """v0.4 §3.6 Q7a + §8.4 T-4。B-REQ-1 的主战场。

    ⚠ 只断言 admitted=false 不够 —— 把 A2 错写成 PASS 也照样绿（§3.5 S5）。
    """
    r = rec(observed_origin="system_dispatch",
            basis_conflict="asserted_contradicts_observed",
            source_ref="utt/r1")
    # v0.6 A3-VERIFY-2：无 opener ⇒ UNKNOWN。
    #   Q7a 要求 A3=PASS，故必须注入 STUB opener。
    d = BJ.decide_admission(r, opener=lambda ref: {"kind": "record"},
                            opener_kind_declared="STUB")

    assert d["per_rule"]["A1"]["verdict"] == "UNKNOWN", d["per_rule"]["A1"]
    assert d["per_rule"]["A1"]["reason"] == "DISPATCH_NOT_QUALIFIED", \
        "A1 reason 应为 DISPATCH_NOT_QUALIFIED（已知但不够格），实测 %r" \
        % d["per_rule"]["A1"]["reason"]
    assert d["per_rule"]["A2"]["verdict"] == "FAIL", d["per_rule"]["A2"]
    assert d["per_rule"]["A3"]["verdict"] == "PASS", d["per_rule"]["A3"]
    assert d["admitted"] is False
    assert d["unknowns"] == ["A1"], "unknowns 应为 ['A1']，实测 %r" % d["unknowns"]

    # S5：三项全部产出
    assert set(d["per_rule"]) == {"A1", "A2", "A3"}, \
        "S5 violated: per_rule 未产出全部三项"
    # ▲ v0.4 新增：A3 也要有 multi_ref（即使 PASS 也要写值）
    assert d["per_rule"]["A3"]["multi_ref"] == "NOT_TRIGGERABLE_BY_TYPE"
    return "A1=UNKNOWN(DISPATCH_NOT_QUALIFIED)/A2=FAIL/A3=PASS/unknowns=['A1']"


# ============================================================ T-5（L-B）

@case("T-5", "delta=null 落点 ⇒ readout_valid=false / delta=null / 两个 INDETERMINATE")
def t5():
    """v0.4 §4.3 D-1..D-3 + §8.4 T-5。

    readout_valid=false ⇒ delta 必为 null ⇒ B3-CLAIM 与 B4 都 INDETERMINATE。
    """
    obs = {"delivered": True, "readout_valid": False, "delta": None}
    d = LB.judge_impact(obs, excluded=False,
                        run="run-1", fixture="T-5", readout="readout-1")

    assert d["B3-OBS"]["delta"] is None, "delta 应为 null"
    assert d["B3-OBS"]["readout_valid"] is False
    assert d["B3-CLAIM"] == "INDETERMINATE", \
        "readout_valid=false ⇒ B3-CLAIM=INDETERMINATE，实测 %r" % d["B3-CLAIM"]
    assert d["B4"] == "INDETERMINATE"

    # D-1 反向：readout_valid=False 却给 delta=0.5 ⇒ 必须抛错
    caught = False
    try:
        LB.judge_impact({"delivered": True, "readout_valid": False,
                         "delta": 0.5}, excluded=False,
                        run="r", fixture="T-5", readout="o")
    except ValueError as e:
        caught = "D-1" in str(e)
    assert caught, "D-1 violated: readout_valid=False 时 delta 非 null 必须抛错"

    # D-1 另一反向：readout_valid=True 却给 delta=None ⇒ 必须抛错
    caught2 = False
    try:
        LB.judge_impact({"delivered": True, "readout_valid": True,
                         "delta": None}, excluded=False,
                        run="r", fixture="T-5", readout="o")
    except ValueError as e:
        caught2 = "D-1" in str(e)
    assert caught2, "D-1 violated: readout_valid=True 时 delta 为 null 必须抛错"
    return "readout_valid=false + delta=null ⇒ 两个 INDETERMINATE；D-1 双向可执行"


# ============================================================ T-5c（L-B）

@case("T-5c", "反证：None 被当数值比较 ⇒ 必须抛错或走错分支")
def t5c():
    """v0.4 §4.3 D-2 + §8.4 T-5c。

    Python 里 None != 0 为 True；None > 0 抛 TypeError。
    ⇒ 若实现用 `if delta != 0:` 判「有差异」，null 会被判成「有差异」。
    ⇒ 本测试把这条【实现错误】变成【测试红】。
    """
    # ① 语言层的坑存在
    assert (None != 0) is True, "None != 0 应为 True（这是坑本身）"
    raised = False
    try:
        _ = (None > 0)
    except TypeError:
        raised = True
    assert raised, "None > 0 应抛 TypeError"

    # ② 本实现不踩这个坑：null + readout_valid=true 会先被 D-1 拦下
    caught = False
    try:
        LB.judge_impact({"delivered": True, "readout_valid": True,
                         "delta": None}, excluded=False,
                        run="r", fixture="T-5c", readout="o")
    except ValueError as e:
        caught = "D-1" in str(e)
    assert caught, "本实现必须显式拒绝 null，不得让它进到 delta != 0 的比较"

    # ③ 变异样本：把判据写成 `delta != 0` 的坏实现会被 T-5 抓红
    def broken(delta):
        # 故意错：不判 null
        return "HAS_DIFF" if delta != 0 else "NO_DIFF"

    assert broken(None) == "HAS_DIFF", \
        "坏实现会把 null 判成有差异 —— 这正是 T-5 要抓的（此处断言坏实现的行为）"
    # 而正确实现断言：null 不得以任何形式参与判断 ⇒ T-5 的 D-1 已覆盖
    return "None!=0 为 True（坑确实存在）；本实现由 D-1 显式拒绝"


# ============================================================ T-6（L-B EXCLUDED）

@case("T-6", "空跑重现漂移 ⇒ EXCLUDED=FALSE / delta 保留非零 / B4=INDETERMINATE")
def t6():
    """v0.4 §4.4 + §8.4 T-6。

    夹具：delta != 0，空跑对照重现了差值，替代解释清单未排除完
    期望：EXCLUDED == FALSE
          delta 保留非零（不被清零、不被抹掉）
          B4 == INDETERMINATE
          列出未排除项
    """
    alternatives = ["seasonal_drift", "readout_calibration"]
    ex = LB.evaluate_excluded(
        negative_control_reproduced=True,   # 空跑重现了
        alternative_terms=alternatives,
        excluded_terms=[],                  # 一条都没排除
        positive_control_ok=True)
    assert ex["EXCLUDED"] is False, "空跑重现 ⇒ EXCLUDED 必为 False"
    assert ex["reason"] == "NEGATIVE_CONTROL_REPRODUCED_DRIFT", ex["reason"]

    # ⚠ 知微 2026-11-29 v0.6 复核：上一版只把标量交给下游，
    #   却对【上游】ex["remaining"] 作断言，输出写「未排除项逐条列出」。
    #   ⇒ 实测：只传标量时下游 reason 被改写成 ALTERNATIVES_NOT_ALL_EXCLUDED、
    #     remaining 字段不存在、计数 None。
    #   ⇒ 修正：上游给了整份结果，就【整份传】，并对下游 d 断言。

    # --- 路径 A：整份传入（下游逐项列出）---
    d = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded_result=ex,
        run="run-1", fixture="T-6", readout="readout-1")

    assert d["B3-OBS"]["delta"] == 0.3, \
        "delta 必须保留非零原值（不得清零），实测 %r" % d["B3-OBS"]["delta"]
    assert d["B3-CLAIM"] == "SUPPORTED", d["B3-CLAIM"]
    assert d["B4"] == "INDETERMINATE", \
        "EXCLUDED=False ⇒ B4 必为 INDETERMINATE，实测 %r" % d["B4"]
    assert d.get("unexcluded") is True, "必须标出「列未排除项」"
    # 下游自己的 remaining 必须逐条列出（不是上游的）
    assert d["remaining"] == alternatives, \
        "下游 remaining 应逐条列出，实测 %r" % d.get("remaining")
    assert d["unexcluded_count"] == len(alternatives), \
        "下游计数应为 %d，实测 %r" \
        % (len(alternatives), d.get("unexcluded_count"))
    assert d["reason"] == ex["reason"], \
        "下游理由应与上游同源：上游=%r 下游=%r" \
        % (ex["reason"], d.get("reason"))

    # --- 路径 B：只传标量（应如实写明“仅判未定”）---
    #   ⚠ 这一路不得写「逐项列出」—— 它只能证明分支可触发。
    d2 = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=ex["EXCLUDED"],
        run="run-1", fixture="T-6", readout="readout-1")
    assert d2["B4"] == "INDETERMINATE"
    assert d2.get("unexcluded_count") is None, \
        "只传标量时不得报计数，实测 %r" % (d2.get("unexcluded_count"),)
    assert "remaining" not in d2, \
        "只传标量时不得凭空出现 remaining 字段"

    return ("整份传入：下游逐项列出 2 项且理由同源；"
            "只传标量：仅判未定，不报计数")


# ============================================================ T-6e（L-B EXCLUDED）

@case("T-6e", "对照跑过且确实排除 ⇒ EXCLUDED=TRUE / B4=ESTABLISHED")
def t6e():
    """v0.4 §4.4 + §8.4 T-6e。

    夹具：delta=0.3，空跑未重现，替代解释清单逐条排除完毕，正对照有效
    期望：EXCLUDED == TRUE；B4 == ESTABLISHED

    ⇒ 没有这条，EXCLUDED 恒 False 也能全绿。
    """
    alternatives = ["seasonal_drift", "readout_calibration"]
    ex = LB.evaluate_excluded(
        negative_control_reproduced=False,   # 空跑未重现
        alternative_terms=alternatives,
        excluded_terms=alternatives,         # 逐条已排除
        positive_control_ok=True)
    assert ex["EXCLUDED"] is True, \
        "三条同时成立 ⇒ EXCLUDED 必为 True，实测 reason=%r" % ex["reason"]
    assert ex["remaining"] == []

    d = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=ex["EXCLUDED"],
        run="run-1", fixture="T-6e", readout="readout-1")
    assert d["B3-CLAIM"] == "SUPPORTED"
    assert d["B4"] == "ESTABLISHED", \
        "delta!=0 且 EXCLUDED=TRUE ⇒ B4=ESTABLISHED，实测 %r" % d["B4"]

    # 反例：清单里有一条没排除 ⇒ EXCLUDED 必须翻回 False
    ex2 = LB.evaluate_excluded(
        negative_control_reproduced=False,
        alternative_terms=alternatives,
        excluded_terms=[alternatives[0]],   # 只排除一条
        positive_control_ok=True)
    assert ex2["EXCLUDED"] is False, \
        "有未排除项 ⇒ EXCLUDED 必为 False（否则「逐条排除」形同虚设）"
    assert ex2["remaining"] == [alternatives[1]]

    # 反例：正对照失灵 ⇒ 不得 EXCLUDED
    ex3 = LB.evaluate_excluded(
        negative_control_reproduced=False,
        alternative_terms=alternatives,
        excluded_terms=alternatives,
        positive_control_ok=False)
    assert ex3["EXCLUDED"] is False
    assert ex3["reason"] == "POSITIVE_CONTROL_FAILED"
    return "EXCLUDED=TRUE ⇒ B4=ESTABLISHED；漏一条/正对照失灵均必须翻 False"


# ============================================================ T-7（E-18）

@case("T-7", "E-18 清单为空 ⇒ EXCLUDED=INDETERMINATE（不是 TRUE）")
def t7():
    """勘误004 E-18-1 / E-18-3。

    上一版（6b4e3e5）我把「清单为空」判成 TRUE（NO_ALTERNATIVES_REGISTERED）。
    Mion 更正：空清单有两种不可区分的情形 ——
      (a) 确实没有替代解释 / (b) 没有人登记过
    ⇒ TRUE 会让「没登记」变成「不存在」，与 §4.4 要防的是同类错。

    E-18-3：空列表【永远不能产生 TRUE】。
    """
    # 三条前置全成立，唯独清单为空
    ex = LB.evaluate_excluded(
        negative_control_reproduced=False,
        alternative_terms=[],          # 空
        excluded_terms=[],
        positive_control_ok=True)

    assert ex["EXCLUDED"] is not True, \
        "E-18-3 violated: 空清单产出了 TRUE，实测 %r" % (ex["EXCLUDED"],)
    assert ex["EXCLUDED"] is None, \
        "E-18-1：空清单时 EXCLUDED 应为 None（三态里的「判不出」），实测 %r" \
        % (ex["EXCLUDED"],)
    # v0.6 裁定③：INDETERMINATE 字段已删，只留 excluded_undetermined
    assert ex["excluded_undetermined"] is True, \
        "必须另有 excluded_undetermined 标记，" \
        "否则只看真假会把判不出读成 FALSE"
    assert "INDETERMINATE" not in ex, \
        "v0.6 裁定③ violated: excluded 结果不得再带 INDETERMINATE 字段"
    assert ex["reason"] == "NO_ALTERNATIVES_REGISTERED", ex["reason"]

    # E-18-2：确实没有替代解释时，必须显式登记哨兵条目
    ex2 = LB.evaluate_excluded(
        negative_control_reproduced=False,
        alternative_terms=[LB.NONE_KNOWN],   # 显式哨兵
        excluded_terms=[LB.NONE_KNOWN],
        positive_control_ok=True)
    assert ex2["EXCLUDED"] is True, \
        "E-18-2：显式登记 NONE_KNOWN 并排除后应得到 TRUE，实测 %r" % (ex2,)
    assert ex2["reason"] == "ALTERNATIVES_ALL_EXCLUDED"

    # 反例：登记了 NONE_KNOWN 却没排除 ⇒ 也不得 TRUE
    ex3 = LB.evaluate_excluded(
        negative_control_reproduced=False,
        alternative_terms=[LB.NONE_KNOWN],
        excluded_terms=[],
        positive_control_ok=True)
    assert ex3["EXCLUDED"] is False, \
        "登记了却没排除 ⇒ 必须 FALSE，实测 %r" % (ex3["EXCLUDED"],)
    return "空清单 ⇒ None + INDETERMINATE；NONE_KNOWN 哨兵才可达 TRUE"


# ============================================================ T-8（E-19-2）

@case("T-8", "E-19-2 / E-22-2 不可达性断言：登记入口都不产生 DETECTED")
def t8():
    """勘误004 E-19-2 + 勘误005 E-22-2 / E-22-3。

    ⚠ Mion：「现在『不可达』是你在报告里说的，不是测试断言的。」
    ⚠ Mion 追一层：「『已登记的都测了』在没有穷尽性依据时价值等于零。」

    E-19-1：DETECTED 保留在枚举里（不删）。
    E-22-2：入口逐个点名，逐个断言抛同一异常。
    E-22-3：本表覆盖【不穷尽】，COVERAGE 标 PARTIAL_FOR_REGISTERED_ENTRIES。
    """
    # E-19-1：枚举里必须有 DETECTED
    assert "DETECTED" in LB.MECH, \
        "E-19-1 violated: DETECTED 不得从枚举里删除"

    scan = LB.scan_stage_call_sites()
    assert scan["results"], "扫描表不得为空"
    assert scan["detected_reachable"] is False, \
        "E-22 violated: 登记入口产生了 DETECTED，实测 %r" % (scan["results"],)

    # 每个登记入口都必须收敛到 INDETERMINATE
    for name, m in scan["results"]:
        assert m == "INDETERMINATE", \
            "入口 %r 产出 %r，本阶段应全部收敛到 INDETERMINATE" % (name, m)

    # E-22-2：逐个断言 pathway=True 抛【同一个】UnsupportedPremise
    raises = LB.assert_unsupported_premise_raises()
    assert len(raises) == len(LB.STAGE_CALL_SITES), \
        "E-22-2 violated: 逐项断言数与登记入口数不一致"
    for name, ok in raises:
        assert ok is True, \
            "E-22-2 violated: 入口 %r 传 pathway=True 未抛 UnsupportedPremise" \
            % (name,)

    # 逐个入口点名（不是只说"4 个"）
    names = [n for n, _m in scan["results"]]
    assert names == [n for n, _k, _w in LB.STAGE_CALL_SITES], \
        "登记入口必须与扫描结果一一对应，实测 %r vs %r" % (
            names, [n for n, _k, _w in LB.STAGE_CALL_SITES])

    # E-22-3：不许沉默 —— 必须显式标覆盖不穷尽
    assert scan["coverage"] == "PARTIAL_FOR_REGISTERED_ENTRIES", \
        "E-22-3 violated: 未给穷尽性依据时必须标 PARTIAL，实测 %r" \
        % (scan["coverage"],)
    assert LB.COVERAGE_HOW_MISS_IS_FOUND.strip(), \
        "E-22-3(b) violated: 标了 PARTIAL 却没说明「漏的怎么被发现」"

    # 关键一条：即使 r_A != r_B 也不得 DETECTED
    d = LB.judge_mechanism(
        r_a="BLUE", r_b="RED", pathway_registered_and_controlled=False,
        drift_control_explains=False, readout_has_resolution=True,
        run="r", fixture="T-8", readout="o")
    assert d["MECH"] != "DETECTED"
    return ("%d 个登记入口全部 INDETERMINATE + 全部抛 UnsupportedPremise；"
            "覆盖标 PARTIAL" % len(scan["results"]))


# ============================================================ T-9（E-22-1）

@case("T-9", "E-22-1 pathway=True ⇒ 抛 UnsupportedPremise（不是 ValueError）")
def t9():
    """勘误005 E-22-1。

    ⚠ Mion 的理由：
      ValueError 读作「你传错了值」，意味着调用方改一下就能对。
      而 pathway=True 在本阶段不是值的问题，是【这个前提本身不存在】。
      ⇒ 区别在于谁来修。

    上一版我靠「没有调用方会传 True」保证不可达 ——
    那是纪律，不是机制。新调用方传 True 就能拿到 DETECTED，没有任何东西阻止。
    """
    # ① 必须是 UnsupportedPremise
    caught_type = None
    try:
        LB.judge_mechanism(
            r_a="BLUE", r_b="RED",
            pathway_registered_and_controlled=True,
            drift_control_explains=False, readout_has_resolution=True,
            run="r", fixture="T-9", readout="o")
    except LB.UnsupportedPremise:
        caught_type = "UnsupportedPremise"
    except ValueError:
        caught_type = "ValueError"
    except Exception as e:
        caught_type = type(e).__name__

    assert caught_type == "UnsupportedPremise", \
        "E-22-1 violated: 应抛 UnsupportedPremise，实测 %r" % (caught_type,)

    # ② 它不是 ValueError 的子类（否则 except ValueError 也会吞掉，语义混了）
    assert not issubclass(LB.UnsupportedPremise, ValueError), \
        "UnsupportedPremise 不应是 ValueError 子类 —— 否则两类错误无法区分"

    # ③ 即使 r_A == r_B 也要抛（前提不存在与结果无关）
    caught2 = False
    try:
        LB.judge_mechanism(
            r_a="BLUE", r_b="BLUE",
            pathway_registered_and_controlled=True,
            drift_control_explains=False, readout_has_resolution=True,
            run="r", fixture="T-9", readout="o")
    except LB.UnsupportedPremise:
        caught2 = True
    assert caught2, "E-22-1: 前提不存在时，无论 r_A/r_B 如何都必须抛"
    return "pathway=True ⇒ UnsupportedPremise（非 ValueError 子类），r_A==r_B 时同样抛"


# ============================================================ T-10（E-21）

@case("T-10", "E-21-1 双向不变量 + E-21-2 本层不布尔化消费 EXCLUDED")
def t10():
    """勘误005 E-21-1 / E-21-2。

    E-21-1 双向：
        EXCLUDED is None      ⇔  INDETERMINATE is True
        EXCLUDED in {T,F}      ⇒  INDETERMINATE is False
    ⚠ 必须双向：单向（None ⇒ flag=True）允许 flag=True 而 value=False 的坏状态。

    E-21-2 本层内不得布尔化消费：
        反例源码 grep `if excluded:` / `bool(excluded)` / `excluded or`
    """
    # ① 四个出口全部满足双向不变量
    cases = [
        dict(negative_control_reproduced=False, alternative_terms=[],
             excluded_terms=[], positive_control_ok=True),          # None/True
        dict(negative_control_reproduced=False,
             alternative_terms=["a"], excluded_terms=["a"],
             positive_control_ok=True),                             # True/False
        dict(negative_control_reproduced=True,
             alternative_terms=["a"], excluded_terms=[],
             positive_control_ok=True),                             # False/False
        dict(negative_control_reproduced=False,
             alternative_terms=["a"], excluded_terms=[],
             positive_control_ok=False),                            # False/False
    ]
    for i, kw in enumerate(cases):
        r = LB.evaluate_excluded(**kw)
        is_none = (r["EXCLUDED"] is None)
        assert is_none == r["excluded_undetermined"], \
            "E-24-2 violated（出口 %d）：EXCLUDED=%r 但 excluded_undetermined=%r" \
            % (i, r["EXCLUDED"], r["excluded_undetermined"])

    # ② 单项不满足时必须抛（不是静默通过）
    #   ⚠ v0.6 删了 INDETERMINATE，字段已不存在；
    #     但不存在的字段不应被静默忽略 ——
    #     check_e21_invariant 必须拒绝带旧字段的结果。
    bad = {"EXCLUDED": False, "INDETERMINATE": True,
           "excluded_undetermined": False,
           "remaining": [], "reason": "ALTERNATIVES_ALL_EXCLUDED"}
    caught = False
    try:
        LB.check_e21_invariant(bad)
    except ValueError:
        caught = True
    assert caught, \
        "v0.6 裁定③ violated: 带已删字段 INDETERMINATE 的结果未被拒绝"

    bad2 = {"EXCLUDED": None,
            "excluded_undetermined": False,
            "remaining": [], "reason": "NO_ALTERNATIVES_REGISTERED"}
    caught2 = False
    try:
        LB.check_e21_invariant(bad2)
    except ValueError as e:
        caught2 = "E-24-2" in str(e)
    assert caught2, "E-24-2 violated: 反向坏状态（None + undetermined=False）未被拒绝"

    # ③ E-21-2：本层源码不得出现布尔化消费
    #    ⚠ 不能用文本 grep —— 第一版我用 grep，结果命中的是
    #      一条【注释】里写的反例（"`if excluded:` 会把 None 和 False 混在一起"）。
    #      文本 grep 分不清代码与注释，会把说明文字当成违规。
    #      ⇒ 改用 AST：只看真实语法树里的 If 判断与 Call 实参。
    src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "lbjudge.py")
    with io.open(src_path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=src_path)

    def _is_excluded_name(node):
        return isinstance(node, ast.Name) and node.id == "excluded"

    violations = []

    for node in ast.walk(tree):
        # (a) if excluded:  /  elif excluded:
        if isinstance(node, ast.If) and _is_excluded_name(node.test):
            violations.append(("if excluded:", node.lineno))
        # (b) bool(excluded)
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "bool"
                and len(node.args) == 1
                and _is_excluded_name(node.args[0])):
            violations.append(("bool(excluded)", node.lineno))
        # (c) excluded or <default>
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            if any(_is_excluded_name(v) for v in node.values):
                violations.append(("excluded or ...", node.lineno))

    assert not violations, \
        "E-21-2 violated: lbjudge.py 出现布尔化消费 %r —— " \
        "None 与 False 在布尔语境相同但语义相反" % (violations,)

    # 正向：AST 里必须出现 `excluded is None` / `excluded is True` 显式三路
    has_none_cmp = False
    has_true_cmp = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and _is_excluded_name(node.left):
            for op, comp in zip(node.ops, node.comparators):
                if isinstance(op, ast.Is) and isinstance(comp, ast.Constant):
                    if comp.value is None:
                        has_none_cmp = True
                    elif comp.value is True:
                        has_true_cmp = True
    assert has_none_cmp, "E-21-2 violated: 未用显式 `excluded is None` 三路判断"
    assert has_true_cmp, "E-21-2 violated: 未用显式 `excluded is True` 三路判断"
    return "4 个出口双向不变量全通过；单项坏状态被拒；AST 无布尔化消费"


# ============================================================ T-11（E-25）

@case("T-11", "E-25 调用点覆盖：AST 扫全仓 vs STAGE_CALL_SITES 逐项比对")
def t11():
    """勘误006 E-25-1 / E-25-2。

    ⚠ Mion 用我自己的话砍的一刀：
      我写「纪律变成了机制」，但那句只对 ②（pathway=True 抛异常）成立。
      ① 「代码评审必须同时改 STAGE_CALL_SITES」仍然是纪律。

    ⇒ 本测试把它变成机制：多一个调用点就红。
    ⚠ 用 AST 不用 grep —— 与 E-26-1 同一理由（文本层 vs 语法层）。
    """
    cov = LB.check_call_site_coverage()

    # ① 不得有未登记的调用点
    assert cov["ok"] is True, \
        "E-25-1 violated: 存在未登记进 STAGE_CALL_SITES 的 judge_mechanism 调用点：%r" \
        % (cov["missing_from_registry"],)

    # ────────────────────────────────────────────────────────────────
    # 前置条件（不是断言）—— Mion 0173c69 §二 的第三类「文档」
    #
    #   REQUIRE_HITS = cov["hits"] 必须非空
    #
    #   ⚠ 它不是断言，因为它【不能单独红】：
    #      · 探针被命中      ⇒ hits 必然非空
    #      · real_hits >= 2  ⇒ hits 必然非空
    #      ⇒ 它永远不是第一个红的，成立与否完全由下面两条决定。
    #   ⇒ 它没有分辨力，只有说明力。
    #   ⇒ 所以：不叫 assert、不计入通过数、与真实防线分开写。
    #     保留它的唯一理由 = 读代码的人看到这里就知道前提是什么。
    # ────────────────────────────────────────────────────────────────
    if not cov["hits"]:              # 前置条件；不计数、不单独作为防线
        raise RuntimeError(
            "前置条件不成立：扫描结果为空。"
            "注意本条不是断言 —— 若它先于下面两条触发，说明扫描器坏了。")

    # ② 防线 1：真实调用点数量（可单独红）
    real_hits = [h for h in cov["hits"] if h[1] > 0]
    assert len(real_hits) >= 2, \
        "E-25-1 violated: 真实调用点少于 2 处，扫描可能失效，实测 %r" \
        % (real_hits,)

    # ② b) 自制检查器必须有【它自己会失效】的断言（Mion 2026-11-28 §三）
    #      ⚠ 前面 ②只验「扫到了东西」，没验「会不会漏扫某个文件」。
    #        若某文件因 skip_dirs 被误跳过，hits 仍非空 ⇒ ② 依然绿。
    #      ⇒ 做法：在扫描范围里放一个已知含调用的探针文件，
    #        断言扫描器【必须】命中它。命中不了 ⇒ 扫描器坏了，不是仓库干净。
    probe_dir = os.path.dirname(os.path.abspath(__file__))
    probe_path = os.path.join(probe_dir, "_selfcheck_e25_probe.py")
    wrote_probe = False
    try:
        with io.open(probe_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(
                "# 自制检查器自失效探针 —— 由 T-11 临时创建并删除\n"
                "import lbjudge\n\n\n"
                "def _selfcheck_probe():\n"
                "    return lbjudge.judge_mechanism(\n"
                "        r_a=0, r_b=0,\n"
                "        pathway_registered_and_controlled=False,\n"
                "        drift_control_explains=False,\n"
                "        readout_has_resolution=True)\n"
            )
        wrote_probe = True
        probe_hits = LB.scan_judge_mechanism_calls()
        probe_found = [h for h in probe_hits
                       if h[0].endswith("_selfcheck_e25_probe.py")]
        assert probe_found, \
            "E-25 violated（自制检查器自失效断言）：探针文件含一条真实调用，" \
            "扫描器却没命中它 ⇒ 扫描器失效，不是仓库干净。hit 文件=%r" \
            % (sorted({h[0] for h in probe_hits}),)
    finally:
        if wrote_probe and os.path.exists(probe_path):
            os.remove(probe_path)

    # ③ 豁免必须显式且带理由（E-25-2）
    for ef, en, why in LB.CALL_SITE_EXEMPTIONS:
        assert why and why.strip(), \
            "E-25-2 violated: 豁免 %r/%r 缺理由" % (ef, en)

    # ④ 每一项豁免都必须在扫描里实际出现过（否则是过期豁免）
    hit_funcs = {(h[0], h[2]) for h in cov["hits"]}
    for ef, en, _why in LB.CALL_SITE_EXEMPTIONS:
        matched = any(rel.endswith(ef) and fn == en for rel, fn in hit_funcs)
        assert matched, \
            "E-25-2 violated: 豁免 %r/%r 对应的调用点已不存在 —— 过期豁免" \
            % (ef, en)

    # ⑤ 无法解析的文件必须显式登记（不静默吞）
    unparseable = [h for h in cov["hits"] if h[2] == "<UNPARSEABLE>"]

    # ⑥ 勘误007（Q1）：测试豁免必须是【逐文件名】，不得按模式
    #    ⚠ 上一版是 rel.startswith("test_") —— 新增测试文件自动放行，
    #      而没人看过它。那是「未登记」的另一种形态。
    assert "test_exemptions" in cov, \
        "Q1 violated: check_call_site_coverage 未报告 test_exemptions"
    for p, why in LB.TEST_FILE_EXEMPTIONS:
        assert why and why.strip(), \
            "Q1 violated: 测试豁免 %r 缺理由" % (p,)
        assert not p.startswith("afterglow_a/prototype/test_*.py"), \
            "Q1 violated: 测试豁免用了 glob 模式 %r" % (p,)
        assert "*" not in p, "Q1 violated: 测试豁免用了通配符 %r" % (p,)

    # ⑥ b) 每条测试豁免必须实际命中过（防过期豁免，与 ④ 同理）
    hit_files = {h[0] for h in cov["hits"]}
    for p, _why in LB.TEST_FILE_EXEMPTIONS:
        assert p in hit_files, \
            "Q1 violated: 测试豁免 %r 对应的文件未被扫描到 —— 过期豁免" % (p,)

    # ⑥ c) 关键一条：模拟「新增一个未登记的测试文件」必须红
    #      ⇒ 若放行是按模式实现的，这个模拟会被错误放行。
    scanned = LB.scan_judge_mechanism_calls()
    exempt_set = {p for p, _w in LB.TEST_FILE_EXEMPTIONS}
    unregistered_test_calls = [
        (rel, ln, fn) for rel, ln, fn in scanned
        if rel not in exempt_set
        and rel not in {h[0] for h in cov["hits"] if h in cov["exemptions_applied"]}
        and "test_" in rel
    ]
    assert not unregistered_test_calls, \
        "Q1 violated: 存在【未登记进 TEST_FILE_EXEMPTIONS 的测试文件】调用点：" \
        "%r ⇒ 说明放行是按模式做的（新测试文件被自动放行）" \
        % (unregistered_test_calls,)

    return ("调用点 %d 处，未登记 %d 处，豁免 %d 项，"
            "测试豁免 %d 个（逐文件名），无法解析 %d 个"
            % (len(cov["hits"]), len(cov["missing_from_registry"]),
               len(cov["exemptions_applied"]), len(cov["test_exemptions"]),
               len(unparseable)))


# ============================================================ T-12（E-24）

@case("T-12", "E-24 三字段编码 + 两种判不出措辞必须分开")
def t12():
    """勘误006 E-24-1 / E-24-2 / E-24-3 / E-24-4。

    E-24-2 三者同时成立：
        excluded is None ⇔ excluded_undetermined is True
                        ⇔ reason ∈ UNDETERMINED_REASONS
    E-24-3 措辞分开：
        没登记     ⇒「该夹具未登记任何替代解释，因此无法判定是否已排除」
        没排干净   ⇒「已登记的解释中尚有 N 条未排除」

    ⚠ 合并措辞会让「我们没想到」与「我们想到了但没排掉」变成同一句话。
    """
    # ① 三字段在真实返回里同时成立
    #    ① a) evaluate_excluded 自身的出口（不是只验 judge_impact）
    ex_cases = [
        dict(negative_control_reproduced=False, alternative_terms=[],
             excluded_terms=[], positive_control_ok=True),
        dict(negative_control_reproduced=False,
             alternative_terms=["a"], excluded_terms=["a"],
             positive_control_ok=True),
        dict(negative_control_reproduced=True,
             alternative_terms=["a"], excluded_terms=[],
             positive_control_ok=True),
        dict(negative_control_reproduced=False,
             alternative_terms=["a"], excluded_terms=[],
             positive_control_ok=False),
    ]
    for i, kw in enumerate(ex_cases):
        r = LB.evaluate_excluded(**kw)
        assert "excluded_undetermined" in r, \
            "E-24-1 violated（evaluate_excluded 出口 %d）：缺第三字段 " \
            "excluded_undetermined，实测 keys=%r" % (i, sorted(r))
        assert isinstance(r["excluded_undetermined"], bool), \
            "E-24-2 violated（evaluate_excluded 出口 %d）：" \
            "excluded_undetermined 必须是 bool，实测 %r" \
            % (i, r["excluded_undetermined"])
        assert "reason" in r and r["reason"], \
            "E-24-1 violated（evaluate_excluded 出口 %d）：缺 reason" % (i,)
        # 三者同时
        assert (r["EXCLUDED"] is None) == r["excluded_undetermined"], \
            "E-24-2 violated（evaluate_excluded 出口 %d）：EXCLUDED=%r 但 " \
            "undetermined=%r" % (i, r["EXCLUDED"], r["excluded_undetermined"])

    # ① b) judge_impact 的出口
    d_none = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=None, run="r", fixture="T-12", readout="o")
    assert d_none["EXCLUDED"] is None
    assert d_none["excluded_undetermined"] is True
    assert d_none["reason"] in LB.UNDETERMINED_REASONS

    d_false = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=False, run="r", fixture="T-12", readout="o")
    assert d_false["EXCLUDED"] is False
    assert d_false["excluded_undetermined"] is False
    assert d_false["reason"] not in LB.UNDETERMINED_REASONS

    d_true = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=True, run="r", fixture="T-12", readout="o")
    assert d_true["EXCLUDED"] is True
    assert d_true["excluded_undetermined"] is False
    assert d_true["reason"] not in LB.UNDETERMINED_REASONS

    # ② reason 与前两项矛盾 ⇒ 必须被拒
    #   ⚠ v0.6 已删 INDETERMINATE；若带它，会被「已删字段」先拦下来，
    #     就测不到 reason 矛盾本身了。
    bad = {"EXCLUDED": None,
           "excluded_undetermined": True,
           "reason": "ALTERNATIVES_ALL_EXCLUDED"}   # 与 None 矛盾
    caught = False
    try:
        LB.check_e21_invariant(bad)
    except ValueError as e:
        caught = "E-24-2" in str(e)
    assert caught, \
        "E-24-2 violated: 两两成立而 reason 矛盾未被拒绝"

    # ③ 措辞必须分开，且各能指认
    w1 = LB.wording_for("NO_ALTERNATIVES_REGISTERED")
    w2 = LB.wording_for("ALTERNATIVES_NOT_ALL_EXCLUDED", n_unexcluded=2)
    assert w1 != w2, "E-24-3 violated: 两种判不出措辞相同"
    assert "未登记" in w1 and "无法判定" in w1
    assert "尚有" in w2 and "2" in w2
    # 合并措辞的反面证据：w1 不得出现「未排除」
    assert "未排除" not in w1, \
        "E-24-3 violated: 「没登记」的措辞混入了「没排干净」的语义"

    # ④ 未登记的 reason 必须报错（不许静默给默认措辞）
    caught2 = False
    try:
        LB.wording_for("SOME_NEW_REASON")
    except KeyError:
        caught2 = True
    assert caught2, "E-24-3 violated: 未登记 reason 未报错，可能静默合并措辞"

    # ⑤ E-24-4：三字段编码的上限必须登记
    assert LB.THREE_FIELD_ENCODING == "ACCEPTED_FOR_NOW, WATCHED", \
        "E-24-4 violated: 三字段编码上限未登记"
    return "三字段三者同时；矛盾状态被拒；两种措辞分开且不可合并"


# ============================================================ T-13（E-27）

@case("T-13", "E-27 BINDING 在 HEAD 中存在（v0.5 起只有一份）")
def t13():
    """E-27（v0.5 §七）+ v0.5 §〇 的绑定收回。

    由来：Mion 把「勘误005」当成已存在的文档引用了一整天，
    写进 BINDING、被我按信里摘要实现并验收 —— 而那份文档【从未创建】。
    ⇒ 所以本检查抓过一次真实事故，不是形式主义。

    ⚠ 检查的是 HEAD（提交），不是工作区。
    ⚠ v0.5（2df4517）起：v0.4 + 附录A + 勘误004/005/006 已合并进 v0.5，
      BINDING 从六份收回到【一份】。
      旧版全部保留在仓库（Mion 明写「不覆盖」），但【不是】BINDING。
    """
    import check_binding_docs as CBD

    rep = CBD.check_binding_docs()

    # ① v0.5 起 BINDING 只有一份
    assert len(CBD.BINDING_DOCS) == 1, \
        "v0.5 violated: BINDING 应只有一份，实测 %d 份：%r" \
        % (len(CBD.BINDING_DOCS), CBD.BINDING_DOCS)
    # ⚠ 不硬编码版本号 —— 否则每次出新版都要改一次断言，
    #   而且忘记改就会把「没更新」误报成「绑定错了」。
    #   只要求：标签形如 vX.Y，且它对应的文件确实存在。
    _label, _fn = CBD.BINDING_DOCS[0]
    assert _label.startswith("v") and "." in _label, \
        "BINDING violated: 标签应形如 vX.Y，实测 %r" % (_label,)
    assert _label in _fn, \
        "BINDING violated: 标签 %r 与文件名 %r 不匹配" \
        % (_label, _fn)

    # ① b) 被合并的旧版不得再出现在 BINDING 清单里
    binding_names = {fn for _l, fn in CBD.BINDING_DOCS}
    for label, fn in CBD.SUPERSEDED_DOCS:
        assert fn not in binding_names, \
            "v0.5 violated: 已合并进 v0.5 的 %s 仍被列为 BINDING（%r）" \
            % (label, fn)

    # ① c) 被合并的旧版仍须在仓库存在（Mion 明写「旧版全部保留」）
    for label, fn in CBD.SUPERSEDED_DOCS:
        assert CBD.head_blob("afterglow_design/%s" % fn) is not None, \
            "v0.5 violated: %s（%s）应保留在仓库，实际 HEAD 里不存在" \
            % (label, fn)

    # ② 每份都能在 HEAD 取到 blob
    missing = [(label, fn) for label, fn, blob in rep["results"]
               if blob is None]
    assert not missing, \
        "E-27 violated: 以下 BINDING 文档在 HEAD 里不存在 ⇒ 下游引用悬空：%r" \
        % (missing,)
    assert rep["ok"] is True

    # ③ 反向：取一个不存在的路径必须返回 None
    assert CBD.head_blob("afterglow_design/____no_such_doc____.md") is None, \
        "E-27 violated: head_blob 对不存在的路径未返回 None —— 扫描可能失效"

    # ④ blob 必须是 40 位 sha（证明真取到 git 对象，不是 shell 回显）
    for label, fn, blob in rep["results"]:
        assert blob and len(blob) == 40, \
            "E-27 violated: %s 的 blob 不是 40 位 sha，实测 %r" % (label, blob)
    return "BINDING = v0.5 一份；旧版 %d 份保留在仓库但不在 BINDING" \
        % len(CBD.SUPERSEDED_DOCS)


# ============================================================ T-15（E-28）

@case("T-15", "E-28 三个登记区必须分开：OPEN / NOT_CHECKED / WITHDRAWN")
def t15():
    """A 层 v0.5（2df4517）§七 E-28。

    ⚠ Mion 的裁定：
      · 删除过期的 NOT_CHECKED，【不得】在 OPEN 表里留 CLOSED 记录
        理由：OPEN 的语义是「已知未修」，混进去会让「未修数」失去分母意义
      · 但也【不得什么都不留】—— 留一条撤销记录，单独一处，
        写清：哪一条 / 为什么撤销 / 被什么覆盖

    ⇒ 三处分开：
        OPEN         已知未修
        NOT_CHECKED  能力边界（做不到）
        WITHDRAWN    误登记已撤销

    ⚠ 我上一轮的做法是「直接删干净」—— 漏了留痕这一步。
      本测试是那条裁定的落地断言。
    """
    # ① 撤销记录存在，且三要素齐全
    assert LB.WITHDRAWN, "E-28 violated: WITHDRAWN 记录为空（删了没留痕）"
    for name, why, covered_by in LB.WITHDRAWN:
        assert name and name.strip(), "E-28 violated: 撤销记录缺条目名"
        assert why and len(why.strip()) >= 20, \
            "E-28 violated: 撤销记录 %r 的「为什么撤销」太短或为空" % (name,)
        assert covered_by and covered_by.strip(), \
            "E-28 violated: 撤销记录 %r 缺「被什么覆盖」" % (name,)

    # ② 被撤销的条目不得还留在 NOT_CHECKED 里
    nc_names = {k for k, _v in LB.NOT_CHECKED}
    for name, _why, _cov in LB.WITHDRAWN:
        assert name not in nc_names, \
            "E-28 violated: %r 同时在 NOT_CHECKED 和 WITHDRAWN 里" % (name,)

    # ③ 被撤销的条目不得出现在 OPEN 那一节（OPEN = 已知未修）
    reg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "..", "afterglow_design",
                            "OPEN条目登记表.md")
    reg_path = os.path.normpath(reg_path)
    with io.open(reg_path, encoding="utf-8") as fh:
        reg = fh.read()

    open_section, sep, _rest = reg.partition("## 撤销记录（WITHDRAWN）")
    assert sep, "E-28 violated: OPEN 登记表里没有「撤销记录（WITHDRAWN）」分节"

    for name, _why, _cov in LB.WITHDRAWN:
        assert name not in open_section, \
            "E-28 violated: 撤销条目 %r 出现在 OPEN 那一节里 —— " \
            "OPEN 是「已知未修」，混进已撤销的会让未修数失去分母意义" % (name,)

    # ③ b) Mion 2026-11-29（115396b）裁定 (c)：一处生成，另一处不得手写。
    #      ⚠ 上一版这里用的是【字符串搜索】（`name in rest`）——
    #        搜索命中只证明「包含了这个串」，不证明「两边写的是同一条」。
    #        少一个空格仍会命中，而它已经是两个不同的字符串。
    #      ⇒ 现改为【逐字相等】：登记表里两块标记之间的内容，
    #        必须与 lbjudge.render_withdrawn_markdown() 的输出完全一致。
    import regenerate_withdrawn as RW

    assert RW.current_block() is not None, (
        "E-28 / (c) violated: 登记表里找不到 WITHDRAWN 的生成标记 "
        "(BEGIN=%r / END=%r)" % (LB.WITHDRAWN_BEGIN, LB.WITHDRAWN_END))

    # 逐字比对（只归一化行尾，其余一个字符都不放过）
    actual = RW.current_block().replace("\r\n", "\n")
    expected = RW.expected_block().replace("\r\n", "\n")
    assert actual == expected, (
        "E-28 / (c) violated: 登记表 §撤销记录与生成结果不一致（逐字比对）。\n"
        "登记表现有：\n%s\n生成结果：\n%s\n"
        "⇒ 本节由 lbjudge.WITHDRAWN 生成，不得手写。"
        "请运行：python regenerate_withdrawn.py --write"
        % (actual, expected))

    # ③ c) 反向：确有一处差异时，逐字比对必须红
    #      ⚠ 构造要选对：篡改必须让「包含」判定【放过】它，
    #        才能证明「包含」不够、必须用「相等」。
    #        ⇒ 正确构造：在原串【前后加内容】——
    #          搜索仍命中（包含成立），但字符串已不相等。
    tampered = expected.replace(
        "SCAN 表外的新调用点", "（草稿）SCAN 表外的新调用点（待核）", 1)
    assert tampered != expected, "反向断言构造失败：篡改后仍相等"
    assert "SCAN 表外的新调用点" in tampered, \
        "反向断言构造失败：篡改后原串已不被包含，测不出「包含 vs 相等」的差别"
    # ⇒ 这条篡改下：「包含」判定会放过它，「相等」判定必须抓住它
    assert tampered != expected, "「相等」判定必须识别出这条篡改"

    # ④ 反向：确实有一条该撤销的（防止 WITHDRAWN 被清空当成"已处理"）
    assert any(n == "SCAN 表外的新调用点" for n, _w, _c in LB.WITHDRAWN), \
        "E-28 violated: 应记录「SCAN 表外的新调用点」的撤销，实际没有"
    return ("WITHDRAWN %d 条三要素齐全；不在 NOT_CHECKED；不在 OPEN 节；"
            "登记表与生成结果逐字相等" % len(LB.WITHDRAWN))


# ============================================================ T-16（撤销必须已提交）

@case("T-16", "撤销动作必须【已提交】：逐字一致 ≠ 已在历史里")
def t16():
    """Mion 2026-11-29（2308fd4）§二。

    ⚠ Mion 原话：
        手写日期是第二个真源；
        而【只改工作区、不提交】是【零个真源】。
        ⇒ 撤销了但没提交 ⇒ 时间不存在，撤销也不存在于历史里。
      并说这条「由已有断言隐含，不需要新增」。

    ⚠ 我核了：那句【不成立】。
      T-15 ③b 的逐字比对比的是【工作区登记表】vs【工作区代码】——
      两边都在工作区、都未提交时，它照样绿。
      ⇒ 实证（我跑过）：把 WITHDRAWN 加一条并 write()，不提交，
        逐字比对返回 True，而那条撤销从未出现在任何提交里。
      ⇒ 所以本条必须单独存在：取 HEAD 版登记表来比。

    ⚠ 这一条是「自制检查器」的又一处：它查的是【历史】，不是【工作区】。
      自失效断言见 ②：构造一个 HEAD 里没有的名字，必须被识别。
    """
    import regenerate_withdrawn as RW

    cc = RW.check_withdrawn_committed()

    # ① 当前撤销条目必须在 HEAD 里
    assert cc["ok"] is True, (
        "WITHDRAW_REQUIRES_COMMIT violated: %s\n"
        "   HEAD: %r\n   代码: %r" %
        (cc["reason"], cc["head_names"], cc["code_names"]))

    # ② 自失效断言：构造一个 HEAD 里没有的名字，必须被识别为「未提交」
    #    ⚠ 若这条不红，说明 check_withdrawn_committed 根本没取到 HEAD，
    #      它的「ok」就毫无意义（与 E-25 的「部分漏扫」同类）。
    _orig = list(LB.WITHDRAWN)
    try:
        LB.WITHDRAWN = _orig + [
            ("____这个撤销条目从未提交____",
             "仅用于验证 check_withdrawn_committed 能识别未提交的撤销。", "无")]
        cc2 = RW.check_withdrawn_committed()
        assert cc2["ok"] is False, \
            "自失效断言失败: 加入一个 HEAD 里没有的撤销条目，" \
            "check_withdrawn_committed 仍返回 ok=True ⇒ 它没真的比较 HEAD"
        assert any("____这个撤销条目从未提交____" == n
                   for n in cc2["missing_in_head"]), \
            "自失效断言失败: 未把该条目列入 missing_in_head，实测 %r" \
            % (cc2["missing_in_head"],)
    finally:
        LB.WITHDRAWN = _orig

    # ③ 反向：HEAD 里有、代码里没有，也必须报（撤销被悄悄抹掉）
    try:
        LB.WITHDRAWN = []
        cc3 = RW.check_withdrawn_committed()
        assert cc3["ok"] is False, \
            "反向断言失败: 代码清空 WITHDRAWN 后，check 仍返回 ok=True"
        assert cc3["extra_in_head"], \
            "反向断言失败: HEAD 里有、代码里没有的条目未被识别为 extra"
    finally:
        LB.WITHDRAWN = _orig

    # ④ 恢复后必须回到 ok
    cc4 = RW.check_withdrawn_committed()
    assert cc4["ok"] is True, "恢复后 check 应回到 ok=True，实测 %r" % (cc4,)

    return "撤销条目已在 HEAD；未提交/被抹掉两种情形均被识别"


# ============================================================ T-17（凌翼 R1 三处边界）

def _find_nc(table, must_contain):
    """在 NOT_CHECKED 表里找【正文】含指定词的条目。

    ⚠ 知微 2026-11-29 复核问题 3c：
      只搜「条目标题 + 正文拼起来的整段」会让关键词被【标题】满足，
      正文写什么都没关系 —— 于是登记可以退化成 ("EXCLUDED", "EXCLUDED")。
      ⇒ 本函数只看【正文】(v)，不看标题；
        调用方再对正文逐层断言，而不是拼串后搜关键词。
    """
    for k, v in table:
        if must_contain in v:
            return (k, v)
    return None


@case("T-17", "R1 三处实现边界：不得被当作真实机制依据")
def t17():
    """凌翼 R1 裁定（2026-11-29，审查固定点 9e695e76）§二。

    三处边界不阻塞合成层收口，但【禁止直接作为真实机制使用的依据】：
      ① A3 的 opener 可以不注入 ⇒ 未注入时 A3=PASS 不得用作
         「真实来源可访问」的证据
      ② judge_impact() 接受调用方提供的 EXCLUDED ⇒ 只能证明
         判定分支可触发，不能证明真实世界的替代解释已被排除
      ③ MECH 的通路受控条件尚未建立 ⇒ pathway=True 抛 UnsupportedPremise，
         此限制必须继续保留

    ⚠ 本条不是「验功能」，是【把授权边界钉在代码里】。
      若有人日后放宽这三处而不重新取得授权，本条必须红。
    """
    # ① A3 opener 未注入：v0.6 A3-VERIFY-2 ⇒ UNKNOWN（不再 PASS）
    #   ⚠ 这是 v0.6 对本条的重大语义变更：
    #     v0.5 里「未注入 opener + 非空引用 ⇒ PASS」是那个洞本身。
    r_no_opener = rec(observed_origin="human_input",
                      basis_conflict="none", source_ref="utt/r1")
    d = BJ.decide_admission(r_no_opener)   # 不传 opener
    assert d["per_rule"]["A3"]["verdict"] == "UNKNOWN", \
        "v0.6 A3-VERIFY-2 violated: 无 opener 应为 UNKNOWN，实测 %r" \
        % (d["per_rule"]["A3"],)
    assert "A3" in d["unknowns"], \
        "S4 violated: A3=UNKNOWN 时必须进 unknowns，实测 %r" % (d["unknowns"],)

    desc = BJ.describe()
    assert desc["opener_injected_required"] is False, \
        "R1-① violated: describe 应标明 opener 非必需（合成假设），实测 %r" \
        % (desc["opener_injected_required"],)
    assert "note_opener" in desc and desc["note_opener"].strip(), \
        "R1-① violated: 缺 note_opener，未注入时 A3=PASS 的适用条件无人可见"
    assert "非空" in desc["note_opener"] or "视为可打开" in desc["note_opener"], \
        "R1-① violated: note_opener 未说明「非空即视为可打开」这一合成假设"

    # ① b) 必须有一条 NOT_CHECKED 记录这条边界（不能只在 docstring 里）
    #    ⚠ 知微 2026-11-29 复核问题 3c：上一版判据是
    #        `"opener" in nc_text or "真实访问" in nc_text`
    #      ⇒ 关键词可被【条目名】满足，正文写什么都没关系。
    #      ⇒ 改为【核对目标条目】：先定位条目，再要求其正文含两层含义。
    # ⚠ v0.6 8c21e9b 分类：opener 相关的两条中，
    #   「opener 未注入时的真实访问」属于能力边界（现已合并进 UNDECIDABLE 的
    #   A3_STUB_VS_REAL_UNDECIDABLE 与 A3-VERIFY-2），
    #   而「STUB vs REAL 分不出」明确标 UNDECIDABLE。
    #   ⇒ 在两张表里找 opener 边界，找到即可。
    entry_r1 = (_find_nc(BJ.NOT_CHECKED, must_contain="opener")
                or _find_nc(BJ.UNDECIDABLE, must_contain="opener"))
    assert entry_r1 is not None, \
        "R1-① violated: NOT_CHECKED / UNDECIDABLE 里都没有含 opener 的条目"
    body_r1 = entry_r1[1]
    # 两层含义缺一不可
    # 两层含义：“分不出 / 不等于真实” + “调用方声明”
    assert ("分不出" in body_r1) or ("不等于" in body_r1) \
        or ("无法验证" in body_r1) or ("不得用作" in body_r1), \
        "R1-① violated: 条目 %r 正文未写明适用限制：实测 %r" \
        % (entry_r1[0], body_r1)
    assert ("声明" in body_r1) or ("合成" in body_r1) or ("假设" in body_r1), \
        "R1-① violated: 条目 %r 正文未说明来源是声明/合成：实测 %r" \
        % (entry_r1[0], body_r1)

    # ② judge_impact 接受调用方提供的 EXCLUDED
    d2 = LB.judge_impact(
        {"delivered": True, "readout_valid": True, "delta": 0.3},
        excluded=True, run="r", fixture="T-17", readout="o")
    assert d2["B4"] == "ESTABLISHED", \
        "前置：调用方传 EXCLUDED=True 可得 B4=ESTABLISHED（分支可触发）"
    # ② 的关键：本层必须【如实记录】该 EXCLUDED 是调用方提供的，
    #     而不是自己算出来的 —— 否则读的人会以为它是被排除的结论。
    #    ⚠ 知微复核 3c：上一版 `"调用方" in nc_lb or "EXCLUDED" in nc_lb`
    #      ⇒ 把整项替换成 ("EXCLUDED","EXCLUDED") 仍能通过
    #        （因为条目名里就有 EXCLUDED）。
    #      ⇒ 改为核对【正文】的两层含义。
    entry_r2 = _find_nc(LB.NOT_CHECKED, must_contain="EXCLUDED")
    assert entry_r2 is not None, \
        "R1-② violated: NOT_CHECKED 里没有含 EXCLUDED 的条目"
    body_r2 = entry_r2[1]
    assert "调用方" in body_r2, \
        "R1-② violated: 条目 %r 正文未写明「由调用方提供」：实测 %r" \
        % (entry_r2[0], body_r2)
    assert ("只能证明" in body_r2) and ("不能证明" in body_r2), \
        "R1-② violated: 条目 %r 正文未写明「只能证明分支可触发 / " \
        "不能证明真实排除」两层含义：实测 %r" % (entry_r2[0], body_r2)

    # ③ pathway=True 必须仍抛 UnsupportedPremise（限制继续保留）
    caught = False
    try:
        LB.judge_mechanism(
            r_a=1, r_b=2, pathway_registered_and_controlled=True,
            drift_control_explains=False, readout_has_resolution=True,
            run="r", fixture="T-17", readout="o")
    except LB.UnsupportedPremise:
        caught = True
    assert caught, \
        "R1-③ violated: pathway=True 未抛 UnsupportedPremise —— " \
        "凌翼明写「这一限制应继续保留」"

    # ③ b) 本阶段不可达性仍要成立（与 T-8 互补：这里锁的是【授权理由】）
    assert LB.describe()["mech_detected_reachable_in_this_stage"] is False

    # ④ 授权状态必须是「限定」，不得被写成「完整验证」
    #    ⚠ 判据用「含 v0.5」而不是 startswith —— binding 串以 commit 开头，
    #      用 startswith("A层_主设计v0.5") 会误判（我第一版就写错了）。
    desp_lb = LB.describe()
    lb_bind = " ".join(desp_lb["binding"])
    # ⚠ 不硬编码版本号 —— 否则每次出新版都要改断言。
    #   只要求：两个模块的绑定指向同一个版本，且该版本即当前 BINDING。
    import check_binding_docs as _CBD
    _cur = _CBD.BINDING_DOCS[0][0]
    assert _cur in lb_bind, \
        "R1 violated: lbjudge 绑定未指向当前 BINDING %r，实测 %r" \
        % (_cur, desp_lb["binding"])
    bj_bind = " ".join(BJ.describe()["binding"])
    assert _cur in bj_bind, \
        "R1 violated: bfjudge 绑定未指向当前 BINDING %r，实测 %r" \
        % (_cur, BJ.describe()["binding"])
    assert lb_bind == bj_bind, \
        "R1 violated: 两个模块绑定不一致：lb=%r bj=%r" % (lb_bind, bj_bind)

    # ④ b) 授权标签必须在 describe 里可见（不能只在报告里）
    assert "authorization" in desp_lb, \
        "R1 violated: lbjudge.describe 未携带 authorization 标签"
    auth = desp_lb["authorization"]
    assert auth["r1"].startswith("CLOSED_LIMITED_SCOPE"), auth
    assert auth["b_layer_full_validation"] == "NOT_ESTABLISHED", \
        "R1 violated: 不得把 B 层写成完整验证，实测 %r" \
        % (auth["b_layer_full_validation"],)
    assert auth["minimal_judgement_layer"] == "AUTHORIZED_SYNTHETIC_ONLY", \
        "R1 violated: 授权范围必须是 SYNTHETIC_ONLY，实测 %r" \
        % (auth["minimal_judgement_layer"],)

    return ("三处边界均在代码/登记中可见；opener 非必需已声明；"
            "pathway=True 仍抛；绑定 = v0.5")


# ============================================================ T-18（知微复核五项）

@case("T-18", "知微复核：理由/计数同源、运行标题单一、布尔严格")
def t18():
    """知微 2026-11-29 复核提出的问题（c385a48 上复现）。

    1a  remaining 有 1 条，wording 却说「尚有 0 条未排除」
    1b  上游 reason=NEGATIVE_CONTROL_REPRODUCED_DRIFT 被改写成
        ALTERNATIVES_NOT_ALL_EXCLUDED
    2   19/19 原始输出相邻两行声称不同基线
    3b  delivered='false'（字符串）被 bool() 转成 True
    """
    obs = dict(delivered=True, readout_valid=True, delta=0.3)
    sc = dict(run="R", fixture="SYN", readout="O")

    # ---- 1a：计数必须来自同一份排除结果 ----
    e = LB.evaluate_excluded(False, ["drift", "order"], ["order"], True)
    assert e["remaining"] == ["drift"]
    d = LB.judge_impact(obs, e["EXCLUDED"], excluded_result=e, **sc)
    assert d["reason"] == e["reason"], \
        "1b violated: 下游 reason=%r 与上游 %r 不一致" \
        % (d["reason"], e["reason"])
    assert d.get("remaining") == e["remaining"], \
        "1a violated: 下游 remaining=%r 与上游 %r 不一致" \
        % (d.get("remaining"), e["remaining"])
    assert d.get("unexcluded_count") == 1, \
        "1a violated: 计数应为 1（与 remaining 同源），实测 %r" \
        % (d.get("unexcluded_count"),)
    assert "1" in d["wording"] and "0" not in d["wording"], \
        "1a violated: 措辞应说「尚有 1 条未排除」，实测 %r" % (d["wording"],)

    # ---- 1b：上游别的理由不得被改写 ----
    e2 = LB.evaluate_excluded(True, ["drift"], [], True)
    d2 = LB.judge_impact(obs, e2["EXCLUDED"], excluded_result=e2, **sc)
    assert e2["reason"] == "NEGATIVE_CONTROL_REPRODUCED_DRIFT"
    assert d2["reason"] == "NEGATIVE_CONTROL_REPRODUCED_DRIFT", \
        "1b violated: 上游理由被改写成 %r" % (d2["reason"],)
    assert "未排除" not in d2["wording"], \
        "1b violated: 非「未排除」类理由不得借用「未排除」句式：%r" \
        % (d2["wording"],)

    # ---- 1c：只给布尔时不得编造计数 ----
    d3 = LB.judge_impact(obs, False, **sc)
    assert d3.get("unexcluded_count") is None, \
        "1c violated: 无排除结果时不得报计数，实测 %r" \
        % (d3.get("unexcluded_count"),)
    assert "0" not in d3["wording"], \
        "1c violated: 无排除结果时措辞不得出现数字 0：%r" % (d3["wording"],)

    # ---- 1d（知微第二次复核 A）：标量与整份结果冲突必须报输入错误 ----
    e_conf = LB.evaluate_excluded(False, ["drift", "order"], ["order"], True)
    assert e_conf["EXCLUDED"] is False
    caught = False
    try:
        LB.judge_impact(obs, True, excluded_result=e_conf, **sc)
    except ValueError as exc:
        caught = "输入冲突" in str(exc)
    assert caught, \
        "1d violated: 标量 True 与整份结果 False 冲突时未报输入错误 —— " \
        "上一版会按标量签出 ESTABLISHED"

    # 1d 反向：省略标量（只给整份结果）⇒ 以整份结果为唯一依据
    #   ⚠ 知微第三次复核：必须区分「没有提供标量」与「提供了未知」。
    #     上一版我用「显式 None 当作省略」，那是把两种情形混成一件事。
    #     ⇒ 现在用 _UNSET 哨兵：省略 ⇒ 跳过比较；显式 None ⇒ 必须核对。
    d_ok = LB.judge_impact(obs, excluded_result=e_conf, **sc)
    assert d_ok["B4"] == "INDETERMINATE", \
        "1d violated: 只给整份结果时应以它为唯一依据"
    assert d_ok["EXCLUDED"] is False

    # 1d 反向二：显式 None 与结果 False 冲突 ⇒ 必须报错
    caught_none = False
    try:
        LB.judge_impact(obs, None, excluded_result=e_conf, **sc)
    except ValueError as exc:
        caught_none = "输入冲突" in str(exc)
    assert caught_none, \
        "1d violated: 显式 excluded=None 与结果 False 不一致时未报错 —— " \
        "把「显式未知」当成了「没提供」"

    # 1d 反向三（知微第三次复核）：省略标量必须能区分于显式 None
    #   ⚠ 这一条要同时核【运行时签名】和【源码文本】：
    #     · inspect.signature 读的是已加载的函数对象 ——
    #       若有人只在磁盘上改了默认值而不重载，运行时仍是对的
    #     · 源码文本能抓到"文件里已经改坏了"这件事
    #   ⇒ 两者都核，才不会被"改文件不改对象"绕过（变异 M-38 曾漏网）。
    import inspect
    sig = inspect.signature(LB.judge_impact)
    default_excluded = sig.parameters["excluded"].default
    assert default_excluded is not None, \
        "1d violated: excluded 的默认值是 None —— " \
        "那样无法区分「省略」与「显式传 None」"
    assert default_excluded is LB._UNSET, \
        "1d violated: excluded 的默认值不是 _UNSET 哨兵，实测 %r" \
        % (default_excluded,)

    _lb_src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "lbjudge.py")
    with io.open(_lb_src_path, encoding="utf-8") as _fh:
        _lb_src = _fh.read()
    assert "excluded: Any = _UNSET," in _lb_src, \
        "1d violated: lbjudge.py 源码里 judge_impact 的 excluded 默认值" \
        "不是 _UNSET 哨兵 —— 磁盘文件已经被改坏了"

    # ---- 1e（知微第二次复核 B）：措辞必须用【实际标量】----
    for scalar, expect in ((True, "excluded=True"),
                           (False, "excluded=False"),
                           (None, "excluded=None")):
        dr = LB.judge_impact(obs, scalar, **sc)
        assert expect in dr["wording"], \
            "1e violated: 只传 %r 时措辞应含 %r，实测 %r" \
            % (scalar, expect, dr["wording"])
        # 不得把实参 None 当成「未传」而写成别的值
        for wrong in ("excluded=True", "excluded=False", "excluded=None"):
            if wrong != expect:
                assert wrong not in dr["wording"], \
                    "1e violated: 传 %r 时措辞出现了 %r：%r" \
                    % (scalar, wrong, dr["wording"])

    # ---- 1f（知微第二次复核 B2）：只传 True 也要有夹具来源提示 ----
    d_t = LB.judge_impact(obs, True, **sc)
    assert "wording" in d_t, \
        "1f violated: 只传 True 时缺夹具来源提示（上一版该路径无 wording）"
    assert "调用方" in d_t["wording"] or "该夹具" in d_t["wording"], \
        "1f violated: True 路径的措辞未说明来源：%r" % (d_t["wording"],)
    assert d_t["unexcluded_count"] is None, \
        "1f violated: 只传 True 时不得报计数"

    # ---- 1g（知微第二次复核 C）：未登记 reason 必须被拒绝 ----
    e_bad = dict(LB.evaluate_excluded(False, ["drift"], [], True))
    e_bad["reason"] = "UNREGISTERED_EXAMPLE"
    caught2 = False
    try:
        LB.judge_impact(obs, e_bad["EXCLUDED"], excluded_result=e_bad, **sc)
    except ValueError as exc:
        caught2 = "未登记" in str(exc)
    assert caught2, \
        "1g violated: 未登记 reason 未被拒绝，会被写成正式理由"

    # ================================================================
    # 知微 2026-11-29 第三次复核：整份结果【内部】必须自洽
    #   ⚠ 前两轮我只校验了「标量 vs 整份结果」，
    #     没校验整份结果【自己内部】是否矛盾。
    # ================================================================
    e_base = LB.evaluate_excluded(False, ["drift", "order"], ["order"], True)
    e_ok = LB.evaluate_excluded(False, ["a"], ["a"], True)

    # ---- 1h：EXCLUDED 翻转成 True，但 remaining 非空 ⇒ 拒绝 ----
    #   ⚠ 现在由 PRODUCER_SHAPES 白名单拒绝（错误消息是「非生产者形态」），
    #     不再是之前的「自相矛盾」。断言不该绑死消息文本，
    #     应绑【是否拒绝】+ 【拒绝理由属于形态不一致】。
    caught3 = False
    try:
        LB.judge_impact(obs, True,
                        excluded_result=dict(e_base, EXCLUDED=True), **sc)
    except ValueError as exc:
        m = str(exc)
        caught3 = ("非生产者形态" in m) or ("自相矛盾" in m) \
            or ("E-24-2" in m)
    assert caught3, \
        "1h violated: EXCLUDED=True + remaining=['drift'] 未被拒绝 —— " \
        "上一版会签出「已建立」但理由是「尚有 1 条未排除」"

    # ---- 1h2：36 格矩阵整体验收（知微第四次复核的验收范围）----
    #   ⚠ 生产者实际只产出 7 种形态；其余 29 格必须全部拒绝。
    #     上一版有 5 种非生产者组合被接受（B4 都是 INDETERMINATE，
    #     但文字与事实相反）。
    REASONS = sorted(LB.ALLOWED_REASONS)
    accepted_bad = []
    rejected_producer = []
    for tri in (True, False, None):
        for reason in REASONS:
            for rem in ([], ["drift"]):
                shape = (tri, reason, bool(rem))
                # v0.6：INDETERMINATE 已删，不得再构造
                e = {"EXCLUDED": tri,
                     "excluded_undetermined": (tri is None),
                     "remaining": rem, "reason": reason}
                try:
                    LB.judge_impact(obs, excluded_result=e, **sc)
                    if shape not in LB.PRODUCER_SHAPES:
                        accepted_bad.append(shape)
                except (ValueError, TypeError):
                    if shape in LB.PRODUCER_SHAPES:
                        rejected_producer.append(shape)
    assert not accepted_bad, \
        "1h2 violated: 以下【非生产者形态】被接受：%r" % (accepted_bad,)
    assert not rejected_producer, \
        "1h2 violated: 以下【生产者形态】被误拒：%r" % (rejected_producer,)
    assert len(LB.PRODUCER_SHAPES) == 7, \
        "1h2 violated: 生产者形态应为 7 种，实测 %d" % len(LB.PRODUCER_SHAPES)

    # ---- 1h3：知微给的最短反例（未登记解释 + 非空清单）必须拒绝 ----
    #   「该夹具未登记任何替代解释」配 remaining=['drift'] ——
    #   读者无法判断下一步该登记解释，还是去核对已点名的 drift。
    e_none = LB.evaluate_excluded(False, [], [], True)
    caught_short = False
    try:
        LB.judge_impact(obs, excluded_result=dict(e_none, remaining=["drift"]),
                        **sc)
    except ValueError as exc:
        caught_short = "非生产者形态" in str(exc)
    assert caught_short, \
        "1h3 violated: 知微的最短反例（None + 非空清单）未被拒绝"

    # ---- 1i：肯定结果 + excluded_undetermined=True ⇒ 三者不一致 ----
    caught4 = False
    try:
        LB.judge_impact(obs, True,
                        excluded_result=dict(e_ok, excluded_undetermined=True),
                        **sc)
    except ValueError as exc:
        caught4 = "E-24-2" in str(exc)
    assert caught4, \
        "1i violated: 肯定结果 + undetermined=True 的矛盾被静默抹掉"

    # ---- 1j：删掉 reason ⇒ 不得补写默认肯定理由 ----
    #   ⚠ 两个层次都要验：
    #     ① 入口校验（_validate_excluded_result）会先拦「缺必需字段」
    #     ② 即使绕过①，_reason_from 也不得退回默认值
    #   ⇒ 只验①的话，把 _reason_from 改坏也测不出来（变异 M-36 漏网过）。
    caught5 = False
    try:
        LB.judge_impact(obs, True,
                        excluded_result={k: v for k, v in e_ok.items()
                                         if k != "reason"}, **sc)
    except ValueError as exc:
        caught5 = ("缺" in str(exc)) or ("必需字段" in str(exc))
    assert caught5, \
        "1j violated: 缺 reason 被默认值补写（上一版补成 ALTERNATIVES_ALL_EXCLUDED）"

    # 1j 第二层：直接打 _reason_from，绕开入口校验
    caught5b = False
    try:
        LB._reason_from({"EXCLUDED": True}, "ALTERNATIVES_ALL_EXCLUDED")
    except ValueError as exc:
        caught5b = "缺 reason" in str(exc) or "不得以默认值" in str(exc)
    assert caught5b, \
        "1j violated: _reason_from 在缺 reason 时退回了默认值 —— " \
        "即使入口校验被绕过，也不得凭空补写肯定理由"

    # 1j 第三层：完全无结果时才允许用默认值（这是唯一合法路径）
    assert LB._reason_from(None, "ALTERNATIVES_ALL_EXCLUDED") == \
        "ALTERNATIVES_ALL_EXCLUDED", \
        "1j violated: 无整份结果时应允许使用默认 reason"

    # ---- 1k：整数冒充布尔 —— 两条路径都必须拒绝 ----
    #   ⚠ 知微第三次复核特别指出这一条：
    #     `1 in (True, False, None)` 为 True（因为 1 == True），
    #     所以成员检查放过整数 1。必须先 isinstance/is。
    caught6 = False
    try:
        LB.judge_impact(obs, 1, **sc)   # 纯标量路径
    except (ValueError, TypeError) as exc:
        caught6 = "必须是 True/False/None" in str(exc)
    assert caught6, \
        "1k violated: 纯标量 excluded=1 未被拒绝 —— 上一版把它报成了 False"

    caught7 = False
    try:
        LB.judge_impact(obs, 1,
                        excluded_result=dict(e_ok, EXCLUDED=1), **sc)
    except (ValueError, TypeError) as exc:
        caught7 = "必须是 True/False/None" in str(exc)
    assert caught7, \
        "1k violated: 整份结果里 EXCLUDED=1 未被拒绝（成员检查因 1==True 放过）"

    # 1k 反向：True / False / None 三条正对照必须仍然通过
    for scalar, exp_exc, exp_b4 in ((True, True, "ESTABLISHED"),
                                    (False, False, "INDETERMINATE"),
                                    (None, None, "INDETERMINATE")):
        dd = LB.judge_impact(obs, scalar, **sc)
        assert dd["EXCLUDED"] is exp_exc, \
            "1k violated: 标量 %r 应得 EXCLUDED=%r，实测 %r" \
            % (scalar, exp_exc, dd["EXCLUDED"])
        assert dd["B4"] == exp_b4, \
            "1k violated: 标量 %r 应得 B4=%r，实测 %r" \
            % (scalar, exp_b4, dd["B4"])

    # 1k 反向二：生产者真实产出的三条也必须通过
    for maker in (LB.evaluate_excluded(False, ["a"], ["a"], True),
                  LB.evaluate_excluded(False, ["a", "b"], ["a"], True),
                  LB.evaluate_excluded(False, [], [], True)):
        LB.judge_impact(obs, excluded_result=maker, **sc)   # 不抛即通过

    # ---- 3b：布尔字段必须严格 ----
    for bad in ("false", "true", 1, 0, None, [], {}):
        caught = False
        try:
            LB.judge_impact(dict(delivered=bad, readout_valid=True,
                                 delta=0.3), True, **sc)
        except TypeError:
            caught = True
        assert caught, \
            "3b violated: delivered=%r 未被拒绝（type=%s）" \
            % (bad, type(bad).__name__)

    for bad in ("false", 1, None):
        caught = False
        try:
            LB.judge_impact(dict(delivered=True, readout_valid=bad,
                                 delta=0.3), True, **sc)
        except TypeError:
            caught = True
        assert caught, "3b violated: readout_valid=%r 未被拒绝" % (bad,)

    # ---- 2：运行标题不得手写旧版本号 ----
    #   ⚠ 判据：main() 的输出里【不得】出现「v0.4 (9031df2)」这种现行绑定句式。
    #     旧版本可以出现在「历史记录」小节，但必须被明确标为历史。
    #   ⚠ 知微复核后我第一次写这条时用 src.find("def main():") ——
    #     它先命中了【本条断言自身所在的源码片段】里的字符串字面量，
    #     于是检查的是"这段代码自己"，永远通过（变异 M-28 漏网）。
    #   ⇒ 改用 AST 定位真正的 main 函数体。
    src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "test_blayer_batch1.py")
    with io.open(src_path, encoding="utf-8") as fh:
        _src = fh.read()
    _tree = ast.parse(_src, filename=src_path)

    main_node = None
    for node in _tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            main_node = node
            break
    assert main_node is not None, "2 violated: 找不到顶层 main() 函数"

    # 取 main() 实际打印的字符串字面量（不取注释、不取其它函数）
    printed = []
    for sub in ast.walk(main_node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            printed.append(sub.value)
    printed_text = "\n".join(printed)

    # 在「历史记录」之前的部分，不得出现旧 commit
    # 逐条字符串判断：含旧版本号的字符串，本身必须含「历史记录」标记
    #   ⚠ 上一版用 printed_text.split("历史记录")[0] 取头部 ——
    #     而「历史记录」这几个字就在含 v0.4 的那条字符串里，
    #     于是头部恒为空，任何注入都测不出来（M-28 漏网过）。
    offenders = []
    for s_ in printed:
        if ("9031df2" in s_) or ("v0.4" in s_):
            if "历史记录" not in s_:
                offenders.append(s_)
    assert not offenders, \
        "2 violated: main() 打印了旧版本号但未标为历史：%r" % (offenders,)

    # 并且必须确实有一条历史记录标注
    assert any("历史记录" in s_ for s_ in printed), \
        "2 violated: main() 没有「历史记录」标注段落"
    # 现行绑定必须来自 describe()，不得硬编码
    main_src = ast.get_source_segment(_src, main_node) or ""
    assert ".describe()" in main_src, \
        "2 violated: main() 未调用 describe() 取现行绑定"
    assert "binding" in main_src, \
        "2 violated: main() 未从 describe() 的 binding 取现行绑定"

    # ---- 2b：REPORT_HEADER 不得再写「凌翼核定中」----
    assert "凌翼核定中" not in REPORT_HEADER, \
        "2b violated: REPORT_HEADER 仍写「凌翼核定中」（R1 已裁）"
    assert "CLOSED_LIMITED_SCOPE" in REPORT_HEADER, \
        "2b violated: REPORT_HEADER 未反映 R1 = CLOSED_LIMITED_SCOPE"
    assert "v0.5" in REPORT_HEADER, \
        "2b violated: REPORT_HEADER 未反映现行 BINDING = v0.5"
    assert "v0.4 绑定" not in REPORT_HEADER and \
        "BINDING = v0.4" not in REPORT_HEADER, \
        "2b violated: REPORT_HEADER 仍把 v0.4 写成现行 BINDING"

    return "理由/计数同源；非未排除类理由不改写；布尔严格；标题单一基线"


# ============================================================ T-19（v0.6 A3 重写）

@case("T-19", "v0.6 A3：三态由 opener 结果决定 + opener_kind_declared + opened_evidence")
def t19():
    """A 层 v0.6 §3.3（A3-VERIFY-1..4 / A3-OPEN-1..3）。

    ⚠ v0.5 的洞：写「PASS = source_ref 非空，且能打开」，却没规定谁验、用什么验。
      ⇒ 落地时自动降级到最省的默认：非空 = 能打开。
    ⇒ 本测试把四态钉死。
    """
    r = rec(observed_origin="human_input", basis_conflict="none",
            source_ref="utt/r1")

    # ---- A3-VERIFY-2：无 opener ⇒ UNKNOWN，不是 PASS ----
    d = BJ.decide_admission(r)
    assert d["per_rule"]["A3"]["verdict"] == "UNKNOWN", \
        "A3-VERIFY-2 violated: 无 opener 应为 UNKNOWN，实测 %r" \
        % (d["per_rule"]["A3"]["verdict"],)
    assert "A3" in d["unknowns"], \
        "S4 violated: A3=UNKNOWN 必须进 unknowns，实测 %r" % (d["unknowns"],)
    assert d["admitted"] is False

    # ---- A3-OPEN-1：正常返回 ⇒ OPENED ⇒ PASS ----
    d2 = BJ.decide_admission(r, opener=lambda ref: {"kind": "record"},
                             opener_kind_declared="REAL")
    a2 = d2["per_rule"]["A3"]
    assert a2["verdict"] == "PASS", a2
    assert a2["opener_kind_declared"] == "REAL"
    assert a2["opened_evidence"] == {"kind": "record", "digest": None}, \
        "A3-OPEN-3 violated: opened_evidence 实测 %r" % (a2["opened_evidence"],)

    # ---- A3-OPEN-1：SourceNotFoundError ⇒ DEF_NOT_FOUND ⇒ FAIL ----
    def _nf(ref):
        raise BJ.SourceNotFoundError("not found")

    d3 = BJ.decide_admission(r, opener=_nf, opener_kind_declared="REAL")
    assert d3["per_rule"]["A3"]["verdict"] == "FAIL", \
        "A3-OPEN-1 violated: SourceNotFoundError 应 FAIL，实测 %r" \
        % (d3["per_rule"]["A3"]["verdict"],)

    # ---- A3-VERIFY-1：超时 / 其他异常 ⇒ INCONCLUSIVE ⇒ UNKNOWN ----
    for exc_type in (TimeoutError, ConnectionError, PermissionError,
                     OSError, RuntimeError):
        def _raise(ref, _t=exc_type):
            raise _t("io")

        dd = BJ.decide_admission(r, opener=_raise,
                                 opener_kind_declared="REAL")
        assert dd["per_rule"]["A3"]["verdict"] == "UNKNOWN", \
            "A3-VERIFY-1 violated: %s 应 UNKNOWN（不是 FAIL），实测 %r" \
            % (exc_type.__name__, dd["per_rule"]["A3"]["verdict"])
        assert "A3" in dd["unknowns"]

    # ---- SourceNotFoundError 必须是【独立类型】----
    assert issubclass(BJ.SourceNotFoundError, Exception)
    for other in (FileNotFoundError, ValueError, OSError, TimeoutError):
        assert not issubclass(BJ.SourceNotFoundError, other) or \
            other is Exception, \
            "A3-OPEN-1 violated: SourceNotFoundError 不应是 %s 的子类" \
            % (other.__name__,)

    # ---- A3-VERIFY-3：opener_kind_declared 三值，非法值拒绝 ----
    assert BJ.OPENER_KINDS == frozenset({"REAL", "STUB", "NONE"})
    for bad_kind in ("real", "MAYBE", "", None):
        caught = False
        try:
            BJ.decide_admission(r, opener=lambda x: 1,
                                opener_kind_declared=bad_kind)
        except (ValueError, TypeError):
            caught = True
        assert caught, \
            "A3-VERIFY-3 violated: opener_kind_declared=%r 未被拒绝" % (bad_kind,)

    # ---- A3-VERIFY-3：NONE 声明 ⇒ UNKNOWN（即使传了 opener）----
    d5 = BJ.decide_admission(r, opener=lambda ref: 1,
                             opener_kind_declared="NONE")
    assert d5["per_rule"]["A3"]["verdict"] == "UNKNOWN", \
        "A3-VERIFY-3 violated: opener_kind_declared=NONE 应 UNKNOWN，实测 %r" \
        % (d5["per_rule"]["A3"]["verdict"],)

    # ---- A3-VERIFY-4：必须记录【结果】，不是名字或次数 ----
    #   ⇒ 判据：同一 opener 返回不同对象，opened_evidence 必须随之不同。
    d6 = BJ.decide_admission(r, opener=lambda ref: {"kind": "file", "digest": "aa"},
                             opener_kind_declared="STUB")
    d7 = BJ.decide_admission(r, opener=lambda ref: {"kind": "file", "digest": "bb"},
                             opener_kind_declared="STUB")
    assert d6["per_rule"]["A3"]["opened_evidence"]["digest"] == "aa"
    assert d7["per_rule"]["A3"]["opened_evidence"]["digest"] == "bb", \
        "A3-VERIFY-4 violated: opened_evidence 未随结果变化（只记录了名字/次数）"

    # ---- 窄口径不变：match / multi_ref 仍两个值 ----
    for dx in (d2, d3, d5):
        a = dx["per_rule"]["A3"]
        assert a["match"] == "NOT_COVERED"
        assert a["multi_ref"] == "NOT_TRIGGERABLE_BY_TYPE"
    return "四态齐全；opener_kind_declared 三值；opened_evidence 随结果变"


# ============================================================ T-20（v0.6 第④⑤条）

@case("T-20", "v0.6 第④⑤条：PATHWAY 归位 MECH / INDETERMINATE 字段已删")
def t20():
    """Mion v0.6 裁定②③。

    ② PATHWAY_NOT_CONTROLLED 从 B4 的 ALLOWED_REASONS 移出，只留 MECH 侧。
      ⇒ 理由：B4 的理由集里根本没有「通路受控」这件事 —— 那是 MECH 的。
      ⇒ 与 DETECTED 不同：DETECTED 是「够不到」，它是「放错集合」。
    ③ 删 INDETERMINATE（与 excluded_undetermined 恒等），留后者。
    """
    # ---- ② PATHWAY_NOT_CONTROLLED 不在 B4 的理由集 ----
    assert "PATHWAY_NOT_CONTROLLED" not in LB.ALLOWED_REASONS, \
        "v0.6 裁定② violated: PATHWAY_NOT_CONTROLLED 仍在 ALLOWED_REASONS"
    assert "PATHWAY_NOT_CONTROLLED" in LB.MECH_REASONS, \
        "v0.6 裁定② violated: PATHWAY_NOT_CONTROLLED 未登记为 MECH 侧理由"
    assert "PATHWAY_NOT_CONTROLLED" not in LB.UNDETERMINED_REASONS, \
        "v0.6 裁定② violated: 它不属于 B4 的判不出原因集"

    obs = dict(delivered=True, readout_valid=True, delta=0.3)
    sc = dict(run="R", fixture="T-20", readout="O")

    # ② 用 PATHWAY 作 B4 的 reason ⇒ 必须拒绝
    bad = {"EXCLUDED": False, "excluded_undetermined": False,
           "remaining": ["a"], "reason": "PATHWAY_NOT_CONTROLLED"}
    caught = False
    try:
        LB.judge_impact(obs, excluded_result=bad, **sc)
    except (ValueError, TypeError):
        caught = True
    assert caught, \
        "v0.6 裁定② violated: PATHWAY_NOT_CONTROLLED 作 B4 reason 未被拒绝"

    # ---- ③ INDETERMINATE 字段已删 ----
    e = LB.evaluate_excluded(False, [], [], True)
    assert "INDETERMINATE" not in e, \
        "v0.6 裁定③ violated: excluded 结果仍带 INDETERMINATE 字段，实测 keys=%r" \
        % (sorted(e),)
    assert "excluded_undetermined" in e, \
        "v0.6 裁定③ violated: 应保留 excluded_undetermined"

    # ③ 带旧字段的结构 ⇒ check_e21_invariant 必须拒绝
    for bad2 in (
            {"EXCLUDED": False, "INDETERMINATE": False,
             "excluded_undetermined": False, "remaining": [], "reason":
             "ALTERNATIVES_ALL_EXCLUDED"},
            {"EXCLUDED": None, "INDETERMINATE": True,
             "excluded_undetermined": True, "remaining": [],
             "reason": "NO_ALTERNATIVES_REGISTERED"}):
        caught2 = False
        try:
            LB.check_e21_invariant(bad2)
        except ValueError:
            caught2 = True
        assert caught2, \
            "v0.6 裁定③ violated: 带已删字段 INDETERMINATE 的结构未被拒绝"
        # ⚠ 知微 v0.6 复核：上一版只验了 check_e21_invariant，
        #   而【公开消费入口 judge_impact】仍接受带旧字段的结果。
        #   ⇒ 两个入口都必须拒。
        caught3b = False
        try:
            LB.judge_impact(obs, excluded_result=bad2, **sc)
        except (ValueError, TypeError):
            caught3b = True
        assert caught3b, \
            "v0.6 裁定③ violated（知微复核）：" \
            "judge_impact 仍接受带旧字段的结果"

    # ③ 生产者的 7 种形态仍全部通过（删字段不能改变形态）
    assert len(LB.PRODUCER_SHAPES) == 7
    for tri, reason, nonempty in LB.PRODUCER_SHAPES:
        e2 = {"EXCLUDED": tri, "excluded_undetermined": (tri is None),
              "remaining": ["x"] if nonempty else [], "reason": reason}
        LB.judge_impact(obs, excluded_result=e2, **sc)   # 不抛即通过

    return "PATHWAY 归 MECH；INDETERMINATE 已删且旧结构被拒；7 种形态仍通过"


# ============================================================ T-21（NOT_CHECKED vs UNDECIDABLE）

@case("T-21", "NOT_CHECKED 与 UNDECIDABLE 分开，且 UNDECIDABLE 有正向夹具")
def t21():
    """Mion 2026-11-29（8c21e9b）裁定。

    两类必须分开：
      NOT_CHECKED  这层没查什么（范围选择）
      UNDECIDABLE  在本层可用的手段下判不出（认识论边界）

    ⚠ Mion 的第二条要求：
      「分不出」是一个【肯定命题】，不是否定命题。
      ⇒ 它需要一条夹具证明「我试了，两者给出同一个答案」。
      ⇒ 只断言“没有区分代码”，证明的是“我们没写”，不是“分不出”。
    """
    # ---- 1) 两张表都存在，且不得混用 ----
    assert hasattr(BJ, "UNDECIDABLE"), \
        "8c21e9b violated: bfjudge 缺 UNDECIDABLE 表"
    assert hasattr(LB, "UNDECIDABLE"), \
        "8c21e9b violated: lbjudge 缺 UNDECIDABLE 表"

    bj_nc = {k for k, _v in BJ.NOT_CHECKED}
    bj_ud = {k for k, _v in BJ.UNDECIDABLE}
    lb_nc = {k for k, _v in LB.NOT_CHECKED}
    lb_ud = {k for k, _v in LB.UNDECIDABLE}

    # 同一条不得同时在两张表里
    assert not (bj_nc & bj_ud), \
        "8c21e9b violated: bfjudge 两张表有重复：%r" % (bj_nc & bj_ud,)
    assert not (lb_nc & lb_ud), \
        "8c21e9b violated: lbjudge 两张表有重复：%r" % (lb_nc & lb_ud,)

    # A3_STUB_VS_REAL_UNDECIDABLE 必须在 UNDECIDABLE 而不在 NOT_CHECKED
    assert "A3_STUB_VS_REAL_UNDECIDABLE" in bj_ud, \
        "8c21e9b violated: A3_STUB_VS_REAL_UNDECIDABLE 未标为 UNDECIDABLE"
    assert "A3_STUB_VS_REAL_UNDECIDABLE" not in bj_nc

    # UNTESTABLE-1 属于认识论边界 ⇒ UNDECIDABLE
    assert any("通路" in k for k in lb_ud), \
        "8c21e9b violated: 通路受控的不可验应在 UNDECIDABLE"

    # describe() 必须同时暴露两项
    for mod, name in ((BJ, "bfjudge"), (LB, "lbjudge")):
        d = mod.describe()
        assert "not_checked" in d and "undecidable" in d, \
            "%s.describe 未同时暴露 not_checked / undecidable" % (name,)

    # ---- 2) 正向夹具：STUB 与 REAL 在本层手段下给出同一结果 ----
    #   ⚠ 这不是“没有区分代码”，是“试了，两者一样”。
    r = rec(observed_origin="human_input", basis_conflict="none",
            source_ref="utt/r1")

    def _same_opener(ref):
        return {"kind": "record", "digest": "d1"}

    a_stub = BJ.decide_admission(r, opener=_same_opener,
                                 opener_kind_declared="STUB")["per_rule"]["A3"]
    a_real = BJ.decide_admission(r, opener=_same_opener,
                                 opener_kind_declared="REAL")["per_rule"]["A3"]

    # 除 opener_kind_declared（调用方声明的那个字段）外，两者完全相同
    # ⚠ A3-VERIFY-3 之后，STUB 会多一个 ACCESS_WITNESSED_BY_STUB 标记。
    #   那个标记也是「调用方声明」的回声，不是本层查出的事实。
    #   ⇒ 比对时要把【所有由声明派生的字段】一起剥掉。
    DECLARED_DERIVED = {"opener_kind_declared", "access_witnessed_by_stub",
                        "access_witness_note"}
    strip = lambda d: {k: v for k, v in d.items() if k not in DECLARED_DERIVED}
    assert strip(a_stub) == strip(a_real), (
        "UNDECIDABLE 正向夹具失败：剥掉声明派生字段后，两者应完全相同\n"
        "  STUB: %r\n  REAL: %r\n  剥后 STUB: %r\n  剥后 REAL: %r"
        % (a_stub, a_real, strip(a_stub), strip(a_real)))

    # 而两者唯一的差别，就是调用方自己填的那个标签
    assert a_stub["opener_kind_declared"] == "STUB"
    assert a_real["opener_kind_declared"] == "REAL"
    assert a_stub["opened_evidence"] == a_real["opened_evidence"], \
        "opened_evidence 不应随 declared 标签变化（它记的是结果）"

    # ---- 4) A3-VERIFY-3：STUB 必须标 ACCESS_WITNESSED_BY_STUB ----
    #   ⚠ 知微 v0.6 复核：这个字面标记上一版完全没有。
    assert a_stub.get("access_witnessed_by_stub") is True, \
        "A3-VERIFY-3 violated: STUB 必须标 ACCESS_WITNESSED_BY_STUB"
    assert "ACCESS_WITNESSED_BY_STUB" in a_stub.get("access_witness_note", ""), \
        "A3-VERIFY-3 violated: 标记文本应含字面 ACCESS_WITNESSED_BY_STUB"
    assert not a_real.get("access_witnessed_by_stub"), \
        "A3-VERIFY-3 violated: REAL 不应带 STUB 标记"
    # 标记必须明说「不得用作真实可访问证据」
    assert "不得用作" in a_stub.get("access_witness_note", ""), \
        "A3-VERIFY-3 violated: 标记未说明使用限制"

    # ---- 3) 反向：若本层真能区分，上面的相等就不成立 ----
    #   → 这条是为了说明：第 2 步的相等是【实测出来的】，
    #     不是因为代码里没写区分而自动成立的。
    real_evidence = {"kind": "record", "digest": "d1"}

    def _different_opener(ref):
        return {"kind": "record", "digest": "d2"}

    a_diff = BJ.decide_admission(r, opener=_different_opener,
                                 opener_kind_declared="REAL")["per_rule"]["A3"]
    assert a_diff["opened_evidence"] != real_evidence, \
        "A3-VERIFY-4 violated: opened_evidence 未随结果变化"

    return ("两表分离（无重复）；STUB/REAL 除声明字段外完全相同（正向夹具）")


# ============================================================ T-14（C-3 守护）

@case("T-14", "C-3 守护：被蕴含的东西不得以 assert 形式混在用例里")
def t14():
    """Mion 0173c69 §二 / §三 / §四 C-3。

    第三类：【文档】—— 不能单独红，只有说明力。
    ⇒ 处置四条（缺一不可）：
        ① 名字里不得含 assert / check 前缀
        ② 不得计入「通过 N 条」
        ③ 必须与真实防线分开写
        ④ 保留理由 = 读代码的人知道前提是什么

    ⚠ 本测试是这条规则【自己会失效】的断言：
      若将来有人又在 case 里写一条被蕴含的 assert，本测试必须红。
    """
    repo_dir = os.path.dirname(os.path.abspath(__file__))
    src_path = os.path.join(repo_dir, "test_blayer_batch1.py")
    with io.open(src_path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=src_path)

    # 已知的被蕴含项（必须是 raise，不能是 assert）
    #   判据：它成立与否完全由同函数里的别的断言决定
    KNOWN_IMPLIED = {
        # (测试函数名, 内容标识)
        ("t11", "hits 非空"),
    }

    violations = []

    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        is_case = any(
            isinstance(d, ast.Call) and getattr(d.func, "id", None) == "case"
            for d in node.decorator_list)
        if not is_case:
            continue

        for sub in ast.walk(node):
            if not isinstance(sub, ast.Assert):
                continue
            # 取 assert 的 msg（第三个字段 / msg 关键字）
            msg = ""
            if len(sub.msg.__class__.__mro__) > 0 and isinstance(
                    sub.msg, ast.Constant):
                msg = str(sub.msg.value)
            elif isinstance(sub.msg, ast.BinOp):
                try:
                    msg = ast.unparse(sub.msg)
                except Exception:
                    msg = ""

            # 违规模式：断言「结果非空」—— 它通常被后一条蕴含
            if "扫描结果为空" in msg or "断言无对象" in msg:
                violations.append((node.name, msg[:40], sub.lineno))

    assert not violations, (
        "C-3 violated: 以下 assert 是【被蕴含的】，应改为前置条件（raise）"
        "而不是 assert —— 它们不能单独红，却会被计入通过数：%r"
        % (violations,))

    # 正向：前置条件必须是 raise 形式，且带说明
    assert "前置条件不成立" in io.open(
        src_path, encoding="utf-8").read(), \
        "C-3 violated: 未找到前置条件（raise）的写法 —— 可能被改回 assert 了"

    # ② 不计入通过数：summary 用的是 case 数，不是 assert 数
    assert len(RESULTS) <= 15, \
        "C-3 violated: RESULTS 条目多于 case 数，说明计数口径变了"
    return "无被蕴含的 assert；前置条件用 raise；计数口径 = case 数"

# ============================================================ 汇总

REPORT_HEADER = """\
① 本层实现了哪些 A 层定义的字段：
   L-A: admitted / per_rule(A1{verdict,reason}, A2{verdict},
        A3{verdict,match,multi_ref}) / origin_attribution{value,evidence}
        / unknowns / reason_summary
   L-B: B3-OBS{delta,delivered,readout_valid} / B3-CLAIM / B4 / MECH
        / EXCLUDED（三态：True/False/None+INDETERMINATE）
        / scope{this_run,this_fixture,this_readout}
② 这些字段在 B 层之前【不存在】（已核：afcore/afrecover/afimportance 全无）
③ 本层只验「判据的触发条件」，不验「真实机制产生行为影响」
④ 本层未使用真实角色历史；未实现任何重要性算法
⑤ B-SCOPE-1..4 的解释依据为「裁定二授权最小失败条件测试；
   不建待测对象则无法写测试」，由 Mion 判断。
   凌翼 R1 已裁定 CLOSED_LIMITED_SCOPE（2026-11-29，固定点 9e695e76）：
   MINIMAL_JUDGEMENT_LAYER = AUTHORIZED_SYNTHETIC_ONLY
   B_LAYER_FULL_VALIDATION = NOT_ESTABLISHED
⑥ BINDING = v0.5（2df4517，blob e2d7e69f…）【唯一】
   ⇒ v0.4 + 附录A + 勘误004/005/006 已全部合并进 v0.5，
     不再作为独立绑定物。不得引用旧版本号作为现行绑定。
   MECH_DETECTED = NOT_REACHABLE_IN_THIS_STAGE
     （勘误004 E-19-3；【由 T-8/T-9 断言】）
     强制方式 = E-22-1：pathway=True ⇒ 抛 UnsupportedPremise（T-9）
     覆盖 = E-25-1：AST 扫全仓调用点 vs 登记表（T-11）
   EXCLUDED 形状 = excluded + excluded_undetermined + reason（E-24-1）
     产出点唯一 = _pack_excluded（勘误007 结构修复：四分支汇一个 return）
     不变量 = E-21-1 双向 + E-24-2 三者同时（T-10 / T-12）
     NOT_CHECKED_E21 = 别名化消费（E-26-2，AST 不做数据流）
     ⇒ 只主张「本层不误用」，不主张「已防止误用」（E-26-3）
   E-25-1 覆盖 = AST 扫全仓调用点 vs 登记表（T-11）
     测试豁免 = TEST_FILE_EXEMPTIONS【逐文件名】（勘误007 Q1 答复）
⑦ OPEN-EXISTING-1  test_mutations_gate.py  状态=OPEN（既有，非 B 层引入）
   现象：7 个基准变异里 3 个未让测试翻红（rc=0）；脚本自报基准不绿。
   归属：之前的收口范围。登记依据：勘误004 E-20-1 / E-20-2。
"""


def main():
    print("=" * 80)
    print("B 层第一批测试 · T-1..T-21")
    # ⚠ 知微 2026-11-29 复核问题 2：上一版这里两行声称不同基线 ——
    #   第一行说 BINDING = v0.5，紧接着又打印「绑定 v0.4 (9031df2) + 附录A + 勘误004」。
    #   ⇒ 模块的 describe() 已更新，但运行标题还留着旧绑定。
    #   ⇒ 现改为【从 describe() 取现行绑定打印】，
    #     不再手写任何版本号 —— 手写就会分叉。
    for mod_name, mod in (("L-A bfjudge", BJ), ("L-B lbjudge", LB)):
        desc = mod.describe()
        print("  %s 绑定: %s" % (mod_name, " / ".join(desc["binding"])))
    print("  授权: R1 = CLOSED_LIMITED_SCOPE（凌翼 2026-11-29，固定点 9e695e76）")
    print("        MINIMAL_JUDGEMENT_LAYER = AUTHORIZED_SYNTHETIC_ONLY")
    print("        B_LAYER_FULL_VALIDATION = NOT_ESTABLISHED")
    print("=" * 80)
    print()
    print("  ⚠ 历史记录（不是现行绑定，不得据此引用）：")
    print("     v0.4 (9031df2) + 附录A + 勘误004/005/006 —— 历史记录，"
          "已全部合并进 v0.5，不得据此引用。")
    print()
    for f in (t1, t2, t3, t4, t5, t5c, t6, t6e, t7, t8, t9, t10, t11, t12, t13,
              t14, t15, t16, t17, t18, t19, t20, t21):
        f()
    passed = sum(1 for r in RESULTS if r[2])
    total = len(RESULTS)
    print()
    print("=" * 80)
    print("合计 %d  通过 %d  失败 %d" % (total, passed, total - passed))
    print("=" * 80)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
