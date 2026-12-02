# 冷封 COLDSEAL · 足球规则回测

伤停进入分析后，主胜概率平均改变多少个百分点？把战意模块关掉，同一批比赛的预测误差会怎样变化？冷封读取你提供的比赛、赔率和模型概率，用同场赛果回答这些问题。

这个工具来自小龙虾、Codex 和 Kimi 足球分析项目。我们用本工具复算了 **11,791 场历史比赛**的胜平负概率。最后检验期共 2,729 场，校准模型的对数损失从 0.983449 降到 0.982498，差值的区间仍跨零。完整数字见[历史回测汇总](BENCHMARK.md)。

## 跑一遍

需要 Python 3.10 或更新版本，只用标准库。在终端执行：

```sh
git clone https://github.com/mayberonger430059-art/coldseal-football-backtest.git
cd coldseal-football-backtest
python backtest.py examples/matches.csv
```

示例中的球队和六场比赛均为虚构。输出是 JSON。全模型与赔率基准配对 6 场，伤停模块有 5 场可比较，战意模块有 4 场。示例中的伤停模块将对数损失降低约 0.0675；这个数只演示读法。

## 用自己的数据

把 UTF-8 CSV 按下面填写，每行一场。主胜、平局、客胜始终按 H、D、A 排列。

| 列 | 内容 |
|---|---|
| `date,home,away` | 比赛日期 YYYY-MM-DD、主队、客队。先统一球队别名；同日同主客重复会提示行号 |
| `result` | 实际赛果 H、D 或 A，与赔率采用同一比赛时段 |
| `odds_H,odds_D,odds_A` | 同组十进制赔率，均大于 1。工具以赔率倒数除以三项倒数之和计算市场基准 |
| `model_H,model_D,model_A` | 你的完整模型给出的三个概率。填 0 到 1 之间的小数，合计为 1 |
| `without_injuries_H,without_injuries_D,without_injuries_A` | 可选。同一模型关闭伤停模块后重新计算的概率。三格全空时该场跳过伤停比较，仍参与整体评估 |

战意、基本面、水位、相似盘口等都可用同样的 `without_模块名_H/D/A` 三列。每次只关一个模块，保持其余输入、参数和样本一致。工具评估你提供的概率，分析文字需要先由你的模型转成概率。多个模块可能共享证据，各项差值不能直接相加。

按日期检验一段独立时期，起始日计入、结束日排除：

```sh
python backtest.py examples/matches.csv --since 2025-04-01 --until 2025-05-01
```

## 怎样读结果

| 输出 | 读法 |
|---|---|
| `market_comparison` | 完整模型和同场市场基准的配对比较 |
| `module_comparisons` | 每个模块分别比较完整模型与移除该模块的版本；先看各自的样本数 `n` |
| `mean_abs_change_pp` | H、D、A 三项概率各自的平均绝对变化，单位是百分点 |
| `delta.log_loss` 和 `delta.brier` | 完整模型减对照。负数表示误差下降。Brier 对同场三项误差平方求和，再跨比赛取平均 |
| `delta.top_hit` | 最高概率方向命中率的差值。并列第一时，在并列项之间均分命中 |

## 定制服务

如果你的历史记录保存在 Excel、CSV 或数据库，可以委托进行数据接入、指定规则的历史复算，或定期生成规则表现报告。可在 [GitHub Issues](https://github.com/mayberonger430059-art/coldseal-football-backtest/issues) 描述数据格式、场数和想回答的问题；公开示例请使用虚构数据。

代码依 [MIT 许可证](LICENSE) 提供，可自行部署、修改和商用。
