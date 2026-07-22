# STRM 内容预览设计

## 目标

在系统配置页的“STRM 生成”分组中增加只读的“STRM 内容预览”，让管理员在保存配置前看到当前基础地址和播放地址模板最终生成的 `.strm` 文件内容。

## 展示位置

- 预览位于“STRM 生成”卡片现有配置项之后。
- 标题显示为“STRM 内容预览”。
- 使用全宽只读输入框展示单行 URL，并使用等宽字体。
- 预览说明明确该内容使用示例媒体参数生成，不会写入文件。

## 实时更新

- 修改 `strm.base_url` 时立即重新计算预览。
- 修改 `strm.url_template` 时立即重新计算预览。
- 不发送额外网络请求，不要求先保存配置。
- `strm.url_template` 为空时使用后端默认模板：

```text
{base_url}/{encoded_filename}?pickcode={encoded_pickcode}
```

## 示例变量

无法从系统配置中确定的媒体变量使用固定示例字符填充：

- `{filename}`：`Example.Movie.2024.mkv`
- `{encoded_filename}`：`Example.Movie.2024.mkv` 经过 URL 编码后的值
- `{pickcode}`：`samplepickcode`
- `{encoded_pickcode}`：`samplepickcode` 经过 URL 编码后的值
- `{path}`：`/115/Movies/Example.Movie.2024.mkv`
- `{basename}`：`Example.Movie.2024`
- `{base_url}`：当前 `strm.base_url` 去除首尾空白和末尾 `/` 后的值
- `{url}`：使用当前基础地址、示例文件名和示例 pickcode 生成的默认播放 URL

前端 URL 编码使用 `encodeURIComponent`，与后端 `urllib.parse.quote` 对示例文件名和 pickcode 的结果保持一致。

## 模板解析规则

- 支持后端现有的全部模板变量：`url`、`base_url`、`filename`、`encoded_filename`、`pickcode`、`encoded_pickcode`、`path`、`basename`。
- 使用全局替换处理同一变量出现多次的情况。
- 模板包含不支持的变量时，不生成误导性 URL。
- 错误状态在预览区域显示“无法预览：不支持的模板变量 {变量名}”，并使用错误样式。
- 基础地址为空时显示“请先填写媒体访问基础地址”。

## 实现范围

- 在 `Settings.vue` 中增加预览计算属性和模板变量替换函数。
- 只在 `group.id === 'strm'` 的配置行后渲染预览区域。
- 在共享样式中增加预览说明、只读框和错误状态样式。
- 不修改后端 STRM 生成逻辑、设置 API 或数据库结构。

## 响应式要求

- 桌面端预览说明和只读框延续现有设置行的左右布局。
- 窄屏下随 `.setting-row` 自动改为上下排列。
- 长 URL 可以横向滚动或在输入框内查看，不撑破卡片宽度。

## 验收标准

- “STRM 生成”分组末尾显示“STRM 内容预览”。
- 修改 `strm.base_url` 或 `strm.url_template` 后预览立即变化。
- 默认模板生成类似 `https://example.com/media/Example.Movie.2024.mkv?pickcode=samplepickcode` 的内容。
- 所有后端支持的模板变量均可预览。
- 不支持的变量和空基础地址提供明确提示。
- 前端生产构建成功。
- Docker 页面与静态资源可正常访问。
