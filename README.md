# DSH Welcome — Alex Brush 笔画启动动画

仿 Google Antigravity 的 DeepSeek Harness 启动欢迎动画：标题用 Alex Brush 按笔画顺序逐笔写出，随后粒子收束成鲸鱼，再揭幕真实的 DSH 界面。

## 目录

- `dsh-welcome-antigravity-plugin/` — 可直接安装的 DSH 插件。当前桌面环境已安装并启用。
- `dsh-welcome-antigravity-strokes.html` — 单文件预览，直接双击即可在浏览器查看完整动画。
- `welcome-preview-assets/` — 重建源文件：字体、鲸鱼蒙版、笔画数据、页面模板和构建脚本。

## 使用

### DSH 插件

- 动画显示期间按任意键可跳过；不显示跳过按钮。
- 在 DSH 的「插件 → Welcome 启动动画」设置页中切换深色 / 浅色。
- 换一台机器时，在 DSH 的「插件 → 添加插件」里选择 `dsh-welcome-antigravity-plugin` 文件夹即可安装。

### 独立预览

- 双击 `dsh-welcome-antigravity-strokes.html` 可播放完整动画。
- 右下角可切换深色 / 浅色配色；动画结束后按 `R` 可重播。

## 重建

在本文件夹中，用 Python 3 依次运行：

```powershell
python welcome-preview-assets\build_strokes.py
python welcome-preview-assets\build_plugin.py
```

第一条重建独立预览页，第二条把最新预览页打包进插件。之后在 DSH 插件管理中重新应用 / 重载插件即可。

## 字体

标题字体为 Alex Brush（SIL Open Font License 1.1），已内嵌进预览页和插件，无需联网。
