# 2モデルの再現手順

以下のパス・コマンドは`act_project/`を基準とします。リポジトリのルートから`cd act_project`して実行してください。

更新日：2026-11-08。[実機結果](act_results_2026-11-07_ja.md)と[今後の計画](../experiment_plan_ja.md)は別ファイルにまとめています。

## 保存した成果物

| パス（act_projectから） | 内容 |
| --- | --- |
| `data/act_demonstrations_raw/` | 50実演の画像、samples.jsonl、commands.jsonl、episode.json |
| `data/act_training/demonstrations_50_20hz/` | 実際に学習した50個のHDF5、変換・分割のmanifest |
| `data/initial_object_labels/` | 50画像の手動ラベルとYOLO形式（学習40／検証10） |
| `data/act_initial_detections_cpu_20261107/` | 初期検出値・角度の学習用NPZ、統計、検出確認画像 |
| `models/yolov8n_coco.pt` | 検出器の学習開始重み |
| `models/detectors/yolov8n_sponge_coin_20261107.pt` | 採用した検出器 |
| `models/torch/hub/checkpoints/resnet18-f37072fd.pth` | ACTのImageNet初期重み |
| `models/act_image_runpod_20261107/` | ACTのbest重み、正規化統計、学習コマンド・コード記録・曲線 |
| `runs/training/initial_detection_act_20261107/` | 小型ACTのbest／last／推論bundle、学習曲線・評価 |
| `runs/training/yolov8n_20261107/` | 検出器の引数、結果、所要時間、データスナップショット |
| `runs/act_robot_trials/` | 実機試験の画像・指令・推論ログ |
| `runs/verification/act_local_cpu_20261107/` | ローカル速度・公式前処理との一致確認 |

`data/`・`models/`・`runs/` はGit管理外です。別PCへ移す場合はコードとともにコピーしてください。配置先が変わる場合、`data/initial_object_labels/dataset.yaml` の絶対パスも修正します。

生記録内の `preview.hdf5` は確認用の派生物だったため削除しました。上記の実学習HDF5と元画像・JSONLは保持しています。

## 実行環境と公式差分

ローカルはPython 3.12、PyTorch 2.5.1 CPU版を使用します。

```bash
uv sync --locked
```

現在のACTは `act/` にある取り込み済みモデル・学習・推論・前処理で完結します。`reference/act` のインポート・追加クローン・差分適用は実行時には不要です。コピー元・ライセンスと変更は [act/UPSTREAM.md](../act/UPSTREAM.md)、差分は `act/official.patch` に記録しています。

`reference/act` は固定コミットの未変更の公式コードで、Git管理外です。必要時は [取得手順](../act/UPSTREAM.md#比較用の公式コード任意) に従って取得してください。小型ACTの再現時は、別コピーに実験用パッチを適用します。手順は [実験のREADME](../experiments/initial_detection_act/README.md) を参照してください。

GPU側の環境は別定義です。GPUホストで `uv sync --project cloud/runpod --frozen` を実行し、ローカルCPU環境と混ぜないでください。

## 実演の収集とHDF5変換

共通ファームウェアはルートの `arm_controller.ino` です。既に書き込み済みなら再書き込みは不要です。収集する場合は別々のターミナルで起動します。

```bash
uv run python -m ui.arm
uv run python -m ui.collect
```

収集画面は http://127.0.0.1:8766 。開始姿勢の設定元は `configs/demonstration.json` の `initial_angles_deg` です。収集とACTの実機試験が同じ設定を読みます。現在は台座70、肩113、肘43、手首80、グリッパー90度。設定を変えても保存済みモデルの学習条件が変わるわけではありません。カメラ・アームを固定し、スポンジとcoinの位置を変えて実演します。成功例を保存し、中断・失敗は破棄します。初期姿勢に戻す操作も収集画面から行えます。

生記録には画像、指令角度、時刻、操作を残します。サーボの実測角度ではありません。記録は20Hzを目標としますが、実際の間隔は処理負荷で変わるため、保存時刻を使って変換します。

既存の学習データは変換済みです。再生成するときは別の出力先を使います。

```bash
uv run python prepare.py \
  --source data/act_demonstrations_raw \
  --output data/act_training/reproduction_50_20hz
```

変換は20Hzの時間軸に指令角度を補間し、各時刻以前の画像を対応させます。停止区間の除去や全実演の時間伸縮は行いません。各実演のステップ数は異なります。HDF5の画像はRGB、480×640、角度は5関節すべてラジアンです。`qpos` が観測指令角度、`action` が次の格子時刻の指令角度で、追加のaction offsetは0です。`qvel` は今回の学習入力には使いません。

分割はseed 1で学習40実演／検証10実演。正規化統計は公式に合わせ全50実演から作成します。チャンク長100は予測する未来の長さで、実演全体を100ステップに縮める意味ではありません。

## モデル1：初期検出値入力の小型ACT

**現在は採用見送り。以下は比較実験を再現するための手順です。**

設定は `experiments/initial_detection_act/config.json` です。

### 検出器

ラベルは `sponge` と `coin` です。学習に使用したラベルと画像を保存済みです。検出器を再学習する場合：

```bash
uv run python experiments/initial_detection_act/train_object_detector.py --output runs/reproduce_yolov8n
```

YOLOv8nのCOCO重みから学習します。上限80 epoch、patience 15、画像640、batch 4、CPU、workers 0、seed 0、mosaic 0.5、close_mosaic 10です。元実験の全引数は `runs/training/yolov8n_20261107/args.yaml` に残しています。再学習の重みは新しい出力先に保存されるため、採用時は設定JSONの `detector.weights` を明示的に変更します。

### 初期検出値の作成と学習

各実演の開始時に静止した異なる5画像を検出し、各物体の矩形・信頼度の中央値を使います。特徴は各クラスの中心x/y、幅、高さ（画像サイズで正規化）、信頼度、有効フラグです。この初期情報は実演中固定し、現在の関節指令角度とともに入力します。

派生データは既に作成済みです。作り直す場合は設定JSONをコピーし、`dataset` を新規の出力先に変更してから次を実行します。既存出力への上書きは拒否します。

```bash
uv run python experiments/initial_detection_act/prepare_initial_detection_act.py --config experiments/initial_detection_act/config.json
```

保存済みデータから学習を再実行する場合：

```bash
uv run python experiments/initial_detection_act/train_initial_detection_act.py --output runs/reproduce_initial_detection_act
```

hidden 192、head 3、FFN 768、encoder 4層、decoder 7層、潜在次元32、chunk 100。5,000 epoch、batch 8、seed 0、CPU 2スレッド、AdamW、学習率1e-5、weight decay 1e-4、L1＋10×KLです。学習ループは公式の `train_bc` を利用します。

実機UIは `experiments/initial_detection_act/test_detection_act.py` です。この試験は毎回先頭アクションを使い、角度変化上限2度・手首80度固定があり、ACTの実行条件とは異なります。モデルのみを変えた公平な比較にはなっていません。

## モデル2：ACT

**現在採用して検証を進めるモデルです。**

設定の記録は `configs/act.json`。ResNet18画像特徴、hidden 512、head 8、FFN 3200、encoder 4層、decoder 7層、潜在次元32、chunk 100です。

GPU側にコード・公式差分・50実演HDF5・初期重みを配置し、以下で独立したACTパッケージから学習します。新規出力先を使用します。

```bash
uv run --project cloud/runpod --frozen python -m act.imitate_episodes --output runs/reproduce_act
```

ローカルCPUで学習する場合は `uv run python -m act.imitate_episodes --device cpu --output runs/reproduce_act_cpu`。ここでの学習先の指定と、CPU専用の実機推論は別です。

`configs/act.json` の `policy` が学習・推論共通のモデル設定です。`training` は学習回数・データ場所・実行デバイスなどの設定です。`act/imitate_episodes.py` はその内容をモデル・データローダー・学習ループへ直接渡します。学習計算の手順は公式から必要部分を取り込んで維持しています。

学習時は解決済みのモデル設定を出力先の `policy_config.json` に保存します。推論は重みと同じフォルダの設定を優先し、古い重みに設定ファイルがない場合だけプロジェクトの `configs/act.json` を使います。これにより、後からプロジェクトの設定を変えても既存モデルの構造は保持されます。現在の採用重みにも、確認済みの構造をこの形式で保存しています。

AdamW、weight decay 1e-4、float32、AMPなし。5,000 epochで計25,000更新です。取り込んだデータローダーが各実演から開始時刻を一様ランダムに選び、そこから未来100ステップを教師にします。終端の不足分はマスクします。各epochで全画像を順に走査する方式ではありません。

学習中のチェックポイントを含め出力容量を確保し、終了後はbest重み・同じ学習の `dataset_stats.pkl`・`policy_config.json` を組にして永続保存してください。採用モデルの元コマンド・コードmanifest・学習曲線は `models/act_image_runpod_20261107/` に保存済みです。履歴内の旧RunPodパスは当時の記録です。

## コードの境界（2026-11-08の整理）

ACTの入口は `act/imitate_episodes.py` です。公式の同名ファイルを土台に、学習・検証と推論の流れを一つにまとめています。シミュレータ・ALOHA・CNNMLPの分岐を除去し、必要なモデル設定・HDF5・実機環境へ置き換えています。

| 関数・ファイル | 責任 |
| --- | --- |
| `imitate_episodes.py: main()` | 学習と推論（`--eval`）の入口 |
| `train()`・`train_bc()` | 学習設定、データ読み込み、検証・更新・重み保存 |
| `load_act()`・`predict()` | CPUモデル読み込みと画像・角度の前処理、モデルの実行 |
| `predict_action()`・`eval_bc()` | 推論間隔、予測チャンクの選択／集約、角度復元、観測→モデル→環境への指令のループ |
| `ui/act_test.py`・`ui/act_test.html` | 操作画面と実機環境。`observe()`・`step()`で観測取得とUSB実行を提供する |
| `policy.py`・`detr/models/` | 学習・推論共通のモデルと取り込んだネットワーク |
| `act/utils.py`・`ui/collect.py`・`prepare.py` | HDF5読み込み、実演収集、変換 |

既定は20制御ステップごとの推論＋temporal aggregationです。`--query-every 1` で毎ステップ推論、`--no-temporal-agg --query-every 100` で100個の予測を順番に使う分岐も同じ `eval_bc()` から実行できます。

同じ重み・画像・2姿勢でモデル出力が変わらないこと、集約が公式の元計算と一致すること、間引き・集約なし・停止時の挙動をテストしています。合成データの1epoch学習・保存・再読み込みも確認しています。実機は動かしていません。

## 実機試験

ローカルCPUでのACT（CPU実行が既定で、切り替え引数はありません）：

```bash
uv run python -m act.imitate_episodes --eval --query-every 20
```

画面は http://127.0.0.1:8767 。起動済みなら二重起動せず、その画面を使います。現在姿勢に合う角度で接続し、開始姿勢への復帰、カメラ確認、予測確認を行ってから実行します。実機の接続・ファームウェアは本書末尾を参照してください。

ACTは公式と同じtemporal aggregation（k=0.01）を用います。20ステップごとの推論では、予測チャンクを保持しながら各制御ステップの指令を集約します。20ステップは学習時の1秒分であり、通信・推論遅延を含む実時間の1秒を保証しません。画像モデルには小型モデル試験の2度クリップはかけず、整数への丸めと範囲検証を行います。

現在は手動停止、実行ステップ上限、実行時間上限で終了します。タスク成功を自動判定するモデルはありません。試験の画像・指令は `runs/act_robot_trials/` に保存します。

## 検証と整理記録

```bash
uv run python -m unittest discover -s tests
git apply --reverse --check act/official.patch
```

これらの検証は実機を動かしません。再学習はCPU／GPUやライブラリ条件により完全に同じ数値になるとは限りません。まず保存済みの重みと統計を使って再現してください。

整理の一覧と保護ファイルのハッシュは `runs/verification/repository_cleanup_20261107/manifest.json` に保存しました。50実演の生画像参照37,675件を検査し、主要なモデル・データmanifestの削除前後ハッシュを照合しています。削除量は約39.7GBです。

## 実機の接続とファームウェア

Adeept ADA031 V4.0、Arduino UNO互換基板（CH340）。共通の制御ファームウェアは `arm_controller.ino`。

手動操作・実演収集・モデルからの制御で同じファームウェアを使用する。PC側でモデルや操作方法を変えるたびに、基板を書き換える必要はない。基板側の通信・指令処理を変更したときに書き込む。

起動識別子は `ARM_CONTROLLER`（バージョン番号なし）。現在のコードでは、基板側はサーボへの直接角度指令だけを処理し、目標角度への補間・速度制限・STEP・JOGはPC側の `ui/arm.py` に移した。以前の基板コードとは通信仕様が異なるため、更新したPythonコードを使う前に現在のコードを書き込む必要がある。2026年11月30日に実機へ書き込み済み。UIからの起動識別と全5関節の状態取得を確認した。その後、本人が実機RLのUIから正常に動くことを確認した。

基板へ送る命令は次の4種類。通信速度は57600bps、各応答の末尾は `DONE`。

| 命令 | 処理 |
| --- | --- |
| `START 2 114` | 肩の制御信号を有効にし、114度を指示する。初動は速度制限なし。 |
| `ANGLE 2 115` | 有効な肩へ115度を直接指示する。 |
| `OFF 2` | 肩の制御信号を解除する。電源自体は切らない。 |
| `STATUS` | 有効状態と最後の指令角度を返す。実測角度ではない。 |

Pythonからの `STEP`・`JOG`・`MOVE`・`SPEED` の指定は `ArmConnection` が解釈する。`commanded` と `targets`、各関節の速度・更新時刻をPC側で管理し、基板には `ANGLE` を送る。ACTの5関節目標も `ArmConnection.move_batch()` へ渡す。PC側の `STOP` は補間と長押しを取り消すだけで、基板へは送らない。接続時は `STATUS` で確認する。USB応答の失敗時は後続の送信を停止し、失敗した角度指令を自動再送しない。

`experiments/initial_detection_act/` の実機テストも共通の `ui/arm.py` を使用する。旧通信クラス・専用操作画面・微調整・復帰処理のコピーは削除済み。

| 関節 | 台座 | 肩 | 肘 | 手首 | グリッパー |
|---|---|---|---|---|---|
| 番号 | 1 | 2 | 3 | 4 | 5 |
| 接続 | Servo1 / D9 | Servo2 / D6 | Servo3 / D5 | Servo4 / D3 | Servo5 / D11 |
| UIの開始角度初期値 | 90° | 0° | 0° | 80° | 90° |

開始角度初期値が、現在の実物の姿勢と一致するとは限らない。有効化の前に確認する。

### USBと書き込み

```bash
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
```

再接続で `/dev/ttyUSB0` が `/dev/ttyUSB1` になることがある。画面では現在のポートを指定する。

ローカルのArduino CLIを使う場合。Arduinoはスケッチ名とフォルダ名の一致が必要なため、ルートの原本をビルド用フォルダへコピーする。変更後は毎回コピーしてからコンパイルする：

```bash
mkdir -p .build/sketch/arm_controller
cp arm_controller.ino .build/sketch/arm_controller/
.tools/arduino-cli compile --fqbn arduino:avr:uno \
  --libraries .tools/libraries \
  --build-path .build/arm_controller_compile \
  --output-dir .build/arm_controller .build/sketch/arm_controller
.tools/arduino-cli upload --fqbn arduino:avr:uno \
  --port /dev/ttyUSB0 --input-dir .build/arm_controller .build/sketch/arm_controller
```

書き込み前にはシリアルポートを使う操作サーバー・モニターを終了する。ServoライブラリとArduino AVRコアの導入が必要。現在はメーカー教材に含まれていたServo 1.2.0を `.tools/libraries/Servo/` に配置している（Git管理外）。別環境ではArduino Library Manager等でServoを用意する。上記のポート名は実際の接続先に合わせる。

### 手動操作

```bash
uv run python -m ui.arm
```

<http://127.0.0.1:8765>。カメラ付き収集は本書の「実演の収集とHDF5変換」を参照。

- 接続時の基板リセットで全関節の保持が解除される。アームを支持してから接続する。
- 有効化は開始角度へ急に動く場合があり、初回STARTは速度制限なし。
- 実演収集画面は矢印の長押しで連続操作。ACT試験画面では停止中に1度単位または角度指定で補正できる。
- 指令速度の既定値は25°/秒。変更は実際の動作にも反映されたとユーザーが確認している。
- グリッパーの暫定指令範囲は50〜150°。他関節の0〜180°は全姿勢で検証済みの可動範囲ではない。
- STOPは移動指令を止め、保持を続ける。OFFは関節の保持を解除する。
- JOGの更新が途絶えるとPC側で250ms後に連続指令を止める。基板側には自動で進む動作はなく、通信が途絶えると最後に受け取った角度を保持する。電源遮断ではない。


肩・肘は姿勢によって動きにくい場合があります。ネジの締め過ぎやケーブルの絡まりでも動作が阻害されます。表示角度は指令値で、実測角度・把持成否ではありません。

## ループ再現・手動補正の記録（2026-11-08準備）

通常と同じ `uv run python -m act.imitate_episodes --eval --query-every 20` で起動します。アームとカメラの準備・有効化・画像入力の確認後、モデルを連続実行してください。2026-11-09に実機検証済み。結果と本人の考察は [検証記録](act_loop_verification_2026-11-09_ja.md) を参照してください。

1. coin付近でループしたら「ループを記録して停止・保持」を押します。自動のループ判定は追加していません。
2. 停止が完了したら、各関節の「−1°／＋1°」または角度入力と「補正」で手動調整します。「有効化」は補正用ではありません。モデル実行中の補正は拒否します。
3. 同じ試行でモデル実行ボタンを押して再開します。「次の試行」や初期姿勢への復帰は不要です。手動補正時は古い予測履歴を消し、再開時に新しい画像・指令角度から推論します。
4. 解放・退避まで進んだか、再びループしたかを確認し、停止してください。成功の自動判定はありません。

記録先は画面に表示される `runs/act_robot_trials/<セッション>/`（2試行目以降はその下のtrialフォルダ）です。

- `events.jsonl`：ループのマーク、停止、手動補正、モデル再開等。要求・受理・失敗、論理ステップ、推論回数、時刻、基板の指令状態と画像ファイル名を保存します。画像が取得できない場合は理由を残します。
- `event_*.png`：上記イベント付近の画像。画像と状態は厳密な同時計測ではありません。
- `query_*.png` と `query_*.json`：モデルに入れた画像、入力角度、生の100ステップ予測（正規化値）、集約後の角度、推論時間。従来どおり保存します。
- `steps.jsonl`：推論しないステップも含め、入力指令角度、集約後の予測、送信角度、論理ステップ、参照した予測列の開始ステップを記録します。
- `metadata.json`：モデル・制御設定と、正規化を戻して予測を比較するための統計値。

分析は `loop_marked` の論理ステップを起点に、直前の予測・送信指令と、`manual_requested`／`manual_accepted` の前後、再開後の新しい予測を比較します。入力・基板の角度は実測ではなく指令角度です。実物が動けていたかは画像・本人の観察と併せて判断します。マーク前に時間が経過しても、同じ試行の画像・ログは削除せず残ります。

通信診断：`serial_events.jsonl` に不正なSTATUS応答と元バイトの16進表記を保存します。応答がDONEまで完結している場合に限り、STATUSを1回取り直します。動作指令は再送しません。画面の「状態再取得回数」で発生頻度を確認できます。2回とも不正、タイムアウト、I/Oエラーでは停止します。

2026-11-09の通信比較では、PCの `ui/arm.py` の `SERIAL_BAUDRATE` と `arm_controller.ino` の `Serial.begin()` をともに57600bpsへ変更した。両者は一致が必要。以前の115200bps版ファームウェアのままでは現在のPCコードと通信できないため、別環境の再現時も現在のファームウェアを書き込む。モデル・推論間隔・関節速度は変更していない。通信低速化により実制御周期は変わり得る。

## アームのUSB接続位置（2026-11-09の試験結果）

アームは**ノートパソコン左側のUSB端子**へ接続する。本人確認では、左側端子へ交換してから今回の試験中に通信エラーは発生していない。今後の再現試験もこの接続位置を前提とする。端子交換で `/dev/ttyUSB*` の番号が変わる場合は、実際のデバイスを確認して指定する。
