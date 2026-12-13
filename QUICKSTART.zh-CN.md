# 给新用户：在 Windows 跑起来

这个仓库提供配置和测速记录，**不包含模型，也不是在线推理服务**。每个人都要把 Strata 和模型装到自己的电脑上。建议先试 A，确认能聊天，再做 B。8 GB 显存是本项目的实测条件，不代表所有 8 GB 卡效果相同；测试机还有约 32 GB 内存。原始 IQ3_S 分片合计约 29.8 GB，转换另占磁盘空间，不要只按下载体积留空间。

## A. 只想试用 Qwen4：先跑 Strata 默认档

1. 去 [Strata 官方 Releases](https://github.com/Niko1221/Strata/releases) 下载 Windows 版。选 NVIDIA/CUDA 运行方式，让 Strata 完成引擎和模型准备。
2. 在模型设置里选 Qwen4-35B-A3B。想贴近本项目，选 [Unsloth UD-IQ3_S GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ3_S)。如果你的 Strata 版本不列出这一档，按[官方说明](https://github.com/Niko1221/Strata)导入 GGUF；不要把别的量化档的成绩当成本项目的成绩。先用较小上下文确认能加载，不要同时运行多个模型。
3. 用 Strata 自带界面发一句「只回答数字 41」。能得到正文就说明模型能用。**这条路线不保证已经应用本仓库的 350K 配置。**

## B. 应用本仓库的 350K 设置

### 1. 准备本地文件

从 [Code → Download ZIP](https://github.com/TheFlyFly/qwen4-35b-8gb-350k/archive/refs/heads/main.zip) 下载本仓库并解压。另备与 Strata Windows CUDA 0.1.77 引擎匹配的 Strata 源码/工具，两个原始 GGUF 分片，和 [RadixArk 原始 DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/e2d573467f835d61d460885e34eb2b0fdd52f187)。以下路径都只是示例。

- **目标模型：**优先用 Strata 的 Qwen4 GGUF 安装步骤生成 `trunk40.gguf` 和原生 `pack`。若用源码工具手动转换，在 Strata 源码根目录执行下方命令。原始第二分片保留，不要拿 trunk 当 PLE 文件。
- **草稿模型：**可以用 Strata 已经准备的 `qwen4-35b-a3b-dflash2.q4_0-selq4.pack`，或者对上述固定版本的 RadixArk 文件转包。若使用第一种，仍要确认取到的是 Qwen4 的 pack，而不是其他模型的。
- **草稿词表：**使用匹配版本 Strata 配套的 `draft_vocab.bin`（实测 CJK 词表 SHA-256：`b1e1d3a7a9e4bf862dcd5923ce661fb59bbd07907e594df5cf86a62ac235cb91`）。可以用 PowerShell 的 `Get-FileHash` 检查。不同草稿 pack／词表会改变速度，不能等同于该仓库里的跑分。

```powershell
# 在包含 tools/ 的 Strata 源码根目录运行。先替换路径。
python tools/qwen4_split_gguf.py --gguf "C:/Models/Qwen4-35B-A3B-UD-IQ3_S-00001-of-00002.gguf" --out "C:/Models/trunk40.gguf"
python tools/iq_pack.py --gguf "C:/Models/trunk40.gguf" --out "C:/Models/pack" --compat-bf16
# 若没有现成 pack，在 Strata 的 Python 环境安装 numpy 后，从固定版本的 checkpoint 转包：
python tools/dflash2_pack.py "C:/Drafter/model.safetensors" "C:/Drafter/config.json" "C:/Drafter/qwen4-dflash2-selq4.pack" --q4_0-selector
Get-FileHash "C:/Drafter/qwen4-dflash2-selq4.pack" -Algorithm SHA256
```

实测草稿 pack SHA-256：`5998c27230a728413d0011a3f9522ea9f856b1ccd8d7f078c4a3335b62ff008b`。以上命令对应工具的本机参数和已用产物；没有在一台全新电脑上重新下载所有权重并完整重装验证。有已经准备好的文件时，不需要重复转换。

### 2. 生成你自己的配置并启动

在本仓库解压目录运行。启动服务时用 Strata 已配好依赖的 Python 环境。若 8080 被占用，服务和后续命令一起换一个未占用端口。

```powershell
python make_config.py --exe "C:/Strata/strata.exe" --trunk "C:/Models/trunk40.gguf" --pack "C:/Models/pack" --ple "C:/Models/Qwen4-35B-A3B-UD-IQ3_S-00002-of-00002.gguf" --draft "C:/Drafter/qwen4-dflash2-selq4.pack" --vocab "C:/Strata/terminal/data/draft_vocab.bin" --output "daily350.json"
python -X utf8 "C:/Strata/terminal/serve/server.py" --engine strata --config "daily350.json" --host 127.0.0.1 --port 8080 --offline --lazy
```

可用 `--profile` 指定你自己在同一模型上生成的专家热度文件；初次安装可以不加。无 profile 的首次启动和速度不保证与报告一致。配置生成脚本不会覆盖已有文件。

### 3. 验证，再接 Cherry Studio

另开一个 PowerShell，在本仓库目录运行：

```powershell
python check_api.py --url http://127.0.0.1:8080/v1 --expect-context 358400
```

第一次正式回复可能要先加载模型。脚本会列出实际模型 ID，发一条短请求，并在后端提供相应字段时检查窗口。然后在 Cherry Studio 的「模型服务」里添加 **OpenAI 兼容**服务：API 地址填 `http://127.0.0.1:8080/v1`，模型 ID 用脚本打印的 ID。把它选为默认模型或在对话中切换即可。不要把这里的本机地址开放到公网。

- **连不上：**先确认启动窗口没关闭、端口一致；在 PowerShell 里直接打开模型列表或跑上面的脚本。
- **模型能列出但请求报错：**核对 Strata 的首次加载日志、分片、trunk、pack 和 draft vocab 是否来自匹配版本；排除另一模型或浏览器占用大部分显存。
- **回复了但窗口没验证：**有些代理在模型列表中不公布窗口；看 Strata 启动日志的 context 值，不要只看 Cherry Studio 显示的数字。
- **8 GB 卡加载不稳：**先用路线 A 验证缩小的窗口。不要为复现而禁用分页或把显存预留压到零。

