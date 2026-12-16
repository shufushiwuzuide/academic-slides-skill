# 学术 PPT 生成与编辑 · 提交说明

## 好任务

科研人员反复需要把同一份论文「翻译」成幻灯片（组会、开题、答辩、评审、基金申请）。
这一步的难点不是把段落复制进页面，而是**取舍与重排**：哪些结果独立成页、方法压成几条、
图 3 与图 4 谁先出现、一页放几个要点听众才跟得上。

现有 Agent 在该场景的失败高度集中且可检查：把摘要整段塞进文本框；关键数字从正文抄错或
按印象取整；图注与图上标注对不上；用占位图或凭空生成的曲线替代真实图表；改一页时改坏
母版与后续所有页；导出 PDF 后字体被替换、文字溢出、图片被裁；多轮迭代后无法回退、也说不
清哪版是交付版。

本题要做的正是把这一高频、可检查的任务做成**可复跑、可独立验证的 Skill**：给定论文/材料，
产出结构清楚、证据可追溯、可编辑且符合模板要求的学术汇报，并让他人能复核「每一页讲了什么、
数字和图从哪里来、导出后是否塌版」。

## 好作品

本作品是一个 Skill（`academic-slides`），核心方法是一条**「证据绑定」流水线**：先把论文解析为
带定位的精确事实库，再按叙事角色规划页面模型（schema `source-bound-academic-presentation/1.0`），
再用脚本确定性地生成/编辑 PPTX，最后**独立回读并渲染校验**，把每页内容映射回来源。

**关键流程（脚本均可独立运行、失败即非零退出）：**

1. `init_result.py` 尽早落盘保底 `result.json`，镜像 case 原始 `output_contract`，不伪造产物。
2. `parse_paper.py` 解析论文 PDF → `paper.json`：章节、图/表题注、公式，以及**逐条带上下文的
   精确数字串**（绝不归一化、绝不四舍五入）。
3. `inspect_template.py` 检查模板/起始 deck → 布局、占位符几何、主题字体配色（不改母版）。
4. 按 `assets/deck_model.schema.json` 写页面模型：每页一个叙事角色、一句主张、证据指针、
   支撑主张（定量主张带逐字 `display`+`unit`）、原生表格、图表资产、散文式讲稿。
5. `check_deck.py` 生成前校验模型（schema、证据、逐字数字、notes 不复述页面、无悬空引用）。
6. `extract_asset.py` 从 PDF 真实页面渲染并裁剪图/表（记录页号、裁剪框、源 PDF 与 PNG 哈希）。
7. `build_deck.py` 只填模板占位符生成可编辑 PPTX（原生表格、图片、来源页脚、讲稿备注）；
   缺 python-pptx 时退回纯标准库最小可用 PPTX 并记录限制；`slide_manifest.json` 为逐页金标准。
8. `verify_deck.py` **独立回读真实 PPTX**：native 包、页数、每页标题+主张、备注含
   quote/source/locator、备注为非复述散文。
9. `render_check.py` 用 LibreOffice 导出 PDF、`pdftoppm` 出逐页 PNG，报告页数、字体、溢出告警。
10. `write_result.py` 组装 `result.json`：`case_id`、回填全部 `output_contract` 字段、`status`、
    `sources`、`uncertainty`、`change_records`、页级证据映射与交付物路径。
11. `edit_deck.py` 对已有 deck 做外科式编辑（retitle / set_points / set_notes / add_picture /
    replace_image / add_evidence_footer / set_style），每条记录 `{before, after, reason}`，
    从不覆盖原稿、不改母版。

**输入**：`/input/case.json`、`/input/task.md`、论文 PDF、可编辑 `.pptx` 模板/起始 deck、图/表资产。
**输出**：`/app/output/` 下的可编辑 deck、渲染 PDF、逐页 PNG、`slide_manifest.json`、
`verification.json`、`render_report.json`、`result.json`。

**三条硬规则**：① 数字/图注逐字取自来源，找不到就写「not found」，绝不补造；② 图表要么引用
原图、要么从真实抽取的数据重绘，绝不生成假曲线（示意图标 `schematic`，不作实验证据）；③ 只填
占位符、不碰母版，导出后必须独立回读与渲染复查。

**适用条件与边界**：适用于「把一篇论文/研究报告变成可讲、可核对的演示稿，或编辑已有 deck 并
保留证据映射与版本记录」。不做文献综述、不做科研绘图算法本身、不做论文润色、不开发 PPT 软件。

**异常处理**：缺图/位图无法取数、模板槽位不足、字体缺失、页数超限、导出失败均被识别并如实
记录到 `status`/`uncertainty`/`change_records`，返回 `partial` 而非伪造成功。

**最小调用示例**：`assets/deck_model.example.json` 是显式合成的接口 fixture（明确标注非真实论文、
非正式案例），配合 `SKILL.md` 末尾四条命令即可复现 check→build→verify 完整调用流程。

## 好效果

本 Skill 相对「基础 Agent 直接写 PPT」的增益在于把三类最易出错、最难复核的环节变成**确定性、
可复跑**的步骤：

- **数字与图注的正确性**：由 `parse_paper.py` 抽取的精确串绑定到页面，Agent 不再「按印象取整」；
  `slide_manifest.json` 记录每页实际写入的文本，`verify_deck.py` 再回读实际 PPTX 逐字比对。
- **模板与母版安全**：生成器只填充模板已有占位符，`inspect_template.py` 先行盘点布局，
  绝不直接改 `slideMasters`/`slideLayouts`；改一页不会改坏其余页。
- **导出与版本可复核**：`render_check.py` 产出真实 PDF + 逐页 PNG，页数/字体自动检查；
  `edit_deck.py` 为每次编辑记录 `{before, after, reason}`，支持逐页 diff 与回退。

以上每一环都留有可独立复核的产物（源文件、页面模型、逐页金标准、导出件、逐页 diff、运行状态），
满足「他人独立复跑并复核」的验收标准；增益来自实际运行产物，而非文字自述。

**相对现有方案与工具的创新边界**：通用 LLM 直接生成会把论文段落整段塞进文本框，并「按印象取整」
关键数字；通用 python-pptx / Quarto / Pandoc 脚本只做版式渲染，不建立「每页主张 → 论文图/表/章节」
的证据指针，也不在生成后独立回读真实 PPTX 逐字比对；商用美化工具聚焦视觉排版而不断言证据来源。
本 Skill 的边界在于「证据绑定 + 确定性生成 + 独立回读」三者闭环——数字逐字绑定、母版字节级不动、
导出后回读校验——这是上述方案不覆盖的学术演示可核验环节。
