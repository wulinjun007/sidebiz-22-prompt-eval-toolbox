# sidebiz-22-prompt-eval-toolbox

方向 22：AI 提示词 + 自动化小脚本工具箱（提示词评估台）。

- 页面：https://wulinjun007.github.io/sidebiz-22-prompt-eval-toolbox/
- 完整报告：report.md
- 脚本：scripts/
- 测试：trials/

网页工具纯前端，不调用模型，不读取任何凭据。示例输出为人工编写。代码 MIT。

## 设计与实现

- 视觉：Apple Keynote 与 appleslides.com 式单页叙事、bento 网格、深浅场交替；系统字体栈（SF Pro / PingFang SC），克制的银灰渐变与蓝色强调。
- 组件与规范参考：Apple Human Interface Guidelines、shadcn/ui、Radix Primitives、Base UI、Geist、Motion 的动效与可访问性做法。
- 动效：只改 transform / opacity；统一 easeOutQuint 曲线 `cubic-bezier(.22,1,.36,1)`；IntersectionObserver 单次触发；滚动进度条、导航高亮、图表生长、数字滚动；`prefers-reduced-motion` 下全部关闭并直接显示。
- 可视化：GitHub 四维堆叠条 + 状态筛选、六层全球坐标栈、地域分段条、规模基准横条与正则回溯柱状图、风险构成条、链路分支图。全部为 HTML / CSS / 内联 SVG，无外链图片。
- 复现：`python3 _gen_site.py` 生成 index.html / report.md / README.md；`python3 trials/fetch_global.py` 更新全球数据；`node trials/t7_page.mjs` 跑页面测试。
