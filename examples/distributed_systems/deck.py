"""Cross-domain showcase #1: Distributed Consensus & Replication (Chinese, 9 slides).

Demonstrates `parchment_deck` with zero copyrighted external assets: procedural plates,
domain-neutral vector glyphs, inline SVG normalization into editable PPTX shapes, native
vector charts, and bilingual CJK+Latin typography.
"""
from __future__ import annotations

import json
from pathlib import Path

from parchment_deck import Deck, Label, Section, Slide, assets, charts, glyphs, layouts
from parchment_deck.theme import (
    BG,
    BLUE,
    DRAWN,
    INK2,
    ORANGE,
    PALE_BLUE,
    PALE_ORANGE,
    PALE_YELLOW,
    Rect,
)

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data" / "metrics.json").read_text(encoding="utf-8"))

# A minimal inline SVG diagram authored with raw RGB colors to demonstrate automatic
# editorial style normalization (`normalize=True`) + mandatory label mapping into native PPTX shapes.
REGION_SVG = """
<svg viewBox="0 0 640 210" xmlns="http://www.w3.org/2000/svg">
  <rect x="20" y="34" width="165" height="140" rx="12" fill="#dbeafe" stroke="#111111" stroke-width="2"/>
  <rect x="238" y="34" width="165" height="140" rx="12" fill="#fed7aa" stroke="#111111" stroke-width="2"/>
  <rect x="455" y="34" width="165" height="140" rx="12" fill="#dbeafe" stroke="#111111" stroke-width="2" stroke-dasharray="6 4"/>
  <line x1="185" y1="104" x2="238" y2="104" stroke="#222222" stroke-width="2"/>
  <line x1="403" y1="104" x2="455" y2="104" stroke="#222222" stroke-width="2" stroke-dasharray="5 4"/>
  <circle cx="102" cy="84" r="22" fill="#3b82f6" stroke="#111111" stroke-width="2"/>
  <circle cx="320" cy="84" r="24" fill="#ef4444" stroke="#111111" stroke-width="2"/>
  <circle cx="538" cy="84" r="22" fill="#9ca3af" stroke="#111111" stroke-width="2" stroke-dasharray="4 3"/>
  <text x="102" y="148" font-size="16" text-anchor="middle" fill="#000000">Region A</text>
  <text x="320" y="148" font-size="16" text-anchor="middle" fill="#000000">Leader Quorum</text>
  <text x="538" y="148" font-size="16" text-anchor="middle" fill="#000000">Async Witness</text>
</svg>
"""


def s01_cover(s: Slide) -> None:
    plate = assets.generate_plate("interference", seed="consensus-cover", size=720)
    layouts.cover_split(
        s,
        name="DISTRIBUTED\nCONSENSUS",
        subtitle="从 Raft 状态机复制到跨区域容错架构",
        occasion="系统架构专题 · 2026",
        art=plate,
        catalog=("SYSTEMS I", "INFRASTRUCTURE", "STATE REPLICATION"),
        credit="封面图版：procedural interference plate（内置程序化生成）",
    )
    s.set_speech(
        "大家好，本次分享围绕分布式共识与状态机复制展开。我们将从故障假设出发，拆解日志复制闭环、多区域写路径权衡，以及工程验证如何从形式化走向真实生产。"
    )


def s02_opening(s: Slide) -> None:
    plate = assets.generate_plate("bauhaus", seed="consensus-part", size=720)

    def d_faults(sl: Slide, r: Rect) -> None:
        for i in range(4):
            glyphs.server(sl, r.x + 0.55 + i * 1.45, r.cy, 0.72, 0.72, accent=ORANGE if i == 1 else BLUE)

    def d_loop(sl: Slide, r: Rect) -> None:
        glyphs.doc(sl, r.x + 0.25, r.cy - 0.32, 0.52, 0.64, PALE_BLUE)
        sl.arrow(r.x + 0.90, r.cy, r.x + 1.55, r.cy)
        glyphs.node_graph(sl, r.x + 2.35, r.cy, 1.30, 0.80)
        sl.arrow(r.x + 3.15, r.cy, r.x + 3.80, r.cy)
        glyphs.database(sl, r.x + 4.35, r.cy, 0.64, 0.72, PALE_ORANGE)

    def d_perf(sl: Slide, r: Rect) -> None:
        glyphs.rivals(sl, r.x + 1.20, r.cy, 1.80, 0.68)
        sl.arrow(r.x + 2.30, r.cy, r.x + 2.95, r.cy)
        glyphs.clock(sl, r.x + 3.55, r.cy, 0.68, PALE_ORANGE)

    def d_verify(sl: Slide, r: Rect) -> None:
        for i in range(3):
            glyphs.gate(sl, r.x + 0.55 + i * 1.45, r.cy + 0.04, PALE_ORANGE if i == 0 else PALE_BLUE, 0.30)
        glyphs.state_mark(sl, r.x + 4.80, r.cy, 0.36, "verified")

    layouts.section_opening(
        s,
        part_label="ARCHITECTURE",
        title="核心脉络",
        topic="从故障模型到线上验收",
        art=plate,
        items=[
            ("四类典型分布式故障", d_faults),
            ("共识闭环与跨区写路径", d_loop),
            ("读租约与延迟吞吐前沿", d_perf),
            ("从模型检验到生产容灾", d_verify),
        ],
        credit="章节图版：procedural bauhaus plate",
    )
    s.set_speech(
        "整场分享分为四个部分：先明确系统必须面对的故障边界，再看共识引擎如何组织写路径，接着用实测指标比较不同协议的延迟前沿，最后讨论多阶段验证。"
    )


def s03_faults(s: Slide) -> None:
    def render_crash(sl: Slide, r: Rect) -> None:
        glyphs.server(sl, r.cx - 0.65, r.cy, 0.82, 0.96, accent=ORANGE)
        sl.box(r.cx + 0.25, r.cy - 0.48, 0.82, 0.96, fill=BG, edge=ORANGE, lw=1.4, dashed=True, container=True)
        sl.centred(r.cx + 0.66, r.cy, "×", 24.0, ORANGE)

    def render_partition(sl: Slide, r: Rect) -> None:
        glyphs.node_graph(sl, r.cx - 0.72, r.cy, 1.15, 0.96, highlight=(1,))
        sl.vline(r.cx, r.cy - 0.60, 1.20, ORANGE, 1.8, dashed=True)
        glyphs.server(sl, r.cx + 0.72, r.cy, 0.74, 0.84, accent=BLUE)

    def render_clock(sl: Slide, r: Rect) -> None:
        glyphs.clock(sl, r.cx - 0.55, r.cy, 0.86, PALE_BLUE)
        glyphs.clock(sl, r.cx + 0.55, r.cy, 0.86, PALE_ORANGE)

    def render_tail(sl: Slide, r: Rect) -> None:
        glyphs.waveform(sl, r.cx, r.cy, 2.20, 1.10, peak=True)

    layouts.columns(
        s,
        [
            layouts.ColumnItem("节点宕机", "进程随时中止", "多数派存盘后即可容忍少数派离线。", render_crash, "可容忍", "verified"),
            layouts.ColumnItem("网络分区", "孤岛与脑裂", "任期号与多数派投票阻止双主写入。", render_partition, "协议防脑裂", "verified"),
            layouts.ColumnItem("时钟漂移", "本地计时不可信", "读租约需结合漂移上界与硬件时钟。", render_clock, "需边界约束", "in_progress"),
            layouts.ColumnItem("灰度慢节点", "长尾延迟放大", "节点未死但响应极慢，拖垮整体 P99。", render_tail, "持续治理", "neutral"),
        ],
        title="共识协议需要同时面对四类真实故障",
        lede="相比彻底宕机，时钟漂移与灰度慢节点往往才是跨区集群的最大隐患。",
        takeaway="共识不仅保证停机不丢数据，更要在慢节点与分区下维持可预测的尾延迟。",
        numbered=True,
        crumbs=("故障模型",),
    )
    s.set_speech(
        "生产环境最棘手的往往不是节点干净地断电，而是网络分区、时钟漂移和灰度慢节点。前两者通过多数派和任期号已能严格证明安全性，后两者则直接决定工程上能否稳定运行。"
    )


def s04_architecture(s: Slide) -> None:
    layouts.loop_architecture(
        s,
        top_cards=[
            (
                "有序日志",
                "追加写 + 任期编号",
                "所有状态变更先落盘为确定序列",
                lambda sl, r: glyphs.docs(sl, r.cx - 0.45, r.cy - 0.42, 0.74, 0.90, PALE_BLUE, 3),
                False,
            ),
            (
                "多数派复制",
                "Quorum 投票确认",
                "超过半数副本持久化即视作提交",
                lambda sl, r: glyphs.node_graph(sl, r.cx, r.cy, 2.15, 1.40, highlight=(1, 4)),
                False,
            ),
            (
                "确定性状态机",
                "相同日志 → 相同状态",
                "故障恢复只需重放快照与增量日志",
                lambda sl, r: glyphs.database(sl, r.cx, r.cy, 1.10, 1.25, PALE_ORANGE),
                True,
            ),
        ],
        operators=("+", "="),
        loop_head="一次写请求的提交闭环",
        loop_steps=[
            ("客户端请求", lambda sl, r: glyphs.person(sl, r.cx, r.cy, 0.82, BLUE)),
            ("主节点追加", lambda sl, r: glyphs.doc(sl, r.cx - 0.30, r.cy - 0.38, 0.60, 0.76, PALE_ORANGE)),
            ("并发复制", lambda sl, r: glyphs.server(sl, r.cx, r.cy, 0.84, 0.80, accent=ORANGE)),
            ("多数派确认", lambda sl, r: glyphs.state_mark(sl, r.cx, r.cy, 0.62, "verified")),
            ("应用并返回", lambda sl, r: glyphs.terminal(sl, r.cx, r.cy, 0.86)),
        ],
        loop_range=(1, 3),
        loop_label="超时或任期变化 → 触发重选并重试",
        title="状态机复制：把一致性拆解为日志、复制与应用",
        lede="只要各副本按相同顺序执行同一条日志，就能在无共享内存的机器间保持状态一致。",
        crumbs=("核心架构",),
    )
    s.set_speech(
        "状态机复制的核心思想非常简洁：把复杂业务状态转化为确定性的日志序列。主节点先追加并并发复制到多数派，拿到确认后才应用到状态机；一旦超时或任期变化，就在中间三步自动重选与重试。"
    )


def s05_pipeline(s: Slide) -> None:
    def draw_regions(sl: Slide, r: Rect) -> None:
        # Import inline raw SVG and normalize colors + stroke + Chinese labels into editable PPTX shapes
        sl.svg_figure(
            REGION_SVG,
            r.x + 0.15,
            r.y + 0.08,
            8.40,
            labels={
                "Region A": "同城从副本",
                "Leader Quorum": Label("主副本多数派", bold=True),
                "Async Witness": "异地异步见证",
            },
            normalize=True,
        )
        tx = r.x + 8.95
        tw = r.right - tx
        glyphs.head(sl, tx, r.y + 0.20, tw, "提交耗时分解", 18.5)
        w_pct = DATA["write_ratio_pct"]
        charts.stacked_bar(
            sl,
            tx,
            r.y + 0.82,
            tw,
            0.38,
            [
                (w_pct["local_quorum"], ORANGE, False),
                (w_pct["wan_sync"], PALE_BLUE, False),
                (w_pct["tail_retry"], BG, True),
            ],
        )
        sl.text(tx, r.y + 1.38, tw, "实线为同城多数派与同步占比（92%）；虚线为尾延迟重试（8%）。", 16.0, INK2, lead=1.35)

    layouts.pipeline(
        s,
        [
            layouts.StageItem("路由定位", "命中当前主节点"),
            layouts.StageItem("预写落盘", "本地 WAL 刷盘"),
            layouts.StageItem("多数派复制", "同城副本落盘", highlight=True),
            layouts.StageItem("租约推进", "更新提交位点"),
            layouts.StageItem("异步归档", "异地见证同步"),
        ],
        title="跨区域写路径：用分层关卡隔离广域网抖动",
        lede="关键路径只等待同城多数派，异地归档留在提交门禁之后异步完成。",
        show_gates=True,
        gate_caption="绿色竖条：任期校验、校验和与多数派持久化门禁",
        bottom_render=draw_regions,
        takeaway="把广域网同步移出提交关键路径，是兼顾强一致与低尾延迟的核心取舍。",
        crumbs=("核心架构", "写路径"),
    )
    s.set_speech(
        "这一页展示写路径的五个阶段以及底部的多区域拓扑。左侧拓扑图由原始 SVG 经样式归一化直接转为 PPTX 原生矢量图形：同城多数派走实线同步，异地见证节点以虚线表示异步复制，从而把 92% 的开销锁定在稳定区间。"
    )


def s06_protocols(s: Slide) -> None:
    def d_single(sl: Slide, r: Rect) -> None:
        glyphs.server(sl, r.cx - 1.9, r.cy, 0.72, 0.76, accent=ORANGE)
        sl.arrow(r.cx - 1.4, r.cy - 0.14, r.cx - 0.4, r.cy - 0.14)
        sl.arrow(r.cx - 1.4, r.cy + 0.14, r.cx - 0.4, r.cy + 0.14)
        glyphs.server(sl, r.cx + 0.1, r.cy - 0.32, 0.64, 0.56, accent=BLUE)
        glyphs.server(sl, r.cx + 0.1, r.cy + 0.34, 0.64, 0.56, accent=BLUE)
        sl.box(r.cx + 0.95, r.cy - 0.32, 2.05, 0.64, fill=PALE_ORANGE, edge=DRAWN, lw=1.0, container=True)
        sl.centred(r.cx + 1.97, r.cy, "强一致线性读", 16.0)

    def d_multi(sl: Slide, r: Rect) -> None:
        glyphs.server(sl, r.cx - 1.8, r.cy, 0.72, 0.76, accent=ORANGE)
        glyphs.server(sl, r.cx - 0.2, r.cy, 0.72, 0.76, accent=ORANGE)
        sl.arrow(r.cx - 1.32, r.cy - 0.12, r.cx - 0.68, r.cy - 0.12)
        sl.arrow(r.cx - 0.68, r.cy + 0.12, r.cx - 1.32, r.cy + 0.12, BLUE)
        sl.box(r.cx + 0.65, r.cy - 0.32, 2.35, 0.64, fill=BG, edge=ORANGE, lw=1.3, dashed=True, container=True)
        sl.centred(r.cx + 1.82, r.cy, "需冲突合并策略", 16.0)

    def d_quorum(sl: Slide, r: Rect) -> None:
        glyphs.node_graph(sl, r.cx - 1.1, r.cy, 2.20, 1.10, highlight=(0, 2, 4))
        sl.box(r.cx + 0.65, r.cy - 0.32, 2.35, 0.64, fill=PALE_BLUE, edge=DRAWN, lw=1.0, container=True)
        sl.centred(r.cx + 1.82, r.cy, "无单主瓶颈", 16.0)

    layouts.row_strip(
        s,
        [
            layouts.RowItem("单主 Raft", "写入集中到主节点", "实现最简单，\n读租约可消除读瓶颈", d_single),
            layouts.RowItem("多主复制", "多区域就近可写", "写入延迟最低，\n但冲突解决成本高", d_multi),
            layouts.RowItem("无主共识", "任意节点发起多数派", "跨区容灾平滑，\n协调复杂度上升", d_quorum),
        ],
        title="三类复制拓扑的延迟与复杂度权衡",
        lede="没有绝对最优的协议，选择取决于写热点分布与跨区域容忍度。",
        takeaway="多数业务场景下，「单主 Raft + 读租约」在工程复杂度与性能间取得最佳平衡。",
        crumbs=("协议权衡",),
    )
    s.set_speech(
        "对比三种主流拓扑：单主 Raft 结构清晰，配合读租约即可应对读多写少；多主虽能就近写入，却把冲突消解推给了应用层；无主共识消除单主瓶颈，但协调状态空间显著扩大。"
    )


def s07_benchmarks(s: Slide) -> None:
    layouts.split_compare(
        s,
        title="读租约将跨区 P99 延迟压低一半以上",
        lede="所有实测点均从 data/metrics.json 自动读取并原生矢量绘制。",
        left=lambda sl, r: charts.scatter_log(
            sl,
            r,
            DATA["protocols_scatter"],
            x_ticks=[(500, "500 ms"), (100, "100 ms"), (25, "25 ms")],
            y_max=100,
            x_label="写/读混合 P99 延迟（越右越快）",
            invert_x=True,
            title="吞吐达成率 vs P99 延迟",
        ),
        right=lambda sl, r: charts.slope_chart(
            sl,
            r,
            "常规心跳读",
            "开启读租约",
            DATA["lease_slope"],
            y_max=100,
            unit=" ms",
            title="开启读租约前后延迟变化",
        ),
        ratio=0.56,
        takeaway="在不牺牲线性一致性的前提下，租约机制移除了读路径上的跨节点往返。",
        crumbs=("实测表现",),
    )
    s.set_speech(
        "左侧是五种方案在延迟与吞吐达成率上的前沿对比，开启读租约的 Raft 位于右上角甜点区；右侧斜率图显示，在同城、跨省和跨洲三种部署下，读租约均大幅拉低了 P99 延迟。"
    )


def s08_verification(s: Slide) -> None:
    glyphs.legend_observed_proposed(s)
    layouts.evidence_ladder(
        s,
        stages=[
            ("形式化规约", lambda sl, r: glyphs.doc(sl, r.cx - 0.26, r.cy - 0.34, 0.52, 0.68, PALE_BLUE)),
            ("故障注入", lambda sl, r: glyphs.terminal(sl, r.cx, r.cy, 0.78)),
            ("同城多活", lambda sl, r: glyphs.server(sl, r.cx, r.cy, 0.66, 0.66, accent=ORANGE)),
            ("跨洲双活", lambda sl, r: glyphs.globe(sl, r.cx, r.cy, 0.68, PALE_ORANGE)),
        ],
        rows=[
            layouts.LadderRow("基础 Raft 日志", 4, "全场景已验证", "高并发下日志压缩抖动", lambda sl, r: glyphs.docs(sl, r.cx - 0.25, r.cy - 0.28, 0.42, 0.54, PALE_BLUE, 2)),
            layouts.LadderRow("读租约优化", 3, "同城多活稳定", "跨洲时钟漂移极端边界", lambda sl, r: glyphs.clock(sl, r.cx, r.cy, 0.60, PALE_ORANGE)),
            layouts.LadderRow("动态成员变更", 2, "Jepsen 通过", "大规模批量迁移稳定性", lambda sl, r: glyphs.gear(sl, r.cx, r.cy, 0.62, PALE_YELLOW)),
            layouts.LadderRow("无主跨区写入", 1, "TLA+ 已证安全", "真实弱网下尾延迟收敛", lambda sl, r: glyphs.node_graph(sl, r.cx, r.cy, 0.80, 0.60)),
        ],
        question_head="尚未闭环的风险",
        title="四项能力的工程验证阶梯",
        lede="实线代表已通过验证的阶段，虚线标出进入大规模跨区生产前仍待补齐的环节。",
        takeaway="形式化证明只保证协议不违反安全性，真实故障注入才能暴露工程实现漏洞。",
        crumbs=("工程验证",),
    )
    s.set_speech(
        "并不是所有通过论文证明的优化都能直接上跨洲双活。这张验证阶梯把已闭环阶段画成实线，未闭环画成虚线：基础日志已全线验证，而读租约和成员变更仍需在极端边界补齐压测。"
    )


def s09_summary(s: Slide) -> None:
    p1 = assets.generate_plate("interference", seed="sum-1", size=400)
    p2 = assets.generate_plate("bauhaus", seed="sum-2", size=400)
    p3 = assets.generate_plate("weave", seed="sum-3", size=400)
    layouts.closing_summary(
        s,
        parts=[
            (
                "PART I",
                "要防什么故障？",
                "分区与慢节点并重",
                "安全靠多数派，体验靠尾延迟隔离",
                p1,
                lambda sl, r: glyphs.shield(sl, r.cx, r.cy, 1.05, 1.15, PALE_BLUE),
            ),
            (
                "PART II",
                "架构如何取舍？",
                "分层提交 + 读租约",
                "把广域网同步移出提交关键路径",
                p2,
                lambda sl, r: glyphs.scale_balance(sl, r.cx, r.cy, 1.50, 1.15, tilt=-0.2),
            ),
            (
                "PART III",
                "如何稳妥上线？",
                "按阶梯逐级放量",
                "先 TLA+ 与故障注入，再跨区灰度",
                p3,
                lambda sl, r: glyphs.state_mark(sl, r.cx, r.cy, 0.90, "verified"),
            ),
        ],
        title="三个核心问题，现在可以回答",
        lede="兼顾强一致、低延迟与可运维性的工程落地路线。",
        crumbs=("总结",),
    )
    s.set_speech(
        "最后回到开场的三个问题：故障模型上既防脑裂也防慢节点；架构上通过分层提交与读租约兼顾一致性与延迟；上线则严格按验证阶梯逐级放量。谢谢大家！"
    )


def build_deck() -> Deck:
    return Deck(
        [
            Section("开场与故障模型", [s01_cover, s02_opening, s03_faults]),
            Section("复制架构与性能", [s04_architecture, s05_pipeline, s06_protocols, s07_benchmarks]),
            Section("工程验证与总结", [s08_verification, s09_summary]),
        ],
        stem="distributed-systems.zh-CN",
        title="分布式共识与跨区域状态机复制",
        brand="SYSTEMS BRIEF",
        lang="zh",
    )
