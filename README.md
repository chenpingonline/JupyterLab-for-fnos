# JupyterLab for fnOS

适用于 x86_64 和 ARM64 飞牛设备的单用户应用。从飞牛桌面打开 **JupyterLab** 即可编写和运行 Python 笔记本。首次打开应用的飞牛管理员成为此实例的使用者。

飞牛桌面和应用中心图标使用 JupyterLab Desktop 官方资源中的 64 和 256 像素原图。[图标来源](https://github.com/jupyterlab/jupyterlab-desktop/blob/9107ff402a715a38eb82fc04e62a8802614b0b37/dist-resources/icons/icon.ico)

JupyterLab 开发者为 [Jupyter](https://jupyter.org)，飞牛 FPK 由 [chenping](https://github.com/chenpingonline) 打包发布。

## 安装和使用

在飞牛应用中心选择「手动安装」，打开与设备架构匹配的 FPK。已发布的安装包可从 [GitHub Releases](https://github.com/chenpingonline/JupyterLab-for-fnos/releases/latest) 下载。应用声明依赖飞牛的 `python312`，解释器由应用中心提供。FPK 自带锁定的 JupyterLab 依赖 wheel，安装或升级时，应用账号会在本机准备服务环境、默认 Python 内核和官方简体中文语言包。下载飞牛运行时或新增在线 Python 库需要网络。

界面语言可从 **Settings → Language → Chinese (Simplified, China)** 切换，确认后页面会刷新。

1. 打开 **JupyterLab**，在启动器的 Notebook 区域选择 **Python 3.12**。
2. 输入 Python 代码，按 Shift + Enter 执行单元格。需要额外的库时，在笔记本中运行 `%pip install 包名`，库会安装到当前内核的环境中。
3. 笔记保存在应用共享目录 `jupyterlab/notebooks`，可从飞牛文件管理导入和导出。升级前已注册的项目内核仍可在笔记本中选择。

## 构建

构建机需要 Python 3、Docker 和 fnpack 1.3.3。首次签名时，在本机证书和私钥所在目录运行 `fnpack cert import -key ./developer.key -crt ./developer.crt`。导入后，分别运行 `./scripts/build.sh x86_64` 和 `./scripts/build.sh arm64`，fnpack 会使用已导入的开发者证书签名，并在 `dist/` 生成对应的 FPK 和 SHA-256 文件。依赖锁位于 `requirements.lock`。首次构建使用对应 Linux 架构的 Python 3.12 下载 wheel，后续可复用通过锁文件哈希校验的缓存。NAS 上只运行飞牛原生应用。

升级依赖时修改 `requirements.in`，再运行：

```sh
uv pip compile requirements.in --python-version 3.12 --python-platform x86_64-manylinux_2_28 --only-binary :all: --generate-hashes --no-annotate --no-header -o requirements.lock
./scripts/build.sh x86_64
./scripts/build.sh arm64
```

## 运行与访问

服务以应用账号运行，HTTP 和内核 WebSocket 共用飞牛网关 `/app/jupyterlab/` 和安装目录的 Unix Socket。每次请求校验飞牛网关转发的管理员标志和绑定的用户 ID。笔记本代码拥有应用账号的文件权限，额外的数据目录按需在飞牛中授权。运行日志位于 `TRIM_PKGVAR/server.log`。

## 实机验收

0.1.2 已在 x86_64 飞牛设备上从 0.1.1 原位升级。桌面只显示 JupyterLab，旧环境管理页面及 API 返回 404。启动器能看到升级前的项目内核，默认 Python 3.12 内核已在 JupyterLab 控制台执行计算。

0.1.1 在 x86_64 飞牛设备上通过应用中心安装，并复用了飞牛 Python 3.12。通过 HTTPS 桌面入口创建项目环境、安装 openpyxl 3.1.5，在该内核中读写临时 CSV 并得到合计 42。保存和刷新笔记后，内核 ID 一致，原变量可继续参与计算。保留数据卸载后在原存储空间重装，笔记、已保存的输出、项目环境及依赖均可用。此轮使用 NAS 的 HTTPS 域名，FN Connect 待单独验证。
