# Isaac Sim・Isaac Lab 2026/11/17 - 22

issac sim, isaac lab を触ってみた記録

isaac lab をつかって強化学習でブロックをつかんでコイン上に置く実験をした

最終的にはインスタンスのお金がかかりすぎるので、できるようになるまえにやめた

[状態入力PPOの学習風景（2分40秒）](media/state_ppo_training_20261121.mp4)  
リンク先のMP4を開いて再生する。

## 到達点と制約

- 以前の状態入力PPOでは固定配置で配置成功を確認しました。
- 実機への転用を目指して導入した画像入力PPOは別実験で、1219更新の固定16環境評価では反対方向の両爪接触9/16、3cm持ち上げ0/16、配置0/16でした。
- 一時接触を把持成功とは数えていません。

- CADは構造確認用の簡略モデルで、質量・摩擦等の実機同定は未完了です。
- 画像入力PPOは自作の学習ループで、公式RSL-RL runnerそのものではありません。
- 整理後のコードをGPUで再実行する検証は未実施です。

- 実験結果・重み・動画などはローカル保存物を含み、GitHubからのクローンだけでは一式を再現できません。

# 検討事項

## 画像入力PPOが自前実装になっている問題

- 記録日：2026-11-22。
- 判断は保留中。

- `smoke_image_ppo.py`は自前のPPOモデル・学習ループで、公式実装のコピーやRSL-RL runnerではない。
- 以前の状態入力PPOはRSL-RLを利用していたが、画像入力版では学習処理も自前に変わっている。

- 本人はこの変更を問題として認識している。
- RSL-RLなどの標準実装へ合わせ直すか、修正するかどうかは後で判断する。
- 現時点では修正に着手しない。

## シミュレーションのシーン設定が usd と python のスクリプトに分散している問題

- シーン構成は、今後アーム・ブロック・コイン・床・照明・カメラなどを含むシーン全体をUSDへ保存し、Pythonから読み込む形にしたいと考えています。
- 現時点では未実施です。
- インスタンスを起動できず表示・動作を確認できないため、現在は`simulation_scene.py`で組み立てる構成を保持しています。

## お金がないので GPU をつかえない問題

- 強化学習をてきとうにやってたら気づいたら 1 万円ぐらいつかっていた
- 再開するには cloud GPU にお金を払い続けるか、GPU パソコンを買う必要がある
- 最低のスペックは公式では rtx 4080 相当、reddit では rtx 3060 12GB でもつかえるといっている人がいた

## 資料

- [実験記録](experiment_record_ja.md)：当初計画、形状・報酬・条件の変更、学習・評価結果の履歴。

## インスタンス起動から実験開始まで

- **利用したインスタンス**

    - サービスはBrev、GPUは公式の推奨に従ってNVIDIA L40Sを選択。
    - 停止・再開後もストレージが保持される構成で、当時選べた最安が **1.74ドル／時間** だった（本人による利用記録）。

- **Brevの画面で起動し、現在の公開IPを確認する。**

    - 起動はBrevの画面で行う。
    - 再起動で公開IPが変わる場合がある。
    - 以前のSSHエイリアスは`open-pink-thrush`。
    - 以下のローカルコマンドは、このエイリアスが設定済みのPCで、リポジトリのルートから実行する。

- **［ローカルPC］SSHで接続する。**

    ```bash
    ssh open-pink-thrush
    ```

- **［インスタンス］isaac lab clone**

    ```bash
    cd /data/isaac-lab
    git clone --branch release/3.0.0 https://github.com/isaac-sim/IsaacLab.git
    cd IsaacLab
    uv sync --extra isaacsim
    ```

- **［インスタンス］Web Viewerの公開IP・ポートを更新する。**

    ```bash
    mkdir -p /data/isaac-browser
    cd /data/isaac-browser
    git clone https://github.com/isaac-sim/IsaacSim.git
    ```

    - `/data/isaac-lab/IsaacLab/`は学習を動かすPython環境、`/data/isaac-browser/IsaacSim/`はブラウザ用Web ViewerのDocker設定を置く場所。
    - Isaac Labでの学習中、シミュレーター本体は前者のPythonプロセスから起動し、後者ではWeb Viewerだけを起動する。

    ```bash
    cd /data/isaac-browser/IsaacSim
    nano tools/docker/.env
    ```

    - `.env`内の該当項目を現在の値へ変更する。
    - `CURRENT_PUBLIC_IP`はBrevに表示される実際の公開IPへ置き換える。
    - 他の既存設定は保持する。

    ```dotenv
    ISAACSIM_HOST=CURRENT_PUBLIC_IP
    ISAACSIM_SIGNAL_PORT=49100
    ISAACSIM_STREAM_PORT=47998
    WEB_VIEWER_PORT=8210
    ```

    - BrevとVMのファイアウォールで、8210/tcp・49100/tcp・47998/udpへの接続許可も確認する。

- **［インスタンス］Web Viewerだけを起動する。**

    ```bash
    cd /data/isaac-browser/IsaacSim
    docker compose --env-file tools/docker/.env -p isim -f tools/docker/docker-compose.yml stop isaac-sim
    docker compose --env-file tools/docker/.env -p isim -f tools/docker/docker-compose.yml up -d --build --no-deps web-viewer
    docker compose --env-file tools/docker/.env -p isim -f tools/docker/docker-compose.yml ps
    ```

    - Viewerの接続先はビルド時に設定されるため、IP変更後は再ビルドする。
    - `--no-deps`でDocker側のIsaac Sim本体を起動せず、Isaac LabのPythonプロセスを配信元として使う。

- **［ローカルPCの別ターミナル］現在のコードとアセットを転送する。**

    ```bash
    ssh open-pink-thrush 'mkdir -p /data/isaac-lab/project/adeept_ada031'
    scp isaac_sim/*.py open-pink-thrush:/data/isaac-lab/project/
    scp isaac_sim/adeept_ada031/adeept_ada031_measured_teeth_m.usda open-pink-thrush:/data/isaac-lab/project/adeept_ada031/
    scp isaac_sim/adeept_ada031/rubberwood_basecolor.png open-pink-thrush:/data/isaac-lab/project/adeept_ada031/
    ```

- **［インスタンス］再開元を確認し、映像配信付きで1時間追加学習する。**

    - PythonがIsaac Simを起動し、シーンを作って学習する。
    - 上のコマンドは手前のターミナルで動くので、実行中はSSHを切断しない。
    - 以下は1219更新モデルからの再開例で、新規学習ではない。

    ```bash
    cd /data/isaac-lab/project
    ISAAC_RUN_DIR="outputs/continue_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$ISAAC_RUN_DIR/source"
    cp ./*.py "$ISAAC_RUN_DIR/source/"
    OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y \
      /data/isaac-lab/IsaacLab/.venv/bin/python -u check_parallel_scene.py \
      --num-envs 16 --device cuda:0 \
      --asset adeept_ada031/adeept_ada031_measured_teeth_m.usda \
      --wood-texture adeept_ada031/rubberwood_basecolor.png \
      --resume /data/isaac-lab/image_ppo16_close12_1h_20261122/training.pt \
      --train-updates 10000 --max-seconds 3600 \
      --episode-seconds 12 --control-mode legacy \
      --output "$ISAAC_RUN_DIR/training.json" \
      --livestream 1 \
      --kit_args="--/exts/omni.kit.livestream.app/primaryStream/publicEndpointAddress=$ISAAC_PUBLIC_IP --/exts/omni.kit.livestream.app/primaryStream/signalPort=49100 --/exts/omni.kit.livestream.app/primaryStream/streamPort=47998" \
      2>&1 | tee "$ISAAC_RUN_DIR/training.log"
    ```

- **［ローカルPC］ブラウザで映像を見る。**

    - `CURRENT_PUBLIC_IP`を実際の公開IPへ置き換える。

    ```bash
    xdg-open 'http://CURRENT_PUBLIC_IP:8210/'
    ```
- **［ローカルPC］終了後の成果物を回収する。**

    ```bash
    mkdir -p isaac_sim/outputs
    scp -r open-pink-thrush:/data/isaac-lab/project/outputs/. isaac_sim/outputs/
    ```
- **Brevの画面でインスタンスを停止する。**

    - 学習終了やブラウザを閉じる操作だけでは、インスタンスは停止しない。

## 現在の構成

- パスはこの`isaac_sim/`からの相対パスです。
- `runs_isaac_lab/`（実験結果・公式Isaac Labの回収コピー）と`robot-experiments.tar.gz`（全実験アーカイブ）はローカル保存のみで、GitHubには含めません。モデル重み・仮想環境・出力ログもGit管理外です。
- 自前のPythonコード・文書と、`adeept_ada031/`内の現在のCAD・STEP・USD・木目素材はGit管理対象です。

- **`experiment_record_ja.md`**
    - 当初計画、モデル作成、条件・報酬の変更、学習・評価結果をまとめた実験記録。

- **`check_parallel_scene.py`**
    - シーン生成を呼び出し、学習・評価を起動する入口。

- **`image_task_reward.py`**
    - シーンの幾何計算を参照し、報酬・成功条件を判定する。

- **`evaluate_image_policy.py`**
    - 学習済みモデルを評価し、接触・持ち上げ・配置などの結果を集計する。

- **`adeept_ada031/`**
    - アームのモデルと床の素材を保存するフォルダ。
    - `adeept_ada031_five_axis.FCStd`：編集用のFreeCADモデル。
    - `adeept_ada031.step`：CADから書き出したSTEP。
    - `adeept_ada031_measured_teeth_m.usda`：学習用USD。外部USDへの参照はない。
    - `rubberwood_basecolor.png`：床の木目素材。

- **`runs_isaac_lab/`**
    - 回収した実験・モデル・ログ・動画とIsaac Lab本体のソース。

- **`robot-experiments.tar.gz`**
    - 回収時の全実験アーカイブ。フォルダではなく圧縮ファイル。

### 整理未完了の経過物

- 以下の3本は、実験途中で自前の処理が増え、想定する構成への整理が未完了の経過物。完成した標準構成として扱わない。修正方針は保留中。

- **`simulation_scene.py`**
    - アームUSDの読込、ブロック・コイン・床・木目・照明・カメラ・接触センサーの生成と、爪の形状・位置計算を集約した暫定的な自前実装。
    - 本来はシーン全体をUSDに保存して読み込む構成にしたいが、まだ実施していない。

- **`smoke_image_ppo.py`**
    - PPOのモデル・学習・保存・再開を行う暫定的な自前実装。
    - 公式PPOのコピーでもRSL-RL runnerでもなく、標準実装を利用する構成に整理できていない。

- **`resnet_encoder.py`**
    - torchvisionの学習済みResNet18を包み、前処理・重み固定・512次元の特徴抽出を行う暫定的な自前クラス。ResNet本体は公式ライブラリ由来。
    - シーンのUSD化とは別の処理。今後、標準PPO側の画像入力との接続方法も含めて整理を検討する。
