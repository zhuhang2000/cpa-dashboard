# 前端样式

## 全局加载顺序

[`index.css`](./index.css) 是全局样式入口。新增文件时，按以下顺序添加 `@import`。

1. [`base/tokens.css`](./base/tokens.css) 和 [`base/base.css`](./base/base.css) 定义主题变量、元素重置和排版工具类。
2. `components/` 先加载按钮、输入框和卡片等基础控件。
3. `layout/` 定义应用框架、页面布局和网格。
4. `components/` 再加载表格、徽章、弹窗等其余通用样式。
5. `views/` 和 `themes/` 依次加载页面样式和主题覆盖。
6. [`base/responsive.css`](./base/responsive.css) 处理全局响应式布局，保持最后加载。

## 维护约定

- 组件私有样式和局部断点写在对应 Vue 文件的 `<style scoped>` 中，跨组件复用的规则放入全局样式。
- 颜色、圆角、阴影等优先使用 `base/tokens.css` 中的变量。
- 新增按钮变体时，在 `.btn` 之后覆盖 `--btn-*` 变量，沿用通用交互规则。详见 [`components/buttons.css`](./components/buttons.css)。
