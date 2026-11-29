# -*- coding: utf-8 -*-
"""登记表 §撤销记录 生成器 —— Mion 2026-11-29（115396b）裁定 (c)

裁定原文：
    一处生成，另一处不得手写。
    · 主键 = 原条目名（不是编号）
    · 编号只作显示用，不进代码常量
    · 登记表的 §撤销记录【不得手写】：由脚本从 lbjudge.WITHDRAWN 生成；
      若生成做不到，则 T-15 必须有一条【逐字相等】的断言。

⇒ 本脚本就是那个「生成做不到时的替代」的正式版本：
  真源 = lbjudge.WITHDRAWN，本脚本只负责把它写进 Markdown 的两块标记之间。

⚠ 不认可字符串搜索桥接：
    搜索命中证明的是「登记表里包含了这个串」，
    证明不了「两边写的是同一条」——
    代码写 "SCAN 表外的新调用点"，登记表写 "SCAN表外的新调用点"（少一个空格）
    搜索仍可能命中 ⇒ 绿，而它已经是两个不同的字符串。
  ⇒ 所以 T-15 验的是【逐字相等】，不是「包含」。

用法：
    python regenerate_withdrawn.py --check    只校验，不改文件（退出码 0/1）
    python regenerate_withdrawn.py --write    写回（人不得手工编辑那块区间）
"""
from __future__ import annotations

import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.normpath(
    os.path.join(HERE, "..", "..", "afterglow_design", "OPEN条目登记表.md"))

sys.path.insert(0, HERE)
import lbjudge as LB  # noqa: E402


def _read_registry() -> str:
    with io.open(REGISTRY, encoding="utf-8") as fh:
        return fh.read()


def _split(text: str):
    """把登记表切成 (前段, 区块, 后段)。找不到标记 ⇒ (text, None, None)。"""
    b = text.find(LB.WITHDRAWN_BEGIN)
    if b < 0:
        return text, None, None
    e = text.find(LB.WITHDRAWN_END, b)
    if e < 0:
        return text, None, None
    e += len(LB.WITHDRAWN_END)
    # 区块包含结束标记后的换行
    while e < len(text) and text[e] in "\r\n":
        e += 1
    return text[:b], text[b:e], text[e:]


def current_block() -> str:
    """登记表里当前那块（含前后标记）。找不到返回 None。"""
    _pre, block, _post = _split(_read_registry())
    return block


def expected_block() -> str:
    return LB.render_withdrawn_markdown()


def check() -> int:
    blk = current_block()
    if blk is None:
        print("[FAIL] 登记表里找不到 WITHDRAWN 的两块标记")
        print("       期望标记：")
        print("         %s" % LB.WITHDRAWN_BEGIN)
        print("         %s" % LB.WITHDRAWN_END)
        return 1

    exp = expected_block()
    # ⚠ 逐字相等，不是「包含」
    #   ⇒ 只把行尾差异（CRLF vs LF）归一化，其余一个字符都不放过。
    a = blk.replace("\r\n", "\n")
    b = exp.replace("\r\n", "\n")
    if a != b:
        print("[FAIL] 登记表 §撤销记录的区块与生成结果不一致（逐字比对）")
        print("------- 登记表现有 -------")
        print(a)
        print("------- 生成结果 -------")
        print(b)
        print("⇒ 本节由 lbjudge.WITHDRAWN 生成，请运行：")
        print("     python regenerate_withdrawn.py --write")
        return 1

    print("[ OK ] 登记表 §撤销记录与 lbjudge.WITHDRAWN 逐字一致")
    print("       条目数：%d" % len(LB.WITHDRAWN))
    for i, (name, _w, _c) in enumerate(LB.WITHDRAWN, 1):
        print("       WITHDRAWN-%d · %s" % (i, name))
    return 0


def write() -> int:
    text = _read_registry()
    pre, block, post = _split(text)
    if block is None:
        print("[FAIL] 找不到标记，无法写回")
        return 1
    new = pre + expected_block() + post
    with io.open(REGISTRY, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    print("[ OK ] 已写回 %s" % REGISTRY)
    return 0


def main(argv) -> int:
    if "--write" in argv:
        return write()
    return check()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
