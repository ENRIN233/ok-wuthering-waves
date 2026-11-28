"""Fork-only add-ons that ship as part of the app.

这些模块原本以 `ok_import/` 外接插件的形式安装，现在直接进本体：
`config.py` 的 `custom_tabs` 把它们挂到界面，随 release 一起分发，
不再依赖用户目录里的插件副本。

这里只放 fork 自己维护的东西，不放上游代码；页面样式与运行时都复用
`ok/` 的公开接口（`CustomTab`、`ok.ui.qt.kit.*`），因此不受上游改动影响。
"""
