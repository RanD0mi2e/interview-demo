# Galgame & Adult RPG LLM Translator (DLsite / MTool / RPG Maker / Wolf RPG)

专门针对 **日系二次元美少女游戏（Galgame）** 与 **同人成人向 RPG（Eroge）** 研发的高性能大模型本地化翻译工具链。

完美适配 **MTool** 导出的 `ManualTransFile.json` 字典，深度融合 **DLsite / 同人黄油中文圈** 汉化标准与叙事风格。采用多线程并发批处理架构，内置引擎特征防护与断点续译持久化缓存。

---

## 目录

- [为什么需要专用译者工具？](#为什么需要专用译者工具)
- [八大核心翻译原则与角色设定](#八大核心翻译原则与角色设定)
- [项目架构与文件目录](#项目架构与文件目录)
- [快速开始](#快速开始)
  - [1. 配置环境](#1-配置环境)
  - [2. 命令行翻译（CLI）](#2-命令行翻译cli)
  - [3. Python 代码中调用](#3-python-代码中调用)
- [设定库与人设模版使用指南](#设定库与人设模版使用指南)
  - [模版 A：通用 20 大经典 ACG 角色全能模版](#模版-a通用-20-大经典-acg-角色全能模版)
  - [模版 B：人妻 / NTR 专属 10 级忠诚度阶梯模版](#模版-b人妻--ntr-专属-10-级忠诚度阶梯模版)
  - [模版定制与游戏专属字典注入](#模版定制与游戏专属字典注入)
- [核心防护机制说明](#核心防护机制说明)

---

## 为什么需要专用译者工具？

传统通用机翻（如 Google / 百度翻译）在日系黄油/RPG 上经常表现灾难，主要根源有四：
1. **安全审查与语境缺失**：公共机翻接口缺乏成人向与同人黑话语境，且触发审查导致荒谬机翻（例如将 *種付け* 翻成“播种”、*In Rut* 翻成“在车辙里”、*Tip* 翻成“提示”、*Cock* 翻成“公鸡”等）。
2. **断行导致上下文碎裂**：RPG 对话框字数限制导致一句话被硬拆成多行，单行独立机翻必然语序颠倒、前言不搭后语。
3. **MTool 贪婪子串陷阱**：在 MTool 机制下，若将英文字典中的独立短介词（如 `of`, `on`, `in`）翻译为中文短语，会导致游戏引擎中包含该子串的单词被粗暴替换（如 `GALLERY` 变成乱码）。
4. **引擎底库代码混杂**：MTool 导出的字典通常混杂了 Pixi.js / WebGL 着色器（Shader）、事件代号（`EV001`）、脚本变量（`\v[n]`, `$gameParty` 等），一旦被机翻会导致游戏直接崩溃闪退。

本项目专门针对上述痛点进行了全方位加固与深度调优。

---

## 八大核心翻译原则与角色设定

内置 Prompt 系统全面落实了以下 8 项高标准翻译规则：

| 规则 | 准则要求 |
| :--- | :--- |
| **1. 忠实优先** | 不增删、不改写、不“意译过头”；原文信息量、潜台词、语气层次及心理活动必须完整保留。 |
| **2. 性格还原** | 译文必须完全贴合角色身份（如傲娇骑士、高冷大小姐、雌小鬼、粗野盗贼等），彻底消除翻译腔与千篇一律的书面机械句。 |
| **3. 人称称谓** | 严格按设定处理第一人称（我/私/俺/仆/本大爷/妾身等）、第二人称（你/您/前辈/主人等）；`さん/ちゃん/様/先輩` 等敬称按语境精准本地化并全篇统一。 |
| **4. 口癖与语尾** | 角色的标志性口癖、语尾助词（如 `～のだ`、`～わ`、`～にゃ`、`～っす`）在中文中确立稳定映射，绝不时有时无。 |
| **5. 成人向内容** | 性描写、情色粗口、调教/屈辱/发情台词保留原意与原尺度，用词完全符合 **DLsite 同人黄油中文圈习惯**；不删减、不净化、不过度文艺化；呻吟、喘息、拟声词（如 `っ`、`あっ`、`んっ`、`はぁ`、`くちゅ`）按中文同人惯例处理并保持节奏感。 |
| **6. 演出感** | 保持视听演出节奏：台词分行、停顿、省略号（`……`）、破折号（`——`）、波浪号（`~`）、心号（`♥`）、音符（`♪`）以及括号内心独白（`（……）`）必须与原文严格对齐。 |
| **7. 术语统一** | 人名、地名、怪物名、专有名词、技能与道具全篇高度统一；支持外部注入专属设定字典。 |
| **8. 格式与安全** | 纯净 JSON 输出，绝不添加多余解释；严格保护游戏变量、转义符（`\r`, `\n`, `\v[n]`, `\c[n]`, `\G` 等）；对话引号统一使用 `「」` 或 `『』`，杜绝未转义半角双引号损坏 JSON 结构。 |

---

## 项目架构与文件目录

```text
translator/
├── config.py                 # 全局配置中心（支持 .env、环境变量或 CLI 覆盖）
├── prompts.py                # 角色形象构建器与提示词（包含 8 大原则与动态注入）
├── translate.py              # CLI 主入口与主业务协调类（GameTranslator）
├── test_suite.py             # 核心组件自动化回归测试套件
├── requirements.txt          # 依赖列表（基于 Python 标准库，零安装即开即用）
├── .env.example              # 环境变量配置模板
├── README.md                 # 项目完整使用手册
│
├── core/                     # 核心底层处理引擎
│   ├── __init__.py
│   ├── api_client.py         # HTTP 客户端（全局超时保护、指数退避重试、JSON 损坏正则自愈）
│   ├── text_filter.py        # 引擎特征识别与代码/符号过滤（Pixi.js Shader、事件、变量防护）
│   ├── text_formatter.py     # 标点符号与格式对齐器（括号对齐、换行符同步、演出符号保持）
│   ├── glossary_manager.py   # 术语表与中立词管理器（菜单直出、MTool 短词中立化）
│   └── cache_manager.py      # 线程安全持久化缓存（原子写入、脏数据阈值落盘、断点续译）
│
└── dicts/                    # 字典与设定库
    ├── common_menu_terms.json       # 常用 RPG / Galgame 菜单通用标准译名
    ├── neutralize_words.json        # 英文短介词中立化列表（防 MTool 贪婪匹配替换）
    ├── game_glossary_template.json  # 通用 20 大经典 ACG 角色与基础术语模版
    └── wife_archetypes.json         # 人妻 / NTR 专属 10 级忠诚度阶梯与 54 组核心术语库
```

---

## 快速开始

### 1. 配置环境

项目基于 **Python 3.8+ 原生标准库** 构建，**无需执行 `pip install` 安装任何三方库**。

复制 `.env.example` 为 `.env` 并填入你的 API Key：
```bash
cp .env.example .env
```
或直接在命令行传参指定 `--api-key`。

### 2. 命令行翻译（CLI）

#### ① 基础通用翻译（自动识别菜单、过滤代码）
直接传入游戏目录下的 `ManualTransFile.json` 即可开始：
```bash
python translate.py -i "F:/new_six/MyGame/ManualTransFile.json"
```

#### ② 搭载人妻/NTR 专属十级忠诚度阶梯与 54 组专业术语库
翻译人妻、出轨、寝取（NTR）、伦理向作品时推荐使用：
```bash
python translate.py -i "F:/new_six/MyGame/ManualTransFile.json" \
                    -g "translator/dicts/wife_archetypes.json" \
                    --game-title "寝取られ人妻の物語" \
                    --workers 8
```

#### ③ 搭载通用 20 大经典 ACG 人设与异世界世界观模版
翻译王道冒险、地下城异世界、恶堕调教类 RPG 时推荐使用：
```bash
python translate.py -i "F:/new_six/MyGame/ManualTransFile.json" \
                    -g "translator/dicts/game_glossary_template.json" \
                    --game-title "圣骑士罗娜的堕落物语" \
                    --workers 8
```

#### 命令行常用参数速查：

| 参数 | 缩写 | 默认值 | 作用说明 |
| :--- | :--- | :--- | :--- |
| `--input` | `-i` | *(必填)* | 目标 JSON 字典路径（如 `ManualTransFile.json`） |
| `--output` | `-o` | 覆盖原文件 | 输出文件路径（默认原地更新，并生成 `ManualTransFile_deepseek.json`） |
| `--api-key` | `-k` | `.env` 或环境变量 | 大模型 API Key（支持 DeepSeek / OpenAI 兼容接口） |
| `--model` | `-m` | `deepseek-chat` | 指定调用的模型名称 |
| `--api-url` | `-u` | DeepSeek 官方接口 | API 请求地址 |
| `--glossary`| `-g` | 无 | 游戏专属设定与术语表文件路径（JSON） |
| `--workers` | `-w` | `8` | 多线程并发请求数（推荐 4～10） |
| `--batch-size`| `-b`| `25` | 单次请求包含的文本条数 |
| `--game-title`| | 无 | 游戏名称（自动注入 Prompt 丰富背景） |
| `--game-synopsis`| | 无 | 游戏世界观与剧情设定（注入 Prompt 指导文风） |
| `--no-backup`| | `False` | 禁止自动生成 `.bak` 原始备份文件 |

---

### 3. Python 代码中调用

你也可以将 `GameTranslator` 嵌入到自己的自动化工作流中：

```python
from translator.config import TranslatorConfig
from translator.translate import GameTranslator

config = TranslatorConfig(
    api_key="your_api_key_here",
    model="deepseek-chat",
    max_workers=8,
    batch_size=25
)

# 传入人妻专属设定库
translator = GameTranslator(config=config, custom_glossary_file="translator/dicts/wife_archetypes.json")

translator.translate_file(
    input_file=r"F:\new_six\妻を寝取られ僕の30日\ManualTransFile.json",
    game_title="妻を寝取られ僕の30日",
    game_synopsis="关于出差在外的丈夫与留守妻子逐渐走向背德沦陷的故事。"
)
```

---

## 设定库与人设模版使用指南

项目在 `translator/dicts/` 下提供了两套经过深度打磨的模版文件，能够大幅提升大语言模型对特定角色声线与剧本题材的领悟力：

### 模版 A：通用 20 大经典 ACG 角色全能模版
* **文件路径**：[`translator/dicts/game_glossary_template.json`](file:///f:/pzj_project/front_end/interview-demo/translator/dicts/game_glossary_template.json)
* **涵盖角色类型**：
  1. 傲娇纯情骑士团长（罗娜）
  2. 市井轻浮浪子盗贼（费尔米）
  3. 温柔虔诚圣职修女（艾琳娜）
  4. 嚣张毒舌雌小鬼（莉莉丝）
  5. 高冷理性黑长直魔导士（赛西莉亚）
  6. 纯直忠犬兽人狼耳娘（希尔法）
  7. 成熟风情未亡人老板娘（克劳迪娅）
  8. 傲慢冷酷帝国女将军（贝蕾妮卡）
  9. 病娇执念青梅竹马（由乃）
  10. 荒蛮魔物/哥布林头领
  11. 刁蛮金发双马尾大小姐（露易丝）
  12. 千年吸血鬼真祖合法萝莉（卡蜜拉）
  13. 无口人造人战斗机械女仆（伊芙）
  14. 阴暗孤僻地雷系死灵术士（莫妮卡）
  15. 艳丽上位魅魔御姐（夏洛特）
  16. 豪爽不良辣妹武斗女（阿葵亚）
  17. 狂热恶堕受孕圣女（阿斯忒莉亚）
  18. 疯狂淫药研究炼金术士（法兰西斯卡）
  19. 以死尽忠冷酷女暗杀者（枫）
  20. 大和抚子贤惠人妻（樱子）

---

### 模版 B：人妻 / NTR 专属 10 级忠诚度阶梯模版
* **文件路径**：[`translator/dicts/wife_archetypes.json`](file:///f:/pzj_project/front_end/interview-demo/translator/dicts/wife_archetypes.json)
* **核心亮点**：
  - **10 级忠诚度心理阶梯**：从 `100% 结衣`（金石之贞 · 誓死捍卫）、`90% 绫香`（软肋受制）、`80% 早纪`（借口牺牲）、`50% 诗织`（身心割裂绝对中立点），直至 `0% 美奈子`（极致放浪），精准刻画每一阶段的抗拒、罪恶感、生理诚实与恶堕质变。
  - **54 组纯正人妻/NTR 专属核心术语**：剔除了异形/地牢/触手等杂项，涵盖**家庭主妇、未亡人、苦主、情夫、婚戒、无性婚姻、秘密私通、把柄胁迫、托卵受孕**等纯正伦理题材高频词，中日英三语无缝映射。

---

### 模版定制与游戏专属字典注入

您可以随时复制现有模版，制作某个游戏专门的 `my_game_glossary.json`：
```json
{
  "game_title": "游戏标题",
  "synopsis": "世界观与剧情设定",
  "characters": [
    {
      "name": "主角或女主原名",
      "identity": "角色身份人设",
      "pronouns": {
        "self": "第一人称（如：私 / 我）",
        "to_husband": "对丈夫称呼（如：亲爱的 / 孩他爸）",
        "to_intruder": "对入侵者称呼（如：先生 / 恶贼）"
      },
      "tone": "说话语调风格、受刺激时的心理反差",
      "catchphrases": "标志性口癖或口头禅"
    }
  ],
  "terms": {
    "OriginalTerm": "固定规范译名"
  },
  "custom_fixes": {
    "ExactString": "强制匹配原样替换内容"
  }
}
```

---

## 核心防护机制说明

1. **自动备份保护（Zero Risk）**：
   - 首次运行前自动创建 `.bak` 原始副本，任何意外均可 100% 还原。
2. **断点续译持久化（Token Saver）**：
   - 翻译结果实时写入同级目录下的 `trans_cache.json`。中途关闭程序或网络波动中断，再次运行将直接跳过已完成项，绝不重复计费。
3. **MTool 贪婪子串中立化（Anti-Greedy Trap）**：
   - `neutralize_words.json` 中的高频介词/代词（如 `of`, `on`, `in` 等）自动保持原样输出，避免 MTool 引擎将包含该字母的系统字符串误替换为乱码。
4. **WebGL Shader 与 Pixi.js 深度过滤（Crash Preventer）**：
   - 内置数十种 WebGL / GLSL 着色器特征及游戏引擎变量规则，自动拦截非文本字符串，避免游戏因编译错误闪退。
5. **健壮的 JSON 自动修复（JSON Auto-Healer）**：
   - 面对剧本台词中未转义的双引号，内置正则分词器自动修复语法错误，确保 100% 成功解析。
