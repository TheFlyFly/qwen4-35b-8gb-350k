# Qwen4 35B：8 GB Windows 350K 日用配置

本项目分享 **Qwen4-35B-A3B 的本地推理配置和实测数据**，不是新训练的模型，也不是 Strata 或 Qwen 官方项目。默认档是 350K（358,400 token），不是 450K/512K。测试环境：Windows、RTX 4070 Laptop 8,188 MiB、约 31.2 GiB 可用物理内存，Strata CUDA 13 Windows 0.1.77（构建提交 `84b1e8307f54`）。

## 如何配置

从零开始请读：[Windows 安装与上手指南](QUICKSTART.zh-CN.md)。已有环境可直接看下方配置。

1. 从 [Strata Releases](https://github.com/Niko1221/Strata/releases)、[Unsloth GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ3_S) 和 [RadixArk DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) 获取相应组件。使用原版 Strata 的 Qwen4 GGUF 转换/打包流程：保留 PLE 第二分片，准备可供 `--native` 使用的 trunk GGUF、密集张量 pack 和 tokenizer。此处不重新分发权重、第三方程序或打包产物；上游组件各自适用原许可。
2. 准备 Strata 兼容的 DFlash2 pack 及 draft vocab。实测 pack 为 **222,655,488 字节**，SHA-256 为 `5998c27230a728413d0011a3f9522ea9f856b1ccd8d7f078c4a3335b62ff008b`（选择器量化版本）。使用不同 pack 或专家初始分布，跑分不会完全复现。专家 profile 用自己机器和语料生成；该项可省略，但不能把省略后的结果称为完全相同配置。此仓库不是一键安装器。
3. 在仓库目录运行（每个路径替换为你的本地文件）：

```powershell
python make_config.py --exe "C:/Strata/strata.exe" --trunk "C:/Qwen/trunk.gguf" --pack "C:/Qwen/pack" --ple "C:/Qwen/model-00002-of-00002.gguf" --draft "C:/Qwen/dflash2.pack" --vocab "C:/Qwen/draft_vocab.bin" --output "daily350.json"
python -X utf8 "完整路径/terminal/serve/server.py" --engine strata --config "daily350.json" --host 127.0.0.1 --port 8080 --offline --lazy
```

先检查 `http://127.0.0.1:8080/v1/models`。Cherry Studio 里添加 OpenAI 兼容服务，本机 API 地址填 `http://127.0.0.1:8080/v1`，模型 ID 按接口返回值填写。本文只给单模型服务示例；实测工作台在代理后用 **Qwen4-35B-A3B** 作为默认模型。保持回环绑定，不要未经鉴权直接公开端口。

**日用档关键参数：**K8V4 KV、20,480 个 GPU 常驻 KV 槽、溢出驻留主机内存，固定预填充分块 3072；DFlash2 以 K=6、置信阈值 0.35、block-input、不回退；专家缓存自适应每 4 步检查、最小增益 3；YaRN 1.3671875；默认推理 low。配置请求保留 512 MiB 显存，该 Windows 服务实测提高到了 640 MiB。默认 350K 和以下 auto/native 实验档不要混为一谈。

## 测试结果

完整表格见：[各场景 Prefill、Decode 与低／中／高同题测试](BENCHMARKS.zh-CN.md)。

| 场景 | 350K 日用档 | 450K 实验档 | 512K 实验档 |
|---|---:|---:|---:|
| 实际长文输入 | 349,918 | 443,288 | 500,111 |
| 初次读到正文 | 219.9 秒 | 282.7 秒 | 341.9 秒 |
| 初次检索，12 个埋点 | 12/12 | 12/12 | 12/12 |
| 复用同一材料后的正文首字 | 约 4.9 秒 | 20.4 秒 | 3.9 秒 |
| 便利店完整生成耗时 | 357.8 秒 | 392.9 秒 | 499.9 秒 |
| 便利店生成速度（含思考） | 104.3 tok/s | 102.4 tok/s | 100.4 tok/s |
| 便利店首段 HTML | 171.2 秒 | 203.4 秒 | 294.8 秒 |
| 未修复首稿在 Edge | 初始渲染通过，未确认完整动作与视觉一致 | 顾客更新引用未定义变量，动画停止 | 雨效着色器编译报错，缺完整离店过程 |

- 长文三列的输入、生成内容和实际缓存比例不同，**不能拿它们做速度排名**；12/12 是合成检索，不是通用长文正确率。74,827 token 的跨段信息题，350K/450K/512K 正文首字分别约 50.2/40.5/40.7 秒。
- **单变量测预填充：**同一 350K 配置只改 `3072 → auto`，同 55K 请求首字 37.0→25.4 秒，另一份 55K 33.1→25.2 秒；同 87K 为 53.6→40.7 秒，三组仍为 12/12。吐字有快有慢。该实验不等同于默认配置。
- 便利店使用相同原提示词、相同采样参数、高推理、不加人工输出预算，从空白生成；本仓库不分发私有提示词、生成 HTML 或手工修过的场景。模型请求耗时不含浏览器验收和任何修复。一份 HTML 不能证明某个上下文长度必然影响创作质量。
- SQL：两档最终查询均通过同一个合成 SQLite 数据集；512K 一次只返回了一条 SQL，350K 首次还输出了不完整草稿。数学、翻译、模拟工具和开关滑条 Canvas 均为小样本。此部署未验证视觉输入。
- `data/` 提供脱敏的测速汇总，包含实际输入、缓存、输出、思考、首正文、首 HTML、整次耗时和停止原因（各记录以实际字段为准）。机器、功耗、内存压力和文本均影响结果。不能直接与 [另一份 8 GB 项目](https://github.com/wiseaser/qwen4-35b-on-8gb-vram-80toks) 的跨机器跑分宣称胜负。

## 结论

保留 **350K 日用档**。更大窗口证明了容量，但在这次创作验收里没有替代日用版。公开内容不包含个人路径、账户设置、聊天、密钥、模型文件或参考素材。



