# MultiCoin Web Miner (Windows)

中文本机 Web 挖矿管理面板，支持手动配置 XMR、ZEPH、ETC、RVN、ERG、LTC、DOGE 和自定义币种。面板本身不捆绑第三方矿工二进制文件；请从矿工官方发布渠道下载并确认文件签名/哈希，再在界面中填写 `.exe` 路径。

## 重要的算法/硬件说明

| 币种 | 算法 | 常见硬件 | 说明 |
|---|---|---|---|
| XMR | RandomX | CPU | XMRig 参数模板 |
| ZEPH | RandomX 系列 | CPU | 需确认矿工版本及矿池支持 |
| ETC | Etchash | GPU | 需选用兼容显卡的矿工 |
| RVN | KawPow | GPU | 需选用兼容显卡的矿工 |
| ERG | Autolykos | GPU | 需确认矿工版本兼容性 |
| LTC | Scrypt | ASIC | 通常需要专用 Scrypt ASIC |
| DOGE | Scrypt | ASIC | 通常与 LTC 合并挖矿，通常需要 ASIC |
| 自定义 | 自定义 | CPU/GPU/ASIC | 自行填写矿工参数模板 |

**本项目是矿工进程管理器，不是矿工本体。** 每个算法所需矿工不同；ETC/RVN/ERG 等 GPU 算法不能仅凭“支持 GPU”就自动运行，必须选对矿工及其 CLI 参数。LTC/DOGE 普通 PC CPU/GPU 基本不具备经济挖矿可行性，界面允许填写 ASIC 兼容软件或设备接入参数。

## 安装运行

1. Windows 10/11 x64 安装 Python 3.11 或更新版本，并勾选 `Add Python to PATH`。
2. 解压本项目，右键 `install.ps1` 选择使用 PowerShell 运行，或双击 `start.bat` 自动创建虚拟环境并安装依赖。
3. 浏览器打开 `http://127.0.0.1:8080`，首次创建管理员账号。
4. 选择币种，填写钱包/矿工用户名、矿池、端口、矿工 exe 路径和参数模板，保存后点击开始。

## 编译真正的 Windows Setup.exe

在 Windows 电脑安装 Inno Setup 6，然后双击 `build-installer.bat`。它会调用 `setup.iss` 编译出 `dist\MultiCoin-Web-Miner-Setup.exe`。此开发环境是 Linux，未安装 Windows 安装程序编译器，因此 ZIP 中提供完整安装脚本与 Inno Setup 工程，但不伪称已生成/测试 Setup.exe。

## 参数模板

可在参数中使用：`{pool}`、`{port}`、`{wallet}`、`{worker}`、`{threads}`、`{cpu_limit}`。参数以 argv 方式传递，不通过 shell 执行。不同矿工 CLI 参数并不统一，使用前请对照该矿工官方文档修改模板。

## 安全与限制

- Web 服务仅绑定 `127.0.0.1`，不会向局域网/公网开放。
- 不捆绑矿工程序，不自动下载或静默运行挖矿软件。
- 首次创建管理员；密码使用 Werkzeug 安全哈希存储。
- CPU 使用率限制只是传给矿工的提示参数，并非所有矿工都支持；需查看矿工文档。GPU 选项也依赖矿工自身参数。
- 挖矿前确认设备散热、电源、功耗和矿池条款。
