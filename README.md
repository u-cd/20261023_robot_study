# ロボットアームで学ぶロボットAI

安価なAdeept ADA031を使い、スポンジをつかんでコインの上に置くタスクを通して、模倣学習と強化学習を学ぶプロジェクトです。

| フォルダ | 内容 |
| --- | --- |
| [act_project/](act_project/README.md) | ACTによる模倣学習と実機テスト。モデル・操作画面・ファームウェア・設定・データ・検証記録 |
| [isaac_sim/](isaac_sim/README.md) | Isaac Sim・Isaac Labによるシミュレーションと強化学習。CAD/USD・学習環境・クラウド設定・実験結果 |
| [real_robot_rl/](real_robot_rl/experiment_plan_ja.md) | 実機での強化学習。スポンジの持ち上げを対象に、検出モデル・成功判定・自動リセット・PPOを検証。現在は準備・試験段階 |

生データ・学習済みモデル・ログ・大部分の動画は、各フォルダ内のGit管理外ディレクトリに保存しています。GitHubからのクローンだけでは実験結果を再現できません。ACTの掲載用動画は[こちら](act_project/docs/media/act_pick_place_2026-11-09.mp4)。

実機強化学習の計画・記録は [real_robot_rl/experiment_plan_ja.md](real_robot_rl/experiment_plan_ja.md) を参照してください。撮影画像・アノテーションは `real_robot_rl/data/`、学習結果・ログは `real_robot_rl/runs/`、学習済み重みと仮想環境もローカルのみで管理しています。これらはGitHubには含まれません。
