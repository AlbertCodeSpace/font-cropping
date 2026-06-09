# font-cropping

游戏字体裁剪工具。把原始字体放进 `input/`，把要保留的字符写进 `config/*.txt`，跑一行命令，就能在 `output/` 拿到裁剪后的字体（`.ttf` + `.woff2`）和一份统计报告。

中文字体动辄 10～50 MB，但游戏里实际只用到其中几百个字符。裁剪掉用不到的字形后通常只剩几十到一百多 KB。拿仓库自带的例子来说，Arial Unicode（22.2 MB）按 143 个字符裁剪后是 67.7 KB（ttf）/ 37.8 KB（woff2），省了约 99.7%。

适合 Cocos、微信小游戏、Web 游戏这类需要控制字体体积的项目接进构建流程。

## 原理

游戏只用到完整字体的一小部分字符——UI 文案、技能名、道具名、职业名、数字符号等，却要打包整个字库。这个工具做的就是子集化（subset）：把配置里列出的字符和原始字体一对照，只保留需要的字形。

## 快速开始

```bash
# 安装依赖，建议用虚拟环境
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 把字体（.ttf/.otf/.woff/.woff2）拷进 input/
cp /path/to/YourFont.ttf input/

# 编辑 config/*.txt，写上要保留的字符（仓库已带示例）

# 运行
python run.py
```

需要 Python 3.10+。依赖 [fontTools](https://github.com/fonttools/fonttools) 做子集化，`brotli` 生成 woff2。

## 目录结构

```
font-cropping/
├─ input/             原始字体（.ttf/.otf/.woff/.woff2）
├─ output/            裁剪产物和报告
├─ config/            字符配置，扫描所有 .txt 并合并去重
│  ├─ base.txt        数字 / 字母 / 标点 / 空格 / 常用符号
│  └─ game.txt        技能名 / 职业名 / 关卡名 / 道具名等游戏文案
├─ src/
│  ├─ main.py         CLI 入口，参数解析和流程编排
│  ├─ config_loader.py 读取并合并 config 文本，去重、保留空格
│  ├─ font_scanner.py 扫描 input 下的字体文件
│  ├─ font_cropper.py 调 fontTools 子集化，检测缺失字符
│  ├─ reporter.py     控制台统计，生成 report.json / chars.final.txt / missing-chars.txt
│  └─ utils.py        体积格式化、百分比等
├─ tests/             单元测试（不依赖字体二进制）
├─ run.py             运行入口，等价于 python -m src.main
├─ requirements.txt
└─ README.md
```

`config/` 可以按需拆成多个 `.txt`，比如再加一个 `extra.txt` 放临时补充的字符——工具会扫描整个目录并合并。clone 下来放入字体就能跑。

## 命令行参数

```bash
python run.py [选项]
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--input <dir>` | `input` | 原始字体目录 |
| `--config <dir>` | `config` | 字符配置目录，递归扫描 `**/*.txt` |
| `--output <dir>` | `output` | 输出目录，不存在会自动创建 |
| `--format <fmt>` | `both` | 输出格式：`ttf` / `woff2` / `both` |
| `--no-overwrite` | 关 | output 已有同名文件时跳过而非覆盖 |
| `--verbose` | 关 | 打印更详细的信息，含 fontTools 子集化日志 |
| `--version` | — | 打印版本号 |

```bash
python run.py                  # 同时输出 ttf + woff2
python run.py --format woff2   # 只要 woff2，Web / 小游戏
python run.py --format ttf     # 只要 ttf，引擎本地优先
python run.py --no-overwrite   # 增量场景，保护已有产物
```

## 字符配置规则

- 扫描 `config/` 下所有 `.txt`（含子目录），把内容拆成单字符、去重后用于裁剪。
- 空格会保留；换行、回车、制表符会被忽略，字体一般不需要这些控制字符。
- 字符按首次出现顺序保存，方便排查某个字来自哪个配置文件。
- 文件名不限，推荐按 `base.txt` / `game.txt` 这种分类命名。
- 配置里可以直接写完整文案或带占位符的模板（比如 `攻击 +{value}%`），工具只提取其中出现过的字符，不解析模板语义。

想保留空格，在某一行里放一个真实空格即可，示例 `base.txt` 已经包含。

## 输出产物

| 文件 | 说明 |
|---|---|
| `<字体名>.cropped.ttf` | 裁剪后的 TTF（`--format ttf`/`both`） |
| `<字体名>.cropped.woff2` | 裁剪后的 WOFF2（`--format woff2`/`both`） |
| `chars.final.txt` | 最终字符集，方便人工核对 |
| `missing-chars.txt` | 字体不支持的字符清单，按字体分组，没有缺失就不生成 |
| `report.json` | 机器可读的完整报告 |

控制台输出大致是这样：

```text
font-cropping v1.0.0

[Config]
- config files: 2
  - base.txt
  - game.txt
- total raw chars: 150
- unique chars: 143

[Input]
- fonts found: 1
  - ArialUnicode.ttf

[Cropping]
ArialUnicode.ttf
- original size: 22.20 MB
- output ttf:     67.68 KB
- output woff2:   37.76 KB
- saved:         99.7%
- status:        success

[Output]
- output/ArialUnicode.cropped.ttf
- output/ArialUnicode.cropped.woff2
- output/chars.final.txt
- output/report.json

Done.
```

`report.json` 的结构：

```json
{
  "project": "font-cropping",
  "generatedAt": "2026-06-09T08:00:58Z",
  "config": {
    "files": ["base.txt", "game.txt"],
    "rawCharCount": 150,
    "uniqueCharCount": 143,
    "uniqueChars": "0123456789abc..."
  },
  "fonts": [
    {
      "input": "input/ArialUnicode.ttf",
      "status": "success",
      "missingCharCount": 0,
      "outputs": [
        { "format": "ttf",   "path": "output/ArialUnicode.cropped.ttf",   "originalSizeBytes": 23278008, "outputSizeBytes": 69300, "savedPercent": 99.7 },
        { "format": "woff2", "path": "output/ArialUnicode.cropped.woff2", "originalSizeBytes": 23278008, "outputSizeBytes": 38664, "savedPercent": 99.83 }
      ]
    }
  ]
}
```

## 边界情况

| 情况 | 处理方式 |
|---|---|
| `config` 里没有任何字符 | 终止运行，提示补充字符，退出码 1 |
| `input` 里没有字体 | 终止运行，提示放入字体，退出码 1 |
| 某些字符字体不支持 | 写入 `missing-chars.txt`，仍输出已支持的字符，不中断 |
| 某个字体处理失败 | 该字体标记 `status=error`，继续处理其余字体，整体退出码 2 |
| 输出目录不存在 | 自动创建 |
| output 已有同名文件 | 默认覆盖，加 `--no-overwrite` 则跳过 |
| 配置里有重复字符 | 自动去重，同时统计 raw / unique 两个数量 |

退出码约定：`0` 全部成功，`1` 前置校验失败（无字符或无字体），`2` 有字体裁剪出错。接 CI / 构建脚本时可以据此判断成败。

## 用在游戏项目里

开发阶段直接用完整字体就行。准备打包上线时，把 UI 文案、技能名、道具名、职业名、关卡名等写进 `config/*.txt`，跑 `python run.py`，用 `output/` 里的裁剪字体替换原字体。引擎本地优先验 `.ttf`，小游戏 / Web 平台优先验 `.woff2`。

## 开发与测试

```bash
# 单元测试，不依赖字体二进制
python tests/test_basic.py
# 装了 pytest 的话
pip install pytest && pytest
```

代码按模块拆开（配置、扫描、裁剪、报告、工具），方便扩展。可以再加的方向：`--scan-project` 自动扫 Cocos 的 ts/json/prefab/scene 文本、HTML 可视化报告等。

## License

[MIT](./LICENSE)
