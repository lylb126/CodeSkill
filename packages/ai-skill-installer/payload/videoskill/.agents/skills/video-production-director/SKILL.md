---
name: video-production-director
description: 策划、制作、编辑和审查视频；适用于产品宣传、技术科普、品牌影片、软件演示及实拍剪辑。先确定叙事与节奏、做动态预演，通过设计门槛后制作并自主审片。仅局部编辑时走专项流程。
---
# 视频导演与制作
1. 读取项目已有品牌、视频、设计规范、历史反馈及素材清单；记录冲突，不覆盖用户已确认决策。
2. 读取 references/product-context.md 核实真实产品和规范。判断任务范围和授权：完整制作默认共同创作；明确授权自主制作时连续推进；局部编辑只加载相关规范并保留其他轨道。只询问阻塞决策的必要问题。
3. 完整制作必须读取 references/direction.md、references/research.md，维护 catalogs/references.json 的案例证据，输出 brief、参考分析和三个实质不同的方案。共同创作等待方向确认；自主模式记录选择依据。参考无法观看时明确标记，不能虚构拆解；必要时暂停方向锁定。
4. 读取 references/storyboard.md、references/visual.md、references/audio.md，按需读取 references/semantic-transition.md、references/motion-library.md，检索 catalogs/motion.json；完成叙事节拍、带时长预算的镜头表、声音方案和风格帧。先按 references/tools.md、references/iteration.md 验证预演工具与预算，通过 references/storyboard.md 的设计检查，再渲染整段低成本动态预演并实测；运行 scripts/validate_design.py，未通过或未观察的核心设计项不得进入正式制作。共同创作另需用户确认，确认不替代设计检查。
5. 验证正式渲染工具、素材许可、预算及输出规格。未经授权不付费、不上传私密素材、不发布。逐镜头实现，保持可编辑工程与确定性时间轴。
6. 读取 references/review.md，渲染实际成片，运行可用检测并进行独立审片；缺少视频或音频观察能力必须标记未验收，不得将技术可播放称为成片通过。自主发现问题、定位、修复并复评，不等待用户指出。按 templates/review.json 记录专项审查及时间戳；最多三轮自动修复为初始预算，仍失败则报告，不伪称合格。
7. 交付成片、可编辑工程、素材许可、方案、评审证据与未解决问题。用户反馈区分项目规则与通用规则，未经确认不提升为全局规范。
