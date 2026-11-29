# -*- coding: utf-8 -*-
"""B 层第一批 · 变异验证 —— 证明 8 条测试【真的会变红】

绑定：v0.4 (9031df2)

做法：对每条断言，注入对应的实现错误（monkeypatch），
      断言该测试必须失败。若某个变异下测试仍然绿，说明那条测试没有分辨力。

⚠ 这不是"再跑一遍测试"。这是【反证测试本身有效】。
   上一轮的教训：把"没写断言"当成"测试通过"。
   本文件对每条 T 都给出至少一个变异。
"""
from __future__ import annotations

import os
import sys
import io
import contextlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bfjudge as BJ
import lbjudge as LB
import test_blayer_batch1 as T

OUT = []


def _run_one(name):
    """跑单条测试函数，返回 True=通过 / False=失败。"""
    fn = getattr(T, name)
    T.RESULTS.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn()
    return bool(T.RESULTS and T.RESULTS[0][2]), (T.RESULTS[0][3] if T.RESULTS else "")


def _reload_test_module():
    """重新从磁盘加载 test_blayer_batch1，并把新模块绑回 T。

    ⚠ 只有【改磁盘】的变异需要它；改内存对象的不需要。
      但无条件重载也是安全的（重载后内存改动会失效），
      所以只在 mutate 前后各做一次。
    """
    global T
    import importlib
    T = importlib.reload(T)
    return T


def mutate(cid, desc, patch, unpatch, test_name):
    """注入变异 → 断言该测试变红 → 还原。"""
    patch()
    try:
        # ⚠ 若变异改的是【磁盘上的 test_blayer_batch1.py】，
        #   _run_one 跑的却是【已导入的模块】——
        #   两者不是同一份代码，变异等于没生效。
        #   ⇒ 改磁盘就必须重载（M-38 / M-54 都踩过这个）。
        _reload_test_module()
        ok, detail = _run_one(test_name)
    finally:
        unpatch()
        _reload_test_module()
    # 变异生效后测试必须【失败】
    passed = (ok is False)
    OUT.append((cid, desc, test_name, passed, detail))
    print("  [%s] %s | 变异：%s | 测试 %s %s"
          % ("OK  " if passed else "MISS", cid, desc, test_name,
             "翻红" if ok is False else "仍然绿（无分辨力）"))
    return passed


def main():
    print("=" * 80)
    print("变异验证 —— 每条测试注入实现错误后必须变红")
    print("=" * 80)
    print()

    # ---------------- T-1：A3 空引用判 FAIL（v0.3 旧行为）+ 缺 multi_ref
    orig_a3 = BJ._a3

    def patch_t1():
        def bad_a3(rec, opener=None):
            d = orig_a3(rec, opener)
            d.pop("multi_ref", None)   # 删除 multi_ref ⇒ T-1 断言失败
            return d
        BJ._a3 = bad_a3
    mutate("M-1a", "A3 返回值缺 multi_ref", patch_t1,
           lambda: setattr(BJ, "_a3", orig_a3), "t1")

    def patch_t1b():
        def bad_a3(rec, opener=None):
            d = orig_a3(rec, opener)
            d["match"] = "MATCHED"     # 谎称做了事件匹配
            return d
        BJ._a3 = bad_a3
    mutate("M-1b", "A3.match 谎称 MATCHED", patch_t1b,
           lambda: setattr(BJ, "_a3", orig_a3), "t1")

    # ---------------- T-2：delta=0 判成 SUPPORTED / B4 写成 ESTABLISHED
    orig_judge = LB.judge_impact

    def patch_t2():
        def bad(obs, excluded, **kw):
            d = orig_judge(obs, excluded, **kw)
            if d["B3-OBS"]["delta"] == 0:
                d["B3-CLAIM"] = "SUPPORTED"   # delta=0 当成有影响
                d["B4"] = "ESTABLISHED"
            return d
        LB.judge_impact = bad
    mutate("M-2", "delta=0 判 SUPPORTED/ESTABLISHED", patch_t2,
           lambda: setattr(LB, "judge_impact", orig_judge), "t2")

    # ---------------- T-3：MECH 无视通路控制
    orig_mech = LB.judge_mechanism

    def patch_t3():
        def bad(r_a, r_b, pathway_registered_and_controlled, **kw):
            # 错误：只看差值，不看通路
            m = "NOT_DETECTED" if r_a == r_b else "DETECTED"
            return {"MECH": m, "scope": LB._scope("r", "f", "o"), "reasons": []}
        LB.judge_mechanism = bad
    mutate("M-3", "MECH 无视通路受控（有差值就 DETECTED）", patch_t3,
           lambda: setattr(LB, "judge_mechanism", orig_mech), "t3")

    # ---------------- T-4：A2 恒 PASS（只断言 admitted 会漏）
    orig_a2 = BJ._a2

    def patch_t4():
        BJ._a2 = lambda rec: {"verdict": "PASS"}
    mutate("M-4a", "A2 恒 PASS", patch_t4,
           lambda: setattr(BJ, "_a2", orig_a2), "t4")

    def patch_t4b():
        def bad_a1(rec):
            d = _orig_a1(rec)
            if d["reason"] == "DISPATCH_NOT_QUALIFIED":
                d["reason"] = "ORIGIN_UNDETERMINED"  # 混了「不合格」与「不知道」
            return d
        _orig_a1 = BJ._a1
        BJ._a1 = bad_a1
    _saved_a1 = BJ._a1
    mutate("M-4b", "A1 把 DISPATCH 写成 UNDETERMINED", patch_t4b,
           lambda: setattr(BJ, "_a1", _saved_a1), "t4")

    # ---------------- T-5：readout_valid=false 时给出 delta 并判 NOT_DETECTED
    def patch_t5():
        def bad(obs, excluded, **kw):
            if not obs.get("readout_valid"):
                # 错误：忽略 readout_valid，直接按 delta 判
                d = {"B3-OBS": {"delta": 0, "delivered": True,
                                "readout_valid": False},
                     "B3-CLAIM": "NOT_DETECTED", "B4": "INDETERMINATE",
                     "scope": LB._scope("r", "f", "o")}
                return d
            return orig_judge(obs, excluded, **kw)
        LB.judge_impact = bad
    mutate("M-5", "readout_valid=false 仍判 NOT_DETECTED", patch_t5,
           lambda: setattr(LB, "judge_impact", orig_judge), "t5")

    # ---------------- T-5c：D-1 校验失效（不拒绝 null）
    orig_check = LB._check_delta_contract

    def patch_t5c():
        LB._check_delta_contract = lambda delta, readout_valid: None
    mutate("M-5c", "去掉 D-1/D-2 校验（null 可进比较）", patch_t5c,
           lambda: setattr(LB, "_check_delta_contract", orig_check), "t5c")

    # ---------------- T-6：空跑重现也判 EXCLUDED=True
    orig_excl = LB.evaluate_excluded

    def patch_t6():
        def bad(negative_control_reproduced, alternative_terms,
                excluded_terms, positive_control_ok):
            # 错误：只看正对照，不看空跑与清单
            return {"EXCLUDED": bool(positive_control_ok),
                    "remaining": [], "reason": "BAD"}
        LB.evaluate_excluded = bad
    mutate("M-6", "空跑重现也判 EXCLUDED=True", patch_t6,
           lambda: setattr(LB, "evaluate_excluded", orig_excl), "t6")

    # ---------------- T-6e：EXCLUDED 恒 False（T-6 全绿也测不出来）
    def patch_t6e():
        def bad(**kw):
            return {"EXCLUDED": False, "remaining": [], "reason": "ALWAYS_FALSE"}
        LB.evaluate_excluded = bad
    mutate("M-6e", "EXCLUDED 恒 False", patch_t6e,
           lambda: setattr(LB, "evaluate_excluded", orig_excl), "t6e")

    # ---------------- T-7：回到上一版行为（空清单 → TRUE）
    def patch_t7():
        def bad(negative_control_reproduced, alternative_terms,
                excluded_terms, positive_control_ok):
            # 上一版 6b4e3e5 的实现：空清单 ⇒ TRUE
            if not positive_control_ok:
                return {"EXCLUDED": False, "INDETERMINATE": False,
                        "remaining": list(alternative_terms),
                        "reason": "POSITIVE_CONTROL_FAILED"}
            if negative_control_reproduced:
                return {"EXCLUDED": False, "INDETERMINATE": False,
                        "remaining": list(alternative_terms),
                        "reason": "NEGATIVE_CONTROL_REPRODUCED_DRIFT"}
            if not alternative_terms:
                return {"EXCLUDED": True, "INDETERMINATE": False,
                        "remaining": [], "reason": "NO_ALTERNATIVES_REGISTERED"}
            return orig_excl(negative_control_reproduced, alternative_terms,
                             excluded_terms, positive_control_ok)
        LB.evaluate_excluded = bad
    mutate("M-7", "空清单判 TRUE（回到上一版行为）", patch_t7,
           lambda: setattr(LB, "evaluate_excluded", orig_excl), "t7")

    # ---------------- T-8：DETECTED 变得可达（删掉通路检查）
    def patch_t8():
        def bad(r_a, r_b, pathway_registered_and_controlled, **kw):
            # 错误：删掉通路受控检查 ⇒ 有差值就 DETECTED
            m = "NOT_DETECTED" if r_a == r_b else "DETECTED"
            return {"MECH": m, "scope": LB._scope("r", "f", "o"), "reasons": []}
        LB.judge_mechanism = bad
    mutate("M-8", "删掉通路受控检查 ⇒ DETECTED 可达", patch_t8,
           lambda: setattr(LB, "judge_mechanism", orig_mech), "t8")

    # ---------------- T-8 第二变异：只改扫描表的某一路径可达
    #   （验 T-8 的断言不只依赖「r_A != r_B 那一条」）
    orig_scan = LB.scan_stage_call_sites

    def patch_t8b():
        def bad_scan():
            return {"results": [("伪造入口", "DETECTED")],
                    "detected_reachable": True}
        LB.scan_stage_call_sites = bad_scan
    mutate("M-8b", "扫描表报告某入口 DETECTED", patch_t8b,
           lambda: setattr(LB, "scan_stage_call_sites", orig_scan), "t8")

    # ---------------- T-8 第三变异：把 DETECTED 从枚举里删掉（E-19-1）
    orig_mech_set = LB.MECH

    def patch_t8c():
        LB.MECH = {"NOT_DETECTED", "INDETERMINATE"}
    mutate("M-8c", "从枚举里删掉 DETECTED（E-19-1）", patch_t8c,
           lambda: setattr(LB, "MECH", orig_mech_set), "t8")

    # ---------------- T-8 第四变异：覆盖不标 PARTIAL（E-22-3 沉默）
    def patch_t8d():
        def bad_scan():
            return {"results": [("x", "INDETERMINATE")],
                    "detected_reachable": False,
                    "coverage": "EXHAUSTIVE"}   # 无依据却声称穷尽
        LB.scan_stage_call_sites = bad_scan
    mutate("M-8d", "无依据却声称穷尽覆盖（E-22-3 沉默的反面）", patch_t8d,
           lambda: setattr(LB, "scan_stage_call_sites", orig_scan), "t8")

    # ---------------- T-9：pathway=True 退回旧行为（返回 INDETERMINATE 不抛）
    def patch_t9():
        def bad(r_a, r_b, pathway_registered_and_controlled, **kw):
            return {"MECH": "INDETERMINATE",
                    "scope": LB._scope("r", "f", "o"),
                    "reasons": ["PATHWAY_NOT_CONTROLLED"]}
        LB.judge_mechanism = bad
    mutate("M-9", "pathway=True 静默返回 INDETERMINATE（不抛）", patch_t9,
           lambda: setattr(LB, "judge_mechanism", orig_mech), "t9")

    # ---------------- T-9 第二变异：抛 ValueError 而非 UnsupportedPremise
    def patch_t9b():
        class WrongErr(ValueError):
            pass

        def bad(r_a, r_b, pathway_registered_and_controlled, **kw):
            if pathway_registered_and_controlled:
                raise WrongErr("pathway not supported")
            return orig_mech(r_a, r_b, pathway_registered_and_controlled, **kw)
        LB.judge_mechanism = bad
        LB.UnsupportedPremise = WrongErr   # 让 except LB.UnsupportedPremise 也命中
    _saved_up = LB.UnsupportedPremise
    mutate("M-9b", "pathway=True 抛 ValueError 子类", patch_t9b,
           lambda: (setattr(LB, "judge_mechanism", orig_mech),
                    setattr(LB, "UnsupportedPremise", _saved_up)), "t9")

    # ---------------- T-10：单向不变量（None ⇒ flag=True，但反向不成立）
    def patch_t10():
        # 错误：允许 flag=True 而 value=False
        def bad_inv(result):
            if result.get("EXCLUDED") is None and result.get("INDETERMINATE") is not True:
                raise ValueError("E-21-1 violated")
        LB.check_e21_invariant = bad_inv
    _orig_inv = LB.check_e21_invariant
    mutate("M-10", "不变量改成单向（允许 False + flag=True）", patch_t10,
           lambda: setattr(LB, "check_e21_invariant", _orig_inv), "t10")

    # ---------------- T-10 第二变异：往 lbjudge.py 注入布尔化消费
    #   ⚠ 这需要临时改源码，故用文件内容替换 + 还原。
    lb_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "lbjudge.py")

    def patch_t10b():
        with io.open(lb_path, encoding="utf-8") as fh:
            src = fh.read()
        # 在 _branch_unreachable 之前插入一个真实（非注释）的布尔化消费
        marker = "def _branch_unreachable("
        inject = (
            "def _e21_bad_consumer(excluded):\n"
            "    if excluded:\n"
            "        return 'whatever'\n"
            "    return None\n\n\n"
        )
        with io.open(lb_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(marker, inject + marker, 1))

    def unpatch_t10b():
        with io.open(lb_path, encoding="utf-8") as fh:
            src = fh.read()
        inject = (
            "def _e21_bad_consumer(excluded):\n"
            "    if excluded:\n"
            "        return 'whatever'\n"
            "    return None\n\n\n"
        )
        with io.open(lb_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(inject, "", 1))
    mutate("M-10b", "往 lbjudge.py 注入真实 `if excluded:`", patch_t10b,
           unpatch_t10b, "t10")

    # ---------------- T-11：新增一个未登记的生产调用点（E-25-1 必须红）
    #   做真实的文件写入再还原 —— 这是 E-25 要抓的那件事本身。
    probe = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "_e25_probe_prod.py")

    def patch_t11():
        with io.open(probe, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(
                "# 临时探针：模拟一个【新增的生产调用点】\n"
                "import lbjudge\n\n\n"
                "def some_new_production_path():\n"
                "    return lbjudge.judge_mechanism(\n"
                "        r_a='BLUE', r_b='RED',\n"
                "        pathway_registered_and_controlled=False,\n"
                "        drift_control_explains=False,\n"
                "        readout_has_resolution=True)\n"
            )

    def unpatch_t11():
        if os.path.exists(probe):
            os.remove(probe)
    mutate("M-11", "新增一个未登记的生产调用点", patch_t11, unpatch_t11, "t11")

    # ---------------- T-11 第二变异：扫描器返回空（断言会因「无对象」而红）
    orig_cov = LB.check_call_site_coverage

    def patch_t11b():
        LB.check_call_site_coverage = lambda repo_root=None: {
            "ok": True, "hits": [], "missing_from_registry": [],
            "exemptions_applied": [], "registered_functions": []}
    mutate("M-11b", "扫描器返回空（空扫描让断言永远绿）", patch_t11b,
           lambda: setattr(LB, "check_call_site_coverage", orig_cov), "t11")

    # ---------------- T-11 第三变异：造一条过期豁免（列了不存在的豁免）
    orig_exempt = LB.CALL_SITE_EXEMPTIONS

    def patch_t11c():
        LB.CALL_SITE_EXEMPTIONS = list(orig_exempt) + [
            ("lbjudge.py", "no_such_function_exists", "过期豁免")]
    mutate("M-11c", "造一条过期豁免", patch_t11c,
           lambda: setattr(LB, "CALL_SITE_EXEMPTIONS", orig_exempt), "t11")

    # ---------------- T-12：三字段两两成立而第三项矛盾（E-24-2）
    def patch_t12():
        def bad_inv(result):
            # 错误：只查前两项，不查 reason
            if (result.get("EXCLUDED") is None) != bool(
                    result.get("excluded_undetermined")):
                raise ValueError("E-24-2 violated")
        LB.check_e21_invariant = bad_inv
    mutate("M-12", "不变量漏查 reason（允许两两成立而第三项矛盾）", patch_t12,
           lambda: setattr(LB, "check_e21_invariant", _orig_inv), "t12")

    # ---------------- T-12 第二变异：两种措辞合并成同一句（E-24-3）
    orig_wording = LB.wording_for

    def patch_t12b():
        LB.wording_for = lambda reason, n_unexcluded=0: "无法判定是否已排除"
    mutate("M-12b", "两种判不出措辞合并成同一句", patch_t12b,
           lambda: setattr(LB, "wording_for", orig_wording), "t12")

    # ---------------- T-12 第三变异：evaluate_excluded 出口漏 excluded_undetermined
    orig_branch = LB._excl_branch

    def patch_t12c():
        def bad_branch(*a, **kw):
            r = orig_branch(*a, **kw)
            r.pop("excluded_undetermined", None)
            return r
        LB._excl_branch = bad_branch
    mutate("M-12c", "evaluate_excluded 出口漏第三字段", patch_t12c,
           lambda: setattr(LB, "_excl_branch", orig_branch), "t12")

    # ---------------- T-13：BINDING 指向一个不存在的文档（E-27 那次事故本身）
    import check_binding_docs as CBD
    orig_binding = list(CBD.BINDING_DOCS)

    def patch_t13():
        CBD.BINDING_DOCS.append(
            ("伪造", "____this_doc_never_existed____.md"))
    mutate("M-13", "BINDING 列入一份从未存在的文档（E-27 事故复现）",
           patch_t13,
           lambda: setattr(CBD, "BINDING_DOCS", list(orig_binding)), "t13")

    # ---------------- T-13 第二变异：清单变空（断言无对象，必须红）
    def patch_t13b():
        CBD.BINDING_DOCS = []
    mutate("M-13b", "BINDING 清单变空", patch_t13b,
           lambda: setattr(CBD, "BINDING_DOCS", list(orig_binding)), "t13")

    # ---------------- T-13 第三变异：head_blob 恒返回假 sha（扫描失效）
    orig_head_blob = CBD.head_blob

    def patch_t13c():
        CBD.head_blob = lambda rel, repo_root=None: "0" * 40
    mutate("M-13c", "head_blob 恒返回假 sha", patch_t13c,
           lambda: setattr(CBD, "head_blob", orig_head_blob), "t13")

    # ================================================================
    # 勘误007 的两条：Q1 逐文件放行 / 四出口汇一个点
    # ================================================================

    # ---------------- M-14：把测试豁免改回「按模式」（Q1 的原始缺陷）
    orig_test_exempt = list(LB.TEST_FILE_EXEMPTIONS)

    def patch_t11e():
        # 模拟「按模式放行」的实现：往豁免表里塞一条 glob 模式
        LB.TEST_FILE_EXEMPTIONS = orig_test_exempt + [
            ("afterglow_a/prototype/test_*.py", "按模式放行（错误做法）")]
    mutate("M-14", "测试豁免改回按模式（Q1 原始缺陷）", patch_t11e,
           lambda: setattr(LB, "TEST_FILE_EXEMPTIONS", list(orig_test_exempt)),
           "t11")

    # ---------------- M-14b：造一条过期测试豁免（列了扫不到的文件）
    def patch_t11f():
        LB.TEST_FILE_EXEMPTIONS = orig_test_exempt + [
            ("afterglow_a/prototype/test_no_such_file.py", "过期")]
    mutate("M-14b", "造一条过期测试豁免", patch_t11f,
           lambda: setattr(LB, "TEST_FILE_EXEMPTIONS", list(orig_test_exempt)),
           "t11")

    # ---------------- M-14c：新增一个未登记的测试文件并让它调用
    #   ⚠ 这是 Q1 真正的攻击场景：新测试文件自动被放行 = 没人看过它。
    probe_test = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "_t_no_such_test_probe.py")

    def patch_t11g():
        with io.open(probe_test, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(
                "# 临时探针：一个未登记进 TEST_FILE_EXEMPTIONS 的测试文件\n"
                "import lbjudge\n\n\n"
                "def probe():\n"
                "    return lbjudge.judge_mechanism(\n"
                "        r_a=1, r_b=2,\n"
                "        pathway_registered_and_controlled=False,\n"
                "        drift_control_explains=False,\n"
                "        readout_has_resolution=True)\n"
            )

    def unpatch_t11g():
        if os.path.exists(probe_test):
            os.remove(probe_test)
    mutate("M-14c", "新增未登记的测试文件（按模式会放过它）",
           patch_t11g, unpatch_t11g, "t11")

    # ---------------- M-15：结构修复倒退 —— 把 _pack_excluded 改成漏字段
    #   ⚠ 勘误007 之前，「漏第三字段」只能靠断言抓；
    #      现在唯一产出点被改了，应当仍然红（断言仍需要作为第二道）。
    orig_pack = LB._pack_excluded

    def patch_t12d():
        def bad_pack(excluded, reason, remaining):
            d = orig_pack(excluded, reason, remaining)
            d.pop("excluded_undetermined", None)
            return d
        LB._pack_excluded = bad_pack
    mutate("M-15", "唯一产出点漏第三字段（结构修复被破坏）", patch_t12d,
           lambda: setattr(LB, "_pack_excluded", orig_pack), "t12")

    # ---------------- M-16：扫描器漏扫某个文件（自制检查器失效）
    #   ⚠ 这是 Mion 2026-11-28 §三 要求的那条：
    #      「凡自制检查器，必须有一条【它自己会失效】的断言」。
    #      探针文件含真实调用，扫描器却不命中它 ⇒ T-11 ②b 必须红。
    #   ⇒ 若这条抓不住，说明我的自失效断言只是摆设。
    orig_scan_calls = LB.scan_judge_mechanism_calls

    def patch_t16():
        def bad_scan(repo_root=None):
            # 错误：悄悄跳过文件名里带 probe 的文件
            return [h for h in orig_scan_calls(repo_root)
                    if "probe" not in h[0]]
        LB.scan_judge_mechanism_calls = bad_scan
    mutate("M-16", "扫描器漏扫探针文件（自失效断言必须红）", patch_t16,
           lambda: setattr(LB, "scan_judge_mechanism_calls", orig_scan_calls),
           "t11")

    # ---------------- M-16b：扫描器对所有文件都漏扫（更彻底）
    def patch_t16b():
        LB.scan_judge_mechanism_calls = lambda repo_root=None: []
    mutate("M-16b", "扫描器返回空（彻底失效）", patch_t16b,
           lambda: setattr(LB, "scan_judge_mechanism_calls", orig_scan_calls),
           "t11")

    # ---------------- M-17：把前置条件改回 assert（违反 C-3）
    #   ⚠ Mion 0173c69 §三 的第三类：【文档】不能单独红，
    #      所以必须用 raise 而不是 assert —— 否则它会被计入通过数。
    t_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "test_blayer_batch1.py")

    def patch_t17():
        with io.open(t_path, encoding="utf-8") as fh:
            src = fh.read()
        old = (
            '    if not cov["hits"]:              # 前置条件；不计数、不单独作为防线\n'
            '        raise RuntimeError(\n'
            '            "前置条件不成立：扫描结果为空。"\n'
            '            "注意本条不是断言 —— 若它先于下面两条触发，说明扫描器坏了。")\n'
        )
        new = (
            '    assert cov["hits"], "E-25-1 violated: 扫描结果为空，断言无对象"\n'
        )
        with io.open(t_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))

    def unpatch_t17():
        with io.open(t_path, encoding="utf-8") as fh:
            src = fh.read()
        old = (
            '    assert cov["hits"], "E-25-1 violated: 扫描结果为空，断言无对象"\n'
        )
        new = (
            '    if not cov["hits"]:              # 前置条件；不计数、不单独作为防线\n'
            '        raise RuntimeError(\n'
            '            "前置条件不成立：扫描结果为空。"\n'
            '            "注意本条不是断言 —— 若它先于下面两条触发，说明扫描器坏了。")\n'
        )
        with io.open(t_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))
    mutate("M-17", "前置条件改回 assert（被蕴含项混入通过数）", patch_t17,
           unpatch_t17, "t14")

    # ================================================================
    # v0.5（2df4517）的三条
    # ================================================================

    # ---------------- M-18：BINDING 退回六份（v0.5 §〇 要求只有一份）
    orig_binding_list = list(CBD.BINDING_DOCS)

    def patch_t13d():
        CBD.BINDING_DOCS.extend(list(CBD.SUPERSEDED_DOCS))
    mutate("M-18", "BINDING 退回六份（v0.5 要求只有一份）", patch_t13d,
           lambda: setattr(CBD, "BINDING_DOCS", list(orig_binding_list)),
           "t13")

    # ---------------- M-18b：旧版被从仓库删掉（应保留）
    orig_superseded = list(CBD.SUPERSEDED_DOCS)

    def patch_t13e():
        CBD.SUPERSEDED_DOCS.append(
            ("伪造旧版", "____no_such_old_version____.md"))
    mutate("M-18b", "旧版文件在仓库里不存在", patch_t13e,
           lambda: setattr(CBD, "SUPERSEDED_DOCS", list(orig_superseded)),
           "t13")

    # ---------------- M-19：撤销记录被清空（删了没留痕）
    orig_withdrawn = list(LB.WITHDRAWN)

    def patch_t15():
        LB.WITHDRAWN = []
    mutate("M-19", "撤销记录被清空（删了没留痕）", patch_t15,
           lambda: setattr(LB, "WITHDRAWN", list(orig_withdrawn)), "t15")

    # ---------------- M-19b：撤销条目又塞回 NOT_CHECKED
    def patch_t15b():
        LB.NOT_CHECKED = list(LB.NOT_CHECKED) + [
            ("SCAN 表外的新调用点", "（错误：已撤销的条目塞回 NOT_CHECKED）")]
    _orig_nc = list(LB.NOT_CHECKED)
    mutate("M-19b", "撤销条目又出现在 NOT_CHECKED 里", patch_t15b,
           lambda: setattr(LB, "NOT_CHECKED", list(_orig_nc)), "t15")

    # ---------------- M-19c：撤销记录缺「被什么覆盖」
    def patch_t15c():
        LB.WITHDRAWN = [(n, w, "") for n, w, _c in orig_withdrawn]
    mutate("M-19c", "撤销记录缺「被什么覆盖」", patch_t15c,
           lambda: setattr(LB, "WITHDRAWN", list(orig_withdrawn)), "t15")

    # ---------------- M-20：手工编辑登记表那块区间（(c) 裁定要防的事）
    #   ⚠ Mion 115396b 裁定 (c)：一处生成，另一处不得手写。
    #      这里真实改文件（模拟"手写"），T-15 的逐字比对必须红。
    #      ⇒ 注意改法必须让「包含」判定仍然放过它，
    #        否则只能证明「包含能抓到」，证明不了「必须用相等」。
    reg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "..", "afterglow_design",
                            "OPEN条目登记表.md")
    reg_path = os.path.normpath(reg_path)

    def patch_t20():
        with io.open(reg_path, encoding="utf-8") as fh:
            src = fh.read()
        # 在原条目名前后加内容：原串仍被包含，但字符串已不相等
        mutated = src.replace(
            "### WITHDRAWN-1 · `SCAN 表外的新调用点`",
            "### WITHDRAWN-1 · `（手写草稿）SCAN 表外的新调用点`", 1)
        with io.open(reg_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(mutated)

    def unpatch_t20():
        with io.open(reg_path, encoding="utf-8") as fh:
            src = fh.read()
        restored = src.replace(
            "### WITHDRAWN-1 · `（手写草稿）SCAN 表外的新调用点`",
            "### WITHDRAWN-1 · `SCAN 表外的新调用点`", 1)
        with io.open(reg_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(restored)
    mutate("M-20", "手工编辑登记表区块（(c) 裁定要防的事；包含判定会放过）",
           patch_t20, unpatch_t20, "t15")

    # ---------------- M-20b：生成结果与代码真源脱钩（改了 WITHDRAWN 但没重新生成）
    def patch_t20b():
        LB.WITHDRAWN = list(orig_withdrawn) + [
            ("伪造撤销条目 XYZ", "这是一条只存在于代码里、登记表没生成的条目，"
             "用来验证逐字比对能抓到不同步。", "不存在")]
    mutate("M-20b", "代码改了 WITHDRAWN 但登记表未重新生成", patch_t20b,
           lambda: setattr(LB, "WITHDRAWN", list(orig_withdrawn)), "t15")

    # ---------------- M-21：check_withdrawn_committed 不真的比 HEAD
    #   ⚠ 这是 Mion 2308fd4 §二 那条的【自失效】验证：
    #     若它只返回 ok=True 而不比较，T-16 的 ② 必须抓住它。
    import regenerate_withdrawn as RW
    orig_committed = RW.check_withdrawn_committed

    def patch_t21():
        RW.check_withdrawn_committed = lambda repo_root=None: {
            "ok": True, "reason": "",
            "head_names": [n for n, _w, _c in LB.WITHDRAWN],
            "code_names": [n for n, _w, _c in LB.WITHDRAWN],
            "missing_in_head": [], "extra_in_head": []}
    mutate("M-21", "「已提交」检查恒返回 ok（不真比 HEAD）", patch_t21,
           lambda: setattr(RW, "check_withdrawn_committed", orig_committed),
           "t16")

    # ---------------- M-21b：head_block 取不到（模拟没有 git / 无 HEAD）
    orig_head_block = RW.head_block

    def patch_t21b():
        RW.head_block = lambda repo_root=None: None
    mutate("M-21b", "取不到 HEAD 版登记表", patch_t21b,
           lambda: setattr(RW, "head_block", orig_head_block), "t16")

    # ================================================================
    # 凌翼 R1 三处边界（T-17）
    # ================================================================

    # ---------------- M-22：① opener 边界从 NOT_CHECKED 撤掉
    #   ⚠ 凌翼 R1 §二 ①：A3=PASS 不得用作「真实来源可访问」的证据。
    #     若有人把这条从登记里删掉，读代码的人就看不到适用范围。
    orig_bj_nc = list(BJ.NOT_CHECKED)

    orig_bj_ud_for22 = list(BJ.UNDECIDABLE)

    def patch_t17():
        # v0.6 分类后，opener 边界在 UNDECIDABLE；两张表都清掉才算撤销
        BJ.NOT_CHECKED = [(k, v) for k, v in orig_bj_nc if "opener" not in v]
        BJ.UNDECIDABLE = [(k, v) for k, v in orig_bj_ud_for22
                          if "opener" not in v]
    mutate("M-22", "撤掉 opener 边界的登记（R1-①，两表均清）", patch_t17,
           lambda: (setattr(BJ, "NOT_CHECKED", list(orig_bj_nc)),
                    setattr(BJ, "UNDECIDABLE", list(orig_bj_ud_for22))), "t17")

    # ---------------- M-22b：opener 声明成「必需」（掩盖合成假设）
    orig_bj_desc = BJ.describe

    def patch_t17b():
        def bad_desc():
            d = orig_bj_desc()
            d["opener_injected_required"] = True
            return d
        BJ.describe = bad_desc
    mutate("M-22b", "把 opener 声明成必需（掩盖合成假设）", patch_t17b,
           lambda: setattr(BJ, "describe", orig_bj_desc), "t17")

    # ---------------- M-23：② EXCLUDED 由调用方提供这条登记被撤掉
    orig_lb_nc = list(LB.NOT_CHECKED)

    def patch_t17c():
        LB.NOT_CHECKED = [(k, v) for k, v in orig_lb_nc
                          if "调用方" not in v]
    mutate("M-23", "撤掉「EXCLUDED 由调用方提供」登记（R1-②）", patch_t17c,
           lambda: setattr(LB, "NOT_CHECKED", list(orig_lb_nc)), "t17")

    # ---------------- M-24：③ pathway=True 不再抛（绕过门禁）
    #   ⚠ 凌翼明写「这一限制应继续保留」。
    orig_mech2 = LB.judge_mechanism

    def patch_t17d():
        def lax(r_a, r_b, pathway_registered_and_controlled, **kw):
            return {"MECH": "INDETERMINATE",
                    "scope": LB._scope("r", "f", "o"),
                    "reasons": ["LAX"]}
        LB.judge_mechanism = lax
    mutate("M-24", "pathway=True 不再抛（绕过 R1-③ 门禁）", patch_t17d,
           lambda: setattr(LB, "judge_mechanism", orig_mech2), "t17")

    # ---------------- M-25：授权标签被写成完整验证
    orig_lb_desc = LB.describe

    def patch_t17e():
        def bad_desc():
            d = orig_lb_desc()
            d["authorization"]["b_layer_full_validation"] = "ESTABLISHED"
            return d
        LB.describe = bad_desc
    mutate("M-25", "把 B 层写成 FULL_VALIDATION（违反 R1 限定）", patch_t17e,
           lambda: setattr(LB, "describe", orig_lb_desc), "t17")

    # ================================================================
    # 知微 2026-11-29 复核五项（T-18）+ T-17 判据收紧
    # ================================================================

    # ---------------- M-26：judge_impact 退回「只用布尔、重编 reason」
    #   知微问题 1b：上游 NEGATIVE_CONTROL_REPRODUCED_DRIFT 被改写
    orig_judge2 = LB.judge_impact
    OBS = dict(delivered=True, readout_valid=True, delta=0.3)
    SC = dict(run="R", fixture="SYN", readout="O")

    def patch_t18():
        def bad(obs, excluded, run=None, fixture=None, readout=None,
                excluded_result=None):
            # 错误：忽略 excluded_result，把 reason 写死
            scope = LB._scope(run, fixture, readout)
            if excluded is False:
                return {"B3-OBS": obs, "B3-CLAIM": "SUPPORTED",
                        "B4": "INDETERMINATE", "scope": scope,
                        "EXCLUDED": False, "excluded_undetermined": False,
                        "reason": "ALTERNATIVES_NOT_ALL_EXCLUDED",
                        "wording": LB.wording_for(
                            "ALTERNATIVES_NOT_ALL_EXCLUDED"),
                        "unexcluded": True}
            return orig_judge2(obs, excluded, run=run, fixture=fixture,
                               readout=readout,
                               excluded_result=excluded_result)
        LB.judge_impact = bad
    mutate("M-26", "忽略 excluded_result、重编 reason（知微问题 1b）", patch_t18,
           lambda: setattr(LB, "judge_impact", orig_judge2), "t18")

    # ---------------- M-27：布尔字段退回 bool() 宽松转换
    orig_require_bool = LB._require_bool

    def patch_t18b():
        LB._require_bool = lambda value, field: bool(value)
    mutate("M-27", "布尔退回 bool() 宽松转换（知微问题 3b）", patch_t18b,
           lambda: setattr(LB, "_require_bool", orig_require_bool), "t18")

    # ---------------- M-28：运行标题退回手写旧版本号
    t_path2 = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "test_blayer_batch1.py")

    def patch_t18c():
        with io.open(t_path2, encoding="utf-8") as fh:
            src = fh.read()
        old = '    print("B 层第一批测试 · T-1..T-21")\n'
        new = ('    print("B 层第一批测试 · T-1..T-21")\n'
               '    print("  绑定 v0.4 (9031df2) + 附录A")\n')
        with io.open(t_path2, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))

    def unpatch_t18c():
        with io.open(t_path2, encoding="utf-8") as fh:
            src = fh.read()
        old = ('    print("B 层第一批测试 · T-1..T-21")\n'
               '    print("  绑定 v0.4 (9031df2) + 附录A")\n')
        new = '    print("B 层第一批测试 · T-1..T-21")\n'
        with io.open(t_path2, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))
    mutate("M-28", "运行标题手写旧版本号（知微问题 2）", patch_t18c,
           unpatch_t18c, "t18")

    # ---------------- M-29：登记退化成 ('EXCLUDED','EXCLUDED')（知微问题 3c）
    orig_lb_nc2 = list(LB.NOT_CHECKED)

    def patch_t17f():
        LB.NOT_CHECKED = [
            (k, v) for k, v in orig_lb_nc2 if "EXCLUDED 由调用方提供" not in k
        ] + [("EXCLUDED", "EXCLUDED")]
    mutate("M-29", "登记退化成 ('EXCLUDED','EXCLUDED')（知微问题 3c）",
           patch_t17f,
           lambda: setattr(LB, "NOT_CHECKED", list(orig_lb_nc2)), "t17")

    # ---------------- M-30：opener 登记退化成标题含关键词、正文空
    orig_bj_nc2 = list(BJ.NOT_CHECKED)

    def patch_t17g():
        BJ.NOT_CHECKED = [
            (k, v) for k, v in orig_bj_nc2 if "opener" not in v
        ] + [("opener 边界", "opener")]
    mutate("M-30", "opener 登记退化：正文只有关键词", patch_t17g,
           lambda: setattr(BJ, "NOT_CHECKED", list(orig_bj_nc2)), "t17")

    # ================================================================
    # 知微 2026-11-29 第二次复核四条（T-18 1d/1e/1f/1g）
    # ================================================================

    # ---------------- M-31：标量优先于整份结果（反例 A 复现）
    orig_resolve = LB._resolve_excluded

    def patch_t18d():
        LB._resolve_excluded = lambda excluded, excluded_result: excluded
    mutate("M-31", "标量优先于整份结果（反例 A：冲突不报错）", patch_t18d,
           lambda: setattr(LB, "_resolve_excluded", orig_resolve), "t18")

    # ---------------- M-32：措辞退回「excluded=None」（反例 B 复现）
    orig_wording_from = LB._wording_from

    def patch_t18e():
        def bad(excluded_result, reason, excluded_value):
            if excluded_result is None:
                return {"wording": "该夹具提供了 excluded=None；…",
                        "unexcluded_count": None}
            return orig_wording_from(excluded_result, reason, excluded_value)
        LB._wording_from = bad
    mutate("M-32", "措辞退回 excluded=None（反例 B）", patch_t18e,
           lambda: setattr(LB, "_wording_from", orig_wording_from), "t18")

    # ---------------- M-33：未登记 reason 不再被拒绝（反例 C）
    orig_allowed = LB.ALLOWED_REASONS

    def patch_t18f():
        LB.ALLOWED_REASONS = frozenset({"ALTERNATIVES_ALL_EXCLUDED",
                                        "ALTERNATIVES_NOT_ALL_EXCLUDED",
                                        "POSITIVE_CONTROL_FAILED",
                                        "NEGATIVE_CONTROL_REPRODUCED_DRIFT",
                                        "NO_ALTERNATIVES_REGISTERED",
                                        "PATHWAY_NOT_CONTROLLED",
                                        "UNREGISTERED_EXAMPLE"})
    mutate("M-33", "把未登记 reason 加进白名单（反例 C）", patch_t18f,
           lambda: setattr(LB, "ALLOWED_REASONS", orig_allowed), "t18")

    # ---------------- M-34：True 路径不再产出 wording（反例 B2）
    #   注：通过让 _wording_from 对 True 返回空 dict 来复现
    def patch_t18g():
        def bad(excluded_result, reason, excluded_value):
            out = orig_wording_from(excluded_result, reason, excluded_value)
            if excluded_value is True:
                out.pop("wording", None)
            return out
        LB._wording_from = bad
    mutate("M-34", "True 路径不产出夹具来源提示（反例 B2）", patch_t18g,
           lambda: setattr(LB, "_wording_from", orig_wording_from), "t18")

    # ================================================================
    # 知微 2026-11-29 第三次复核（T-18 1h/1i/1j/1k）
    # ================================================================

    # ---------------- M-35：取消整份结果内部一致性校验
    orig_validate = LB._validate_excluded_result

    def patch_t18h():
        LB._validate_excluded_result = lambda e: None
    mutate("M-35", "取消整份结果内部一致性校验（反例1/2）", patch_t18h,
           lambda: setattr(LB, "_validate_excluded_result", orig_validate),
           "t18")

    # ---------------- M-36：缺 reason 时退回默认值（反例3）
    _orig_reason_from2 = LB._reason_from

    def patch_t18i():
        def bad(excluded_result, default):
            if excluded_result is not None and \
                    excluded_result.get("reason") is None:
                return default          # 错误：凭空补写
            return _orig_reason_from2(excluded_result, default)
        LB._reason_from = bad
    mutate("M-36", "缺 reason 时退回默认值（反例3）", patch_t18i,
           lambda: setattr(LB, "_reason_from", _orig_reason_from2), "t18")

    # ---------------- M-37：三态判定退回成员检查（整数冒充）
    orig_valid = LB._valid_tristate

    def patch_t18j():
        LB._valid_tristate = lambda v: v in (True, False, None)
    mutate("M-37", "三态判定退回成员检查（1 == True 会放过整数）", patch_t18j,
           lambda: setattr(LB, "_valid_tristate", orig_valid), "t18")

    # ---------------- M-38：标量默认值退回 None（分不清省略与显式 None）
    t_path3 = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "lbjudge.py")

    def patch_t18k():
        with io.open(t_path3, encoding="utf-8") as fh:
            src = fh.read()
        old = "                 excluded: Any = _UNSET,"
        new = "                 excluded: Any = None,"
        with io.open(t_path3, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))

    def unpatch_t18k():
        with io.open(t_path3, encoding="utf-8") as fh:
            src = fh.read()
        old = "                 excluded: Any = None,"
        new = "                 excluded: Any = _UNSET,"
        with io.open(t_path3, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, new, 1))
    mutate("M-38", "标量默认值退回 None（分不清省略与显式 None）", patch_t18k,
           unpatch_t18k, "t18")

    # ================================================================
    # 知微 2026-11-29 第四次复核：7 种生产者形态为验收范围
    # ================================================================

    # ---------------- M-39：白名单放宽到 36 格全接受
    orig_shapes = LB.PRODUCER_SHAPES

    def patch_t18l():
        import itertools
        LB.PRODUCER_SHAPES = frozenset(
            (t, r, nb)
            for t in (True, False, None)
            for r in LB.ALLOWED_REASONS
            for nb in (True, False))
    mutate("M-39", "白名单放宽到 36 格全接受（5 种非生产者形态回流）",
           patch_t18l,
           lambda: setattr(LB, "PRODUCER_SHAPES", orig_shapes), "t18")

    # ---------------- M-40：白名单退回只看 EXCLUDED（丢掉 reason/清单维度）
    def patch_t18m():
        LB.PRODUCER_SHAPES = frozenset(
            (t, r, nb)
            for t in (True, False, None)
            for r in ("ALTERNATIVES_ALL_EXCLUDED",
                      "ALTERNATIVES_NOT_ALL_EXCLUDED")
            for nb in (True, False))
    mutate("M-40", "白名单丢掉 POSITIVE/NEGATIVE/NO_ALTERNATIVES 三种",
           patch_t18m,
           lambda: setattr(LB, "PRODUCER_SHAPES", orig_shapes), "t18")

    # ---------------- M-41：白名单漏掉「控制类理由 + 非空清单」两格
    #   知微明写：正对照失败或负对照重现漂移时，生产者允许清单为空或非空，
    #             这两种都应保留。删掉它们会误拒真实生产者输出。
    def patch_t18n():
        LB.PRODUCER_SHAPES = frozenset(
            s for s in orig_shapes if not (s[2] and s[0] is False
                                           and s[1] in (
                                               "POSITIVE_CONTROL_FAILED",
                                               "NEGATIVE_CONTROL_REPRODUCED_DRIFT")))
    mutate("M-41", "白名单漏掉控制类理由的非空清单两格（误拒真实输出）",
           patch_t18n,
           lambda: setattr(LB, "PRODUCER_SHAPES", orig_shapes), "t18")

    # ================================================================
    # v0.6（Mion 30474f4）：A3 三态 / PATHWAY 归位 / INDETERMINATE 删除
    # ================================================================

    # ---------------- M-42：无 opener 退回 v0.5 的 PASS（洞的复现）
    orig_a3 = BJ._a3

    def patch_t19():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            d = orig_a3(rec_, opener, opener_kind_declared)
            if opener is None and d["verdict"] == "UNKNOWN":
                d["verdict"] = "PASS"          # v0.5 的行为：非空即能打开
            return d
        BJ._a3 = bad
    mutate("M-42", "无 opener 退回 v0.5 的 PASS（洞复现）", patch_t19,
           lambda: setattr(BJ, "_a3", orig_a3), "t19")

    # ---------------- M-43：超时退回 FAIL（把「没验出」写成「确定打不开」）
    def patch_t19b():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            try:
                if opener is not None and opener_kind_declared != "NONE":
                    opener(rec_.get("source_ref"))
            except BJ.SourceNotFoundError:
                pass
            except Exception:
                # 错误：任何异常都判 FAIL
                return {"verdict": "FAIL", "match": "NOT_COVERED",
                        "multi_ref": "NOT_TRIGGERABLE_BY_TYPE",
                        "opener_kind_declared": opener_kind_declared,
                        "opened_evidence": None}
            return orig_a3(rec_, opener, opener_kind_declared)
        BJ._a3 = bad
    mutate("M-43", "超时退回 FAIL（没验出写成确定打不开）", patch_t19b,
           lambda: setattr(BJ, "_a3", orig_a3), "t19")

    # ---------------- M-44：A3 返回形状丢掉 opener_kind_declared / opened_evidence
    def patch_t19c():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            d = orig_a3(rec_, opener, opener_kind_declared)
            d.pop("opener_kind_declared", None)
            d.pop("opened_evidence", None)
            return d
        BJ._a3 = bad
    mutate("M-44", "A3 形状丢 opener_kind_declared / opened_evidence",
           patch_t19c, lambda: setattr(BJ, "_a3", orig_a3), "t19")

    # ---------------- M-45：opened_evidence 只记名字不记结果
    orig_make_ev = BJ._make_evidence

    def patch_t19d():
        BJ._make_evidence = lambda returned: {"kind": "unknown", "digest": None}
    mutate("M-45", "opened_evidence 只记常量不记结果（A3-VERIFY-4）",
           patch_t19d,
           lambda: setattr(BJ, "_make_evidence", orig_make_ev), "t19")

    # ---------------- M-46：opener_kind_declared 不再校验
    def patch_t19e():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            return orig_a3(rec_, opener, "NONE" if opener is None else "REAL")
        BJ._a3 = bad
    mutate("M-46", "opener_kind_declared 被改写/不校验", patch_t19e,
           lambda: setattr(BJ, "_a3", orig_a3), "t19")

    # ---------------- M-47：PATHWAY_NOT_CONTROLLED 放回 B4 的理由集
    orig_allowed2 = LB.ALLOWED_REASONS

    def patch_t20():
        LB.ALLOWED_REASONS = frozenset(orig_allowed2
                                       | {"PATHWAY_NOT_CONTROLLED"})
    mutate("M-47", "PATHWAY_NOT_CONTROLLED 放回 B4 理由集（v0.6 裁定②）",
           patch_t20,
           lambda: setattr(LB, "ALLOWED_REASONS", orig_allowed2), "t20")

    # ---------------- M-48：INDETERMINATE 字段复活
    orig_pack2 = LB._pack_excluded

    def patch_t20b():
        def bad(excluded, reason, remaining):
            d = orig_pack2(excluded, reason, remaining)
            d["INDETERMINATE"] = (excluded is None)
            return d
        LB._pack_excluded = bad
    mutate("M-48", "INDETERMINATE 字段复活（v0.6 裁定③）", patch_t20b,
           lambda: setattr(LB, "_pack_excluded", orig_pack2), "t20")

    # ---------------- M-49：check_e21_invariant 不拒绝已删字段
    orig_inv2 = LB.check_e21_invariant

    def patch_t20c():
        def bad(result):
            r = dict(result)
            r.pop("INDETERMINATE", None)
            return orig_inv2(r)
        LB.check_e21_invariant = bad
    mutate("M-49", "不拒绝已删字段 INDETERMINATE", patch_t20c,
           lambda: setattr(LB, "check_e21_invariant", orig_inv2), "t20")

    # ================================================================
    # 分类裁定（Mion 8c21e9b）：NOT_CHECKED vs UNDECIDABLE
    # ================================================================

    # ---------------- M-50：两张表合并（分类失效）
    orig_bj_ud = list(BJ.UNDECIDABLE)
    orig_lb_ud = list(LB.UNDECIDABLE)

    def patch_t21():
        BJ.NOT_CHECKED = list(BJ.NOT_CHECKED) + list(orig_bj_ud)
        BJ.UNDECIDABLE = []
    mutate("M-50", "把 UNDECIDABLE 并回 NOT_CHECKED（bfjudge）", patch_t21,
           lambda: (setattr(BJ, "NOT_CHECKED",
                            [x for x in BJ.NOT_CHECKED if x not in orig_bj_ud]),
                    setattr(BJ, "UNDECIDABLE", list(orig_bj_ud))), "t21")

    # ---------------- M-51：A3_STUB_VS_REAL 不在 UNDECIDABLE
    def patch_t21b():
        BJ.UNDECIDABLE = [x for x in orig_bj_ud
                          if x[0] != "A3_STUB_VS_REAL_UNDECIDABLE"]
    mutate("M-51", "A3_STUB_VS_REAL_UNDECIDABLE 从 UNDECIDABLE 移除",
           patch_t21b,
           lambda: setattr(BJ, "UNDECIDABLE", list(orig_bj_ud)), "t21")

    # ---------------- M-52：STUB 与 REAL 结果不同（说明本层真能区分）
    #   这一条验的是【正向夹具本身】：
    #   若本层真能区分，那 T-21 的相等断言就应该失败。
    orig_a3_2 = BJ._a3

    def patch_t21c():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            d = orig_a3_2(rec_, opener, opener_kind_declared)
            # 错误：本层假装能区分 STUB/REAL
            if opener_kind_declared == "STUB" and d.get("opened_evidence"):
                d["opened_evidence"] = dict(d["opened_evidence"],
                                            digest="STUB_PROOF")
            return d
        BJ._a3 = bad
    mutate("M-52", "本层假装能区分 STUB/REAL（正向夹具失效）",
           patch_t21c, lambda: setattr(BJ, "_a3", orig_a3_2), "t21")

    # ---------------- M-53：describe 不暴露 undecidable
    orig_bj_desc2 = BJ.describe

    def patch_t21d():
        def bad():
            d = orig_bj_desc2()
            d.pop("undecidable", None)
            return d
        BJ.describe = bad
    mutate("M-53", "describe 不暴露 undecidable", patch_t21d,
           lambda: setattr(BJ, "describe", orig_bj_desc2), "t21")

    # ================================================================
    # 知微 v0.6 复核的三处（T-6 断言对象 / 旧字段 / STUB 标记）
    # ================================================================

    # ---------------- M-54：T-6 退回「只传标量」，但仍声称逐项列出
    #   这不是改实现，是改【断言对象】”——
    #   知微指出的就是这个：断言上游 ex["remaining"]，却写成下游行为。
    #   ⚠ 若未来有人拆回单标量调用，且断言改回上游，T-6 必须红。
    t_path4 = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "test_blayer_batch1.py")

    def patch_t6():
        with io.open(t_path4, encoding="utf-8") as fh:
            src = fh.read()
        old = "        excluded_result=ex,\n        run=\"run-1\", fixture=\"T-6\""
        neww = "        excluded=ex[\"EXCLUDED\"],\n        run=\"run-1\", fixture=\"T-6\""
        with io.open(t_path4, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, neww, 1))

    def unpatch_t6():
        with io.open(t_path4, encoding="utf-8") as fh:
            src = fh.read()
        old = "        excluded=ex[\"EXCLUDED\"],\n        run=\"run-1\", fixture=\"T-6\""
        neww = "        excluded_result=ex,\n        run=\"run-1\", fixture=\"T-6\""
        with io.open(t_path4, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(src.replace(old, neww, 1))
    mutate("M-54", "T-6 退回只传标量（下游无 remaining）", patch_t6,
           unpatch_t6, "t6")

    # ---------------- M-55：入口不再拒旧字段 INDETERMINATE
    orig_validate2 = LB._validate_excluded_result

    def patch_t20d():
        def bad(e):
            r = dict(e)
            r.pop("INDETERMINATE", None)
            return orig_validate2(r)
        LB._validate_excluded_result = bad
    mutate("M-55", "入口不再拒旧字段 INDETERMINATE", patch_t20d,
           lambda: setattr(LB, "_validate_excluded_result", orig_validate2), "t20")

    # ---------------- M-56：STUB 不标 ACCESS_WITNESSED_BY_STUB
    orig_a3_3 = BJ._a3

    def patch_t21e():
        def bad(rec_, opener=None, opener_kind_declared="NONE"):
            d = orig_a3_3(rec_, opener, opener_kind_declared)
            d.pop("access_witnessed_by_stub", None)
            d.pop("access_witness_note", None)
            return d
        BJ._a3 = bad
    mutate("M-56", "STUB 不标 ACCESS_WITNESSED_BY_STUB", patch_t21e,
           lambda: setattr(BJ, "_a3", orig_a3_3), "t21")

    # ---------------- 汇总
    total = len(OUT)
    ok = sum(1 for r in OUT if r[3])
    print()
    print("=" * 80)
    print("变异总数 %d  被抓住 %d  漏网 %d" % (total, ok, total - ok))
    print("=" * 80)
    if ok != total:
        print("\n⚠ 以下变异未被抓住（对应测试无分辨力）：")
        for cid, desc, tname, passed, detail in OUT:
            if not passed:
                print("  %s | %s | 测试 %s" % (cid, desc, tname))
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())
