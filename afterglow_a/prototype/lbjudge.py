# -*- coding: utf-8 -*-
"""B 层 L-B 判定层 —— 影响与因果（按 A 层 v0.5 §四 / §六 实现）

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
    ⇒ 以上范围外的实现和使用，不因追认而自动获准。

实现范围（v0.5 §8.1 B-SCOPE-1 明列的字段）：
    B3-OBS    { delta, delivered, readout_valid }
    B3-CLAIM  SUPPORTED | NOT_DETECTED | INDETERMINATE
    B4        ESTABLISHED | INDETERMINATE
    MECH      DETECTED | NOT_DETECTED | INDETERMINATE
    EXCLUDED  三字段（excluded / excluded_undetermined / reason）
    INDETERMINATE 的 scope 进【返回结构】（v0.5 §4.7 E-16）

⚠ 凌翼 R1 §二 点名的三处实现边界（不阻塞合成层收口，
  但禁止将其直接作为真实机制使用的依据）：

  ① A3 的 opener 可以不注入。
     bfjudge._a3 在未提供 opener 时，将非空 source_ref 视为可打开。
     ⇒ 不等于实际打开过引用；A3=PASS 不得用作「真实来源可访问」的证据。
     ⇒ 未来若授权非合成准入，必须重新规定 opener 的验证契约。

  ② judge_impact() 接受调用方提供的 EXCLUDED 状态。
     合成夹具可人为传 EXCLUDED=True 从而触发 B4=ESTABLISHED。
     ⇒ 只能证明判定分支可触发，
       不能证明真实世界的替代解释已被排除。

  ③ MECH 的通路受控条件尚未建立。
     pathway_registered_and_controlled=True ⇒ 抛 UnsupportedPremise。
     ⇒ 避免仅凭参数声明取得真实机制检测结论。此限制【继续保留】。

⚠ 本文件不是重要性机制：
    不含任何评分、排序、学习器、真实历史读取（B-SCOPE-2）。
"""
from __future__ import annotations

import io
import os
from typing import Any, Dict, List, Optional, Tuple

# ============================================================ 常量（全部来自 A 层）

B3_CLAIM = {"SUPPORTED", "NOT_DETECTED", "INDETERMINATE"}
B4 = {"ESTABLISHED", "INDETERMINATE"}
MECH = {"DETECTED", "NOT_DETECTED", "INDETERMINATE"}

#: v0.4 §4.7 E-16-1：INDETERMINATE 的 scope 必须三项齐全
SCOPE_KEYS = ("this_run", "this_fixture", "this_readout")

#: 勘误004 E-18-2：清单「确实没有替代解释」时，必须显式登记一个哨兵条目，
#: 不得用空列表表达。
NONE_KNOWN = "NONE_KNOWN"

#: 勘误006 E-24-2：三个字段表达【同一件事】（判不出），必须三者同时成立。
#:   excluded is None  ⇔  excluded_undetermined is True  ⇔  reason ∈ UNDETERMINED_REASONS
#: 不得两两成立而第三项不成立。
UNDETERMINED_REASONS = frozenset({
    "NO_ALTERNATIVES_REGISTERED",     # 没登记（E-18-1）
})

#: 勘误006 E-24-4：三字段编码表达一件事 —— 本阶段接受，但设上限并登记。
#: 若将来出现第四个字段表达同一件事，说明形状该换了，不得继续加字段。
THREE_FIELD_ENCODING = "ACCEPTED_FOR_NOW, WATCHED"

#: 勘误006 E-26-2：AST 不做数据流，别名化消费查不到。
#: 报告只许写「本层不误用」，不许写「已防止误用」。
NOT_CHECKED_E21 = (
    "别名化消费（如 x = excluded; if x:）—— AST 不做数据流分析，"
    "此形态查不到。本阶段不要求数据流分析。"
)

#: 勘误005 E-22-1：本阶段不该被提出的前提。
class UnsupportedPremise(Exception):
    """本阶段不存在的前提被传入。

    ⚠ E-22-1：为什么不是 ValueError ——
      ValueError 读作「你传错了值」，意味着【调用方改一下就能对】。
      而 pathway_registered_and_controlled=True 在本阶段不是值的问题，
      是【这个前提本身不存在】（通路受控不可验，UNTESTABLE-1）。
      ⇒ 区别在于谁来修：值错是调用方修；前提不存在是【能力】没到，
        改参数不会让它成立。
    """


#: 勘误005 E-22-3(b)：本层覆盖穷尽性【未证】。
#: 「已登记 4 个入口」≠「只有 4 个入口」——
#: 这与 E-18 同形：没登记 ≠ 不存在。
COVERAGE = "PARTIAL_FOR_REGISTERED_ENTRIES"
COVERAGE_HOW_MISS_IS_FOUND = (
    "新增入口若未登记进 STAGE_CALL_SITES，E-22-2 的逐项断言不会覆盖它；"
    "发现方式：① 任何 importer 新增 judge_mechanism 调用点时，"
    "代码评审必须同时改这张表（写在 NOT_CHECKED 里）；"
    "② MECH 构造点唯一（仅 judge_mechanism），故【产 MECH 的地方】可穷尽，"
    "但【调用方会不会传 pathway=True】穷不尽 —— 后者靠 E-22-1 抛异常兜住。"
)


# ============================================================ scope（§4.7）

def _scope(run: Optional[str] = None,
           fixture: Optional[str] = None,
           readout: Optional[str] = None) -> Dict[str, Any]:
    """构造 INDETERMINATE 的 scope（v0.4 §4.7 E-16-1）。

    ⚠ E-16-2：scope 三项不全的 INDETERMINATE，按【实现错误】处理。
      ⇒ 本函数不补齐、不猜；缺就给 None，
        INDETERMINATE 的调用方必须校验（见 _require_scope）。
    ⇒ 理由与 C-2 同源：若 scope 只在报告里（L4），
      下游拿到的就是一个裸的 INDETERMINATE（L1 缺失）。
    """
    return {
        "this_run": run,
        "this_fixture": fixture,
        "this_readout": readout,
    }


def _require_scope(scope: Dict[str, Any]) -> None:
    """E-16-2：scope 三项不全 ⇒ 抛错（实现错误，不是判据模糊）。"""
    missing = [k for k in SCOPE_KEYS if scope.get(k) is None]
    if missing:
        raise ValueError(
            "E-16-2 violated: INDETERMINATE 的 scope 缺 %r；"
            "scope 三项不全按实现错误处理" % (missing,))


# ============================================================ delta 三约束（§4.3）

def _check_delta_contract(delta: Any, readout_valid: bool) -> None:
    """§4.3 D-1 / D-2 / D-3 的可执行校验。

    D-1  delta = null 当且仅当 readout_valid = false
    D-2  null 【不参与】任何数值比较（==0 / !=0 / >0 / <0 都不行）
    D-3  readout_valid 的判定在 delta 之前

    ⚠ 为什么写死：
        Python 里 None != 0 → True；None > 0 → TypeError
        ⇒ 若代码写成 `if delta != 0:`，null 会被判成【有差异】。
    """
    # D-1：双向当且仅当
    if not readout_valid and delta is not None:
        raise ValueError(
            "D-1 violated: readout_valid=False 时 delta 必须为 null，实测 %r"
            % (delta,))
    if readout_valid and delta is None:
        raise ValueError(
            "D-1 violated: readout_valid=True 时 delta 不得为 null")

    # D-2：null 不参与数值比较 —— 本实现用显式分支，不做隐式比较。
    #      这里只做类型校验：非 null 时必须是数值（不接受 bool）。
    if delta is not None:
        if isinstance(delta, bool) or not isinstance(delta, (int, float)):
            raise ValueError(
                "D-2 violated: delta 必须是 number|null，实测 %r" % (delta,))

    # D-3：调用顺序由 judge_impact 保证（先判 readout_valid，再碰 delta）


# ============================================================ B3 / B4（§4.2 表）

#: 生产者 evaluate_excluded 实际能产出的【7 种】形态（知微 2026-11-29 第四次复核）
#: 格式：(EXCLUDED, reason, remaining 是否非空)
#:
#: ⚠ 这是本项的【验收范围】：36 格里只接受这 7 种，其余 29 种一律拒绝。
#:   上一版只做了「理由-三态」的方向性检查，漏掉了这 5 种：
#:     (False, NO_ALTERNATIVES_REGISTERED, 空/非空)  ← 「没登记」却报「已判否」
#:     (False, PATHWAY_NOT_CONTROLLED,     空/非空)  ← MECH 的理由混进 B4
#:     (None,  NO_ALTERNATIVES_REGISTERED, 非空)     ← 「没登记」却带剩余清单
#:   ⇒ 前面那两态虽然不是 ESTABLISHED，但文字与事实相反
#:     （「该夹具未登记任何替代解释」配 remaining=['drift']），
#:     读者无法判断下一步该登记解释，还是去核对已点名的 drift。
PRODUCER_SHAPES = frozenset({
    (True, "ALTERNATIVES_ALL_EXCLUDED", False),
    (False, "ALTERNATIVES_NOT_ALL_EXCLUDED", True),
    (False, "POSITIVE_CONTROL_FAILED", False),
    (False, "POSITIVE_CONTROL_FAILED", True),
    (False, "NEGATIVE_CONTROL_REPRODUCED_DRIFT", False),
    (False, "NEGATIVE_CONTROL_REPRODUCED_DRIFT", True),
    (None, "NO_ALTERNATIVES_REGISTERED", False),
})
#: 「未提供标量」的哨兵 —— 区分「省略」与「显式传 None」
#:
#: ⚠ 知微 2026-11-29 第三次复核：
#:   「建议区分『没有提供标量』和『提供了未知』。
#:     当前 excluded 是必填参数。完全省略并只传 excluded_result=e，实测为 TypeError；
#:     显式传 None 配一份肯定结果，则返回 ESTABLISHED。」
#:   ⇒ 用哨兵作默认值：省略 ⇒ 跳过比较；显式三态 ⇒ 一律核对。
_UNSET: Any = object()


def judge_impact(b3_obs: Dict[str, Any],
                 excluded: Any = _UNSET,
                 run: Optional[str] = None,
                 fixture: Optional[str] = None,
                 readout: Optional[str] = None,
                 excluded_result: Optional[Dict[str, Any]] = None,
                 ) -> Dict[str, Any]:
    """按 v0.5 §4.2 判定表 + §4.5 四步顺序判定 B3-CLAIM / B4。

    输入 b3_obs = { delta, delivered, readout_valid }
    输入 excluded = EXCLUDED（True / False / None）
    输入 excluded_result = evaluate_excluded(...) 的**整份返回**（可选）

    ⚠⚠ 知微 2026-11-29 复核问题 1：上一版只接受 `excluded` 这一个布尔，
      上游的 reason / remaining / 未排除计数【全部丢失】——
        ① remaining=['drift'] 却说「尚有 0 条未排除」
        ② 上游 reason=NEGATIVE_CONTROL_REPRODUCED_DRIFT
           被改写成 ALTERNATIVES_NOT_ALL_EXCLUDED
      ⇒ 修法：把整份排除结果传进来，理由 / 剩余项 / 计数【从同一份结果取】，
        不在这一步重新编造。
      ⇒ 若调用方只给布尔（无 excluded_result），
        则报告只陈述「该夹具提供了这个值」，
        **不得**输出与剩余项相关的措辞或计数。

    ⚠ 凌翼 R1 §二 边界②：excluded 仍由调用方提供。
      传入 excluded_result 只是【让来源可追溯】，不是自己算。

    返回 { B3-OBS, B3-CLAIM, B4, scope, ... }

    §4.5 判定顺序（不许跳）：
        第 1 步  干预是否送达？        未送达 ⇒ 两个 INDETERMINATE
        第 2 步  读出是否有分辨力？    读不出 ⇒ 两个 INDETERMINATE
        第 3 步  记 B3-OBS 的 delta
        第 4 步  判 B3-CLAIM / B4（按 §4.2 表）
    """
    # ⚠ 知微 2026-11-29 第二次复核（两处新反例，均已复现）：
    #   A. 标量 True 与整份结果 False 冲突时，仍按标量签出 ESTABLISHED。
    #   B. 只传 False 时，字段 EXCLUDED=False 而文字写成「excluded=None」。
    #   C. 未登记 reason（如 UNREGISTERED_EXAMPLE）被原样写成正式理由。
    # ⇒ 修法（知微三条建议）：
    #   ① 有整份结果时，【以它为唯一依据】；标量只做兼容入口，
    #      消费前校验它与整份结果的三态【严格一致】，冲突就报输入错误。
    #   ② 措辞用【实际标量】生成，分 True / False / None 三路；
    #      无清单时只报告所给三态与证据范围。
    #   ③ reason 必须是【已登记】的；未登记 ⇒ 拒绝。
    excluded = _resolve_excluded(excluded, excluded_result)

    # ⚠ 知微复核 3b：布尔字段必须【严格是布尔】。
    #   上一版 `bool(b3_obs.get("delivered"))` 会把字符串 "false" 转成 True，
    #   超出 v0.5 的布尔 schema 却静默改写观测。
    delivered = _require_bool(b3_obs.get("delivered"), "delivered")
    readout_valid = _require_bool(b3_obs.get("readout_valid"), "readout_valid")
    delta = b3_obs.get("delta")

    # D-1 / D-2 先校验（D-3：readout_valid 在 delta 之前已取出）
    _check_delta_contract(delta, readout_valid)

    scope = _scope(run, fixture, readout)
    obs = {"delta": delta, "delivered": delivered, "readout_valid": readout_valid}

    # 第 1 步：未送达
    if not delivered:
        _require_scope(scope)
        return {"B3-OBS": obs, "B3-CLAIM": "INDETERMINATE",
                "B4": "INDETERMINATE", "scope": scope}

    # 第 2 步：读出无分辨力
    if not readout_valid:
        _require_scope(scope)
        return {"B3-OBS": obs, "B3-CLAIM": "INDETERMINATE",
                "B4": "INDETERMINATE", "scope": scope}

    # 第 3 步已由 obs 记录；第 4 步按 §4.2 表
    #   此时 D-1 已保证 delta 不是 None，可安全做数值比较
    if delta == 0:
        # delta = 0 ⇒ NOT_DETECTED / B4 = INDETERMINATE
        # 措辞：只许写「该读出在此次对照未检出差异」
        _require_scope(scope)
        return {"B3-OBS": obs, "B3-CLAIM": "NOT_DETECTED",
                "B4": "INDETERMINATE", "scope": scope}

    # delta != 0
    # ⚠ 勘误005 E-21-2：本层内不得对 EXCLUDED 做布尔化消费。
    #   `if excluded:` 会把 None 和 False 混在一起（两者在布尔语境相同，
    #   但语义相反：None=判不出 / False=判出了没排除成功）。
    #   ⇒ 必须显式三路。
    if excluded is None:
        # 勘误006 E-24-2：三字段必须同时成立
        # ⚠ 知微复核 1：理由必须来自【同一份排除结果】，不得在此重编
        reason = _reason_from(excluded_result, "NO_ALTERNATIVES_REGISTERED")
        _require_scope(scope)
        out = {"B3-OBS": obs, "B3-CLAIM": "SUPPORTED",
               "B4": "INDETERMINATE", "scope": scope,
               "EXCLUDED": None,
               "excluded_undetermined": True,
               "reason": reason,
               "unexcluded": True}
        out.update(_wording_from(excluded_result, reason, None))
        return out
    if excluded is True:
        reason = _reason_from(excluded_result, "ALTERNATIVES_ALL_EXCLUDED")
        out = {"B3-OBS": obs, "B3-CLAIM": "SUPPORTED",
               "B4": "ESTABLISHED", "scope": scope,
               "EXCLUDED": True,
               "excluded_undetermined": False,
               "reason": reason}
        # 知微第二次复核 B2：只传 True 时也要有夹具来源提示
        out.update(_wording_from(excluded_result, reason, True))
        return out

    # delta != 0 且 EXCLUDED = FALSE ⇒ SUPPORTED / INDETERMINATE（列未排除项）
    # ⚠ 知微复核 1a/1b：理由与计数必须来自同一份排除结果。
    #   上一版在这里写死 reason="ALTERNATIVES_NOT_ALL_EXCLUDED" 且
    #   wording 用默认 n=0 —— 于是 remaining=['drift'] 却说「尚有 0 条」，
    #   且上游的 NEGATIVE_CONTROL_REPRODUCED_DRIFT 被静默改写。
    reason = _reason_from(excluded_result, "ALTERNATIVES_NOT_ALL_EXCLUDED")
    _require_scope(scope)
    out = {"B3-OBS": obs, "B3-CLAIM": "SUPPORTED",
           "B4": "INDETERMINATE", "scope": scope,
           "EXCLUDED": False,
           "excluded_undetermined": False,
           "reason": reason,
           "unexcluded": True}
    out.update(_wording_from(excluded_result, reason, False))
    return out




def _valid_tristate(v: Any) -> bool:
    """严格三态判定：只接受 True / False / None（拒绝 1 / 0 / 字符串）。

    ⚠ 知微第三次复核：`1 in (True, False, None)` 为 True，
      因为 1 == True。整数 1 会冒充布尔通过成员检查。
      ⇒ 必须先 isinstance(v, bool) 或 v is None。
    """
    return (v is True) or (v is False) or (v is None)


#: 生产者 evaluate_excluded 产出的字段组合（知微第三次复核的收口条件）
#: 有整份结果时，按此检查必需字段、严格三态、理由与剩余项的内部一致性。
#: ​v0.6§4.4：INDETERMINATE 已删（与 excluded_undetermined 恒等，属冗余）
_E24_REQUIRED = ("EXCLUDED", "excluded_undetermined",
                 "remaining", "reason")


def _validate_excluded_result(e: Dict[str, Any]) -> None:
    """知微 2026-11-29 第三次复核：整份结果必须在【消费前】自洽。

    ⚠ 上一版只校验了「标量 vs 整份结果的 EXCLUDED」，
      没有校验【整份结果内部】是否自洽。
      ⇒ 于是只改 EXCLUDED 一个字段，就能签出
        「ESTABLISHED + reason=ALTERNATIVES_NOT_ALL_EXCLUDED + remaining=['drift']」，
        也就是「已建立」配「尚有 1 条未排除」—— 自相矛盾。

    收口条件（按知微建议）：
      · 必需字段齐全
      · EXCLUDED / INDETERMINATE / excluded_undetermined 严格三态/bool
      · E-24-2 三者同时：EXCLUDED is None ⇔ INDETERMINATE ⇔ excluded_undetermined
      · reason 必须在 ALLOWED_REASONS 里
      · ⚠ 肯定结果只能配「全部排除」的理由 + 空剩余清单
      · 剩余项必须与理由一致（NOT_ALL_EXCLUDED ⇔ 非空 remaining）
      · 缺字段或相互矛盾 ⇒ ValueError，不以默认肯定理由修补
    """
    # ⚠ 知微 2026-11-29 v0.6 复核：旧字段必须在【入口就拒。
    #   上一版只在 check_e21_invariant 里拒，
    #   而 judge_impact 走的是 _validate_excluded_result，
    #   所以「旧结构被拒」只对一半入口成立。
    if "INDETERMINATE" in e:
        raise ValueError(
            "v0.6 裁定③ violated：excluded 结果不得再带 "
            "INDETERMINATE 字段（已删：与 excluded_undetermined 恒等）。"
            "诊断：实测 keys=%r" % (sorted(e),))

    missing = [k for k in _E24_REQUIRED if k not in e]
    if missing:
        raise ValueError(
            "excluded_result 缺必需字段 %r（实测 keys=%r）。"
            "缺字段不得以默认值修补 —— 那会凭空造出一个肯定结论。"
            % (missing, sorted(e)))

    exc = e["EXCLUDED"]
    und = e["excluded_undetermined"]
    remaining = e["remaining"]
    reason = e["reason"]

    # ① 严格三态（拒绝 1 / 0 / 字符串冒充）
    if not _valid_tristate(exc):
        raise ValueError(
            "excluded_result['EXCLUDED'] 必须是 True/False/None，实测 %r"
            "（type=%s）。整数 1 不等于 True 这件事必须显式拦住。"
            % (exc, type(exc).__name__))
    for name, val in (("excluded_undetermined", und),):
        if not isinstance(val, bool):
            raise ValueError(
                "excluded_result[%r] 必须是 bool，实测 %r（type=%s）"
                % (name, val, type(val).__name__))

    if not isinstance(remaining, list):
        raise ValueError(
            "excluded_result['remaining'] 必须是 list，实测 %r"
            % (type(remaining).__name__,))

    if reason not in ALLOWED_REASONS:
        raise ValueError(
            "未登记的 reason：%r。已登记的有 %r。"
            % (reason, sorted(ALLOWED_REASONS)))

    # ② E-24-2 二者同时（v0.6：INDETERMINATE 已删，只剩这一对）
    #    ⚠ v0.5 时代这里是「三者同时」，含 INDETERMINATE。
    #      Mion v0.6 裁定③ 删掉它，因为两者恒等 ⇒ 必有一个冗余。
    #    ⇒ 现在只有一对：EXCLUDED is None ⇔ excluded_undetermined
    is_none = (exc is None)
    if is_none != und:
        raise ValueError(
            "E-24-2 violated：EXCLUDED is None=%r 但 "
            "excluded_undetermined=%r" % (is_none, und))

    # ③ 理由与结果必须一致 —— 按【生产者的 7 种形态】验收
    #    ⚠ 知微 2026-11-29 第四次复核：
    #      上一版只做了方向性检查（True 配 ALL_EXCLUDED 等），
    #      漏掉了 5 种生产者不会给出的组合。它们的 B4 都是 INDETERMINATE，
    #      但【文字与事实相反】—— 例如「该夹具未登记任何替代解释」
    #      配 remaining=['drift']，读者无法判断下一步该登记解释，
    #      还是去核对已点名的 drift。
    #    ⇒ 修法：以 PRODUCER_SHAPES（7 种）为白名单，其余 29 格一律拒绝。
    shape = (exc, reason, bool(remaining))
    if shape not in PRODUCER_SHAPES:
        raise ValueError(
            "非生产者形态：EXCLUDED=%r reason=%r remaining 非空=%r。"
            "evaluate_excluded 实际只产出以下 7 种形态：\n  %s\n"
            "⇒ 直接构造的字典必须与生产者形态一致；"
            "未在此列的组合会被拒绝，不以默认措辞修补。"
            % (exc, reason, bool(remaining),
               "\n  ".join(sorted("%r %s remaining%s"
                                  % (s[0], s[1], "非空" if s[2] else "空")
                                  for s in PRODUCER_SHAPES))))


def _resolve_excluded(excluded: Any,
                      excluded_result: Optional[Dict[str, Any]]
                      ) -> Optional[bool]:
    """知微第二/三次复核：整份结果优先，标量只做兼容入口且必须一致。

    规则：
      ① 有 excluded_result ⇒ 先做【内部自洽校验】，再以它为唯一依据
      ② 标量【显式给出】（含显式 None）⇒ 校验两者严格相等（is 语义）
         标量【省略】（_UNSET）⇒ 跳过比较
      ③ 不一致 / 不自洽 ⇒ 抛 ValueError（输入错误，不是判定结果）
    """
    if excluded_result is None:
        # 无整份结果：标量必须是严格三态（拒绝 1 / 0 / 字符串）
        if excluded is _UNSET:
            raise TypeError(
                "必须提供 excluded 或 excluded_result 之一")
        if not _valid_tristate(excluded):
            raise ValueError(
                "excluded 必须是 True/False/None，实测 %r（type=%s）。"
                "整数 1 不等于 True 这件事必须显式拦住 —— "
                "上一版把 1 报成了 False。" % (excluded, type(excluded).__name__))
        return excluded

    # —— 有整份结果 ——
    _validate_excluded_result(excluded_result)
    from_result = excluded_result["EXCLUDED"]

    # 标量显式给出（含显式 None）⇒ 必须严格相等
    if excluded is not _UNSET:
        if excluded is not from_result:
            raise ValueError(
                "输入冲突：标量 excluded=%r 与 excluded_result['EXCLUDED']=%r "
                "不一致。有整份结果时以整份结果为唯一依据；"
                "若同时传标量，两者必须严格相等（不得用布尔化比较）。"
                % (excluded, from_result))

    return from_result


def _require_bool(value: Any, field: str) -> bool:
    """知微复核问题 3b：布尔字段必须严格是 bool。

    ⚠ bool("false") is True —— 字符串会被静默转成 True，
      超出 v0.5 的布尔 schema 却改写观测。
    ⇒ 拒绝非 bool（含 0/1 整数、字符串）。
      若入口直接消费字典，应在布尔转换前拒绝此输入。
    """
    if not isinstance(value, bool):
        raise TypeError(
            "%s 必须是 bool，实测 %r（type=%s）。"
            "字符串/整数不会被自动转换 —— "
            "这是 v0.5 的布尔 schema，越界输入应在上游被拒绝。"
            % (field, value, type(value).__name__))
    return value


#: 所有【允许出现】的 reason 值（含 evaluate_excluded 与判不出原因集）
#: ⚠ v0.6 裁定②：PATHWAY_NOT_CONTROLLED 从 B4 的 ALLOWED_REASONS 移出，
#:   只留在 MECH 侧。
#:   Mion：「B4 的理由集里根本没有「通路受控」这件事 —— 那是 MECH 的。」
#:   它与 DETECTED 不同：DETECTED 是「判据上有定义、本阶段够不到」（保留 + 不可达测试）；
#:   它是「放错集合」（挪走）。
ALLOWED_REASONS = frozenset({
    "ALTERNATIVES_ALL_EXCLUDED",
    "ALTERNATIVES_NOT_ALL_EXCLUDED",
    "POSITIVE_CONTROL_FAILED",
    "NEGATIVE_CONTROL_REPRODUCED_DRIFT",
    "NO_ALTERNATIVES_REGISTERED",
})

#: MECH 侧的 reason（不属于 B4 的理由集）
MECH_REASONS = frozenset({"PATHWAY_NOT_CONTROLLED"})


def _reason_from(excluded_result: Optional[Dict[str, Any]],
                 default: str) -> str:
    """从【同一份】排除结果取 reason；没有结果时用默认值。

    ⚠ 知微第二次复核 C：未登记 reason 不得被原样写成正式理由。
      ⇒ 有结果时，其 reason 必须在 ALLOWED_REASONS 里；
        否则抛 ValueError（上游给的字典不可信）。
    """
    if excluded_result is None:
        return default

    r = excluded_result.get("reason")
    if r is None:
        # 知微第三次复核：删去 reason 后不得补写肯定理由
        raise ValueError(
            "excluded_result 缺 reason。不得以默认值 %r 修补 —— "
            "那会凭空造出一个肯定理由。" % (default,))
    if r not in ALLOWED_REASONS:
        raise ValueError(
            "未登记的 reason：%r。已登记的有 %r。"
            "直接传入的字典不经过 evaluate_excluded 的自检，必须在此区分。"
            % (r, sorted(ALLOWED_REASONS)))
    return r


def _wording_from(excluded_result: Optional[Dict[str, Any]],
                  reason: str,
                  excluded_value: Optional[bool]) -> Dict[str, Any]:
    """措辞与计数必须来自同一份排除结果（知微复核 1 + 第二次复核 B）。

    ⚠ 知微第二次复核 B：上一版无 excluded_result 时写成
      「该夹具提供了 excluded=None」—— 把【实参 None】当成了【传入值】。
      ⇒ 现改为用【实际标量 excluded_value】生成，分 True/False/None 三路。
    """
    out: Dict[str, Any] = {}

    has_remaining = (excluded_result is not None
                     and isinstance(excluded_result.get("remaining"), list))

    if has_remaining:
        remaining = excluded_result["remaining"]
        out["remaining"] = list(remaining)
        out["unexcluded_count"] = len(remaining)
        if reason == "ALTERNATIVES_NOT_ALL_EXCLUDED":
            out["wording"] = wording_for(reason, len(remaining))
        elif reason in UNDETERMINED_WORDING:
            out["wording"] = wording_for(reason)
        else:
            out["wording"] = _generic_wording(reason)
        return out

    # —— 无清单：只报告【所给三态】与证据范围，不编造计数 ——
    out["unexcluded_count"] = None
    if excluded_value is True:
        out["wording"] = ("该夹具提供了 excluded=True（来源由调用方给出）；"
                          "本层未收到替代解释清单，"
                          "因此不能证明真实世界的替代解释已被排除")
    elif excluded_value is False:
        out["wording"] = ("该夹具提供了 excluded=False（来源由调用方给出）；"
                          "本层未收到替代解释清单，"
                          "不陈述剩余项数量")
    else:  # None
        out["wording"] = ("该夹具提供了 excluded=None（来源由调用方给出）；"
                          "本层未收到替代解释清单，"
                          "不陈述剩余项数量")
    return out


#: 上游可能给出的、不属于「未排除」句式的理由 ⇒ 各自措辞
_OTHER_REASON_WORDING = {
    "NEGATIVE_CONTROL_REPRODUCED_DRIFT":
        "空跑对照重现了差值，因此不足以归因（未声称已排除）",
    "POSITIVE_CONTROL_FAILED":
        "正对照失灵，因此先进入判不出出口",
}


def _generic_wording(reason: str) -> str:
    return _OTHER_REASON_WORDING.get(
        reason, "上游给出的理由：%s" % reason)


# ============================================================ EXCLUDED（§4.4）

def evaluate_excluded(negative_control_reproduced: bool,
                      alternative_terms: List[str],
                      excluded_terms: List[str],
                      positive_control_ok: bool) -> Dict[str, Any]:
    """§4.4：EXCLUDED = TRUE 当且仅当三条同时成立。

    ① 已登记的替代解释清单【逐条】被有效排除，且
    ② 空跑对照未重现差值，且
    ③ 正对照有效

    对照检出了足以解释差值的漂移        ⇒ EXCLUDED = FALSE
    清单里有任何一条未被排除            ⇒ EXCLUDED = FALSE
    正对照失灵                          ⇒ 先进入 INDETERMINATE 出口

    ⚠ 「对照跑过」不等于「排除成功」。
      本函数按【清单逐条已被排除】判定，不按「跑过对照」判定。

    ⚠ 勘误004 E-18（本版更正，上一版实现为 TRUE）：
      「替代解释清单为空」在现有字段上有两种不可区分的情形：
        (a) 确实没有替代解释   ⇒ 「逐条排除」平凡成立
        (b) 没有人登记过       ⇒ 我们不知道有没有
      ⇒ 空清单产生 TRUE，会让 EXCLUDED 在「我们没想过」的时候变成 TRUE。
        那正是 §4.4 要防的同类错误：把「没登记」当成「不存在」。
      ⇒ E-18-1 清单为空 ⇒ EXCLUDED = INDETERMINATE，
                       reason = NO_ALTERNATIVES_REGISTERED
      ⇒ E-18-2 若确实没有替代解释，必须显式登记哨兵条目 NONE_KNOWN，
               不得用空列表表达
      ⇒ E-18-3 空列表的唯一含义是「没人登记」，因此【永远不能产生 TRUE】

    返回 { EXCLUDED: True|False|None, INDETERMINATE: bool,
           remaining: [...], reason }
    ⇒ ⚠ 三态表达：EXCLUDED 为 None 且 INDETERMINATE=True 表示「判不出」。
      调用方若只看真假，会把「判不出」读成「FALSE」，所以两个字段都要看。
    ⇒ 每个出口都过一遍 check_e21_invariant（E-21-1 双向不变量）。
    """
    return _finalize_excluded(_excl_branch(
        negative_control_reproduced, alternative_terms,
        excluded_terms, positive_control_ok))


def _excl_branch(negative_control_reproduced, alternative_terms,
                 excluded_terms, positive_control_ok) -> Dict[str, Any]:
    """evaluate_excluded 的分支计算 —— 【单一出口】。

    ⚠ 勘误006 E-24-1：每个出口都必须带齐三字段
      （excluded / excluded_undetermined / reason），
      否则 E-24-2 的「三者同时」在 evaluate_excluded 这一层就无从校验。

    ⚠ 勘误007（结构修复，Mion 2026-11-28 §五 问的那句「能汇吗」）：
      上一版这里有【四个 return】，每个各自带齐三字段。
      我漏了其中一个 → 全红，靠测试才发现。
      ⇒ 现在改成【只算 (excluded, reason)，最后从一个出口组字段】。
      ⇒ 这样「某个分支忘带第三字段」在结构上【不可能】——
        不是靠断言兜住，是根本没有第二个地方能产出这个字典。
      ⇒ 结构比断言硬（Mion 原话）。
    """
    remaining: List[str] = []
    excluded = False
    reason = ""

    if not positive_control_ok:
        # 正对照失灵 ⇒ 不算 EXCLUDED（调用方应先走 INDETERMINATE 出口）
        excluded = False
        reason = "POSITIVE_CONTROL_FAILED"
        remaining = list(alternative_terms)

    elif negative_control_reproduced:
        # 空跑对照重现了差值 ⇒ 不足以归因
        excluded = False
        reason = "NEGATIVE_CONTROL_REPRODUCED_DRIFT"
        remaining = list(alternative_terms)

    elif not alternative_terms:
        # E-18-1：清单为空 ⇒ INDETERMINATE（不是 TRUE）
        excluded = None
        reason = "NO_ALTERNATIVES_REGISTERED"
        remaining = []

    else:
        # 清单里未被排除的项
        excluded_set = set(excluded_terms)
        remaining = [t for t in alternative_terms if t not in excluded_set]
        if remaining:
            excluded = False
            reason = "ALTERNATIVES_NOT_ALL_EXCLUDED"
        else:
            # E-18-3：非空清单且逐条排除 ⇒ 这时才允许 TRUE
            excluded = True
            reason = "ALTERNATIVES_ALL_EXCLUDED"

    # ——— 唯一出口：三字段在这里一次性组齐 ———
    return _pack_excluded(excluded, reason, remaining)


def _pack_excluded(excluded: Optional[bool], reason: str,
                   remaining: List[str]) -> Dict[str, Any]:
    """勘误006 E-24-1：三字段的【唯一】产出点。

    ⚠ E-24-2 的三者同时不在这里「检查」，而是【由构造保证】：
      excluded_undetermined 不是独立传入的，而是从 excluded 推出来的。
      ⇒ 两者在结构上不可能不一致。
      ⇒ INDETERMINATE 同理。
      ⇒ 剩下的 reason 一致性由 check_e21_invariant 兜（它必须能验证输入的错）。
    """
    is_none = (excluded is None)
    return {
        "EXCLUDED": excluded,
        "excluded_undetermined": is_none,
        "remaining": list(remaining),
        "reason": reason,
    }


def _finalize_excluded(result: Dict[str, Any]) -> Dict[str, Any]:
    """E-21-1：每个出口都做双向不变量校验，再返回。"""
    check_e21_invariant(result)
    return result


# ============================================================ MECH（§六）

def judge_mechanism(r_a: Any, r_b: Any,
                    pathway_registered_and_controlled: bool,
                    drift_control_explains: bool,
                    readout_has_resolution: bool,
                    run: Optional[str] = None,
                    fixture: Optional[str] = None,
                    readout: Optional[str] = None) -> Dict[str, Any]:
    """§六 MECH 三态判定。

    MECH =
      NOT_DETECTED   r_A == r_B，且输入通路已注册受控，且漂移对照未解释差异
      DETECTED       r_A != r_B，且输入通路已注册受控，且漂移对照未解释差异
      INDETERMINATE  以下任一：
                       · 输入通路未受控
                       · 空跑漂移足以解释差值
                       · 读出无分辨力

    ⚠ 关键一句（v0.4 §六）：
      DETECTED 只在【输入通路已注册且受控】时可用。否则一律 INDETERMINATE
      —— 即使 r_A != r_B。

    ⚠ 本阶段 pathway_registered_and_controlled 恒为 False 且不可验
      （UNTESTABLE-1）⇒ DETECTED 分支【在本阶段不可达】。
      本函数保留该分支是为了让判据完整；
      测试 T-3 必须验：即使 r_A != r_B，通路未受控 ⇒ INDETERMINATE。

    ⚠ 勘误005 E-22-1（本版加强）：
      传 pathway_registered_and_controlled=True ⇒ 抛 UnsupportedPremise。
      理由：这在本阶段不是「可以成立的输入」，而是【不该被提出的前提】。
      上一版靠「没有调用方会传 True」来保证不可达 —— 那是【纪律】，
      不是【机制】：新调用方传 True 就能拿到 DETECTED，而没有任何东西阻止。
      ⇒ 改成抛异常后，不可达从「靠没人这么调」变成「这么调就炸」。
    """
    # E-22-1：该前提本阶段不存在 ⇒ 抛，不返回
    if pathway_registered_and_controlled:
        raise UnsupportedPremise(
            "E-22-1: pathway_registered_and_controlled=True 在本阶段不可成立"
            "（通路受控不可验，UNTESTABLE-1）。"
            "这不是值错误，是本阶段没有这个能力 —— 改参数不会让它成立。")

    scope = _scope(run, fixture, readout)

    # 任一前置不成立 ⇒ INDETERMINATE（顺序不影响结论，但逐一列出）
    if not readout_has_resolution:
        _require_scope(scope)
        return {"MECH": "INDETERMINATE", "scope": scope,
                "reasons": ["READOUT_NO_RESOLUTION"]}
    if drift_control_explains:
        _require_scope(scope)
        return {"MECH": "INDETERMINATE", "scope": scope,
                "reasons": ["DRIFT_CONTROL_EXPLAINS"]}

    # 到这里 pathway 必为 False（True 已在上方抛异常）
    _require_scope(scope)
    return {"MECH": "INDETERMINATE", "scope": scope,
            "reasons": ["PATHWAY_NOT_CONTROLLED"]}


def _branch_unreachable(r_a: Any, r_b: Any) -> Dict[str, Any]:
    """保留 DETECTED / NOT_DETECTED 分支的判据定义（E-19-1：不删除）。

    ⚠ 这个函数【当前没有任何调用路径】。它存在的唯一理由是：
      判据上 DETECTED 是有定义的（§六：通路受控时可用），只是本阶段够不到。
      删掉 = 假装这个分支不需要存在；
      将来补上通路受控能力时，没有人会记得要把它加回来（与 C1-TYPE-1 同源）。

    ⇒ 若真要调用它，必须先经过 E-22-1 的检查（即在拿到通路受控能力后，
      重新审 E-22-1 是否还成立）。
    """
    m = "NOT_DETECTED" if r_a == r_b else "DETECTED"
    return {"MECH": m}


# ============================================================ E-19-2 不可达性

#: 本阶段调用方【实际可能】传入的 MECH 参数组合。
#:
#: ⚠ E-19-2 要求「断言本阶段任何调用路径都不产生 DETECTED」。
#:   但「任何调用路径」不能靠枚举全部可能的参数组合（那是数学上无限的），
#:   只能靠【枚举本阶段实际存在的调用入口】—— 即下面这张表。
#:
#: ⇒ 这张表的每一项都必须能指认到本仓库里的一处真实调用点。
#:   若某天新增了一个调用点而没有加进这张表，
#:   那不可达性断言就不再覆盖它 —— 这是本表的已知边界，写在 NOT_CHECKED 里。
#:
#: 每一项 = (调用点名称, 参数 dict, 依据)
STAGE_CALL_SITES: List[Tuple[str, Dict[str, Any], str]] = [
    (
        "T-3 默认路径",
        {"r_a": "BLUE", "r_b": "RED",
         "pathway_registered_and_controlled": False,
         "drift_control_explains": False,
         "readout_has_resolution": True},
        "本阶段通路受控不可验（UNTESTABLE-1）⇒ 恒传 False",
    ),
    (
        "无差值 + 通路未受控",
        {"r_a": "BLUE", "r_b": "BLUE",
         "pathway_registered_and_controlled": False,
         "drift_control_explains": False,
         "readout_has_resolution": True},
        "同上；验 NOT_DETECTED 也走不到",
    ),
    (
        "有差值 + 漂移可解释",
        {"r_a": "BLUE", "r_b": "RED",
         "pathway_registered_and_controlled": False,
         "drift_control_explains": True,
         "readout_has_resolution": True},
        "空跑漂移先收敛到 INDETERMINATE",
    ),
    (
        "有差值 + 读出无分辨力",
        {"r_a": "BLUE", "r_b": "RED",
         "pathway_registered_and_controlled": False,
         "drift_control_explains": False,
         "readout_has_resolution": False},
        "读出无分辨力先收敛到 INDETERMINATE",
    ),
]


def scan_stage_call_sites() -> Dict[str, Any]:
    """E-22-2：逐一跑本阶段每个登记入口，收集 MECH 取值。

    返回 { results: [(name, MECH)], detected_reachable: bool, coverage: str }
    ⇒ detected_reachable 必须为 False。
    ⇒ 这是【测试断言的依据】，不是报告里的说明文字。

    ⚠ E-22-3：本函数的覆盖【不穷尽】，COVERAGE 标
      PARTIAL_FOR_REGISTERED_ENTRIES。理由见 COVERAGE_HOW_MISS_IS_FOUND。
    """
    results = []
    for name, kwargs, _why in STAGE_CALL_SITES:
        d = judge_mechanism(run="scan", fixture=name, readout="scan", **kwargs)
        results.append((name, d["MECH"]))
    reachable = any(m == "DETECTED" for _n, m in results)
    return {"results": results, "detected_reachable": reachable,
            "coverage": COVERAGE}


def assert_unsupported_premise_raises() -> List[Tuple[str, bool]]:
    """E-22-2：逐项断言 pathway=True 会抛【同一个】异常类型。

    返回 [(入口名, 是否抛 UnsupportedPremise)]
    ⇒ 调用方（测试）断言每一项都为 True，且异常类型一致。
    """
    out = []
    for name, kwargs, _why in STAGE_CALL_SITES:
        call = dict(kwargs)
        call["pathway_registered_and_controlled"] = True
        try:
            judge_mechanism(run="scan", fixture=name, readout="scan", **call)
            out.append((name, False))
        except UnsupportedPremise:
            out.append((name, True))
        except Exception:
            # 抛了别的类型 ⇒ 不算通过（E-22-1 要求同一个异常）
            out.append((name, False))
    return out


# ============================================================ E-25 调用点覆盖

#: 勘误006 E-25-2：确属调用点但【不应】进清单的，必须显式豁免并写明理由。
#: 格式：(文件后缀, 所在函数名, 理由)
#:
#: ⚠ 这里【不】放 judge_mechanism 的定义处 ——
#:   定义是 ast.FunctionDef，不是 ast.Call，扫描器根本不会命中它。
#:   写一条永远匹配不上的豁免，正是 T-11 ④ 要抓的「过期豁免」。
CALL_SITE_EXEMPTIONS: List[Tuple[str, str, str]] = [
    (
        "lbjudge.py", "scan_stage_call_sites",
        "扫描器自身；它调用的就是 STAGE_CALL_SITES 里的入口",
    ),
    (
        "lbjudge.py", "assert_unsupported_premise_raises",
        "验证 pathway=True 抛异常的辅助函数（走同一张表）",
    ),
]

#: 勘误007（Q1 答复）：测试文件豁免必须【逐文件名】列出，不得按模式。
#:
#: ⚠ 上一版是 `rel.startswith("afterglow_a/prototype/test_")` ——
#:   那是【按模式】放行。Mion 2026-11-28 §一 指出：
#:     新增一个测试文件会自动被放行，而没人看过它。
#:     ⇒ 那是「未登记」的另一种形态，与 E-22-3「已登记 4 个 ≠ 只有 4 个」同源。
#: ⇒ 改成逐文件名列表：新文件出现时清单不变 ⇒ T-11 红 ⇒ 必须有人来判断。
#:
#: ⚠ 本表每条都必须【实际被扫描命中】才有资格留在这里（T-11 ⑥b）。
#:   我第一版放了两条，第二条（变异脚本）其实是过期的 ——
#:   变异脚本用 setattr 替换函数对象，从不写 `judge_mechanism(` 字面调用。
#:   ⇒ 被 ⑥b 抓到并删除。这就是「过期豁免」的形状：它不起作用，
#:     却让读的人以为这里有个需要豁免的调用点。
TEST_FILE_EXEMPTIONS: List[Tuple[str, str]] = [
    ("afterglow_a/prototype/test_blayer_batch1.py",
     "用登记入口的行为做断言，不是新增生产调用点"),
]


def scan_judge_mechanism_calls(repo_root: Optional[str] = None
                               ) -> List[Tuple[str, int, str]]:
    """勘误006 E-25-1：用 AST 扫全仓 `judge_mechanism(` 的调用点。

    返回 [(相对路径, 行号, 所在函数名)]
    ⚠ 不用文本 grep —— grep 分不清注释、字符串与真实调用（E-26 的同一教训）。
    ⚠ 只扫本仓 .py 文件；不扫虚拟环境与 reports。
    """
    import ast as _ast

    if repo_root is None:
        # lbjudge.py 位于 <root>/afterglow_a/prototype/
        repo_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    skip_dirs = {".git", "__pycache__", "node_modules", "reports",
                 ".venv", "venv", "2.6", "models"}
    hits: List[Tuple[str, int, str]] = []

    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, repo_root).replace("\\", "/")
            try:
                with io.open(full, encoding="utf-8") as fh:
                    tree = _ast.parse(fh.read(), filename=full)
            except (SyntaxError, UnicodeDecodeError):
                # 无法解析的文件不参与比对；单独登记，不静默吞
                hits.append((rel, -1, "<UNPARSEABLE>"))
                continue

            # 建立 节点 → 所在函数 的映射
            owner: Dict[int, str] = {}

            def _walk(node, current="<module>"):
                for child in _ast.iter_child_nodes(node):
                    nxt = current
                    if isinstance(child, (_ast.FunctionDef,
                                          _ast.AsyncFunctionDef)):
                        nxt = child.name
                    owner[id(child)] = nxt
                    _walk(child, nxt)

            _walk(tree)
            for node in _ast.walk(tree):
                if not isinstance(node, _ast.Call):
                    continue
                f = node.func
                name = None
                if isinstance(f, _ast.Name):
                    name = f.id
                elif isinstance(f, _ast.Attribute):
                    name = f.attr
                if name == "judge_mechanism":
                    hits.append((rel, node.lineno,
                                 owner.get(id(node), "?")))
    return hits


def check_call_site_coverage(repo_root: Optional[str] = None
                             ) -> Dict[str, Any]:
    """勘误006 E-25-1：AST 调用点 vs STAGE_CALL_SITES 逐项比对。

    ⚠ 上一版这一半是【纪律】（"代码评审必须同时改清单"）。
      本函数把它变成【机制】：多一个调用点就红。

    返回 { ok, hits, missing_from_registry, exemptions_applied }
    """
    hits = scan_judge_mechanism_calls(repo_root)
    registered_funcs = {name for name, _k, _w in STAGE_CALL_SITES}

    # 勘误007：测试文件豁免必须【逐文件名】，不得按模式
    test_exempt_paths = {p for p, _why in TEST_FILE_EXEMPTIONS}

    exemptions_applied = []
    missing = []
    for rel, lineno, func in hits:
        # 定义处、扫描器自身、辅助验证函数 ⇒ 显式豁免（E-25-2）
        exempted = any(
            rel.endswith(ef) and (func == en or func == "?")
            for ef, en, _why in CALL_SITE_EXEMPTIONS
        )
        if exempted:
            exemptions_applied.append((rel, lineno, func))
            continue
        # 勘误007：测试文件按【逐文件名】放行（不是按 test_ 前缀）
        if rel in test_exempt_paths:
            continue
        missing.append((rel, lineno, func))

    return {
        "ok": not missing,
        "hits": hits,
        "missing_from_registry": missing,
        "exemptions_applied": exemptions_applied,
        "test_exemptions": sorted(test_exempt_paths),
        "registered_functions": sorted(registered_funcs),
    }


# ============================================================ A 层条款 → 断言映射

CLAUSE_MAP: List[Tuple[str, str, str]] = [
    ("B3-SPLIT", "B3 拆成 OBS 与 CLAIM，不混", "v0.4 §4.2"),
    ("B3-TABLE", "判定表五行不跳步", "v0.4 §4.2"),
    ("D-1", "delta=null ⇔ readout_valid=false", "v0.4 §4.3 D-1"),
    ("D-2", "null 不参与数值比较", "v0.4 §4.3 D-2"),
    ("D-3", "readout_valid 判定在 delta 之前", "v0.4 §4.3 D-3"),
    ("EXCL-3", "EXCLUDED 三条同时成立才算", "v0.4 §4.4"),
    ("EXCL-NOT-RUN", "「对照跑过」≠「排除成功」", "v0.4 §4.4"),
    ("E-18-1", "清单为空 ⇒ EXCLUDED=INDETERMINATE",
     "勘误004 E-18-1"),
    ("E-18-3", "空列表永不产生 TRUE（三态补齐）", "勘误004 E-18-3"),
    ("E-21-1", "双向不变量：EXCLUDED is None ⇔ INDETERMINATE is True",
     "勘误005 E-21-1"),
    ("E-21-2", "本层内不得布尔化消费 EXCLUDED（AST 检查）",
     "勘误005 E-21-2 + 勘误006 E-26-1"),
    ("E-24-1", "EXCLUDED 三字段编码：excluded / excluded_undetermined / reason",
     "勘误006 E-24-1"),
    ("E-24-2", "三字段同时成立（不得两两）", "勘误006 E-24-2"),
    ("E-24-3", "两种判不出措辞分开", "勘误006 E-24-3"),
    ("E-24-4", "三字段编码设上限，不许加第四个", "勘误006 E-24-4"),
    ("E-25-1", "AST 扫调用点 vs 登记表逐项比对（覆盖从纪律变机制）",
     "勘误006 E-25-1"),
    ("E-25-2", "豁免必须显式且写明理由", "勘误006 E-25-2"),
    ("E-26-1", "AST 取代 grep（文本层 vs 语法层）", "勘误006 E-26-1"),
    ("E-26-2", "别名化消费记 NOT_CHECKED_E21", "勘误006 E-26-2"),
    ("E-26-3", "只许写「本层不误用」，不许写「已防止误用」",
     "勘误006 E-26-3"),
    ("ORDER-4", "四步顺序不许跳", "v0.4 §4.5"),
    ("TEXT-STATE", "文本干预与状态干预分开", "v0.4 §4.6"),
    ("E-16-1", "INDETERMINATE 返回值必须含 scope 三项", "v0.4 §4.7"),
    ("E-16-2", "scope 三项不全按实现错误处理", "v0.4 §4.7"),
    ("MECH-DETECTED", "DETECTED 仅在通路受控时可用", "v0.4 §六"),
    ("E-19-1", "DETECTED 保留在枚举里（不删除）", "勘误004 E-19-1"),
    ("E-22-1", "pathway=True ⇒ 抛 UnsupportedPremise（不是 ValueError）",
     "勘误005 E-22-1"),
    ("E-22-2", "入口清单显式登记 + 逐个断言抛同一异常", "勘误005 E-22-2"),
    ("E-22-3", "穷尽性依据：标 PARTIAL_FOR_REGISTERED_ENTRIES",
     "勘误005 E-22-3(b)"),
]

#: v0.6 分类（Mion 8c21e9b）：NOT_CHECKED 与 UNDECIDABLE 必须分开
#:
#:   NOT_CHECKED  关于【本层】的陈述：这层没查什么。
#:                主语是【我们】—— 一个范围选择，
#:                换一层 / 换一个工具就可能查得了。
#:   UNDECIDABLE  关于【这件事】的陈述：在本层可用的手段下判不出。
#:                主语是【这件事】—— 一个认识论边界，
#:                换工具也未必有用，因为区分依据不存在。
#:
#: ⚠ 混在一个词里的后果：
#:   把 UNDECIDABLE 记成 NOT_CHECKED ⇒ 下一个人以为「加个检查就能解决」。
#:   把 NOT_CHECKED 记成 UNDECIDABLE ⇒ 下一个人以为「本来就判不出」，变成免责。
NOT_CHECKED: List[Tuple[str, str]] = [
    ("归属性", "只检出存在性，不检出「是哪一条」（v0.6 §六）"),
    ("真实历史", "只用合成夹具；未读取任何真实角色历史"),
    ("B1/B2", "被保存 / 被检索不在本层；本层只判 B3/B4/MECH"),
    ("别名化消费 E-21-2", NOT_CHECKED_E21),
    ("EXCLUDED 由调用方提供",
     "凌翼 R1 §二 边界②：judge_impact() 接受调用方传入的 EXCLUDED。"
     "合成夹具可人为给 EXCLUDED=True 从而触发 B4=ESTABLISHED ——"
     "这只能证明【判定分支可触发】，"
     "不能证明【真实世界的替代解释已被排除】。"),
]

#: 判不出（认识论边界）—— 不是「没查」，是「查了也分不出」
UNDECIDABLE: List[Tuple[str, str]] = [
    ("真实通路是否受控",
     "UNTESTABLE-1：通路能否禁干净，本阶段不可验。"
     "⇒ 换工具也未必有用：没有「通路已受控」的判定依据。"),
]

#: v0.5 E-28：三处必须分开，不得混算
#:     NOT_CHECKED  能力边界（做不到）
#:     OPEN         已知未修（见 afterglow_design/OPEN条目登记表.md）
#:     WITHDRAWN    误登记已撤销（曾经以为做不到，后被机制覆盖）
#: ⇒ 混在一起会让「未修数」失去分母意义 ——
#:   与「被蕴含的断言混进通过数」是同一个病。

#: v0.5 E-28：撤销记录（单独一处）
#: 格式：(原条目名, 为什么撤销, 被什么覆盖)
#:
#: ⚠ 留痕理由：删除本身是一个决定。
#:   不留痕的话，下一次有人会重新加回来 ——
#:   因为它看起来「显然该在 NOT_CHECKED 里」。
#: ⚠ 不得写进 OPEN：OPEN 的语义是「已知未修」，
#:   把 CLOSED 混进去，「未修数」就失去分母意义。
#:
#: ⚠⚠ Mion 2026-11-29（115396b）裁定 (c)：一处生成，另一处不得手写。
#:    · 主键 = 【原条目名】，不是编号
#:      理由：编号是【位置】的标识，不是【对象】的标识。
#:            撤掉一条后编号会留洞，补洞的两种方式（重排 / 复用）
#:            都会让旧记录指向错的对象 —— 那是「一个字段装两层事实」。
#:    · 编号（WITHDRAWN-1）只作显示用，不进代码常量。
#:    · afterglow_design/OPEN条目登记表.md §撤销记录【不得手写】，
#:      由 render_withdrawn_markdown() 生成。
#:      ⇒ 字符串搜索桥接【不认可】：搜索命中证明的是「包含了这个串」，
#:        证明不了「两边写的是同一条」。
#:        少一个空格仍会命中，而它已经是两个不同的字符串。
WITHDRAWN: List[Tuple[str, str, str]] = [
    (
        "SCAN 表外的新调用点",
        "原文自己写着「E-25-1 已用 AST 扫全仓并逐项比对 ⇒ 新增调用点会红」"
        "——它不是未检查项，是已覆盖项。留在 NOT_CHECKED 里名实不符："
        "让一个已覆盖的东西占据一个未覆盖的位置，真出现新缺口也看不出多了一条。",
        "E-25-1（AST 扫全仓 vs STAGE_CALL_SITES 逐项比对）+ T-11",
    ),
]


#: 登记表里撤销记录的起止标记（生成器与校验器共用同一对常量）
WITHDRAWN_BEGIN = "<!-- BEGIN:WITHDRAWN (generated, do not edit) -->"
WITHDRAWN_END = "<!-- END:WITHDRAWN -->"


def render_withdrawn_markdown() -> str:
    """v0.5 E-28 / Mion 115396b：登记表里的撤销记录由本函数【生成】。

    ⚠ 一处生成，另一处不得手写。
      ⇒ 登记表里那块区间由本函数产出并写回；
        人不得直接编辑那两块标记之间的内容。
      ⇒ 编号只是显示用的序号（WITHDRAWN-n），不进代码常量。

    输出形如：
        ### WITHDRAWN-1 · `SCAN 表外的新调用点`
        - 为什么撤销：...
        - 被什么覆盖：...
    """
    lines = [WITHDRAWN_BEGIN, ""]
    for i, (name, why, covered_by) in enumerate(WITHDRAWN, 1):
        lines.append("### WITHDRAWN-%d · `%s`" % (i, name))
        lines.append("")
        lines.append("- **为什么撤销**：%s" % why)
        lines.append("- **被什么覆盖**：%s" % covered_by)
        lines.append("")
    lines.append(WITHDRAWN_END)
    return "\n".join(lines) + "\n"


def check_e21_invariant(result: Dict[str, Any]) -> None:
    """勘误005 E-21-1 + 勘误006 E-24-2：三字段同时成立的不变量。

    E-21-1（两字段，本版仍保留）：
        EXCLUDED is None          ⇔  INDETERMINATE is True
        EXCLUDED in {True, False}  ⇒  INDETERMINATE is False

    E-24-2（三字段，本版加强）：
        excluded is None
          ⇔  excluded_undetermined is True
          ⇔  reason ∈ UNDETERMINED_REASONS
        ⇒ 不得两两成立而第三项不成立。

    ⚠ 为什么必须【双向】且【三者同时】：
      单向（None ⇒ flag=True）允许 flag=True 而 value=False 的坏状态存在。
      两两成立允许「excluded is None 且 undetermined=True，但 reason 写着
      一个"已排除"的原因」这种自相矛盾存在 —— 那时读的人不知道信哪个。

    ⚠ 勘误006 E-24-4：三字段表达同一件事，本阶段接受但设上限。
      若将来要加第四个字段表达同一件事，说明形状该换 —— 不许继续加。
    """
    value = result.get("EXCLUDED")
    undetermined = result.get("excluded_undetermined")
    reason = result.get("reason")

    # ①a v0.6 裁定③：已删字段不得静默存在
    #   ⚠ 即使它已不在必需字段里，
    #     带着它的结果也不能通过 ——
    #     否则「删了但没真删」会一直潜伏。
    if "INDETERMINATE" in result:
        raise ValueError(
            "v0.6 裁定③ violated: excluded 结果不得再带 "
            "INDETERMINATE 字段（已删：与 excluded_undetermined 恒等）")

    # ① 必须是三态之一，不是别的
    #   ⚠ v0.6：INDETERMINATE 字段已删（恒等冗余），
    #     所以这里只校两项。
    if value not in (True, False, None):
        raise ValueError(
            "E-21-1 violated: EXCLUDED 必须 ∈ {True, False, None}，实测 %r"
            % (value,))
    if not isinstance(undetermined, bool):
        raise ValueError(
            "E-24-2 violated: excluded_undetermined 必须是 bool，实测 %r"
            % (undetermined,))

    # ② E-24-2：EXCLUDED is None ⇔ excluded_undetermined
    is_none = (value is None)
    if is_none != undetermined:
        raise ValueError(
            "E-24-2 violated：EXCLUDED is None=%r 但 "
            "excluded_undetermined=%r；两者必须同时成立"
            % (is_none, undetermined))

    # ④ E-24-2：reason 也必须同时（判不出 ↔ reason 属于判不出的原因集）
    reason_in_undetermined = (reason in UNDETERMINED_REASONS)
    if is_none != reason_in_undetermined:
        raise ValueError(
            "E-24-2 violated：EXCLUDED is None=%r 但 reason=%r"
            "（是否属于判不出原因集=%r）；两者必须同时成立"
            % (is_none, reason, reason_in_undetermined))


#: E-24-3：两种「判不出」在报告里的措辞必须分开。
UNDETERMINED_WORDING = {
    # 没登记 ⇒ 「该夹具未登记任何替代解释，因此无法判定是否已排除」
    "NO_ALTERNATIVES_REGISTERED":
        "该夹具未登记任何替代解释，因此无法判定是否已排除",
    # 没排干净 ⇒ 「已登记的解释中尚有 N 条未排除」
    #   ⚠ 这条不是「判不出」的 reason（它对应 EXCLUDED=False），
    #     单独登记以防两种措辞被合并。
    "ALTERNATIVES_NOT_ALL_EXCLUDED":
        "已登记的解释中尚有 {n} 条未排除",
}


def wording_for(reason: str, n_unexcluded: int = 0) -> str:
    """E-24-3：按 reason 给出【分开的】措辞。

    ⚠ 合并措辞会让「我们没想到」（没登记）与
      「我们想到了但没排掉」（没排干净）变成同一句话 ——
      而它们的补救方式完全不同。
    """
    tpl = UNDETERMINED_WORDING.get(reason)
    if tpl is None:
        raise KeyError("E-24-3: reason %r 没有登记措辞" % (reason,))
    return tpl.format(n=n_unexcluded)


def describe() -> Dict[str, Any]:
    return {
        "binding": [
            "30474f4 (v0.6) blob a84e1f75…",
        ],
        "authorization": {
            "r1": "CLOSED_LIMITED_SCOPE（凌翼 2026-11-29，固定点 9e695e76）",
            "minimal_judgement_layer": "AUTHORIZED_SYNTHETIC_ONLY",
            "b_layer_test_support": "ACCEPTED_LIMITED",
            "b_layer_full_validation": "NOT_ESTABLISHED",
        },
        "fields_implemented": [
            "B3-OBS{delta,delivered,readout_valid}",
            "B3-CLAIM", "B4", "MECH", "EXCLUDED", "scope",
        ],
        "clause_map": CLAUSE_MAP,
        "not_checked": NOT_CHECKED,
        "undecidable": UNDECIDABLE,
        "mech_detected_reachable_in_this_stage": False,
        "mech_detected_enforcement": "E-22-1：pathway=True 抛 UnsupportedPremise",
        "mech_detected_assertion": "test_blayer_batch1.py::t8 / t9",
        "coverage": COVERAGE,
        "coverage_how_miss_is_found": COVERAGE_HOW_MISS_IS_FOUND,
        "excluded_empty_list": "INDETERMINATE（勘误004 E-18-1）",
        "excluded_shape": ("excluded ∈ {True,False,None} + excluded_undetermined: bool"
                           " + reason（勘误006 E-24-1）"),
        "excluded_invariant": ("E-21-1 双向 + E-24-2 三者同时："
                               "None ⇔ undetermined=True ⇔ reason ∈ 判不出原因集"),
        "three_field_encoding": THREE_FIELD_ENCODING,
        "not_checked_e21": NOT_CHECKED_E21,
        "call_site_coverage": "E-25-1 AST 扫全仓 judge_mechanism( vs 登记表",
    }
