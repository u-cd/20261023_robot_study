# ロボットアームで学ぶロボットAI

安価なAdeept ADA031を使い、スポンジをつかんでコインの上に置くタスクを通して、模倣学習と強化学習を学ぶプロジェクトです。

| フォルダ | 内容 |
| --- | --- |
| [act_project/](act_project/README.md) | ACTによる模倣学習と実機テスト。モデル・操作画面・ファームウェア・設定・データ・検証記録 |
| [isaac_sim/](isaac_sim/README.md) | Isaac Sim・Isaac Labによるシミュレーションと強化学習。CAD/USD・学習環境・クラウド設定・実験結果 |

全体の計画と経過は[ACTの実験計画と再開メモ](act_project/experiment_plan_ja.md)、変更時の方針は[AGENTS.md](AGENTS.md)にまとめています。

ACTのコマンドは`cd act_project`して実行します。Isaac Sim側は[案内](isaac_sim/README.md)を参照してください。手元にある既存のACT用Python環境はルートの`.venv/`に保持し、`act_project/.venv`から参照しています。新規クローンでは`act_project/`内で`uv sync --frozen`して環境を作成してください。

生データ・学習済みモデル・ログ・大部分の動画は、各フォルダ内のGit管理外ディレクトリに保存しています。GitHubからのクローンだけでは実験結果を再現できません。ACTの掲載用動画は[こちら](act_project/docs/media/act_pick_place_2026-11-09.mp4)。

## 将来の関心

現在のプロジェクトとは別の候補として、SmolVLA・OpenVLA、強化学習、Isaac Sim／Isaac Lab、世界モデルを試したい。模倣学習手法の同一データでの比較とレポート作成も関心として残す。直近の作業には着手しない。
