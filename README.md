# Deskflow Harmony LAN

用一套 Windows 11 键鼠，通过局域网控制鸿蒙电脑（HarmonyOS 7 / API 26，如 MateBook Pro S）。
Win11 端为服务端，鸿蒙端为客户端，基于 Deskflow（Barrier 协议 v1.8）修改。

> 非 Deskflow 官方项目，与 Deskflow 项目无隶属关系。许可证为 GPL-2.0，见 `LICENSE` 与 `NOTICE`。

## 功能

- 鼠标、键盘、滚轮跨屏共享，从屏幕边缘穿越
- 服务端用 UDP 24801 广播，客户端自动扫描
- 首次用 6 位配对码配对，之后永久信任，可在服务端撤销
- 服务端界面可选择穿越边缘（上/下/左/右）
- 文字剪贴板双向同步（见限制）

## 已知限制

- **不支持图片同步，只同步文字。** 客户端只实现文本剪贴板；上游 Deskflow 1.26 抓取图片剪贴板有崩溃风险（deskflow#9869），所以已有意禁用。
- 鸿蒙到 Win11 的剪贴板：读取剪贴板需要受限权限，声明后安装会失败（9568289），目前只能通过粘贴按钮触发，体验有限。
- 每次连接可能弹出键鼠注入授权框（调试签名下系统不持久授权）。
- 仅限可信局域网：网关令牌为明文，没有 TLS。
- **部分应用的点击可能无效（未查明原因）**：例如汽水音乐的“领取”按钮，共享鼠标点击无反应，而触控板点击正常，同一应用的播放按钮用共享鼠标可用。抓取日志时未能确认点击是否送达该应用，原因未定位，可能是应用对注入输入的校验或风控，也可能是点击没有落在按钮上。遇到此类应用请改用触控板操作。
- 托盘悬停提示与右键菜单第一行固定显示“Deskflow 键鼠共享”，不显示连接状态。系统不会随状态刷新这些文字，状态以应用主界面为准。
- 未上架应用市场，需要自行签名侧载（见下）。

## 环境要求

- Win11，Python 3.10+（带 tkinter）
- Deskflow 1.26.0 Windows 版（取 `deskflow-core.exe`），自行下载：https://github.com/deskflow/deskflow/releases
- 鸿蒙电脑：HarmonyOS 7（API 26），开启开发者模式和无线调试
- 构建机：DevEco Studio、对应 SDK、`hdc`
- 两台设备在同一局域网

## 一、Win11 服务端

1. 解压 Deskflow，把其中文件放进 `win-server/deskflow-core/`，确保存在 `deskflow-core.exe`；或直接把 `win-server` 内容放到核心同目录。
2. 运行 `python server-app.py`。
3. 界面中点击启动，会启动核心（监听 127.0.0.1:24802）、网关（0.0.0.0:24800）和 UDP 广播。
4. 界面显示 6 位配对码。
5. 选择穿越边缘（鸿蒙在主屏下方就选「下」）。改边缘会重写配置并重启核心。
6. 防火墙放行 TCP 24800（仅专用网络、本地子网）和 UDP 24801。

配置中屏幕名：服务端 `WindowsPC`，客户端 `HarmonyPC`，需与客户端填写一致。

## 二、鸿蒙客户端：自己签名并侧载

调试签名绑定设备，**无法分发现成 HAP**，需自行构建：

1. 用 DevEco Studio 打开 `harmony-client/`。
2. File → Project Structure → Signing Configs，登录华为账号，勾选 Automatically generate signature（设备需连接并开启开发者模式）。
3. 签名信息写入本机，**不要提交**。详见 `harmony-client/signingConfigs/README.md`。
4. 构建 HAP：Build → Build Hap(s)。
5. 连接设备：`hdc tconn <设备IP>:<端口>`（无线调试端口会变）。
6. 安装：`hdc -t <设备IP:端口> install -r <entry-default-signed.hap 的绝对路径>`
7. 启动：`hdc -t <设备IP:端口> shell "aa start -a EntryAbility -b com.deskflow.ohospoc"`（屏幕需解锁）。

## 三、使用

1. 打开鸿蒙端应用，进入自动发现，选择服务端。
2. 首次输入服务端界面显示的配对码连接，成功后令牌保存，下次免码。
3. 首次连接按提示授权键鼠注入。
4. 将鼠标移到所设边缘，即进入鸿蒙屏幕；反方向移回。
5. 滚轮方向反了可在客户端开关调整。

## 四、撤销与换设备

- 撤销：服务端「已信任设备」列表中撤销，之后需重新配对。
- 换一台鸿蒙电脑：重新生成该设备的调试签名、重新构建安装，再配对。
- 换服务端电脑：在新电脑重复第一部分。

## 排错

- 扫描不到：确认同网段、UDP 24801 未被拦截。
- 连接中断：检查防火墙、核心是否运行。
- 无法启动应用：屏幕需解锁。
- 更多见 `harmony-client/docs/TROUBLESHOOTING.md`。

## 许可证

GPL-2.0，附 OpenSSL 例外（沿用 Deskflow）。第三方组件见 `NOTICE`。
