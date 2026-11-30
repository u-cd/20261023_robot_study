# Isaac Sim・Isaac Labの実験記録

この文書は、当時の計画・条件変更・結果を残す履歴です。「現在」「次回」「未確認」は各記載時点の状態で、現在の実行手順ではありません。現在の構成は[README](README.md)、実行方法は[学習ガイド](isaac_lab_training_guide_ja.md)を参照してください。ACT単独の計画・検証記録は[ルートの計画書](../experiment_plan_ja.md)へ分離しています。

保存時の旧パスを履歴内に保持しています。旧`simulation/adeept_ada031/`は現在のスクリプトがある`isaac_sim/`とモデルがある`isaac_sim/adeept_ada031/`に分かれ、旧`runs/isaaclab/`の回収内容は現在`isaac_sim/isaac-lab/`にあります。削除済みファイルや過去の公開IPも記録中に含まれます。

日付ごとに古い順で配置しています。同日内は実験番号と当時の流れを優先し、複数日にまたがる実績対照表は末尾にまとめています。

## 2026-11-18

### Isaac Sim／Isaac Lab：当初計画

計画の基準日：**2026-11-18**。以下の6段階を当初計画として保存する。後で実際にできたこととの差分を確認するため、実績に合わせてこの当初計画を書き換えず、進捗・変更理由・結果は次の「実績と差分」に追記する。

最終目標は、自分のAdeept ADA031 V4.0アームを仮想空間で再現し、学習したAIモデルを評価して実機でも検証すること。直近の目標は、段階1〜3の「自分のアームを取り込み、各関節を動かす」まで。

| 段階 | 作業 | 当初の到達目標・残すもの |
|---|---|---|
| 01 | **CAD・URDFを準備** | アームの3D形状・関節・質量を定義する。既存資料・モデルを調べ、使用するモデルとその出典、寸法・質量などの設定値を残す。 |
| 02 | **Isaac Simにインポート** | 自分のアームを取り込み、再利用できるUSDとして保存する。インポート設定と使用バージョンも残す。 |
| 03 | **Spawn・動作確認** | 仮想空間に配置し、Pythonで各関節を動かす。関節の回転方向・可動範囲・姿勢を確認し、配置・操作コードと確認結果を残す。 |
| 04 | **Isaac Labで訓練環境を作る** | タスクの観測・行動・報酬・終了条件を定義する。開始状態へのリセットも含め、訓練環境とその設定を残す。 |
| 05 | **AIモデルを訓練** | 強化学習または模倣学習で訓練する。採用した手法、学習設定、データ、ログ、学習済みモデルを記録する。 |
| 06 | **評価・実機で検証** | 成功率を確認し、シミュレーターと実機の差を調べて調整する。評価条件・試行数・成功数・補正の有無・差分を残す。 |

#### まだ決めていないこと

- CAD・URDFをどこまで既存資料から用意できるか。簡略形状から始める場合は、実機との違いを明記する。
- 質量・慣性・摩擦などをどこまで実測し、どこを仮置きするか。未確認の値を実測値として扱わない。
- 訓練タスクの具体的条件。既存の「スポンジをcoin上へ運ぶ」実機タスクとの対応を、段階4で決める。
- 強化学習か模倣学習か、使うモデル・データ・学習量。両方を必ず実施するという計画ではない。
- 成功判定、評価試行数、必要な成功率。評価前に条件を決める。

#### 開始時点の状況（2026-11-18）

- Isaac Simのブラウザ表示は11月17日に確認済み。11月18日の新しいBrev／Crusoe VMでも、公式コンテナの起動完了とWebページへの接続を確認した。これは環境準備の到達点であり、自分のアームのインポート完了ではない。
- 段階1は資料調査中。公式V4資料・組立図・部品一覧を確認したが、そのまま使えるCAD・URDFはまだ見つかっていない。詳細は[モデル資料の調査結果](isaac_sim/docs/adeept_model_sources_ja.md)を参照する。
- 段階2〜6は未着手。Isaac Labの訓練環境・モデル・実機転送はまだ作っていない。
- クラウドの構成・起動手順は[Isaac Sim環境の記録](isaac_sim/cloud/README.md)を参照する。

### モデル作成・動作検証の補足履歴

旧アームREADMEから移した記録です。上の履歴と同一の段落は除外しました。旧版ファイルやコマンドは当時の記録であり、現在の実行手順には使いません。

2026-11-18。現在の方針は **FreeCADで形状と寸法を確認してから、URDF・Isaac Simへ進む**。先に作った箱形状のURDFは保留し、CADの確認が済むまで使わない。

### 以前の仮URDF（採用保留）

以下はCAD作成前の記録。Isaac Sim 6.2.0で箱形状の仮URDFをUSDへ変換したが、寸法・物理特性・ブラウザでの見た目・動作は未確認。現在のCADから生成したものではない。

### ファイルと構造

`adeept_ada031.urdf` に形状・慣性・関節をまとめる。外部メッシュやROS環境は不要。

```text
base_link → base → base_yaw_link → shoulder → upper_arm_link
  → elbow → forearm_link → wrist → wrist_link
    ├ gripper → left_finger_link
    ├ gripper_follower → right_finger_link（逆方向mimic）
    └ tool_center_fixed → tool_center
```

実機の5操作チャンネルに対し、爪の従動側も含めた可動関節は6個。mimicのインポート・連動はIsaac Sim上で確認する必要がある。実物のギア・爪の輪郭・肩肘周辺の平行リンクは再現していない。実際のリンク機構を確認して、必要なら構造から修正する。

### 資料と確認範囲

公式V4 ZIPの `Tutorials-pdf/5. Assembly of the Robotic Arm.pdf` の113ページ（爪付き全体写真）、140ページ（直立姿勢）と、`_2 Packing List.pdf` の2〜3ページ（部品図）を目視確認した。これらは組立図・部品一覧で、確認した図に関節中心間距離の寸法線や数値はない。ネジやスペーサーにはサイズ表記があるが、アームのリンク長を直接示すものではない。ページ上の図を原寸大とも扱わない。

#### 寸法情報の追加調査（2026-11-18）

V4配布ZIPのチュートリアルPDF 18件（GwBlock教材を除く）をテキスト抽出して、寸法・リンク長・運動学を示す記述を検索した。ライブラリを除く `.ino` / `.pde` 14件も検索したが、関節中心間距離を定義する定数は見つからなかった。

`Code/11. write and draw/ProcessingWritingAndDrawing/ProcessingWritingAndDrawing.pde` は、`xy[mY][mX]` の対応表からサーボ指令を取得し、オフセットを加えて送信する。画面サイズや画面座標の倍率を、実機のmm寸法として使わない。PDFテキスト検索では画像内の文字を網羅できないため、寸法が資料のどこにも存在しないという断定はしない。

組立図39〜77ページは、駆動側と従動側を組み合わせたリンク機構を扱う。現在の直列2関節モデルがその運動をどこまで表現できるかは未確認。寸法が同じでもサーボ角度とURDF関節角度がそのまま一致するとは扱わない。

### 全数値は未測定の仮置き

下記を含め、URDFの形状寸法・質量・関節制限・摩擦・減衰・速度・トルクはすべて構造確認用の仮値。メーカー仕様や実測値ではない。慣性は仮質量の一様な箱として計算した。学習・実機制御への転用はまだ行わない。

| 項目 | 仮値 | 設定箇所 |
|---|---|---|
| 机面から肩軸まで | 80 mm | baseとshoulderのorigin z各40 mmの合計 |
| 肩軸〜肘軸 | 100 mm | upper_arm_linkの長さ・重心・慣性、elbowのorigin |
| 肘軸〜手首軸 | 100 mm | forearm_linkの長さ・重心・慣性、wristのorigin |
| 手首軸〜閉じた爪先中心 | 85 mm | wrist_link・爪形状、tool_center_fixed |
| 台座・肩・肘・手首の範囲 | ±90° | 各limit。実機の0〜180°指令とは未対応 |
| 爪の開き | 0〜0.6 rad（従動側は逆符号） | gripperとgripper_followerのlimit |

URDFの全関節0は直立する仮の基準姿勢。実機の90°や `configs/demonstration.json` の開始角度に対応すると仮定しない。台座と手首は局所z軸、肩肘と爪は局所y軸回転としたが、実機との正負・ゼロ点・軸オフセットは未校正。

### 次の確認

1. 説明書内の寸法情報を確認し、不足する寸法だけ実測・メーカー照会などで補う。
2. 実物のリンク機構と、サーボ角度・関節角度の関係を確認する。
3. 仮寸法を更新し、質量・慣性を整合させる。
4. 変換済みUSDをブラウザで開き、関節を1個ずつ確認する。変換済みでも物理動作の検証は未完了。

公式インポート手順：<https://docs.isaacsim.omniverse.nvidia.com/latest/importer_exporter/import_urdf.html>。

### 仮モデルのインポート確認（2026-11-18）

Brev `open-pink-thrush` の既存コンテナ `isim-isaac-sim-1` で、公式の `standalone_examples/api/isaacsim.asset.importer.urdf/urdf_import.py` を変更せずに使った。結果は `Import complete - 1 succeeded, 0 failed.`、プロセス終了コード0。ブラウザ配信用アプリのステージは変更していない。

VM上で実行した変換コマンド：

```bash
docker exec isim-isaac-sim-1 /isaac-sim/python.sh \
  /isaac-sim/standalone_examples/api/isaacsim.asset.importer.urdf/urdf_import.py \
  --urdf /isaac-sim/.local/share/ov/data/ada031_draft/adeept_ada031.urdf \
  --usd-path /isaac-sim/.local/share/ov/data/ada031_draft/usd \
  --fix-base --no-allow-self-collision --joint-target-type position \
  --no-run-multi-physics-conversion
```

固定台座・自己衝突なし・位置制御を指定し、複数物理エンジン向け追加変換は無効にした。出力に他エンジン用レイヤーが存在しても、そのエンジンでの動作確認を意味しない。URDFインポーターの既定のAsset Transformer処理は有効。

#### ブラウザで開く

1. [Isaac Sim](http://160.211.47.252:8210/) を開く。
2. 保存したい作業中のシーンがあれば保存する。
3. `File > Open` で以下のコンテナ内パスを指定する。URDFからの再インポートは不要。

```text
/isaac-sim/.local/share/ov/data/ada031_draft/usd/adeept_ada031/adeept_ada031.usda
```

最初はPlayせず、形状と関節の配置を見る。実物の再現精度や把持能力はまだ評価しない。

#### 保存先

- VM側：`/data/isaac-sim/data/ada031_draft/`。コンテナ内の上記データ領域と同じ。
- 手元：`isaac_sim/runs/isaacsim/ada031_draft/` に生成USDの全レイヤーと `import.log` を保存。生成物はGit管理対象外。
- 編集元：このフォルダの `adeept_ada031.urdf`。寸法が確定したらこちらを更新し、USDを再生成する。

USDは複数レイヤーを参照するため、保存・移動時は `usd/adeept_ada031/` フォルダ全体を扱う。

追加のUSD再読込チェックは、専用Pythonランタイムの起動待ちが長かったため中断した（結果未取得）。このため、変換成功とXMLのリンク参照確認までを今回の確認範囲とし、USD内の関節・mimicの有効性や物理動作は確認済みとしない。追加検証プロセスは終了し、ブラウザ配信用の両コンテナはhealthyであることを確認した。

### 現在確認するCAD：5軸のみ

- 編集用：[cad/adeept_ada031_five_axis.FCStd](cad/adeept_ada031_five_axis.FCStd)。FreeCAD 1.1.4。
- プレビュー：[斜めから](cad/preview.png)、[正面から](cad/front.png)。
- 再生成：[cad/create_model.FCMacro](cad/create_model.FCMacro)。同名CADを再生成するため、手編集したCADは別名で保存する。

本人が指定した台座・肩・肘・グリップ・グリップの回転の **5操作軸** に絞った構成確認モデル。台座板、肩までの支持部、上腕、前腕、グリップ回転部、爪の接続部、左右の爪の8ソリッド。電子基板・配線・電池・サーボ外装・ネジは含めない。実物の詳細輪郭やリンク機構、部品寸法を再現した製造用CADではない。

| 操作 | CAD内の動き |
|---|---|
| 台座 | 上下方向（z）の軸で旋回 |
| 肩 | 根元の横軸（局所y）で上腕を動かす |
| 肘 | 肘の横軸（局所y）で前腕を曲げ伸ばし |
| グリップの回転 | 前腕の長手方向（局所z）の軸で爪全体を回す。曲げる軸は追加しない |
| グリップ | 左右の爪が同じ値から逆向きに回り、開閉する。左右別々の操作軸ではない |

FreeCADのツリーで **「操作する5軸（角度）」** をダブルクリックし、B列を変更する。角度は `=25 deg`、負の値は `=-20 deg` のように入力する。CADの幾何角度であり、実機サーボの指令値や安全可動域とはまだ対応させていない。初期表示は腕を曲げ、爪を開いた構成確認用の姿勢。

**寸法はすべて未実測の仮値。** 「寸法（未実測・仮値）」のB列で長さ・厚み等を変更できる。爪の輪郭は編集可能なスケッチと押し出し、上腕・前腕は丸い端と穴を持つ簡略形状で作成した。グリップ歯車・爪の正確な輪郭・実物の平行リンク拘束は未再現。

確認結果：8ソリッドの形状が有効で体積が正、5つすべての角度パラメーターがそれぞれの回転へ反映、上腕長100→120→100 mmへの変更が反映、保存後に再読込して各軸にエラーがないことを確認した。

このCADには形状を動かす5つのパラメーターと階層を定義しているが、物理エンジン用の関節や質量はまだ定義していない。旧CAD `adeept_ada031_draft.FCStd` と旧URDFは採用保留。この5軸CADをユーザーが確認してからURDF・Isaac Simへの反映へ進む。

### 現在のCADをIsaac Simへ取り込む（2026-11-18）

正常な保存状態の `cad/adeept_ada031_restored.FCStd` を編集せずに読み、8つの最終形状だけをSTEPへ出力した。STEPをFreeCADで再読込し、ソリッド数・体積・外形境界を照合済み。未保存のCAD画面の変更は含めない。

#### 生成したもの

- [export/adeept_ada031.step](export/adeept_ada031.step)：部品名・配置を持つCAD形状。
- [export/cad_export.json](export/cad_export.json)：元CADとSTEPのSHA-256、部品名、境界、出力条件。
- [usd/adeept_ada031.usda](usd/adeept_ada031.usda)：公式HOOPSで変換した形状。元のCADはmm、USDの `metersPerUnit` は0.001。
- [usd/preview.usda](usd/preview.usda)：単位をmにそろえ、アームへの参照・照明・確認用カメラを置いたシーン。
- [usd/conversion.json](usd/conversion.json)：8メッシュと8部品の対応・変換結果・CADとの外形境界照合。

公式コンバーターの結果は成功（status 0）。全頂点を世界座標へ変換してCADと照合した境界差は最大約0.0029 mm。これは形状変換時の数値差であり、実機との精度ではない。寸法は引き続き仮値。回転した局所バウンディングボックスの合算は余白が増えるため、照合には全頂点を使用した。

元のCADの表示色はヘッドレスSTEP出力では維持されなかったため、生成マクロで使用した同じ部品色をUSDの表示用マテリアルとして設定した。

#### Web画面で開く

1. [既存のIsaac Sim](http://160.211.47.252:8210/) を開く。
2. `File > Open` で次のパスを指定する。

```text
/isaac-sim/.local/share/ov/data/ada031_cad/preview.usda
```

モデルが見えなければ、Stageツリーの `/World/Arm` を選び、ビューポート内でFキーを押して全体を表示する。作成したカメラは `/World/Camera`。

VMのホスト側保存先は `/data/isaac-sim/data/ada031_cad/`。手元の `usd/` 内の2つのUSDは相対参照しているため、一緒に保持する。ブラウザ配信サービスは再起動せず、既存画面のシーンも自動変更していない。ブラウザ操作機能が利用不可のため、Web画面での目視確認はユーザー側で行う。

**ここまでで取り込んだのは形状だけ。** CADの表や角度変更機構は物理関節には変換していない。衝突・質量・モーター・5軸の関節は次の作業で設定する。Playして動くロボットになったとは扱わない。旧仮URDFは使っていない。

#### 再生成コマンド

スクリプトは変換だけに簡略化した。色の追加・寸法検査・JSON記録・`preview.usda` の生成は行わない。既存のUSDと表示用シーンは以前の出力として保持している。新しい出力は `adeept_ada031.usda` を直接開く。

手元PC（FreeCADを使う）：

```bash
/home/u/Applications/FreeCAD-1.1.4/squashfs-root/AppRun freecadcmd \
  isaac_sim/adeept_ada031/export_step_local.py
```

処理は2つの環境に分かれる。スクリプト自身はファイルを転送しない。

```text
手元PC：export_step_local.py → STEP
                 ↓ scpでSTEPとconvert_usd_instance.pyを転送
インスタンス：convert_usd_instance.py → USD
```

手元PCから転送（SSH接続設定が済んでいること）：

```bash
scp isaac_sim/adeept_ada031/export/adeept_ada031.step \
  isaac_sim/adeept_ada031/convert_usd_instance.py open-pink-thrush:/tmp/
```

続いてインスタンスのターミナルで配置する：

```bash
sudo mkdir -p /data/isaac-sim/data/ada031_conversion_test
sudo cp /tmp/adeept_ada031.step /tmp/convert_usd_instance.py /data/isaac-sim/data/ada031_conversion_test/
sudo chown -R 1234:1234 /data/isaac-sim/data/ada031_conversion_test
```

インスタンスでUSDへ変換：

```bash
docker exec isim-isaac-sim-1 /isaac-sim/kit/kit \
  /isaac-sim/kit/apps/omni.app.empty.kit \
  --ext-folder /isaac-sim/extscache \
  --enable omni.usd --enable omni.kit.scripting \
  --enable omni.kit.converter.hoops_core \
  --exec /isaac-sim/.local/share/ov/data/ada031_conversion_test/convert_usd_instance.py \
  --no-window --allow-root \
  --/log/file=/isaac-sim/.local/share/ov/data/ada031_conversion_test/convert_kit.log \
  --/telemetry/enabled=false --/telemetry/enableAnonymousData=false \
  --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false
```

使用環境：Isaac Sim 6.2.0内の `omni.kit.converter.hoops_core` 512.2.1。公式コンバーターは変更せず、公開APIから呼び出した。初回はSimulationAppを使ったが、描画を伴わない変換には不要なので、再現コマンドはKitの最小構成にした。ログはVMの `convert.log`、手元の `isaac_sim/runs/isaacsim/ada031_cad/` に保存。

配信ComposeのヘルスチェックはKit配下で一番新しいログを参照するため、変換用Kitのログで一時的にunhealthy表示になった。配信プロセスと49100/tcp・47998/udpの待受は維持されていた。今回の変換用ログ2件を `ada031_cad/kit_logs/` に移し、以降の再現コマンドはログ出力先を明示して混在を防ぐ。変換用Kitが起動した不要なテレメトリー処理は終了し、再現コマンドでは関連設定を無効にする。

参考：[公式CAD Converter](https://docs.omniverse.nvidia.com/extensions/latest/ext_cad-converter/manual.html)、[HOOPS Core API](https://docs.omniverse.nvidia.com/kit/docs/omni.kit.converter.hoops_core/latest/Overview.html)。

### Pythonから5操作を指定する

`move_arm.py` は、本人がGUIで設定した物理関節のAngular Driveに目標角度を設定する。変換スクリプトとは別で、Isaac SimのScript Editor内で実行する。関節名は現在の `adeept-ada031-physics.usd` に対応している。

1. Isaac Simで `ada031_conversion_test/adeept-ada031-physics.usd` を開く。
2. 重力0、各Driveがaccelerationの状態でPlayする。
3. `Window > Script Editor` を開き、次を貼ってRunする。

   ```python
   exec(open("/isaac-sim/.local/share/ov/data/ada031_conversion_test/move_arm.py").read())
   ```
4. 末尾の `move_arm(...)` の値を変えて再実行する。

```python
move_arm(base=0, shoulder=0, elbow=0, grip_rotation=5, grip=5)
```

単位は度。0はCADから取り込んだ関節の基準姿勢で、実機サーボの0度ではない。`grip=5` は左爪+5度・右爪−5度。引数なしの `move_arm()` は全目標を0に戻す。スクリプトは保存・Play・Stopを自動実行しない。

2026-11-18：本人がGUIで全関節の動作と爪の対称動作を確認。重力下で生じた姿勢ずれは重力0で解消。質量・慣性・重力下のゲイン調整、衝突設定の完成、実機角度との対応は今後の作業。

操作スクリプトは別のKitプロセスで検証済み。目標 `[0,0,0,5,5,-5]`、全0への復帰、範囲外指令の拒否を確認。物理シミュレーションでのスクリプト操作の目視確認は本人が行う。

### つかむブロック（机は置かない）

`create_block.py` をStop中にScript Editorで実行すると、現在の左右爪の間を初期位置にして `/Block` を作る。25mm角・5gは確認用の仮値。Rigid BodyとColliderを有効にし、ブロックの重力だけ一時的に無効化する。アームのDriveや重力設定は変更しない。既存のBlockは上書きしない。

```python
exec(open('/tmp/b.py').read())
```

`/tmp/b.py` はコンテナ内の短い入力用コピー。元ファイルは `/isaac-sim/.local/share/ov/data/ada031_conversion_test/create_block.py`。コンテナ再作成後は一時コピーを作り直す。最初に接触と開閉を確認し、その後Blockだけ重力を有効にして保持を試す。

## 2026-11-19

### 一連の流れを試した後、時間があれば取り組む目標

2026-11-19の本人の希望として記録する。

- まず、現在進めているIsaac Sim／Isaac Labによる環境作成・学習・評価の一連の流れを試す。
- その後、以前の実機での模倣学習と同じ「スポンジをつかんでcoinの上へ運び、離す」タスクを、Isaac Sim／Isaac Labを使う方法でも実施したい。
- シミュレーションで学習したものを実機で試し、実機でのファインチューニングまで経験できるとよい。

現時点では、時間があれば取り組む追加目標。具体的な学習手法と実機でのファインチューニング方法は未決定。

#### 2026-11-19の到達点（本人による動作確認）

全回転関節をStiffness=400・Damping=40に統一。アーム各Rigid Bodyの重力は無効。爪とGripRotationBody間にFiltered Pairsを設定し、内部接触による勝手な動きを解消。1gのBlockを把持したまま各関節を動かせた。実機の動力特性との一致は未検証。Drive方式は維持し、キネマティック制御への変更は未実施。

`move_arm` は省略した引数を0にするため、運搬時は閉じ角度も毎回指定する（例：`move_arm(shoulder=5, grip=15)`）。

### Isaac Lab読み込み確認（2026-11-19）

`isaaclab_check.py` は、学習を始めずに現在のGUI作成USDをIsaac Labから操作できるか確認する。既存のブラウザ用USD・開いているシーンは変更しない。

#### 確認結果

- L40S上の `cuda:0` で6個の回転関節を認識。操作としては5軸で、爪の左右2関節を1操作にまとめる。
- 各関節に個別に5°を指令し、2秒（240ステップ）後の角度を確認。最大誤差は約0.000080°。最後に全関節を0へ戻すことも確認。
- これはブロックを除いた、アーム単体・限られた姿勢での動作確認。把持成功率や学習、全可動域での安定性、実機への一致を確認したものではない。
- 単位変換前後のアーム外形の座標差は最大約1.35e-9m。実物との寸法精度ではなく、今回の変換で形状が変わっていないことの検査。
- 結果は手元の `isaac_sim/runs/isaaclab/ada031_check/check_result.json`、ログは同じ場所の `check.log`。これらはGit管理外。

#### 公式環境

- インスタンス上 `/data/isaac-lab/IsaacLab` に公式Isaac Labを取得し、既存Composeとは別のuv環境を作成。
- 公式リポジトリ：https://github.com/isaac-sim/IsaacLab
- `release/3.0.0`、コミット `223feed9679e554394f847ad90da3d6aca895c7a`。公式ソース・lockに変更なし。
- Isaac Sim 6.2.0.0、Python 3.12、PyTorch 2.11.0+cu130。使用ブランチのPython配布メタデータは `isaaclab=28.0.1`（実際の取得元は上記コミット）。
- 導入は `/data/isaac-lab/bin/uv sync --extra isaacsim`。再構築時は上記コミットへ固定してから実行する。uvキャッシュ・Pythonも `/data/isaac-lab/` 内。

#### 元モデルから検証用コピーへの変更

1. mm単位の位置・形状・関節位置をm単位へ変換。質量kgと回転角は維持。
2. 台座の底板を剛体としてworldへFixed Jointで固定。台座の回転関節のBody 0を底板へ接続し、1つのArticulationにまとめる。
3. 親Xformに残っていたCollider APIを除去。子MeshのColliderとFiltered Pairsは維持。
4. 初回検証はアーム単体なので、コピーからBlockとGUI側のPhysicsSceneを除く。PhysicsSceneはIsaac Labが生成する。
5. Driveのゲインは再調整せずUSDから読み込む。位置指令はIsaac Labのラジアン単位に変換する。

生成モデルは `/data/isaac-lab/ada031_check/adeept_ada031_articulation.usda`。手元にも `usd/adeept_ada031_articulation.usda` として回収した。元の `adeept-ada031-physics.usd` は保持する。

#### インスタンス上での再実行

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y .venv/bin/python /data/isaac-lab/isaaclab_check.py \
  --source /data/isaac-sim/data/ada031_conversion_test/adeept-ada031-physics.usd \
  --output-dir /data/isaac-lab/ada031_check \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-check.log"
```

### Isaac Labの持ち上げ環境（2026-11-19）

`lift_env.py` に、公式の `DirectRLEnv` を継承する独自タスクを用意した。公式Isaac Labのソースは変更していない。`check_lift_env.py` が環境の動作検査用の入口。

机は作らず、本人の希望に合わせて床を追加する。床上の25mm角・1gのブロックをつかんで持ち上げるタスク。ブロックは最初から重力あり。アームの重力無効・Driveの400/40・Collider等は検証済みUSDの値を維持する。

| 項目 | 初期設定 |
|---|---|
| 物理計算・操作周期 | 120Hz・20Hz（6物理ステップで1行動） |
| 行動 | 台座・肩・肘・グリップ回転・開閉の5次元。−1〜1を最大±3°/行動の目標角度増分にする。左右の爪は逆符号 |
| 角度制限 | 最初の4軸±85°、開閉0〜35°。CAD基準の相対角度で、実機サーボ角ではない |
| 観測 | 28次元：6関節角、6関節速度、ブロックと爪中心の相対位置3、ブロック姿勢4（XYZW）、並進速度3、目標角度5、初期位置からの高さ1。画像は使わない |
| ブロック初期位置 | 各環境原点から(0.24, 0.06, 0.013)m（2026-11-19変更）。台座の正面、台座幅の中心線上。姿勢は単位回転。位置は固定で、まだランダム化しない |
| 報酬 | ブロックへの接近、爪付近での持ち上げ、成功加点、行動量・範囲外の罰則。係数は動作確認用の初期案で、学習結果による調整は未実施 |
| 成功終了 | 初期高さより3cm以上高く、ブロック中心が爪中心から3.5cm以内、左爪角度が3°超という状態を0.5秒継続 |
| 失敗終了 | ブロックが床より3cm以上下、または環境原点から水平距離50cm超 |
| 時間切れ | 15秒（300行動）で終了。成功・失敗・時間切れの後は環境が自動リセット |

成功判定は接触力を使った把持の証明ではなく、位置・角度・継続時間による暫定判定。床から実際につかんで持ち上げられること、成功判定の妥当性、全域の衝突・可動域、報酬で学習が進むことは次の検証事項。学習はまだ実行していない。

#### 再実行

`lift_env.py` と `check_lift_env.py` を同じ `/data/isaac-lab/` に配置する。前節で生成したArticulationのUSDを使う。

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y .venv/bin/python /data/isaac-lab/check_lift_env.py \
  --asset /data/isaac-lab/ada031_check/adeept_ada031_articulation.usda \
  --output-dir /data/isaac-lab/lift_check \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-lift-check.log"
```

検査は既存のブラウザ用コンテナと別プロセスで動作し、開いているGUIのシーンは変更しない。結果は `/data/isaac-lab/lift_check/check_result.json`、手元の保存先は `isaac_sim/runs/isaaclab/lift_check/`（Git管理外）。

2026-11-19：L40S上の2環境で `LIFT_ENV_CHECK_PASSED` を確認。観測(2,28)・行動(2,5)、床上1秒後のブロック中心高さ約12.500mm、台座±6°、爪左右±6°の動作を確認。リセット時の観測差0、時間切れ・作業範囲外での自動リセットも通過した。実際の把持・持ち上げ成功はこの検査の対象外。

#### ブラウザで表示する

`view_lift_env.py` は同じ環境を1個表示し、ゼロ行動で初期姿勢を保持する。AIによる操作・学習は行わない。20Hz相当の実時間で進め、環境の時間切れは15秒ごと。表示プロセス自体は30分で終了する。視点はマウスで変更できる。

インスタンス上の `/data/isaac-lab/` に `view_lift_env.py` と `isaac_sim/cloud/start_lab_view.sh` を配置して実行する。

```bash
bash /data/isaac-lab/start_lab_view.sh
```

手動操作用の `isim-isaac-sim-1` を停止し、Isaac Labの `--livestream 1` へ切り替える。公式Web Viewerコンテナと既存の49100/TCP・47998/UDP・8210/TCPを再利用し、ポートは追加しない。公開IPはComposeの `tools/docker/.env` の `ISAACSIM_HOST` を使うため、インスタンス再開でIPが変わった場合は従来どおり配信設定を更新する。

ブラウザは `http://<現在のISAACSIM_HOST>:8210/` を再読み込み。ログは `/data/isaac-lab/lift_view.log`。元の手動操作画面へ戻す場合：

```bash
kill "$(cat /data/isaac-lab/lift_view.pid)"
cd /data/isaac-browser/IsaacSim
docker compose -p isim -f tools/docker/docker-compose.yml start isaac-sim
```

表示が自動終了済みなら `kill` は不要。元の保存済みUSDは変更しない。表示の終了だけではVM自体は停止しない。

#### 床からの把持・持ち上げ確認（2026-11-19）

`check_grasp.py` はUSDの関節位置・軸・接続を読み、順運動学とSciPyの最小二乗法で「ブロック上方→ブロック位置→閉じる→上方」の目標角度を求める。Labから取得した底板の実際の姿勢を起点にし、ゼロ姿勢の爪位置が計算と1mm以内で一致することを確認してから操作する。

実行中は5次元の通常行動だけを渡す。ブロックの瞬間移動・固定・重力無効化は行わない。既存の1g、400/40、アームのみ重力無効という設定を維持する。ゆっくり動作確認するため、この検査と経路再生だけ時間切れを60秒に延長し、通常タスクの15秒設定は変えない。

2回の固定配置試行で環境の成功終了を確認。詳細記録を追加した2回目では、ブロック中心高さ12.500mm→57.605mm（約45.1mm上昇）、終了直前の爪中心との距離約6.3mm。初期高さ+3cm・近接・閉じ角度の条件が0.5秒続き成功終了した。成功時に自動リセットされるため、`after_lift` は復帰後の状態。持ち上げ中の証拠は `max_block_height_m`、`last_state_before_autoreset`、`trajectory.json` を見る。

結果は手元の `isaac_sim/runs/isaaclab/grasp_check/{result,trajectory}.json`、クラウドの `/data/isaac-lab/grasp_check/`。これは固定配置・検証用経路での物理把持確認であり、AIの学習成功率やランダム配置の評価ではない。

インスタンス上の再実行（`check_grasp.py` を `/data/isaac-lab/` に置く）：

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y .venv/bin/python /data/isaac-lab/check_grasp.py \
  --asset /data/isaac-lab/ada031_check/adeept_ada031_articulation.usda \
  --output-dir /data/isaac-lab/grasp_check \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-grasp.log"
```

既存の表示プロセスを上記の `kill` で停止してから、成功経路をブラウザで反復表示できる：

```bash
bash /data/isaac-lab/start_lab_view.sh --grasp-waypoints /data/isaac-lab/grasp_check/result.json
```

約3秒待って上方へ移動し、下降・閉じる・持ち上げを順番に行う。成功後は初期状態へ戻り繰り返す。表示は30分で終了。経路はAIの出力ではなく、保存された目標角度を通常の行動へ変換する。接触計算は各回実行されるため、結果ファイルをそのまま動画再生する処理ではない。

#### PPOの初回短時間学習（2026-11-19）

`train_ppo.py` は公式RSL-RLの `OnPolicyRunner`・PPOと、Isaac Labの公式 `RslRlVecEnvWrapper` を使用する。このプロジェクト独自の部分は `LiftEnv` と設定・実行の入口。公式ライブラリのソースは変更しない。先ほどのIK経路や実演は学習に使わず、環境からの報酬で学習する。

- 固定配置、128並列環境、100更新、各環境32ステップ/更新。合計409,600環境ステップ。
- Actor/Critic各MLP `[128,128]`・ELU、観測正規化あり。ActorはGaussian、初期標準偏差1.0。
- PPO：学習率3e-4・adaptive、更新あたり5 epoch・4 minibatch、clip 0.2、gamma 0.99、GAE lambda 0.95、entropy係数0.005、勾配上限1.0。
- 物理120Hz・行動20Hz・15秒終了、質量・重力・報酬は `lift_env.py` の初期設定。Driveの400/40は維持し、PPO用の比較設定として関節トルク上限0.5Nm・速度上限1.5rad/sを指定する。これらは未実測の仮値。開始時はエピソード経過数のみランダム化し、ブロック位置や関節初期角度は固定。
- TensorBoardはローカルログのみ。外部の実験追跡サービスへ送信しない。25更新ごとと最後に保存。
- 保存した `final.pt` を再読込し、探索ノイズなしで各環境の最初の1エピソードを評価する。同じ固定初期条件なので、128エピソードでも位置一般化の評価ではない。

インスタンス上での実行例。出力先は既存ディレクトリを拒否するため、再実行時は新しい名前にする。

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y .venv/bin/python /data/isaac-lab/train_ppo.py \
  --asset /data/isaac-lab/ada031_check/adeept_ada031_articulation.usda \
  --output-dir /data/isaac-lab/ppo_20261119_002 --num-envs 128 --iterations 100 \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-ppo-002.log"
```

出力先に `settings.json`・TensorBoardログ・チェックポイント・`result.json` を保存。実行時の独自コードは `source/` にも保存する。評価結果は学習処理が通ったことと、タスクを達成できたことを分けて確認する。

初回 `ppo_20261119_001` は上限を元USDのほぼ無制限のまま実行し、iteration 67の後、観測にNaNが出て停止。途中の0・25・50のチェックポイントとログを保持した。根本原因は未確定。`ppo_20261119_002` は上記の有限の上限を入れ、同じseedで最初からやり直す比較試行。物理的な実機再現性を改善したという扱いにはしない。

既存の表示プロセスを停止した後、学習済みモデルは以下でブラウザ表示できる。IK経路の再生と同時指定はできない。

```bash
bash /data/isaac-lab/start_lab_view.sh --checkpoint /data/isaac-lab/ppo_20261119_002/final.pt
```

表示時もチェックポイントと同じフォルダの `settings.json` からトルク・速度上限を読み、学習時と揃える。

##### 初回結果

- `ppo_20261119_002` は100更新・409,600ステップの学習と保存を完了。学習ループのログ時間は約6分4秒。RSL-RL 5.5.1を使用。
- 学習後に評価へ切り替える際、独自環境のバッファがinference tensorへ置き換わり、通常モードのresetでエラーが発生した。バッファを再代入せずin-place更新するよう `lift_env.py` を修正。保存済みモデルを使い、学習せず評価のみを別プロセスで実行した。学習時のコードは `source/`、修正後の評価コードは `evaluation_source/` に分けて保持。
- 評価結果：同じ固定初期条件の128エピソードで成功0回、平均報酬20.716、最大上昇量約14.6mm。3cm持ち上げて0.5秒保持する成功条件には達していない。学習・保存・モデル読込・推論の動作確認は完了したが、把持動作の学習成功とは扱わない。
- 結果は手元の `isaac_sim/runs/isaaclab/ppo_20261119_002/` に回収。`final.pt`・`settings.json`・`result.json`・学習/評価ログ・TensorBoardログを保持。途中停止した001も別名で保持。
- 今回の報酬は接近して停滞しても継続的に加点されるため、成功率と報酬の上昇は別に評価する。次は実際の失敗動作を見て、接近・把持・持ち上げの探索や報酬設計を検討する。長時間の追加学習はまだ実行していない。

評価だけ再実行する場合、上記学習コマンドに `--evaluate-only` を追加する。同じ出力先のモデルを読み、学習をやり直さず `result.json` を更新する。今回の `training_seconds_including_startup` は評価単独実行なのでnull。学習時間は `ppo_002.log` の最終 `Time elapsed` を参照する。

#### 爪のギザギザを追加した比較モデル（2026-11-19）

本人の指摘を受け、`add_grip_teeth.py` でシミュレーション用USDのコピーへ爪の歯を追加した。元のUSDとFreeCADは変更しない。実機の歯の寸法は未測定で、今回は機能確認用の仮形状。

- 左右それぞれ4個。爪の長さ方向32・36・40・44mmの内側輪郭に沿って配置。
- 歯は深さ2mm・幅3mm・厚さ6mmの三角柱。元の爪へ0.4mm重ねて接続する。
- 各歯は見えるMeshとconvex hull Colliderを持ち、元の爪Rigid Bodyに属する。新たな関節や物体の固定処理は追加しない。
- 摩擦・Drive・ブロック質量・重力は比較元の把持検査と同じ。元の爪は自動質量のため、追加形状は自動計算される質量・慣性にも影響する。
- `check_grasp.py --add-teeth` が別名のUSDを生成して同じIK経路で把持を検査する。今回の検査は元の把持試験と同じDrive上限であり、PPO試行002の有限トルク・速度上限の試験とは区別する。

結果：歯付きモデルでも成功。ブロック中心高さ12.500mm→58.037mm（約45.5mm上昇）。歯なしの計算済み経路も成功していたため、この結果だけでPPO失敗の原因が歯の有無だった、あるいは成功率が改善したとは判断しない。PPOの追加学習・同じ方策での形状比較は未実施。

生成モデルはクラウド `/data/isaac-lab/grasp_teeth_check/adeept_ada031_serrated.usda`、手元 `usd/adeept_ada031_serrated.usda`。結果・軌跡は `isaac_sim/runs/isaaclab/grasp_teeth_check/` に保存。

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y .venv/bin/python /data/isaac-lab/check_grasp.py --add-teeth \
  --asset /data/isaac-lab/ada031_check/adeept_ada031_articulation.usda \
  --output-dir /data/isaac-lab/grasp_teeth_check \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-grasp-teeth.log"
```

表示プロセスを停止してから、歯付きモデルで計算済み経路を反復表示する：

```bash
bash /data/isaac-lab/start_lab_view.sh \
  --asset /data/isaac-lab/grasp_teeth_check/adeept_ada031_serrated.usda \
  --grasp-waypoints /data/isaac-lab/grasp_teeth_check/result.json
```

これはPPOの動作ではなく、形状確認用のスクリプト操作。CADから再変換した場合も、歯を使うにはこの追加処理を再適用する。

#### 学習中の映像配信

本人の希望に合わせ、`train_ppo.py --livestream 1` で学習プロセス自身をブラウザ配信する。別の方策を再生するのではなく、PPOが探索行動を出して経験を集め、重みを更新している同じ環境の表示。

2026-11-19に `ppo_20261119_003_live` として歯付きモデル・128環境・100更新の新規試行を開始した。既存002の重みやIK経路を読み込んで学習する処理はない。モデル形状以外の学習設定は002と同じ。描画するため、描画なしの学習より遅くなることがある。

画面の `PPO status` は、`TRAINING PPO`（探索あり学習中）→ `EVALUATING SAVED MODEL`（保存モデルの評価）→ `TRAINING FINISHED - policy playback`（学習終了後、探索なし推論）の順に変わる。`--preview-seconds 600` は最後の推論表示を10分続ける設定で、追加学習時間ではない。映像は同じ8210番のWeb Viewerを使用する。

再実行例（既存配信プロセスを停止し、ComposeのISAACSIM_HOSTと同じ公開IPを `PUBLIC_IP` に設定してから実行。出力先は新しい名前にする）：

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PUBLIC_IP=<現在の公開IP> \
  .venv/bin/python /data/isaac-lab/train_ppo.py --livestream 1 --preview-seconds 600 \
  --asset /data/isaac-lab/grasp_teeth_check/adeept_ada031_serrated.usda \
  --output-dir /data/isaac-lab/ppo_20261119_003_live --num-envs 128 --iterations 100 \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-ppo-live.log"
```

今回のプロセスIDファイルは `/data/isaac-lab/ppo_live.pid`、ログは `/data/isaac-lab/ppo_003_live.log`。設定・モデル・評価結果は出力ディレクトリに保存する。

映像確認後、本人から床とアームがどちらも白く見分けにくいとの指摘。床の `GroundPlaneCfg.color` を `(0.08, 0.10, 0.12)` に変更し、接触・摩擦など物理設定は維持した。003を停止し、最新の `model_75.pt`（76更新済み）から `ppo_20261119_004_live` へ再開。重み・観測正規化・最適化状態を復元し、総100更新までの残り24更新を行う。環境・乱数は再初期化するので、停止なしの実行と同じ軌跡になるという扱いではない。

再開は `--resume /data/isaac-lab/ppo_20261119_003_live/model_75.pt` と新しい出力先を指定する。`--iterations` は追加回数ではなく総更新数。004のログは `/data/isaac-lab/ppo_004_live.log`。具体的なKit表示設定で環境0を近くから映し、暗い床とのコントラストを描画画像で確認した。

#### 学習映像を録画する

`train_ppo.py --record-video --livestream 1` は公式 `VideoRecorderCfg(source='visualizer:kit')` で、今回実行する学習更新分の3D画面をMP4へ保存する。操作画面のUIやPPO計算待ち時間の画面キャプチャではなく、シミュレーションの描画フレームを記録する。

- 公式録画機能用にMoviePy 1.0.3・imageio-ffmpeg 0.8.1を追加。`UV_CACHE_DIR=/data/isaac-lab/uv-cache /data/isaac-lab/bin/uv pip install --python /data/isaac-lab/IsaacLab/.venv/bin/python 'moviepy==1.0.3'` で導入した。公式ソース・uv.lockは変更しない。
- 録画時は起動引数で公式 `omni.replicator.core` 拡張を有効にする。
- 1280×720、2制御ステップごとに1フレーム、10fps。100更新×32ステップ＝3,200制御ステップを1,600フレーム・160秒として保存する。実時間の学習所要時間とは別。
- 動画出力は `<output-dir>/videos/ppo_training_0000.mp4`。1クリップだけ記録し、続く評価・推論は同じ動画へ追加しない。既定カメラは環境0を映し、背景にも他の並列環境が見える。
- フレームをメモリへ蓄積し、最後にH.264で書き出す方式。ファイルが完成するのは録画対象の学習ステップが終わった後。

2026-11-19：2更新・32フレームの試験録画で、H.264・yuv420p・3.2秒のファイルと実際の映像を確認。その後004の100更新済みモデルから、追加100更新（総更新数200）を `ppo_20261119_006_video` として録画開始。テスト用の追加2更新のモデルは本番録画へ引き継がず、同じ004から開始した。

実行例（既存配信を停止し、出力先と公開IPを現在値に合わせる）：

```bash
cd /data/isaac-lab/IsaacLab
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PUBLIC_IP=<現在の公開IP> \
  .venv/bin/python /data/isaac-lab/train_ppo.py --livestream 1 --record-video --preview-seconds 600 \
  --resume /data/isaac-lab/ppo_20261119_004_live/final.pt \
  --asset /data/isaac-lab/grasp_teeth_check/adeept_ada031_serrated.usda \
  --output-dir /data/isaac-lab/ppo_20261119_006_video --num-envs 128 --iterations 200 \
  --kit_args="--/telemetry/enabled=false --/telemetry/enableAnonymousData=false --/privacy/usage=false --/privacy/performance=false --/privacy/personalization=false --/log/file=/data/isaac-lab/kit-ppo-video.log"
```

録画完了：追加100更新（101〜200更新目）の全3,200制御ステップを1,600フレーム・160秒の動画へ保存した。1280×720・10fps・H.264/yuv420p、約5.85MB。FFmpegで全フレームをエラーなく読み出し、末尾画像も確認。ブラウザ再生しやすいよう、映像を再圧縮せず `-c copy -movflags +faststart` でMP4を再格納した。

- 手元：`isaac_sim/runs/isaaclab/ppo_20261119_006_video/videos/ppo_training_100_updates.mp4`
- クラウド：`/data/isaac-lab/ppo_20261119_006_video/videos/ppo_training_100_updates.mp4`
- 再生用コピー：既存Web Viewerコンテナの `/app/dist/recordings/ppo_training_100_updates.mp4`。現在の公開IPの8210番 `/recordings/ppo_training_100_updates.mp4` で配信。HTTP 200・範囲要求206を確認。コンテナを再作成した場合は本体からコピーし直す。
- `recording.json` に更新範囲・仕様・SHA-256を保存。手元とクラウドのSHA-256一致も確認した。

006の学習・保存・評価も完了。今回の追加学習と録画書き出しを含む時間は約6分53秒。固定配置の評価は成功0/128、最大上昇約3.84mm。録画できたこととタスクを学習できたことは区別する。モデル・設定・評価結果・ログも同じ手元の実行フォルダに回収した。

#### 2026-11-19：実機写真に基づく爪輪郭の修正

最初の4個の追加突起は実機写真と異なったため、`add_grip_teeth.py` を修正した。
先端斜面への追加突起を廃し、左右の爪の内側の長い縁を連続した鋸歯に置き換える。
現在は片側8歯、ピッチ3mm、深さ1.5mm、厚さ6mmの仮寸法。写真から測定した値ではない。
元の爪Meshを三角形化した輪郭押し出しMeshへ置換し、コライダーはconvexDecomposition。
関節・剛体・摩擦・駆動設定は維持する。CADファイルは変更していない。

- 新モデル：`usd/adeept_ada031_serrated_edge.usda`
- 輪郭確認画像：`usd/serrated_edge_preview.png`
- インスタンス：`/data/isaac-lab/serrated_edge_v2/adeept_ada031_serrated_edge.usda`
- 旧4突起モデルおよび既存PPOの成果物は保持。新形状での学習・把持性能は未検証。

USD生成とIsaac Labの読み込み・Web表示を確認済み。形状の確認を先に行う。

#### 2026-11-19：本人の説明による修正（先端接触部分）

上記「内側の長い縁」という解釈は誤り。実機は、閉じたときに左右の爪が当たる先端部分がギザギザになっている。
`add_grip_teeth.py` を再修正し、長い縁を元の形状へ戻し、先端側8mmの接触輪郭だけを4歯にした。
ピッチ2mm・深さ1mmは仮寸法。CAD、関節、摩擦、駆動設定は未変更。
現在の確認用USDは `usd/adeept_ada031_serrated_tip.usda`、輪郭画像は `usd/serrated_tip_preview.png`。
インスタンスでは `/data/isaac-lab/serrated_tip_v3/` に保存。旧形状は比較用として残す。

#### 2026-11-19：閉鎖時の先端の角度・噛み合い

先端の角度も合っていないという指摘を受け、関節の閉鎖姿勢を基準に再設計。
確認用の閉鎖位置を `grip=24` 度（CAD基準の相対関節角、実機サーボ角ではない）とし、
USDの回転軸間隔26mm、初期角±16度に合わせて共通接触境界を各爪ローカルへ逆変換した。
左右が同じ鋸歯境界を挟むため、歯と谷は相補的になる。先端側8mm、4歯、ピッチ2mm、
左右の境界の横方向すきま0.2mm。いずれも未実測の仮寸法。
`usd/adeept_ada031_matched_tips.usda` と `usd/serrated_closed_preview.png` が現行確認用。
輪郭の三角形化と共通境界のすきまを数値確認済み。物理的な把持性能は未検証。
`view_lift_env.py --grip 24` で閉鎖姿勢の確認表示が可能。学習設定は変更していない。

2026-11-19：ブロックを台座の四角形の前方延長内へ移動。台座範囲X=0〜0.14m、Y=0〜0.12mに対し、ブロック中心X=0.24m、Y=0.06m。既存学習結果は旧位置であり、新位置で再評価が必要。

#### 2026-11-19：新しい爪・正面配置の把持確認とPPO

- `grasp_matched_front`：固定経路で持ち上げ成功。ブロック中心は約12.5mmから57.9mmへ上昇。
- `grasp_matched_front_capped`：PPOと同じ力上限0.5Nm・速度上限1.5rad/sの設定でも成功。
  これは固定経路での物理確認であり、学習済みAIの成功ではない。
- 新しい噛み合い位置に合わせ、`LiftEnvCfg.grip_limit_deg=24` として、それ以上閉じる目標を抑制。
- `ppo_20261119_007_matched_front`：新形状・ブロック正面配置で最初からPPO100更新、128並列、録画あり。
  旧チェックポイントは引き継がない。実行時ソースは実行先の `source/` に保存。

`ppo_20261119_007_matched_front` 完了：100更新・409,600遷移、起動込み343.2秒。
固定配置での決定的方策の評価128エピソードは成功0件、最大持ち上げ高さ約0.147mm、平均リターン9.464。
同一初期状態・決定的方策のため128件は独立した配置での成功率評価ではない。
固定経路による物理把持は可能だが、短いPPO学習では持ち上げ行動を獲得できなかった。
形状修正だけで学習問題が解消したとは言えない。次は報酬（接近だけで報酬を得られる点）や
探索・学習量を切り分ける。追加学習はまだ開始していない。
最終モデル・設定・ソース・評価・録画をローカル `isaac_sim/runs/isaaclab/ppo_20261119_007_matched_front/` へ回収済み。
録画は `videos/ppo_matched_front_100_updates.mp4`（100更新分、2分40秒）。

#### 2026-11-19：近接停滞への報酬変更（progress_v2）

本人の観察：グリップはブロックに近づくが、つかめずに終わる。
旧報酬は近くにいる毎ステップで接近報酬が入るため、接近だけの方策を評価してしまう可能性がある。
次の比較用に `LiftEnvCfg.reward_version='progress_v2'` を追加し、以下へ変更した。

- 接近：距離の改善量を加点。静止では加点なし。遠ざかれば減点。
- 閉鎖：25mm以内での近接度×実グリッパー角の改善量。閉じるだけの把持成功判定には使わない。
- 持ち上げ：近接度×ブロック上昇量の改善を大きく評価。落下・離脱で減点。
- 成功終了は+10、失敗終了は−2を1回加算し、step_dtを掛けて弱めない。
- 時間・操作のコストを付ける。保持して近くに居続けるだけでは報酬が蓄積しない。

重みは接近3、閉鎖補助2、持ち上げ10。仮説検証用の設定で、学習改善は未確認。
静止・遠方での閉鎖が正の報酬にならないこと、接近・近接閉鎖・上昇の加点、落下の減点を数値確認。
007の保存済み `source/lift_env.py` は旧報酬であり、新報酬と区別する。

#### 2026-11-19：左右接触を含む報酬（bilateral_grasp_v3）

本人が承認した比較案を実装。接近の改善量×1、近接閉鎖の改善量×0.5、
左右接触による把持イベント+3、持ち上げの改善量×10、成功終了+20。
時間・操作コスト、失敗終了−2は維持する。各改善量は0〜1の指標の差分。
持ち上げ指標は近接度と上昇高さを掛け、3cmで高さ成分を満額とする。

公式ContactSensorCfgを左右の爪剛体に1個ずつ置き、相手を各環境のBlockだけに限定。
法線接触力が左右とも0.001Nを超える状態が0.1秒続くと、そのエピソードの初回のみ+3。
これは左右接触の操作的定義であり、安定把持の保証ではない。
成功条件は従来の3cm上昇・近接・0.5秒保持に加え、左右接触の継続を要求する。
したがって旧成功率との比較では、この判定厳格化にも注意する。

固定経路で、開始・接近中は左右0N、閉鎖時は左右約0.24N、上昇中は約0.40Nを取得し、
左右接触判定と持ち上げ成功を確認。数値テストでは片側接触を除外、0.1秒待機、
把持加点が1回のみ、静止時の非加点、0.5秒保持の成功判定を確認した。
評価結果には `evaluation_bilateral_grasps` と `reward_version` を追加。

`ppo_20261119_008_bilateral`：新規100更新・128並列・409,600遷移を完了（起動込み324.0秒）。
同じ固定初期配置の決定的方策評価は左右接触あり128/128、持ち上げ完了0/128。
最大上昇は約1.065mm。左右接触は検出できるが、安定した持ち上げは未獲得。
固定配置を繰り返した評価であり、独立したランダム配置に対する成功率ではない。
前回007には接触センサーがなかったため、前回の把持件数と数値比較はできない。
報酬体系も異なるので平均リターンの大小は直接比較しない。

成果物：`isaac_sim/runs/isaaclab/ppo_20261119_008_bilateral/`。
録画：`videos/ppo_bilateral_100_updates.mp4`（100更新分）。
追加学習は未開始。次の切り分けは接触中の実際の姿勢・挟む場所・上昇行動の有無を映像で確認し、
十分な保持ができているかと、学習量・探索・上昇報酬の届き方を確認する。

#### 2026-11-19：把持判定の訂正（opposed_grasp_v4）

008の128/128は左右の接触検出であり、挟めた件数ではない。
本人の指摘を受け、接触点間の方向とBlockへ作用する法線力を用いる対向接触判定へ変更した。
Block中心が爪の間にある条件は使わない。端の把持をそれだけで除外しない。

- 左右ともBlockとの法線接触力が0.001N超。
- 平均接触点間隔が0.5mm超で、接触位置と力の値が有限。
- 各力が反対側の接触点へ向く（その方向との内積cos>0.5）。
- 左右の力がほぼ反対向き（正規化内積<−0.8）。
- 0.1秒継続で把持の補助報酬+3を1試行1回。持ち上げ成功にも対向接触を要求。

接触位置は公式センサーの平均値、力は法線力の合計であり、多点接触や摩擦を含む厳密な安定把持判定ではない。
閾値は検証用の仮設定。保持性能の最終評価は持ち上げと0.5秒保持で行う。
接近などの報酬重みは変更していない。
数値テストで両側押し・上押し・外向き力・片側接触・端把持・同一接触点・欠損位置を検査。
固定経路テスト `grasp_opposed_v4` では実接触位置・力で対向接触を検出し、約45.4mmの持ち上げに成功した。

008を新基準で再評価した結果（`ppo_008_rescore_opposed_v4`）：
対向接触の把持0/128、持ち上げ完了0/128、最大上昇約0.786mm。
旧基準の「両爪接触128/128」を把持成功と解釈してはいけない。
追加学習は行っていない。旧結果は保持し、新基準の結果を別に保存した。

#### 2026-11-19：対向接触判定による学習成功（009）

`ppo_20261119_009_opposed`：opposed_grasp_v4で最初から100更新、128並列、409,600遷移。
起動込み352.5秒（約5分52秒）。形状・正面配置・PPO設定は008と同じで、
両爪接触だけの加点を対向接触の把持加点へ変更した。
固定配置の決定的方策評価で対向接触128/128、持ち上げ・0.5秒保持の成功128/128。
最大上昇約58.75mm。固定された同じ初期条件の繰り返しであり、独立したランダム配置での成功率ではない。
位置変更・物性変更・実機への一般化は未検証。

この学習の途中に提案された「両爪先端の間への位置合わせ報酬」は未実装。
まず成功した設定を保持し、位置合わせ報酬は必要に応じた追加比較とする。
モデル・設定・実行ソース・評価・録画は `isaac_sim/runs/isaaclab/ppo_20261119_009_opposed/`。
動画 `videos/ppo_opposed_100_updates.mp4` は100更新分（2分40秒）。

#### 2026-11-19：成功モデル009の位置変更評価

`evaluate_positions.py` で009のfinal.ptを変更・再学習せず、ブロックXY初期位置だけ変更。
基準(0.24,0.06,0.013)mと、X/Y各方向±1cm・±2cmの計9条件、各8環境（72エピソード）。
各位置内は同じ初期状態・決定的方策の繰返しで、ランダム配置の独立標本ではない。
接触計算等の数値的な差により、同じ位置でも成否が分かれる場合がある。

| 基準からの移動 | 成功 / 8 |
|---|---:|
| 変更なし | 8 |
| X+1cm（台座から遠く） | 0 |
| X−1cm（台座へ近く） | 7 |
| Y+1cm | 8 |
| Y−1cm | 2 |
| X+2cm（台座から遠く） | 8 |
| X−2cm（台座へ近く） | 2 |
| Y+2cm | 4 |
| Y−2cm | 0 |

位置による成否の差が大きく、「近いほど成功する」という単調な範囲ではない。
最大上昇が大きくても、対向接触を伴う保持がなければ成功には数えていない。
結果・設定・ログは `isaac_sim/runs/isaaclab/positions_009_1cm_2cm/`。
評価前後の重みSHA-256一致を確認。位置以外の力上限・速度上限は009の設定から読込。
次に改善する場合は、009を保存したまま初期位置をランダム化した別学習と比較する。

#### 2026-11-19：初期XYランダム化の追加学習（010）

009を残し、別出力先 `ppo_20261119_010_random_xy` へ100更新を追加。
`--resume .../009/final.pt --iterations 200 --block-xy-range .02` で、総200更新。
毎試行のBlock初期位置を基準(0.24,0.06,0.013)mからX/Y各軸独立の一様分布±2cmへ変更。
Z、姿勢、形状、報酬は同じ。既定のrange=0は従来の固定配置を維持する。
毎回の再抽選・範囲・Z固定・部分resetの分離・inference_mode内外のresetを確認済み。

追加学習は起動込み333.2秒（約5分33秒）、409,600遷移。
追加学習後の新しいランダム配置128エピソードで対向接触128/128、持ち上げ・保持成功127/128（約99.2%）。
失敗例もあるため、あらゆる配置での成功を保証しない。上昇高さだけで成功にはしない。
100更新の追加学習も行っているので、ランダム化だけの効果を切り離した比較ではない。
成果物 `isaac_sim/runs/isaaclab/ppo_20261119_010_random_xy/`、録画 `videos/ppo_random_xy_100_updates.mp4`。

010を009と同じ9固定位置×8環境で評価（`positions_010_1cm_2cm`）。
全9条件で8/8成功、合計72/72。009の39/72から改善し、基準位置の8/8も維持。
9点はXYの軸上だけであり、範囲内の全位置や斜め方向すべてを保証する試験ではない。
一方、新ランダム配置評価127/128には失敗が1件残る。
位置別結果は `isaac_sim/runs/isaaclab/positions_010_1cm_2cm/`。
成功009は保持し、010も別保存。Web表示は010を `--block-xy-range .02` で試行ごとに位置変更して再生。

#### 2026-11-19：前方の到達候補全体へ拡張

`inspect_workspace.py` はUSDの関節フレームと±85度の操作制限から、床にある25mmブロックの
把持姿勢・6cm上の接近姿勢・7cm上の持ち上げ姿勢へIK到達できる候補を計算する。
台座軸は環境座標(0.07,0.06)m、初期正面は−20度。相対yaw±85度に対応する170度、
半径9.5〜25.5cmが候補となった。5度×5mm格子の1,133点から台座と重なる点を除外済み。
半径に比例した重みで抽選し、面積分布を近似する。連続な全域の一様サンプリングではない。
IK到達は衝突回避や全点の物理把持の保証ではない。代表9点では固定経路の物理把持・保持が全成功。

範囲図・候補JSONは `isaac_sim/runs/isaaclab/workspace_front/`。
`--block-workspace /path/to/workspace.json` で学習・表示に使用できる。
従来の `--block-xy-range` とは同時指定しない。候補位置抽選・再resetを16環境で確認済み。

010を追加学習前に22代表位置×4回で評価し16/88成功。
`evaluate_positions.py --workspace ...` による同じ位置群で再評価して比較する。
011は010の200更新済みモデルから、別保存先で総300更新まで追加100更新、録画あり。
元モデル009/010は変更しない。範囲拡張と学習量の追加を同時に行うため、各効果を単独には分離しない。

011（前方全域）追加100更新完了：起動込み326.9秒、409,600遷移。
前方候補から抽選した128エピソードの評価は25/128成功（19.5%）、対向接触25/128。
広範囲の配置抽選は動作するが、全域で安定して成功するモデルにはまだなっていない。
旧010の±2cmでの99.2%とは評価する配置分布が異なり、その数字を直接性能比較には使わない。
全域へ一度に広げる難しさがあるため、次の改善候補は角度・距離を段階的に広げるカリキュラム。
011の成果物は `isaac_sim/runs/isaaclab/ppo_20261119_011_front_workspace/`。

同じ22位置×4回で比較すると、010は16/88、011は22/88成功。
011では−45度・中距離や+45度・中距離などへ成功が広がった一方、元の位置は4/4→3/4となり、
従来成功していた+15度・中距離などで失敗も増えた。固定位置での繰返しであり、各方向の確定的な成功率ではない。
全域・端・遠距離への対応は未完成。010と011を別保存し、次の改善候補は段階的な角度・距離拡張とする。
広範囲比較は `isaac_sim/runs/isaaclab/workspace_eval_010/` と `workspace_eval_011/`。
物理確認は `workspace_physics_check/`、抽選・リセット確認は `workspace_reset_check_v2/`。
表示は011を `--block-workspace .../workspace.json` で再生し、広い範囲が収まるカメラへ変更。

#### 2026-11-19：再起動後の3段階カリキュラム（012〜014）

再起動後もL40S・Isaac Lab・モデル・候補JSONは/dataに保持されていた。
公開IP変更により.envと公式Web Viewerを更新。現在の表示先は http://204.52.26.43:8210/ 。
`run_curriculum.py` で成功モデル010から各100更新ずつ、総500更新まで追加した。
範囲は初期正面の左右30度/半径13.5〜21.5cm→左右60度/11.5〜23.5cm→左右85度/9.5〜25.5cm。
各段階の領域全体80%と旧±2cm領域20%を混合する（領域は重複する）。
候補重み・実行ソースは `isaac_sim/runs/isaaclab/curriculum_20261119/source/` に固定保存。
各段階ごとのモデル・設定・動画・評価を012/013/014として別保存した。

| 段階 | その段階の混合分布での成功 | 共通の前方22位置（88試行） | 元位置 |
|---|---:|---:|---:|
| 012・左右30度 | 119/128 | 30/88 | 4/4 |
| 013・左右60度 | 86/128 | 28/88 | 4/4 |
| 014・前方170度 | 62/128 | 29/88 | 4/4 |

共通位置の改善は010の16/88・直接拡大011の22/88に対して限定的。
途中段階が最終段階より1件高いが、少数の固定位置の繰返しであり、優劣の確定的な根拠ではない。
分布・学習量・旧範囲の混合を同時に変えているため、カリキュラムだけの効果を分離した比較ではない。
今回の300更新で、前方全域の安定把持はまだ達成できていない。

3段階の学習・共通評価は合計1157秒（約19分17秒）で完了。
最終014を旧成功領域の20%混合を外した前方全候補から抽選して評価し、51/128成功（39.8%）、対向把持56/128。
前回011の全域評価25/128（19.5%）に対して改善が見られるが、今回だけでカリキュラムの因果効果は断定しない。
異なる新規サンプルであり、更新数も増えている。共通22固定位置は011の22/88から014の29/88。
最終014は広域評価を含めた最新モデルとして残し、途中012/013と旧009/010/011も全て保持する。
全域評価は `isaac_sim/runs/isaaclab/curriculum_full_workspace_evaluation/`。
最終段階の録画は `isaac_sim/runs/isaaclab/curriculum_20261119/videos/curriculum_final_100_updates.mp4`。
Web表示は最終014を元の前方全候補（混合なし）で再生する。表示は10分で終了する設定。
追加学習はこれ以上開始していない。

#### 2026-11-19：閉鎖補助報酬を削除（opposed_grasp_v5_no_closure）

本人の指示で、ブロックに近い場所で爪を閉じるだけの補助報酬（重み0.5）を削除。
接近改善量×1、対向接触の把持イベント+3、近接上昇改善量×10、完了+20、失敗−2、時間/操作コストは維持。
過去のカリキュラム固定ソースと既存モデルは旧v4のまま保持する。新設定での学習は未開始。

### 2026-11-19以降の形状・学習の記録

- 2026-11-19：実機グリッパー写真を受け、先端への4突起は形状が異なると判明。
  爪の内側の縁を連続した鋸歯へ置換した別USD（`adeept_ada031_serrated_edge.usda`）を作成し、Web表示を確認。
  歯の寸法は仮置き。CADは未変更。旧モデル・学習結果を残し、まず本人が形状を確認してから把持検証へ進む。
- 同日訂正：ギザギザの場所は「内側の長い縁」ではなく「左右の爪が当たる先端部分」と本人が説明。
  長い縁を元へ戻し、先端接触部分のみを鋸歯にした `adeept_ada031_serrated_tip.usda` を作成。寸法は確認用の仮置き。
- 2026-11-19：閉鎖時の接触面の角度も合わせる必要があるため、`grip=24` 度の関節配置を基準に先端を再設計。
  共通の鋸歯境界から左右輪郭を作り、歯と谷を相補形状にした。現行確認用は `adeept_ada031_matched_tips.usda`。
  閉鎖輪郭・すきまを数値確認。寸法は未実測、把持性能は別途検証する。

- 2026-11-19：本人の希望でブロック初期位置を台座の前方延長の中心線上（0.24, 0.06, 0.013m）へ変更。旧学習結果とは位置条件が異なる。
- 2026-11-19：新しい噛み合う爪・正面配置で固定経路の把持持ち上げが成功（約45.4mm上昇）。
  PPOと同じ力・速度上限設定でも確認。閉鎖目標上限を24度とし、PPO100更新・128並列を新規開始、録画あり。
- 同試行完了：PPO100更新・約5分43秒。決定的方策の固定配置評価は0/128成功、最大上昇約0.147mm。
  固定経路では把持・持ち上げ可能だが、学習では未獲得。次は報酬・探索・学習量を切り分ける。
  成果物と録画を `isaac_sim/runs/isaaclab/ppo_20261119_007_matched_front/` に保存。追加学習は未開始。
- 2026-11-19：本人の「近づくだけでつかめない」という観察を受け、報酬をprogress_v2へ変更。
  滞在加点をやめ、接近・近接閉鎖・持ち上げの改善量を評価する。閉鎖は補助指標で把持判定ではない。
  成功終了報酬を時間刻みで弱めない。数値テスト済み。学習による改善は未確認。
- 2026-11-19：本人承認の報酬案 bilateral_grasp_v3 を実装。接近1・閉鎖補助0.5・左右接触3（1回のみ）・上昇10・完了20。
  ブロックを対象とする左右の接触センサーを追加。左右0.001N超が0.1秒続いた場合に把持イベントとする。
  完了には左右接触を保つ持ち上げも要求。固定経路で接触検出・持ち上げ成功、数値的に一度だけ加点することを確認。
- 同日：bilateral_grasp_v3 の100更新を完了（約5分24秒）。固定配置の評価で左右接触128/128、持ち上げ成功0/128、最大上昇約1.065mm。
  接触段階に到達したが持ち上げ未獲得。旧設定とは報酬・成功条件が違い、前回は接触件数も未計測。
  モデル・設定・録画・検証記録を `isaac_sim/runs/isaaclab/ppo_20261119_008_bilateral/` 等へ保存。
- 2026-11-19：本人の指摘で「両爪接触」と「挟む」を区別。中心が爪の間にある条件は採用せず、接触位置と対向する内向き法線力で判定する opposed_grasp_v4 を実装。
  上からの両爪押しは数値テストで除外し、端の把持は通過。固定経路で対向接触と持ち上げを確認。
  学習済み008の再評価を旧成果物とは別の `ppo_008_rescore_opposed_v4` で実行。追加学習ではない。
- 再評価完了：008の新基準では対向接触0/128・持ち上げ成功0/128。旧128/128は両爪接触であり把持成功ではなかった。
  固定経路の本当の把持は新基準でも成功。追加学習は未実施。
- 2026-11-19：009（対向接触基準）の比較学習中に、本人から「両爪先端の間にブロックがある」位置合わせ報酬の提案。
  次の比較候補とする。ブロック中心の包含を必須にせず、先端間の空間とブロックの重なりを評価し、対向接触の把持判定とは分ける。
  009の途中では報酬を変更しない。位置合わせ報酬はまだ実装していない。
- 2026-11-19：009（opposed_grasp_v4）の100更新が完了、約5分52秒。
  固定配置の決定的方策評価で対向接触128/128、持ち上げ・保持128/128、最大上昇58.75mm。
  同じ初期条件の評価であり、位置変更や実機への一般化は未確認。成果物は `isaac_sim/runs/isaaclab/ppo_20261119_009_opposed/` に保存。
  先端間の位置合わせ報酬は追加していない。まず成功設定を残し、追加比較は必要に応じて行う。
- 2026-11-19：009を再学習せず、基準と前後左右±1cm/±2cmの計9位置で評価、各8環境。
  基準8/8、X+1cm 0/8、X−1cm 7/8、Y+1cm 8/8、Y−1cm 2/8、X+2cm 8/8、X−2cm 2/8、Y+2cm 4/8、Y−2cm 0/8。
  同一位置内は固定状態の繰返し。位置への依存が大きく、成功範囲は単調でない。重みは評価前後でSHA-256一致。
  `isaac_sim/runs/isaaclab/positions_009_1cm_2cm/` に保存。次の改善候補は初期位置ランダム化の学習。追加学習は未開始。
- 2026-11-19：本人承認でブロックXYを基準位置から各軸±2cmの一様乱数に変更した追加学習010を開始。
  成功モデル009の100更新済みチェックポイントを別出力先で引き継ぎ、総200更新まで（追加100更新）。128並列・報酬・形状は維持、録画あり。
  毎resetの再抽選、範囲、Z固定、部分resetの独立性、inference_mode内外のresetを8環境で確認。
  終了後に同じ9位置テストで比較する。追加学習量も変わるので、ランダム化だけの効果とは断定しない。
- 同日010完了：追加100更新、約5分33秒。±2cmの新ランダム配置128エピソード評価で対向接触128/128、持ち上げ保持127/128（99.2%）。
  旧009の重みは変更せず保存。前回と同じ9位置の比較評価を続けて実行。
- 010の同9位置比較：全位置8/8、合計72/72成功（009は39/72）。基準位置の8/8も維持。
  9固定点の繰返しであり、全域の保証ではない。ランダム評価127/128には失敗1件が残る。
  009・010・位置別評価を別保存し、Web表示は010のランダム配置再生へ戻した。追加の学習は未開始。
- 2026-11-19：本人承認で、台座軸を中心とする前方全域へ配置範囲を拡張する作業を開始。
  USDの関節から把持・上方6cmの接近・上方7cmへの持ち上げをIK計算し、半径9.5〜25.5cm、初期正面±85度（170度）の候補を得た。
  台座との重なりを除いた5度×5mm格子の1,133候補を半径比例の重みで抽選する。これは面積分布の近似で、連続な全域・全点の物理把持を保証するものではない。
  代表9点（方向−100/−20/+60度、距離11.5/17.5/23.5cm）で固定経路による物理把持・保持成功を確認。
- 広範囲の学習前比較：010を22代表位置×4回で評価し16/88成功。
  前方候補サンプラーのリセット検証を16環境で確認後、011を010から追加100更新（総300更新）で開始。
  `--block-workspace` で1,133候補の全域を使用し、旧モデルは保存。終了後に同22位置で比較する。
- 011完了：追加100更新・約5分27秒。前方候補全域から抽選した128試行で25/128成功（19.5%）。
  配置の拡張は完了したが、全域で安定した把持は未達。旧±2cmの評価と分布が異なるため数字を直接比較しない。
  次の改善候補は角度・距離を段階的に拡大する学習。追加実行はまだ行っていない。
- 同22位置比較の結果：010は16/88、011は22/88。元位置は4/4→3/4で、広い範囲への改善と従来位置での悪化が混在。
  010・011を別保存。配置を前方170度全域へ拡張する機能と評価は完了、全域での安定把持は未達。
  次に行うなら段階的な角度・距離拡大。今回はそれ以上の追加学習は行わない。
- 2026-11-19：インスタンス再作成後の継続確認。L40S・Isaac Lab・モデル009/010/011・候補データは `/data` に保持されていた。
  公開IPは204.52.26.43に変更され、公式Web Viewerの接続先を更新した。
  カリキュラムは未開始だったため010から開始：左右30度/半径13.5〜21.5cm→左右60度/11.5〜23.5cm→左右85度/9.5〜25.5cm、各100更新。
  候補全域80%と旧±2cm領域20%の混合抽選（重複あり）にする。012/013/014を別保存し、各段階を同じ前方22位置×4回で比較する。
  実行状態は `/data/isaac-lab/curriculum_20261119/status.json`。各段階でモデル・評価・動画を保存し、実行エラー時は次段階へ進まない。
- カリキュラム第1段階012完了：左右30度（旧範囲20%混合）の評価119/128成功。前方22位置は30/88成功、元位置4/4。
  広範囲の比較は010の16/88、全域へ直接広げた011の22/88より改善。学習量や分布も異なるため単独の因果比較ではない。
  第2段階013（左右60度）へ進行。
- カリキュラム第2段階013完了：左右60度（旧範囲20%混合）の評価86/128成功。共通の前方22位置は28/88成功、元位置4/4。
  第1段階の30/88から単調には改善していない。第3段階014（前方170度）へ進行し、途中モデルも比較対象に残す。
- カリキュラム全3段階完了。012:119/128（領域混合）・共通30/88、013:86/128・28/88、014:62/128・29/88。元位置はいずれも4/4。
  010の16/88、011の22/88に対して改善は限定的で、全域で安定する目標は未達。
  300更新追加の全モデルと設定・録画・固定ソースを保存。最終014の純粋な全域分布でも別評価する。
- 再起動後の3段階・共通評価は約19分17秒で完了。最終014を旧範囲20%混合なしの全域で別評価し、51/128成功（39.8%）、対向把持56/128。
  011の全域25/128から改善はあるが、更新数・学習分布・評価サンプルも異なるため単独の因果比較ではない。
  元の成功位置は全段階4/4維持。全域安定は未達。012/013/014と旧モデルを保持し、全モデル・動画・設定・ソース・ログ・評価を手元へ保存。
  新URL http://204.52.26.43:8210/ で最終014の全域再生へ切り替え。今回の追加300更新は終了し、それ以上の学習は未開始。
- 2026-11-19：本人の指示で「近くで爪を閉じる」補助報酬を削除。新設定は opposed_grasp_v5_no_closure。
  接近1・対向接触の把持+3・近接上昇10・完了+20・失敗−2・時間/操作コストは維持。
  閉鎖角の報酬参照を削除し、状態が同じなら閉じるだけで加点されないこと、把持・上昇報酬は残ることを数値確認。
  過去のモデル・固定保存ソース・評価結果は変更しない。新設定での学習はまだ開始していない。

#### 2026-11-19：グリッパー基準点の変更

- 新規学習では、閉鎖24°の噛み合わせ領域（爪の長さ方向40〜48mm）の中央を基準点にする。Palmローカル座標は `(0.022, 0.005, 0.049)` m。Palmに固定し、開閉角で位置を変えない。
- `lift_env.py` の `grip_center()` を変更。ブロック中心との差を使う観測・接近報酬・上昇報酬・成功距離の判定に共通して反映。対向接触の把持判定は維持。設定名は `opposed_grasp_v6_closed_tip`。
- `check_grasp.py` と `inspect_workspace.py` のIK計算も同じ基準点へ変更。過去の到達候補JSONは旧基準点なので、新設定の学習前に別名で再生成する。GUI用の旧 `create_block.py` は従来の手動配置補助のまま。
- 学習済みモデルの再生・評価・再開では保存設定から基準点を復元する。項目のない旧モデルは旧定義（各爪の36mm地点の中間）を使う。過去モデル・固定ソース・評価結果は変更しない。新しい基準点で試すには新規学習が必要。
- USDの関節フレームと爪の輪郭から閉鎖時の領域中央を独立計算し、設定との誤差は約5.2×10⁻¹⁰m。Isaac Labの2環境で開閉姿勢への非依存、操作・reset・時間切れ・範囲外終了を確認。結果は `isaac_sim/runs/isaaclab/closed_tip_reference_check/`。
- この変更で学習は開始していない。把持成功率への効果は未検証。


#### 2026-11-19：爪先の間への進入を補助報酬に追加

- `opposed_grasp_v7_between_tips`：左右の噛み合わせ領域中央（爪ローカル座標から現在姿勢で変換）を結ぶ線分と、ブロック中心から半径7.5mmの球の重なりを使う。本人指定で初案12.5mmから縮小。立方体そのものの衝突判定ではない。
- 中心から線分への最短距離をdとして `clamp(1-d/0.0075, 0, 1)` を得点にする。線分上で1、7.5mm以上離れると0。端点の外側でも球と線分が重なる場合は得点になる。
- 得点の前ステップからの増分に重み2を掛けて報酬へ追加。待機による継続加点はなく、離れると減点。爪を閉じること自体への補助報酬は復活させない。
- 接近1、近接上昇10、対向接触の把持+3、完了+20、失敗−2、時間・操作コストは維持。この幾何条件だけで把持成功とは扱わない。
- 中心・半径内・半径外・端点外・線分長ゼロの数値検査を実施。新設定での学習は未開始。旧モデル・保存済みソース・結果は変更しない。
- Isaac Labの2環境でも有限の観測・報酬、操作、reset、終了処理の検査を通過。結果は `isaac_sim/runs/isaaclab/between_tips_check/check_result.json`。把持成功率への効果は未評価。


#### 2026-11-19：015・左右45度で新規学習

- 本人指定の初期正面±45度、台座回転中心から13.5〜21.5cm。新基準点でIKを再計算し323候補を使用。旧範囲混合なし、候補半径に比例した抽選。5度×5mmの離散格子で、衝突・全点の把持成功は未保証。
- 全域の新IK候補は半径10〜26.5cm（旧基準点では9.5〜25.5cm）。今回の範囲を最大到達距離まで広げない。
- `opposed_grasp_v7_between_tips`、爪先間の球半径7.5mm・重み2、Palm固定の閉鎖先端基準。128環境、100更新、409,600遷移、新規初期化。旧モデルからの再開なし。1試行15秒、20Hz、学習後に同じ分布の128試行を評価する。
- 実行先 `/data/isaac-lab/ppo_20261119_015_front45_tip_reward`、固定ソース・候補・ログは `/data/isaac-lab/ppo_plan_015/`。学習を起動しGPU稼働を確認。録画あり。過去のモデル・結果は保持。

- 015完了：100更新・409,600遷移、学習330.84秒（約5分31秒）。探索ノイズなし・同じ323候補分布の初回128試行で成功98/128（76.56%）、対向把持102/128。未見の連続位置や全域の成功率ではない。前回の±30度・継続学習とは範囲・初期化・観測・報酬が異なり直接の改善比較はできない。
- 結果は `isaac_sim/runs/isaaclab/ppo_20261119_015_front45_tip_reward/`、候補・固定ソース・起動記録は `isaac_sim/runs/isaaclab/ppo_plan_015/` に回収。学習録画は http://204.52.26.43:8210/recordings/front45_015_training.mp4 。追加学習と範囲拡大は未実施。

- 015の追加評価：前回と同じ前方22地点×4回で 32/88成功（36.36%）、基準位置1/4。追加学習なし・重みSHA不変。初期正面からの相対角−85/−55/−25/+5/+35/+65/+85度、各半径11.5/17.5/23.5cmの順に成功数は `0,0,0 / 0,4,0 / 4,4,4 / 4,4,4 / 0,1,2 / 0,0,0 / 0,0,0`（各4回）。学習範囲外の位置も含む。範囲内抽選98/128とは別評価。詳細 `isaac_sim/runs/isaaclab/workspace_eval_015/result.json`。


#### 2026-11-19：016・同設定で追加100更新

- 本人の指示で015の `final.pt` から最適化状態を含め再開し、総計200更新まで追加100更新する。範囲は初期正面±45度・13.5〜21.5cm、同じ323候補、128環境。追加409,600遷移。
- 015の固定ソースと候補JSONをそのまま使用。`opposed_grasp_v7_between_tips`、半径7.5mm・重み2、基準点・時間間隔・seedの一致を確認。報酬と範囲の変更なし。
- 出力 `/data/isaac-lab/ppo_20261119_016_front45_continue`、実行記録 `/data/isaac-lab/ppo_plan_016`。終了後に範囲内128試行と前回と同じ前方22地点×4回を評価する。015は保持。

- 016完了：総計200更新、追加409,600遷移、追加学習315.91秒（約5分16秒）。範囲内抽選128試行は120/128成功（93.75%）、対向把持122/128。015は98/128（76.56%）。同じ分布の評価であり、抽選位置の完全一致を保証した対比較ではない。
- 同じ前方22地点×4回は53/88成功（60.23%）、基準位置4/4。015は32/88（36.36%）、基準位置1/4。初期正面からの角度−85/−55/−25/+5/+35/+65/+85度、各半径11.5/17.5/23.5cmの順で `0,0,0 / 4,4,3 / 4,4,3 / 4,4,4 / 4,4,0 / 1,4,1 / 1,0,0`（各4回）。全域の安定成功は未達。重みを変えずに評価したことをSHAで確認。
- モデル・設定・録画は `isaac_sim/runs/isaaclab/ppo_20261119_016_front45_continue/`、実行記録は `isaac_sim/runs/isaaclab/ppo_plan_016/`、22地点評価は `isaac_sim/runs/isaaclab/workspace_eval_016/` に回収。前回の固定ソース `ppo_plan_015/source` と候補 `ppo_plan_015/workspace45.json` を再使用。
- 追加学習と評価は終了。範囲拡大や報酬変更は実施していない。録画：http://204.52.26.43:8210/recordings/front45_016_training.mp4


#### 2026-11-19：017・左右60度へ拡張

- 本人承認の初期正面±60度・距離11.5〜23.5cmに拡張。新基準点で計算済みの到達候補から625点を選択。半径比例抽選、旧範囲との混合なし。
- 016の200更新モデルから追加100更新して総計300更新。128環境・追加409,600遷移、報酬 `opposed_grasp_v7_between_tips` と半径7.5mm・重み2を維持。015の固定ソースを今回用にもコピー保存。
- 出力 `/data/isaac-lab/ppo_20261119_017_front60`、設定候補・実行記録 `/data/isaac-lab/ppo_plan_017/`。学習録画あり。終了後に拡張範囲128試行、同じ固定22地点×4回、旧±45度・13.5〜21.5cmの128試行を別々に評価する。旧モデルは保持。

- 017完了：総計300更新・追加409,600遷移、学習316.68秒（約5分17秒）。拡張±60度・11.5〜23.5cmの抽選128試行は115/128成功（89.84%）、対向把持116/128。
- 元の±45度・13.5〜21.5cmは別途学習なしで121/128成功（94.53%）。016の120/128（93.75%）とほぼ同水準。ただし同一位置ごとの対比較ではなく、同じ分布の抽選評価。
- 同じ固定22地点×4回は46/88成功（52.27%）で、016の53/88（60.23%）より低下。基準位置4/4は維持。相対角−85/−55/−25/+5/+35/+65/+85度、各半径11.5/17.5/23.5cmの順で `0,0,0 / 4,4,4 / 4,4,3 / 4,4,0 / 3,4,0 / 4,0,0 / 0,0,0`（各4回）。範囲全体が一様に改善したわけではない。
- 旧モデル016を保持。017のモデル・設定・録画を `isaac_sim/runs/isaaclab/ppo_20261119_017_front60/`、固定ソース・候補・実行記録を `isaac_sim/runs/isaaclab/ppo_plan_017/`、固定22地点を `isaac_sim/runs/isaaclab/workspace_eval_017/`、旧範囲を `isaac_sim/runs/isaaclab/previous_range_eval_017/` に回収。
- 学習と全評価は終了。さらなる範囲拡大・報酬変更は未実施。録画：http://204.52.26.43:8210/recordings/front60_017_training.mp4

## 2026-11-20

更新日：2026-11-20。現在は、自作アームをIsaac Simに取り込み、Isaac Labでの学習から実機検証まで進めることを目標にする。以前のACT実機実験の到達点・再開課題は後半に保持する。

#### 2026-11-20：018・左右75度へ拡張

- 本人承認の初期正面±75度（全150度）、距離11.5〜23.5cm。新基準点の到達候補から775点、半径比例抽選・旧範囲の特別混合なし。
- 017の300更新モデルから追加100更新、累計400更新。128環境・追加409,600遷移。報酬 `opposed_grasp_v7_between_tips`、半径7.5mm・重み2、モデル構造・時間設定を維持。
- 出力 `/data/isaac-lab/ppo_20261120_018_front75`、固定ソース・候補・実行記録 `/data/isaac-lab/ppo_plan_018/`。再生中017を停止して学習・録画を起動。
- 終了後は拡張範囲128試行、同じ固定22地点×4回、旧±60度・11.5〜23.5cmの128試行を評価する。017を保持。配信IPは204.52.28.164。

- 018完了：総計400更新、追加409,600遷移、学習302.81秒（約5分3秒）。拡張±75度・11.5〜23.5cmの抽選128試行で126/128成功（98.44%）、対向把持126/128。
- 旧±60度・11.5〜23.5cmも追加学習なしで123/128成功（96.09%）。017の同範囲115/128（89.84%）から改善。同じ分布の抽選評価であり、抽選位置が一致した対比較ではない。
- 同じ固定22地点×4回で76/88成功（86.36%）。017の46/88（52.27%）から改善。基準位置4/4。相対角−85/−55/−25/+5/+35/+65/+85度、各半径11.5/17.5/23.5cmの順で `4,4,0 / 4,4,4 / 4,4,4 / 4,4,4 / 4,4,4 / 4,4,0 / 4,4,0`（各4回）。失敗は−85/+65/+85度の23.5cmに集中、うち+65度は今回の学習範囲内。
- モデル・設定・録画は `isaac_sim/runs/isaaclab/ppo_20261120_018_front75/`、固定ソース・候補・実行記録は `isaac_sim/runs/isaaclab/ppo_plan_018/`、固定地点は `isaac_sim/runs/isaaclab/workspace_eval_018/`、旧範囲は `isaac_sim/runs/isaaclab/previous_range_eval_018/` に回収。学習・全評価は終了、さらに範囲を広げる処理は行っていない。
- 録画：http://204.52.28.164:8210/recordings/front75_018_training.mp4


#### 2026-11-20：019・左右85度へ拡張

- 本人指示で初期正面±85度（全170度）へ拡張。距離11.5〜23.5cmは維持、875候補を半径比例で抽選。距離方向の拡張は次の検討とし、今回は実施しない。
- 018の400更新モデルから追加100更新、累計500更新。128環境、追加409,600遷移。固定ソースと報酬 `opposed_grasp_v7_between_tips`、半径7.5mm・重み2を維持。
- 出力 `/data/isaac-lab/ppo_20261120_019_front85`、固定ソース・候補・実行記録 `/data/isaac-lab/ppo_plan_019/`。録画あり。終了後に拡張範囲128試行、同じ固定22地点×4回、旧±75度・同距離の128試行を評価する。018を保持。

- 019完了：累計500更新、追加409,600遷移、学習303.36秒（約5分3秒）。拡張±85度・11.5〜23.5cmの抽選128試行は124/128成功（96.88%）、対向把持125/128。
- 旧±75度・同距離の別評価は122/128成功（95.31%）。018の126/128（98.44%）から4回低下。抽選位置が一致した対比較ではなく、単一評価で劣化の原因・有意性までは断定しない。
- 同じ固定22地点×4回で78/88成功（88.64%）、018の76/88（86.36%）から2回増。基準位置4/4。相対角−85/−55/−25/+5/+35/+65/+85度、各半径11.5/17.5/23.5cmの順で `4,4,4 / 4,4,4 / 4,4,4 / 4,4,0 / 4,4,4 / 4,4,4 / 4,2,0`（各4回）。−85度の23.5cmは改善。一方+5度23.5cmは前回4/4から0/4、+85度17.5cmは4/4から2/4。全面的な改善ではない。
- モデル・設定・録画は `isaac_sim/runs/isaaclab/ppo_20261120_019_front85/`、固定ソース・候補・実行記録は `isaac_sim/runs/isaaclab/ppo_plan_019/`、固定地点は `isaac_sim/runs/isaaclab/workspace_eval_019/`、旧範囲は `isaac_sim/runs/isaaclab/previous_range_eval_019/` に回収。018を保持。
- 学習・評価は終了。距離の拡張は未実施。次は本人の希望に従って距離方向を検討する。録画：http://204.52.28.164:8210/recordings/front85_019_training.mp4

### 現在の次の目標：スポンジをcoinの上へ置き、実機へつなげる

2026-11-20、本人がタスク変更を指示。持ち上げ範囲をさらに広げる学習はいったん止め、以前ACTで行ったタスクをIsaac Sim／Isaac Labで再現する。最終目標は実機での実行。本人の補足：ACT実演と同じ細かい動作順序や退避は必須ではないが、押すだけでは不可。一度つかんで持ち上げ、coin上に置くことを達成目標とする。

#### 次回の学習計画：既存の把持能力を使う配置学習（2026-11-20）

この節を次回試行の基準とする。重み移行と初回100更新はplace004として完了し、実績は末尾に保持する。その学習中の本人指摘を反映した持上3・搬送1のv4は次回用で未学習。成功条件の環境検査は実施済み。

**目的**：対象物をつかんで持ち上げ、coin上に置く。ACT実演と同じ軌跡や関節の順序、置いた後の退避は要求しない。押して載せたものは成功に含めない。

##### 1. 環境と初期配置

- 対象物は一辺2.5cm・質量1gの剛体ブロックで仮置き。coin直径5cm（半径2.5cm）・厚さ1mm。本人の訂正を反映。実寸を測った後で更新する。変形する実スポンジの再現は後段。
- 最初は固定配置を維持する。対象物中心(0.24,0.06,0.013)m、coin中心(0.22,0.13,0.0005)m。水平距離約7.3cm。coinが大きくても対象物の初期底面と重ならない。
- 現行アーム形状・Drive・関節限界・20Hz制御は維持。1試行20秒。初回は双方の位置を同時にランダム化しない。

##### 2. 出発モデル

- 持ち上げ019の500更新モデルを使用する。±85度・距離11.5〜23.5cmの評価で124/128成功。失敗した新規初期化place001を出発点にしない。
- 入力を28→31次元に拡張する。従来28次元に対応するactor/criticの重みと正規化統計を引き継ぎ、coin位置差3次元に対応する最初の層の追加列を0で初期化する。新しい観測の正規化方法を明示する。
- 移行直後は追加3次元の値を変えても、同じ従来28次元の観測に対して旧モデルと同じ行動が出ることを数値検査する。これは重み移行の検査であり、新環境での成功保証ではない。
- 新報酬・追加入力に合わせoptimizerは新規開始。旧学習の単純なresumeと区別し、親モデルのパス/SHA・累積500更新と今回追加分を記録する。旧モデルは上書きしない。

##### 3. 現在採用する4項目の報酬（2026-11-20本人確定）

| 内容 | 条件 | 点数 |
|---|---|---:|
| 接近 | グリッパーが対象物へ近づいた進展分。離れれば相殺 | 最大1 |
| 持ち上げ | 把持状態で3cm以上持ち上げた履歴が初めて成立したときのみ | +1 |
| 搬送 | 前後の制御ステップで把持し、coinへ近づいた進展分。初期距離で正規化、試行内加点残高0〜1 | 合計最大1 |
| 配置成功 | 把持・持上履歴があり、全底面がcoin内、支持なしで0.5秒安定 | +10、成功終了 |

爪先間・把持単独・着地・解放単独の加点は使用しない。時間・操作量・落下/範囲外の減点も使用しない。落下・範囲外・20秒経過は終了条件だけにする。旧報酬は各固定ソースと過去記録に保存し、現在の設定と区別する。

##### 4. 成功条件

1. 左右の対向接触による把持が0.1秒成立。
2. 把持状態で初期床上位置から3cm以上持ち上げ、0.1秒維持した履歴がある。
3. 対象物の底面四隅がcoin外周から2mm内側にすべて収まる。
4. coin上の支持高さ±2mm、傾き10度未満、並進速度2cm/s未満・角速度0.2rad/s未満、爪への接触力各1mN未満が0.5秒続く。

退避は不要。coin上に触れただけ・把持したまま・押して載せただけは不合格。place001の旧1件は本人の映像確認に基づき有効成功0/128として保持する。

##### 5. 学習・評価と次へ進む判断

- 初回は固定配置128環境・PPO追加100更新（409,600遷移）。ネットワーク[128,128]、既存PPO設定を維持。固定ソース・設定・親モデル・環境のSHAと録画を保存。
- 前後で探索ノイズなし128試行を評価する。成功数だけでなく、把持・3cm持ち上げ・coin内への到達・非接触解放・安定配置の各到達数、所要時間、失敗段階を集計する。押すだけの例は別枠にする。
- 学習中録画と評価時の短い録画を分ける。代表的な成功・失敗について対象物/coin位置、関節角、接触力、履歴フラグを保存し、映像と照合する。
- 100更新後に結果を確認する。改善途中なら同設定でさらに100更新する案、把持を失っているなら移行/報酬、搬送や解放で止まるなら該当段階を調べる案を比較する。報酬と配置範囲を同時に変えない。追加分の自動実行はこの計画には含めない。
- 固定配置で90%以上を目安に安定し、映像でも正しい達成と確認できてから、まずcoin位置の小さい変化、次に対象物位置の変化、最後に両方の変化へ進む。固定配置の高成功率を位置一般化の証拠にはしない。
- 100更新は過去実測から学習約5〜6分、起動・評価・記録を含め約7〜10分が目安。重み移行実装と検査の作業時間は別。実行速度により変わる。

##### 6. 実機へ向けた次段階

まず配置タスクを成立させ、その後に実測した対象物・coin・アーム寸法、質量・摩擦・関節追従へ合わせる。方策入力に使っているシミュレータの真の物体座標・姿勢・速度・関節実速度を実機でどう得るかを決め、カメラ推定や取得できる指令値との対応を整える。報酬に使う接触真値は実機方策の必須入力とはしない。サーボ角の零点・符号・範囲も校正してから実機検証へ進む。

#### 確認した以前のタスク

- Adeept ADA031 V4.0、固定Webカメラ1台。スポンジをつかむ→coin上へ搬送→解放→アームを上へ退避。
- 初期サーボ指令角度は台座・肩・肘・手首回転・開閉の順に70/113/43/80/90度。初期姿勢を固定し、スポンジとcoinの位置を変えて成功実演50回を収集。20Hz、画像と5関節の指令角度を使用。
- 関節角は実測ではなく指令値。以前の配置依存・把持失敗・解放前ループは比較用に残す。出典 `configs/demonstration.json`、`docs/act_results_2026-11-07_ja.md`、`docs/act_loop_verification_2026-11-09_ja.md`。

#### 次の実装方針（未実装・未学習）

1. 床・対象物・coinの目標位置を用意する。まずは現行の剛体対象物で配置タスクを成立させ、その後、実際のスポンジの寸法・質量・摩擦との差を合わせる。剛体の成功を変形スポンジの再現成功とは呼ばない。スポンジとcoinの実寸は未確認。
2. 最初は固定した2位置で、対象物をcoin上に置くことを確認。把持・搬送・解放は想定する手段であり、動作順序を固定した成功条件にはしない。その後、双方の位置を作業範囲内で変える。対象物同士の初期重なり・台座との干渉を避ける。現在の±85度・11.5〜23.5cmは候補範囲として保持し、初回から全域の2物体組合せは使わない。
3. 完了は「一度つかんで持ち上げた履歴があり、対象物全体がcoinの範囲内に置かれ、グリッパーの支えなしで安定していること」で判定する。アームの退避は必須にしない。覆う範囲の許容差・安定時間・制限時間は実装前に定める。目標付近へ運ぶだけ・把持したまま・目標上を通過しただけでは成功にしない。
4. 報酬はcoin上への配置を最終目標とし、接近・挟み込み・持ち上げ・搬送などの補助報酬は必要に応じて使う。実演の動作順序や退避を必須条件にしない。持ち上げタスクの学習済みモデル019は保持。coin位置など観測次元を追加するため、そのまま継続ロードできるとは扱わず、モデル移行か新規学習かを決める。
5. 実機への移行ではサーボ角の零点・符号・範囲、初期姿勢、関節追従、物体座標とカメラ座標を校正する。シミュレータの相対角0度を実機サーボ0度へ直接送らない。
6. 現方策は正確な物体位置・速度、関節実速度を観測し、報酬・終了判定には接触センサーも使用。実機では同じ観測を直接得られないので、カメラからの位置推定・速度推定か、実機で取得可能な観測への変更を検討する。訓練時だけ使う成功判定の真値と、実機の方策入力を分ける。
7. シミュレーション評価→実機との差の校正→必要ならランダム化や実機データでの追加学習。現状は寸法が仮値、アーム重力無効、対象物は1g・25mm立方体なので、そのまま実機へ適用できたとは扱わない。

当初の計画記録。以降の初回実装・学習結果は末尾の「配置タスクplace001」に記録する。

#### 2026-11-20：配置タスクplace001の初回実装

- 本人承認で `place_env.py` に配置環境を追加。持ち上げ環境と過去の固定ソース・モデルは保持。`train_ppo.py --task place` で選択（既定は従来のlift）。
- 仮の対象物は従来の25mm・1g剛体立方体。coinは直径20mm・厚さ1mmの固定円柱、実測寸法ではない。対象物は(0.24,0.06,0.013)m、coinは(0.22,0.13,0.0005)m。固定配置から開始し、実物スポンジの変形・質量・摩擦との一致は未検証。
- 観測は従来28次元にcoin−対象物の位置差3次元を加えた31次元。正確なシミュレータ状態を使用するので、実機用の観測・座標校正は別途必要。旧28次元モデルから継続せず新規学習。
- 成功はcoin中心が対象物の底面内（縁から2mm余白）、傾き10度未満、coin上の支持高さ±2mm、並進速度2cm/s未満・角速度0.2rad/s未満、左右爪への接触力各1mN未満が0.5秒継続。coin全体を覆う条件ではなく中心が覆われる条件。退避や把持履歴を必須にしない。
- 報酬は進展差分。接近1・爪先間2・目標付近で減衰する持ち上げ3・目標への接近10・目標付近での着地8と非接触解放3。対向把持の初回+3、配置成功+20、範囲外/落下−2、時間/操作コスト。未実測の仮設定、性能を確認して調整する。接近・解放得点は成功そのものとは別。
- `check_place_env.py` の2環境検査に合格。目標外・爪支持・空中・移動中・大きい傾きを拒否。対象物を検査用にcoin上へ移して、実際の物理計算でも成功と自動resetを確認（方策の成功ではない）。
- 固定配置128環境・100更新・409,600遷移の新規学習を起動、1試行20秒・20Hz。記録 `/data/isaac-lab/place_plan_001/`、モデル `/data/isaac-lab/ppo_20261120_place001_fixed/`。録画し学習後に探索なし128試行を評価する。

- place001の100更新完了：409,600遷移、学習340.79秒（約5分41秒）。探索なし・同じ固定配置128試行で成功1/128（0.78%）、対向把持0/128、最大持ち上がり9.85mm。固定配置の反復であり位置一般化の評価ではない。成功1回の動作方式は未特定。安定配置・実スポンジ・実機での達成は未実現。
- 持ち上げ019からの重み移行は行っていない。新規初期化・短い100更新・新報酬が同時に異なるため、失敗原因を報酬だけに断定しない。次の候補は把持モデルの観測拡張を伴う重み移行、または段階的な学習など。今回さらに自動で学習を増やす処理は行わない。
- モデル・結果・設定・学習録画は `isaac_sim/runs/isaaclab/ppo_20261120_place001_fixed/`、固定ソース・ログは `isaac_sim/runs/isaaclab/place_plan_001/`、環境検査は `isaac_sim/runs/isaaclab/place_check_20261120_001/` に保存。`view_lift_env.py --task place` で新モデルの再生に対応（既定のlift表示は維持）。
- ブラウザ http://204.52.28.164:8210/ で配置モデルを30分再生、追加学習なし。録画 http://204.52.28.164:8210/recordings/place001_training.mp4 。


#### 2026-11-20：coin寸法・押して置く成功判定の訂正

- 本人指定でcoin半径を対象物の一辺25mmの2倍＝50mm（直径100mm）へ変更。厚さ1mm・対象物25mmは維持、全て実測までの仮値。中心位置は維持し、初期対象物とcoinの輪郭が重ならない配置。
- 配置条件を「対象物底面の四隅の水平投影が、coin外周から2mm内側にすべて入る」に変更。従来はcoin中心が対象物底面内という大小関係が逆の条件だった。支持高さ・傾き・静止・非接触・0.5秒継続は維持。
- `place_v2_large_coin_pick_required`：対向接触の把持が0.1秒成立し、把持しながら初期床上位置から3cm以上の持ち上げが0.1秒続いた履歴を必須とする。履歴は各試行resetで消去。退避は不要。押して載せただけでは成功にしない。
- 本人の映像観察ではplace001の旧成功1件は押してcoin上へ置いた例。旧生のresult.jsonは監査用に維持し、有効成功数を0/128へ訂正する。対向把持0回・最大上昇9.85mmで新条件も満たさない。記録 `isaac_sim/runs/isaaclab/ppo_20261120_place001_fixed/result_review.json`。
- 過去モデル・固定ソース・旧評価結果は上書きしない。今回の変更で追加学習は行わない。旧モデルの表示は旧固定ソースによる再生であり、この新設定を学習済みではない。

- 2026-11-20 本人の寸法訂正：現在のcoinは**直径5cm・半径2.5cm**。先の半径5cm・直径10cmを訂正し、設定と次回計画を更新。過去の検査・固定ソースは旧寸法の履歴として保持。追加学習なし。


#### 2026-11-20：place002・把持モデルから配置タスクへ移行

- 本人承認の次回計画を実装。coinは訂正済みの直径5cm・半径2.5cm。25mm・1gの剛体対象物、固定位置、20Hz・1試行20秒を維持。`place_v3_transfer_held_transport`。
- 持ち上げ019（500更新）のactor/criticを28→31入力へ拡張。追加3列は0、旧28入力の正規化・行動分散は継承、新3入力は平均0・std0.1m（var0.01）。optimizerと配置タスクの更新数は新規。移行直後の重みをinitial.ptへ保存。
- `transfer_lift.py` は256観測×3種類の追加入力で旧ネットワークとの出力一致（許容誤差5e-5）を検査し、通過時だけ学習へ進む。親SHA・更新数・最大誤差をmigration.jsonへ記録する。
- 接近1・爪先間2、対向把持成立の初回+3。前後両方で把持を維持したステップだけ、3cmまでの高さ増分×10とcoinへの水平距離減少/.25m×10を加点。離れれば搬送は減点、待機は0。把持ON/OFFだけ・押して動かすだけは搬送加点なし。coin中心から2.5cm以内の下降は持ち上げ分の減点を抑えて着地を許す。
- 持ち上げ履歴後だけ目標付近の着地8・非接触解放3の進展を評価。成功+20、落下/範囲外−2、時間・操作コストを維持。最終成功は従来v2の把持/持上履歴と全底面の配置・非接触静止0.5秒。
- `place_check_20261120_003`：把持前/後の切替・押す・待機・目標上の下降では持上/搬送加点0、把持したままの持上/搬送では正の加点を数値検査。直径5cmで物理・成功・履歴resetの検査も通過。
- 128環境・100更新・409,600遷移、学習と評価を別録画。移行直後initial.ptも同環境128試行で別途評価。段階別の把持/3cm持上/coinから2cm以内/安定解放到達数と、先頭8環境の評価中位置・関節・接触力・持上履歴を保存する。
- 実行記録 `/data/isaac-lab/place_plan_002`、モデル `/data/isaac-lab/ppo_20261120_place002_transfer`、移行直後評価 `place002_initial_eval`、評価録画 `place002_recorded_eval`。旧モデル・旧結果は保持。今回の100更新以上を自動追加する処理はない。

- place002はMLPのスライスAPI、place003は比較用ネットワークで共有活性化層を一つ省略した検査実装の問題で、どちらも移行検査中・学習更新0回で停止。ログと出力を保持。検査を独立したELU/線形計算へ修正し、シミュレータ外のGPU検査でactor/criticとも誤差0を確認。
- 同じ学習条件を `place_plan_004` / `ppo_20261120_place004_transfer` で再実行。学習前重みの評価は `place004_initial_eval`、学習後の評価録画は `place004_recorded_eval`。番号002/003は学習済みモデルとして数えない。

- 2026-11-20 本人指定：次回の見た目はアーム黒・スポンジ白・coin黒に合わせる。床の色は指定されていないので解釈で変更しない。現在のplace004は固定保存済みの外観で継続。現方策は画像を入力しないため色変更自体は今回の状態入力PPOの観測を変えないが、実機画像を使う段階には必要。色の反映は未実施。

- 2026-11-20 本人観察：place004は持ち上げ後に停止している。搬送の「1点」は、毎ステップ+1ではなく、到達まで合計最大1点という本人回答で確定。次回用 `place_v4_transport_one_point` は初期対象物〜coinの水平距離（現配置約7.3cm）で正規化して、把持維持中の距離減少分×1を加点。25cm換算を廃止。停止0・後退は減点。持上は3cmまでで最大3点へ縮小。今回実行中のplace004固定ソースv3は変更せず、v4での追加学習はまだ開始しない。

- place004完了：親019の500更新重みを移行して配置100更新（409,600遷移）。学習310.33秒（約5分10秒）。移行検査はactor/criticとも誤差0、optimizer新規。学習前の固定配置128試行は把持127・3cm持上127・coin中心2cm以内0・安定解放0・成功0。学習後は把持128・3cm持上120・2cm以内1・安定解放0・成功0。
- 別の評価録画も成功0/128、把持128・3cm持上120・2cm以内3・安定解放0。同じ固定配置でも物理挙動の差があり、学習後の主評価1件と録画評価3件を混同しない。本人観察の「持ち上げた状態で止まる」と整合し、搬送・解放が未習得。実機では未評価。
- モデル・移行記録・トレースは `isaac_sim/runs/isaaclab/ppo_20261120_place004_transfer/`、固定ソース・ログは `isaac_sim/runs/isaaclab/place_plan_004/`、学習前評価は `isaac_sim/runs/isaaclab/place004_initial_eval/`、学習後の別録画評価は `isaac_sim/runs/isaaclab/place004_recorded_eval/`。主評価と別録画は同じ学習後重みを使用し、追加学習なし。
- 次回用v4は持上最大3点、搬送は固定初期距離約7.3cmを基準とした合計最大1点。100等分して進む数値検査で合計0.99999994、把持なし0、同じ距離の後退で相殺することを確認。v4の学習はまだ開始しない。次回外観はアーム黒・対象物白・coin黒（未反映）。
- 学習動画 http://204.52.28.164:8210/recordings/place004_training.mp4 、評価動画 http://204.52.28.164:8210/recordings/place004_evaluation.mp4 。

- 次回用v4の搬送点は試行内の純加点残高も0〜1点に制限し、再把持や押し戻しを挟む反復で1点を超えないよう実装。連続接近の合計1点、把持なし0、反復接近でも上限1点の数値検査を通過。v4は未学習。


#### 2026-11-20：place005・4項目報酬で追加100更新

- 本人確定の4項目のみ：接近進展最大1、把持状態で3cm持上が初成立したとき+1、把持維持でcoin接近の進展合計最大1、正しい配置が支持なし0.5秒で+10・成功終了。`place_v5_four_rewards`。
- 爪先間・把持単独・着地・解放単独の加点、落下/範囲外−2、時間/操作コストを全削除。落下・範囲外・時間切れは終了条件のみ。持上の繰り返しでは再加点しない。搬送点は把持切替を挟む反復でも上限1。
- 色を本人指定に合わせてアーム黒・対象物白・coin黒へ変更。旧USDは書き換えずspawn設定でマテリアル指定。方策は状態入力なので外観変更は入力には影響しない。
- coin直径5cm、対象物一辺2.5cm・1g、固定位置と成功条件は維持。place004の配置100更新モデルからoptimizerを含めresumeし、追加100更新で配置累計200更新。元の持上事前学習500更新とは区別する。
- 配置タスクの31入力resumeを有効化し、入力数を検査。`place_check_20261120_004`は色指定の構成クラス参照で学習前停止、修正版`place_check_20261120_005`は環境・成功・履歴reset・搬送上限・把持なし加点0の検査を通過。静止中に報酬がほぼ0となることも確認。
- 出力 `/data/isaac-lab/ppo_20261120_place005_four_rewards`、固定ソース・記録 `/data/isaac-lab/place_plan_005/`。学習100更新と128試行評価、旧place004を同じ新環境で再評価、学習後方策を別録画する。旧モデルと結果は保持。

- place005完了：place004の配置100更新から追加100更新し配置累計200更新。追加409,600遷移、学習326.79秒（約5分27秒）。主評価128試行は把持128・3cm持上117・持上履歴後のcoin中心水平2cm以内23・安定解放0・配置成功0。
- 同じ新環境・新報酬で旧place004を再評価すると把持128・3cm持上120・2cm以内3・安定解放0・成功0。到達は増えたが配置タスクは未達。同一固定配置の反復であり位置一般化の評価ではない。
- 新モデルの別録画評価は把持128・3cm持上118・2cm以内24・安定解放0・成功0。主評価の23回と別録画の24回を混同しない。対象物がcoinから水平2cm以内でも、全底面の配置・高さ・解放・静止を満たしたという意味ではない。
- 確定成功条件は対向把持0.1秒と把持したまま3cm以上持上0.1秒の履歴、底面四隅がcoin半径25mmから2mm内側、支持高さ±2mm・傾き10度未満・並進2cm/s未満・角速度0.2rad/s未満・爪接触各1mN未満を0.5秒。退避は不要。条件を変更せず主評価と比較・録画を実施。
- モデル・設定・トレースを `isaac_sim/runs/isaaclab/ppo_20261120_place005_four_rewards/`、固定ソース・実行ログを `isaac_sim/runs/isaaclab/place_plan_005/`、旧モデル比較を `isaac_sim/runs/isaaclab/place005_previous_model_eval/`、別録画を `isaac_sim/runs/isaaclab/place005_recorded_eval/`、環境検査を `isaac_sim/runs/isaaclab/place_check_20261120_005/` に保存。旧モデルは保持。学習・評価は終了し、自動追加学習は行っていない。
- 評価動画 http://204.52.28.164:8210/recordings/place005_evaluation.mp4 、学習動画 http://204.52.28.164:8210/recordings/place005_training.mp4 。外観は黒アーム・白対象物・黒coinを画像で確認済み。

#### 2026-11-20：place005の追加分析（学習せず128試行を再評価）

- 次の学習前に、全128環境の物理更新後・自動reset前の状態を記録。位置、姿勢、速度、爪接触、把持/持上履歴、終了条件を保存。`isaac_sim/adeept_ada031/analyze_place.py` を使用し、place005の固定ソース・重みを読み込んだ。学習遷移0、重みSHA-256は前後一致。実際の成功・終了条件は変更していない。
- 位置条件だけを「ブロック中心がcoin半径の75%以内（18.75mm）」へ置き換えた場合を同じ軌跡で受動判定。把持履歴128 → 3cm持上履歴118 → 持上後に75%範囲へ到達19 → その範囲で配置高さ±2mmにも到達6 → 同時に爪から解放4 → 同時に傾き10度未満1 → 静止も満たす1 → 全条件0.5秒維持1。各段は前段条件を同じフレームで満たした試行数。把持・持上は過去の履歴であり、範囲到達時も把持中だったことは意味しない。
- 持上118試行のうち99試行は75%範囲に入らない。到達19試行のうち13試行は範囲内で配置高さにならず、6試行のうち2試行はその高さで解放されない。解放4試行のうち3試行はその条件下で姿勢を満たさない。条件を一度通ったことと、狙って安定配置を学習したことは区別する。
- 元の全底面内包条件では成功0/128。75%中心条件なら成功相当1/128（約0.8%）、中心がcoin半径100%以内でも1/128。したがって位置条件の緩和だけでは大部分の失敗は解消しない。主に搬送・配置高さへの下降・解放までの一連の動作が未習得。報酬が原因であると断定はしない。
- この再評価は主評価（持上117、水平2cm到達23）とは別実行。閾値も異なり物理再評価のばらつきがあるため混同しない。固定された一配置の反復128件であり、未知位置での成功率ではない。緩和判定は同じ軌跡での比較であり、その条件で再学習した結果ではない。
- 記録：`isaac_sim/runs/isaaclab/place005_analysis_001/` の `result.json`、`trajectories.npz`、`breakdown.json`、`analysis.png`。元の厳格条件で終了した場合の軌跡を使うため、緩和成功によるreset・後続行動の変化はシミュレートしていない。今回の実際の厳格成功は0なので、その終了による打ち切りの影響はない。
- 次の判断：成功位置条件の75%化と、搬送後に下降・解放する学習上の誘導は別問題として検討する。現時点で追加学習や成功条件の変更は行わない。

#### 2026-11-20：place006・搬送報酬を最大3点へ

- 本人承認により搬送の重みのみ1→3へ変更（`place_v6_transport_three`）。把持維持中の水平距離の減少÷初期水平距離×3。停止0、後退は減点、累計0〜3点。接近最大1・持上初回1・安定配置10は維持。成功位置条件も元の全底面内包を維持。
- place005の累計200更新モデルとoptimizerを引き継ぎ、累計300まで追加100更新。固定ソースと起動設定は `isaac_sim/runs/isaaclab/place_plan_006/`、出力は `/data/isaac-lab/ppo_20261120_place006_transport_three/`。主評価128試行と旧モデルの同環境再評価、別録画評価を実行する。追加更新を自動継続しない。

#### 2026-11-20：成功位置条件の訂正・place007

- 本人の意図は、底面四隅条件を廃止し「ブロック中心の水平距離がcoin半径75%以内」へ変更することだった。分析のみとして扱ったのはエージェントの誤り。coin半径25mmなので閾値18.75mm。把持/持上履歴、高さ、姿勢、速度、解放、0.5秒安定は維持。
- 誤って四隅条件で開始したplace006は途中停止。ログ・重みは保全するが、その途中重みからは再開しない。place005の確定モデル・optimizerから追加100更新をplace007としてやり直す。搬送最大3点、`place_v7_transport_three_center75`。出力 `ppo_20261120_place007_center75`、固定ソース `place_plan_007/source`。位置境界18.74mmを受理、18.76mmを拒否する検査を通過。

#### 2026-11-20：本人指定による成功条件の簡略化・place008

- 独立した把持履歴の条件は不要（把持したまま持ち上げた履歴に含まれる）。実装も成功ゲートはever_liftedのみ。把持履歴の統計記録と持上判定用の接触確認は維持。
- 配置高さ±2mm・傾き10度未満を成功判定から削除。残す条件は、把持したまま3cm以上持上を0.1秒維持した履歴、中心水平距離18.75mm以内、両爪接触力各0.001N未満、並進速度2cm/s未満・角速度0.2rad/s未満を0.5秒維持。成立時10点・成功終了。高さや地面接触の直接判定はしない。
- place007は途中停止して保全。place005の確定重み・optimizerから改めて追加100更新（累計300）をplace008として開始。搬送最大3点は維持。`place_v8_center75_release_still`、出力 `ppo_20261120_place008_release_still`、固定ソース `place_plan_008/source`。
- 数値検査：75%境界、爪接触中の拒否、運動中の拒否、高さ・姿勢を判定しないことを確認。既存環境検査の高さ・傾きの期待値も新仕様へ更新。

- place008完了：place005から追加100更新（409,600遷移、学習約5分41秒）。主評価は成功21/128、把持128、持上122、持上後coin中心水平2cm以内116。前place005を同じ新成功条件で再評価すると成功2/128、持上118、2cm以内23。別録画評価は成功22/128。固定初期配置のシミュレーションであり、実機や未知位置での成功率ではない。
- 成功条件は高さやcoinとの接触を直接確認しないため、判定成功だけでは実際にcoin上に載ったと断定できない。映像で確認が必要。改善には搬送報酬と成功条件の両変更が含まれるため、搬送報酬だけの効果とは言えない。
- 動画 http://204.52.28.164:8210/recordings/place008_evaluation.mp4 。モデルSHA-256 `b9a410a465c1baaa7059063b3052f028338a258dced97c71a1091ed2a986a992`。

#### 2026-11-20：place009・同条件で追加100更新

- 本人希望によりplace008のモデルとoptimizerを引き継ぎ、報酬・成功条件・固定配置は変更せず累計300→400更新。固定ソース `place_plan_009/source`、出力 `ppo_20261120_place009_release_still`。学習後に固定配置128試行、place008の同条件再評価、録画評価を行う。
- place009完了：place008から同設定・optimizerを引き継ぎ追加100更新（409,600遷移、約5分29秒）。主評価は成功72/128（56.3%）、把持128、持上123、持上後2cm以内119。同条件での前モデル再評価は成功22/128（17.2%）。別の録画評価は成功63/128（49.2%）。評価はいずれも固定配置のシミュレーションで、対象物の高さやコインとの接触は成功条件に含まれないため、映像で実際の配置を確認する必要がある。
- 録画 http://204.52.28.164:8210/recordings/place009_evaluation.mp4 、モデルSHA-256 `62c9289336126545106366615ad4a618a49efbcadb4b55993dbaf1d696ce999d`。追加学習は自動継続しない。

#### 2026-11-20：place010・同条件でさらに100更新

- 本人希望によりplace009のモデルとoptimizerを引き継ぎ、報酬・成功条件・固定配置は変更せず配置学習累計400→500更新。固定ソース `place_plan_010/source`、出力 `ppo_20261120_place010_release_still`。終了後に固定配置128試行、place009の同条件再評価、録画評価を行い、伸びを比較する。
- place010完了：place009から同設定・optimizerを引き継ぎ追加100更新（409,600遷移、約5分29秒）。主評価122/128（95.3%）、把持128・持上128・持上後2cm以内128。同条件で前モデルを再評価した結果は63/128（49.2%）。別録画評価も122/128。固定初期配置のシミュレーションであり、未見の配置への一般化や実機での成功率を示さない。成功条件に高さ・coinへの接触は含まれず、映像確認が必要。学習回数の天井は一度の追加評価だけでは断定できない。
- 動画 http://204.52.28.164:8210/recordings/place010_evaluation.mp4 、モデルSHA-256 `93441845ec1f3adad1341bd7cfe6303e2d2d2c5e5c51e08075cc450dc11923aa`。追加学習を自動継続しない。

#### 2026-11-20：place011・低い位置での解放

- 本人観察：place010の成功判定の多くは高所から落とす動作。低い位置での解放を学習するためplace010を引き継いで追加100更新。
- 従来4項目に、把持・持上後、中心がcoin半径75%内にある状態で底面を下げた進展に最大1点（3cmの下降を1点換算、後退分減点）、その範囲で表面から−3〜10mmの高さで爪の接触が全てなくなった瞬間に初回1点を追加。
- 成功は低い位置での解放履歴と、中心75%内・底面最低点がcoin表面から±3mm・爪非接触・静止が0.5秒。再接触したら解放履歴を取り消す。物理的なコインとの接触自体は直接検知していない。立方体の最低点は姿勢を考慮して求める。
- 物理環境で空中、接触中、移動中、目標外は配置判定にならず、履歴を与えた配置で成功・resetすることを検査（place_check_011b）。固定ソース `place_plan_011/source`、出力 `ppo_20261120_place011_low_release`。
- place011完了：追加100更新、409,600遷移、約5分24秒。新条件で主評価101/128（78.9%）、前place010モデルの同条件再評価116/128（90.6%）。別録画評価101/128。固定配置での比較で、成功数は前モデルを下回った。新条件でも前モデルが多数成功しており、1cm条件や接触力による解放判定が本人のいう「落とす」を十分区別しているとは限らない。動画と実際の解放時の高さ・接触状態の分析が必要。
- 動画 http://204.52.28.164:8210/recordings/place011_evaluation.mp4 、モデルSHA-256 `e837a1f95fb284615600e4b4c79f482c10be3a46b44517a796e41c05cbde4633`。

#### 2026-11-20：place012・低い位置での解放直後に成功

- 本人確定の5報酬：接近最大約1、把持3cm持上初回1、把持搬送最大3、把持下降最大1、低位置解放の成功10。旧解放単独1点を削除。
- 成功は持上履歴あり、中心がcoin半径75%以内、底面最低点がcoin表面から−3〜+10mm、直前に片方以上接触し現在両爪とも0.001N未満となった瞬間。静止・0.5秒保持・最終接地条件は要求しない。接触喪失は滑り落ちも含む。成功後直ちに終了するので実際に着地したかは評価しない。
- 条件関数の閾値内外、未把持履歴、接触継続、接触なし継続を数値検査。place011のモデルとoptimizerから100更新（600→700）。固定ソース `place_plan_012/source`、出力 `ppo_20261120_place012_release_immediate`。
- place012完了：place011から追加100更新、409,600遷移、約5分36秒。新条件で主評価101/128（78.9%）、把持128、3cm持上107。学習前place011を同条件で再評価107/128（83.6%）、持上121。別録画評価101/128。固定配置であり実機での成功率ではない。成功直後にresetするため、その後コイン上に着地したかはこの評価では観察できない。
- 評価動画 http://204.52.28.164:8210/recordings/place012_evaluation.mp4 、モデルSHA-256 `b1b011988f30c74d283bed7796c91878b86bfe57a29766f3b5f389c278f4db59`。自動追加学習なし。

#### 2026-11-20：place013・解放高さ上限5mm

- 本人希望により、成功する解放時の底面高さの上限をcoin表面+10mmから+5mmに変更。下限−3mm・中心半径75%・把持持上履歴・接触消失時に終了、5項目の報酬はそのまま。5mm内外と下限の境界を検査。
- place012のモデルとoptimizerから追加100更新（累計700→800）。固定ソース `place_plan_013/source`、出力 `ppo_20261120_place013_release_5mm`。完了後に128試行と前モデルの同条件評価、録画評価を実施。
- place013完了：place012から追加100更新、409,600遷移、約5分31秒。5mm条件の主評価128/128、前モデルの同条件再評価99/128。録画評価128/128。固定配置であり、解放直後に終了するため着地後や実機の成功率ではない。動画 http://204.52.28.164:8210/recordings/place013_evaluation.mp4 、モデルSHA-256 `4b76259a56d086b2e59bf92e7df35f141436d29f0857d551b48e8fa3a7375b82`。

- 本人が設定変更・追加学習できるよう、Brev上に編集用 `/data/isaac-lab/manual_place/` をplace013の固定ソースから作成（既存ファイルは上書きしない）。手順は `isaac_sim/adeept_ada031/isaac_lab_training_guide_ja.md`。place013のfinal.ptとsettings.jsonを手元へ取得し、モデルSHA-256照合済み。追加学習は実行していない。

#### 2026-11-20：place014・解放高さ上限3mm

- 本人希望により、成功する解放時の底面高さをcoin表面−3〜+5mmから−3〜+3mmに変更。その他の条件と5項目の報酬を維持。±3mmの境界を数値検査。
- place013のモデルとoptimizerから追加100更新（配置学習累計800→900）。固定ソース `place_plan_014/source`、出力 `ppo_20261120_place014_release_3mm`。固定配置128試行と前モデルの同条件再評価、録画評価を行う。
- place014完了：place013から追加100更新（409,600遷移、約5分51秒）。±3mm条件の主評価105/128（82.0%）、把持126、持上112。学習前のplace013を同じ±3mm条件で再評価128/128。録画評価105/128。固定配置での結果であり、接触喪失時に終了するため着地成功を保証しない。今回は前モデルからの改善は確認できなかった。
- 動画 http://204.52.25.36:8210/recordings/place014_evaluation.mp4 。モデルSHA-256 `511af35fc44045ab788a48c9b1d5b579f183cf9a4cd0527e2a9d2ea7b4da17fb`。インスタンス再起動後のビューアーIPを204.52.25.36へ変更。

#### 2026-11-20：place015・低位置解放と安定配置

- 本人確定の報酬：グリップ接近最大約1、把持状態の3cm持上初回1、把持搬送最大1、低位置解放初回3、低位置解放後にコイン上で安定0.5秒10・成功終了。下降単独の報酬は削除。
- 成功は把持・持上履歴と、中心がcoin半径75%以内・底面が表面−3〜+3mmでの接触消失履歴を必須にし、中心が同じ範囲・底面±3mm・爪非接触・並進速度2cm/s未満・角速度0.2rad/s未満・コイン接触力0.001N超を0.5秒維持。再接触した場合は低位置解放履歴を取り消し、その後の低位置解放を再度要する。低位置解放の3点は一試行につき初回のみ。爪との接触消失には滑落も含まれる。
- 接触センサーは静的コライダーでフィルターが使えなかったため、コインを固定キネマティック剛体に変更。`place_check_015b`で実際のcoin接触状態・成功・リセットと履歴なしでの拒否を確認。検査時の履歴は注入されたもので学習成功の証拠ではない。
- place014のモデルとoptimizerから追加100更新（配置学習900→1000）。固定ソース `place_plan_015/source`、出力 `ppo_20261120_place015_stable_placement`。同じ新条件で前モデル比較と録画を実施。
- place015完了：追加100更新（409,600遷移、約5分40秒）。固定配置の新条件主評価128/128、把持128・持上128・低位置解放128。同条件で学習前place014を再評価102/128、別録画評価128/128。0.5秒安定後に終了する。解放後滑落と意図的な開放は区別しない。固定配置・シミュレーションであり未見位置や実機には未評価。
- 動画 http://204.52.25.36:8210/recordings/place015_evaluation.mp4 、モデルSHA-256 `f715b798ad3b1fec7c9eb48153ec99782c786ba1037510eb6cd482cfa56fcc6a`。

#### 2026-11-20：手首0度目標・高さ±2mmの準備

- 本人希望により配置環境の手首回転（RevoluteJoint2）の目標角度範囲を0〜0に制限。爪の開閉と他関節は従来どおり。方策との互換性維持のため操作の5次元は残し、手首成分の指令は目標に反映しない。これは位置制御の目標固定であり、剛体の関節拘束そのものを固定に変更したものではない。
- 低位置解放時の底面高さと解放後の配置高さをともにcoin表面±2mmに変更。±2mmの境界検査と物理環境の既存検査を実施。手首へ回転指令を20ステップ与えた検査では、目標0・測定角度最大0radだった（他関節は静止させた短い検査）。全姿勢や接触負荷時の完全固定を保証する結果ではない。
- 変更済みコードは `isaac_sim/adeept_ada031/place_env.py`、Brev `manual_place/place_env.py`、固定コピー `place_setup_wrist_zero/source`。モデルはplace015までで、この設定での学習・評価は未実施。

#### 2026-11-20：place016・手首0度目標と高さ±2mmで追加学習

- 本人希望でplace015のモデルとoptimizerから配置学習を累計1000→1100へ追加100更新。手首の回転目標を0度に固定し、低位置解放時とその後の配置高さをcoin表面±2mmに変更。入力・行動次元はモデル互換のため維持し、手首操作出力は目標値に反映しない。固定はモーターの位置目標であり、物理関節のロックではない。
- 旧学習済みplace015も同じ新条件で評価し、学習後モデルの主評価と別録画評価を行う。固定ソース `place_plan_016/source`、出力 `ppo_20261120_place016_wrist_zero`。開始前に±2mm境界、手首への指令を与えても目標が0になること、コイン接触・安定判定を検査。
- place016は本人が画面上で0度固定では手首が垂直と確認し、停止を指示。学習・後続評価を停止（ログ最終1030/1100）、完了モデルとして採用しない。状態はstopped_by_user。
- 手首を開始時から＋90度、以降の目標も＋90度に修正。爪の開閉は変更せず、±2mm条件を維持。固定は関節ロックではなく位置目標。手首指令を与えた短時間の検査で90度からの最大誤差0rad、配置環境検査も通過。ただし画面上で水平に見えることや全姿勢・負荷時は未確認。固定コピー `place_setup_wrist_90/source`、編集用 `manual_place/place_env.py`。新設定の学習は未開始。

#### 2026-11-20：place017・手首＋90度目標で追加学習

- 本人指示により、完了済みplace015のモデルとoptimizerから累計1000→1100更新。初期・目標の手首回転を＋90度、解放・安定高さをcoin表面±2mmに設定。手首は位置目標を固定し、物理関節自体はロックしない。place016の途中重みは使用しない。
- 固定ソース `place_plan_017/source`、出力 `ppo_20261120_place017_wrist_90`。学習後に新条件の128試行、place015の同条件比較、録画評価を実施。
- place017は本人が水平のずれを指摘し停止（途中重み保全、完成モデルとして未採用）。仮想アームの前進運動学で、爪先間を結ぶ線と地面の角度を測定：手首+90度で約20度、+70度でほぼ0度。台座15度、爪開度10度、肩肘5組（0/0、30/0、0/40、−40/−30、30/−40度）で+70度の傾きは0〜0.00008度。姿勢の幾何計算であり物理負荷時・すべての姿勢の保証ではない。計測ログ `isaac_sim/runs/isaaclab/place_setup_wrist_90/orientation_sweep.log` および `orientation_variations.log`。現状の設定は+90度のまま、学習停止中。

#### 2026-11-20：place018・手首＋70度目標で追加学習

- 本人希望により、水平測定で確認した手首＋70度を開始姿勢・位置目標に設定。解放・配置高さは±2mm、報酬と成功条件は維持。実機の角度とは未校正。
- place015の完了モデル・optimizerから100更新（1000→1100）。place016・017の途中停止重みは使用しない。固定ソース `place_plan_018/source`、出力 `ppo_20261120_place018_wrist_70`。同条件の旧モデル評価と録画を予定。
- 学習前の環境検査で、手首に指令を与えても目標は70度、短時間の測定誤差0rad。配置・接触・履歴resetも検査。過去に把持できなくなったため、学習後は把持・持上・配置を別々に確認する。
- place018完了：追加100更新（409,600遷移、約4分37秒）。手首70度条件の主評価は把持0/128、持上0/128、配置0/128。学習前place015の同条件再評価も把持0/128、配置0/128。録画評価も把持0/128。元モデルが手首可動で学習したことと姿勢変更は影響候補だが、原因は未特定であり、接触や到達可能性などを検査する必要がある。固定位置のシミュレーション結果。
- 動画 http://204.52.25.36:8210/recordings/place018_evaluation.mp4 、モデルSHA-256 `cc28ca50421aa3b2503f2c4c35394b4fb4206a6e1c03c70277e6fe568880b001`。自動追加学習はしない。

#### 2026-11-20：place019・ブロックへの接近報酬を5倍

- 本人提案によりブロック接近の進展報酬を5倍（ポテンシャル差×5、理論上0〜5点の範囲）。初期位置が近い場合は到達までの実際の累計上限は5未満。接近ポテンシャルは距離30cm以上で飽和し、停止時0・後退時減点。他の報酬・成功条件・手首70度目標は維持。
- place018のモデル・optimizerから追加100更新（1100→1200）、出力 `ppo_20261120_place019_approach_5`、固定ソース `place_plan_019/source`。固定配置128試行、前モデルの同条件評価、録画を実施する。把持・持上・成功を確認。
- place019完了：近づく進展報酬を5倍として追加100更新（409,600遷移、約4分41秒）。固定配置の主評価・録画評価は把持0/128、持上0、成功0。前モデルの同条件評価も把持0/128。平均報酬は前モデル0.505、追加学習後1.605だが、評価トレースには爪先位置がなく、報酬差だけでは接近距離がどれほど改善したか確定できない。原因未特定。動画 http://204.52.25.36:8210/recordings/place019_evaluation.mp4 。モデルSHA-256 `c844d8be782961609a82421b6d0932a1782857caa0e414ad22a0742f5d710ff5`。

#### 2026-11-20：place020・試行開始距離を基準に接近最大5点

- 本人希望により、各試行の最初の行動直前のグリップ基準点〜ブロック中心の距離を記録し、接近ポテンシャルを `1 - clamp(距離/開始距離, 0, 1)` とする。隣接ステップ差×5を加点、停止0・後退は減点。開始距離より遠い範囲は0に飽和。理想上距離0までの累計最大5点（ゼロ除算防止下限1e-6m）。各resetで基準を取り直す。把持時は中心距離0でないこともある。
- 評価時、128試行それぞれの開始距離と最小距離を `result.json` に記録。20Hzの行動直前のグリップ基準点〜中心であり、爪先〜表面ではない。自動reset直前の最終状態は含まない。
- place019モデル・optimizerから100更新（累計1200→1300）。他の報酬・成功条件・手首70度を維持。固定ソース `place_plan_020/source`、出力 `ppo_20261120_place020_initial_distance`。環境と手首・成功resetの検査は `place_check_020` を通過。学習後に前モデルの同条件再評価と録画を実施する。
- place020完了：追加100更新。固定配置128試行は把持0、成功0。グリップ基準点〜ブロック中心の距離は開始時平均14.65cm、行動直前に測った試行内最短距離の平均は学習後3.38cm、前モデルの同条件再評価5.02cm。前モデルと今回とも把持0。別録画評価0/128。距離は20Hzサンプリングで終端直前の状態を含まず、爪先〜表面の距離ではない。動画 http://204.52.25.36:8210/recordings/place020_evaluation.mp4 。モデルSHA-256 `38c5573f7d6921ec40990380c118589a1105f4ad8974457f4982dec7fd1f3340`。

#### 2026-11-20：place021・爪先間と把持の報酬を追加

- 本人同意により、左右の爪先中心の線分とブロック中心から半径7.5mmの球の距離に基づくスコアの進展差×2（最大2点相当、戻れば減点）、対向する両爪の接触を0.1秒維持した初回の把持＋3点を追加。他の報酬・成功条件はplace020を維持。
- 評価時は5段階の到達履歴に爪先間スコア>0の到達を追加。線分と球の重なりは幾何的近似であり、両爪接触や実際の把持と同義ではない。接近距離128試行も維持。
- 中央・端寄り・範囲外・往復の数値検査と、物理環境・目標70度・リセット検査（place_check_021）を通過。place020モデル・optimizerから100更新（1300→1400）、`place_plan_021/source` と `ppo_20261120_place021_grasp` に記録。
- place021完了：place020から追加100更新。128試行は爪先線分と7.5mm球の重なり0、把持0、持上0、成功0。直前モデルの同条件再評価も爪先間0・把持0。グリップ基準点〜ブロック中心の試行内最短距離の平均は直前3.38cmから今回2.94cm。距離は20Hzの行動直前に記録、最終reset直前は含まない。固定位置のシミュレーションで一般化は未評価。動画 http://204.52.25.36:8210/recordings/place021_evaluation.mp4 。モデルSHA-256 `0d98f4dc2c65fab6174419bb1176f2806a3d86a905349dea4b8201156cfcbf0c`。

#### 2026-11-20：place022・爪をより開いた初期姿勢

- 本人観察：接近するが爪の間隔が狭い。シミュレーション上、従来の初期角0度は従来の許可範囲で最大に開いた位置で、爪先中心間約38.2mm。place021の環境0評価ログでは爪関節は開始後も約0度で、途中で閉じていたわけではない。中心間距離は実際の衝突形状の最小隙間ではない。
- 仮に開く範囲を−6度まで拡大し、開始時の左右爪関節を−6/+6度、指令も−6度に設定。前進運動学の爪先中心間は約47.7mm。これはシミュレーション内の仮角度であり実機サーボの許容範囲を意味しない。手首70度・報酬・成功条件は維持。
- `place_check_022`は初期姿勢の環境・手首目標・接触とresetの検査に通過。place021からモデル・optimizerを引き継ぎ追加100更新（1400→1500）、前モデルを同じ新初期姿勢で再評価する。固定ソース `place_plan_022/source`、出力 `ppo_20261120_place022_open_gripper`。

#### place022：爪の開き幅の再確認で中断

- 本人は映像上、ブロックをつかめるだけの内側の開き幅がなかったと指摘。前回報告した0度で38.2mm、−6度で47.7mmは爪の代表点同士の距離であり、衝突形状や爪の厚みを含む最狭通路幅の実測ではない。ブロック一辺25mmとの比較だけで入ると判断できない。
- place021の環境0ログでは初期から爪関節は約0度で、接近後も約0度。後から閉じて狭くなったという推測は支持されない。評価動画の一例 `isaac_sim/runs/isaaclab/place021_visual_review/approach_frame.png`。
- −6度初期角によるplace022は本人の指摘を受けて途中停止、結果は未評価・採用しない。ユーザーが指定した初期幅の実現には、ブロックと爪の衝突形状による通過・接触確認が必要。通常の作業コードはplace021に戻し、place022の固定ソースは保全した。
- 爪とブロックの衝突をシミュレーションで追加検査：重力0、25mm立方体を爪先基準点の中央に位置・向きを合わせ、掌から爪先方向に沿って約70mmを80点で強制移動。爪センサーの0.001N超は爪角0度・−6度でいずれも0ステップ、閉鎖24度の対照では左右22・23ステップで検出。0度で最大0.000243N、−6度で最大0.0000072N、24度の対照最大9.53/12.62N。強制移動のため連続衝突や実際のアーム軌道の検査ではなく、特定の位置・向きでの接触結果。ログ `isaac_sim/runs/isaaclab/place021_visual_review/collision_control.log`、スクリプト同フォルダ。実際の方策・動画で見える接近姿勢で通るかは未確認であり、本人の観察を否定するものではない。学習は再開していない。

#### 2026-11-20：place023・両爪を大きく開いた初期姿勢

- 本人希望で従来の0度より左右の爪関節を外向きに各12度、角度差合計24度広げた初期姿勢（指令−12度、左右関節−12/+12度）に設定。従来の動作範囲の下限0度を−12度へ拡大。シミュレーション値で、実機サーボ角度は未校正。手首70度・報酬・成功条件維持。
- 環境検査place_check_023を通過。place021モデル・optimizerから100更新（1400→1500）、学習前モデルの同条件評価と録画を行う。本人は様子を見て必要なら途中停止する予定。
- place023完了：爪を初期姿勢から左右各12度広げた状態で追加100更新。主評価・録画評価は把持0/128、爪先間0/128、成功0/128。学習前モデルの同じ開き姿勢の再評価も把持0・爪先間0。グリップ基準点とブロック中心の試行内最短距離は学習後平均4.22cm、学習前4.22cm。従来の開き姿勢だったplace021の2.94cmとは初期姿勢が異なり、単純な方策性能比較ではない。モデルの手首や爪の姿勢変更に伴う接近の変化は未分析。録画 http://204.52.25.36:8210/recordings/place023_evaluation.mp4 。モデルSHA-256 `539a82562ed05c50d51a256410f9f4ced3b3988d268b47300e802cd08897ea60`。

#### 2026-11-20：接近報酬を最大1点に変更

- 本人指示で、開始距離基準のグリップ接近進展の重みを5→1に変更。距離0まで近づけば最大1点、停止0、後退で進展を相殺。爪先間2・把持3・持上1・搬送1・低位置解放3・安定配置10は維持。手首70度、初期爪−12/+12度、成功条件も維持。`place_v21_approach_1`。
- ローカル `isaac_sim/adeept_ada031/place_env.py` およびBrevの編集用 `manual_place/place_env.py` に反映。Brevの編集用コードはplace018時点のままでユーザー編集がないことをハッシュ照合し、place023の最新評価コードも同時に反映した。コードの構文確認済み。この設定での学習は未開始。

#### 2026-11-20：place024・爪の初期開きを左右10度に

- 本人指定で初期爪関節を−10/+10度（従来の0度から左右各10度外向き）に変更。可動範囲の下限−12度は維持するため、開始後にさらに開くことも可能。接近進展の重みは本人指定の最大1点、他の報酬と成功条件は維持。
- place023からoptimizerを含め100更新（1500→1600）。固定ソース `place_plan_024/source`、出力 `ppo_20261120_place024_grip10`。環境・成功判定・リセット検査 `place_check_024` 通過。固定位置で学習前後128試行を比較する。
- place024完了：左右各10度の初期開き、接近最大1点でplace023から追加100更新。主評価・録画評価とも固定配置128試行で把持0、爪先間0、成功0。前モデルの同条件評価も同じ。グリップ基準点からブロック中心までの試行内最短距離は学習後平均4.1805cm、学習前4.2048cm。固定配置で、行動前サンプリングの値。学習後動画 http://204.52.25.36:8210/recordings/place024_evaluation.mp4 。モデルSHA-256 `0bc5d6cc8b3b6658b984ead9251fee2a0da5e8cdc63b865d977c2e12fab16254`。

#### 2026-11-20：grasp001・爪先間から把持・持上

- 本人希望で、開いた爪先の間にブロックがある初期状態から開始し、把持して3cm持上を0.1秒保つまでを学習。コインへの搬送・配置は本タスクの目標と報酬には含めない。
- 固定ブロック位置(.24,.06,.013)mに対し、workspace85のIK候補を使い台座20°・肩7.759°・肘35.327°・手首70°・左右爪−10/+10°を開始姿勢とした。物理検査4環境では初期のブロック中心〜爪先間線分0.314mm、線分上の位置約50%、爪接触力0N。20ステップ静止時もブロックは床に残り、爪接触0Nだった。接触力0は数値しきい値未満の確認であり、全形状のめり込み検査ではない。
- 報酬は両側把持0.1秒の初回+3、把持して3cm持上0.1秒の初回+10・成功終了。初期から目標間にあるため接近・爪先間報酬は与えない。31観測・5行動と手首70度位置目標を維持。place024モデル・optimizerから100更新（配置モデル更新1600を引き継ぎ累計1700）して試行。物理的に爪先線分との位置関係は検査したが全ての衝突のめり込みは未確認。固定ソース `grasp_plan_001/source`、出力 `ppo_20261120_grasp001_between`。
- grasp001完了：place024から追加100更新、約5分47秒、409,600遷移。爪先間からの固定姿勢において128試行すべて把持0・3cm持上0・成功0。前モデルの同じ条件での評価も把持0・成功0。学習後の評価最大持上は約3.9mmだが、把持状態での3cm持上はない。稀な成功が得られず報酬が疎なことは原因候補だが未確定。動画 http://204.52.25.36:8210/recordings/grasp001_evaluation.mp4 、モデルSHA-256 `ead08ddc5275e983b68c7577beb44952dd866b90ee9f848a2e93458203ea33be`。

#### 2026-11-20：grasp002・爪を閉じる進展に最大3点

- 本人指定で、ブロック中心7.5mm球が爪先線分に重なる間、実際の爪関節が閉じ方向へ進んだ距離×3/34度を加点。−10度開始から24度閉鎖まで34度を最大3点に対応。各ステップ前後とも爪先間条件が必要で、把持済み以降は付与しない。累積0〜3点、開き直しで得点を減算。両側把持0.1秒で初回3点、把持状態3cm持上0.1秒で10点・成功終了は維持。
- `grasp_plan_002/source/check_closing.py` で閉じると加点、実際に開くと減点を物理環境で確認。指令を開き方向に変えた直後も慣性で実際には閉じ続けたステップは加点される（報酬は指令でなく実測角度に基づく）。開始姿勢検査も実施。
- grasp001モデル・optimizerから100更新（累計1700→1800）、出力 `ppo_20261120_grasp002_closing3`。前モデルの同条件評価と録画を行う。
- grasp002は本人指示で学習を停止し、距離ペナルティの検討に移行。途中の学習結果は採用しない。

#### 2026-11-20：grasp003・爪先線分からの距離ペナルティ

- ブロック中心から左右爪先を結ぶ線分への最短距離dについて、毎秒 `−0.5 × clamp((d−0.0075)/0.015, 0, 1)` を加算（制御20Hzなので1ステップはこの1/20）。7.5mm以内0、15mmで−0.25点/秒、22.5mm以上−0.5点/秒。距離を保つ限り累積し、20秒最大−10点。
- 閉じ進展最大3・把持初回3・3cm持上10はgrasp002と同じ。grasp002は途中停止のため、grasp001完了モデルとoptimizerから100更新（1700→1800）。配置は爪先間から開始、固定ソース `grasp_plan_003/source`、出力 `ppo_20261120_grasp003_distance_penalty`。
- 距離しきい値ごとの数値チェックと物理環境での閉じる報酬を確認。コインの配置報酬は本タスクにはない。
- grasp003完了：把持128/128、3cm持上成功0/128、全環境の最大持上1.56cm。学習前grasp001の同条件再評価は把持0/128、成功0/128。固定位置のシミュレーションであり実機未評価。動画 http://204.52.25.36:8210/recordings/grasp003_evaluation.mp4 。モデルSHA-256 `58ad577fb29a3feeab97f40117cd12dd4db53c2ce3a9542a7b3a4ed66dde5e87`。
- 本人提案：次回は把持して持ち上げた高さの進展に応じた連続報酬に変更することを検討。3cm持上成功条件を維持する案、上昇進展は最大10点の案。未実装・未学習。

#### 2026-11-20：grasp004・持上高さの連続報酬

- 本人希望で3cm到達時に一括10点をやめ、把持を前後のステップで維持中の高さの進展に対し累計最大10点を付与。初期高さから0〜3cmの範囲の差分×10/3cmを加点し、下げるとそれまでの点の範囲で減点。把持していないときは0、累計0〜10点。3cm以上の把持状態を0.1秒保ったら成功終了。閉じる最大3・把持初回3・爪先からの距離ペナルティは維持。
- 数値例：把持して1.5cm上昇で+5、さらに1.5cmで+5、下げると減点、把持なし0、上限10を確認。初期環境も起動確認。grasp003モデル・optimizerから100更新（1800→1900）、固定ソース `grasp_plan_004/source`、出力 `ppo_20261120_grasp004_continuous_lift`。
- grasp004完了：grasp003から追加100更新（409,600遷移、約5分32秒）。固定姿勢128試行の主評価は把持128・3cm持上成功127、録画評価も127/128。前grasp003を同条件で再評価した結果は把持128・成功0。成功時は即終了、固定姿勢・剛体ブロックのシミュレーションで、接近や配置および実機は未評価。動画 http://204.52.25.36:8210/recordings/grasp004_evaluation.mp4 。モデルSHA-256 `ac6f94037c9e4588091067c055921119441688ee6113c926ee283092bc54d9b6`。

#### 2026-11-20：grasp_place001・爪先間から把持しcoinに配置

- 本人希望でgrasp004の爪先間初期姿勢から持上後も終了せず、低位置で解放しcoinへ置くタスクへ移行。grasp004のモデル・optimizerから追加100更新（1900→2000）、固定ソース `grasp_place_plan_001/source`、出力 `ppo_20261120_grasp_place001`。
- 報酬：爪閉じ進展最大3、対向把持初回3、把持中の持上進展最大10、把持中のcoin接近進展最大3、低位置解放初回3、0.5秒安定配置成功10。爪先からブロック中心が離れるペナルティは低位置解放後に停止。再接触時は低位置解放履歴が消え再び適用。成功には把持3cm持上0.1秒履歴・coin中心75%内の低位置±2mm解放・coin接触・低位置±2mm・両爪非接触・静止0.5秒を要求。成功判定の接触消失は滑落も含む。
- 初期配置の動作と、持上のみでは終端しないことを `grasp_place_plan_001/check.log` で確認。学習前後の同条件評価と録画を行う。Brev再起動後の視聴先 http://160.211.45.204:8210/。
- grasp_place001完了：固定配置の主・録画評価は把持128/128、持上120/128、持上後coin中心2cm以内120/128、低位置解放0、成功0。学習前のgrasp004を同条件で再評価すると把持128、持上127、coin2cm以内120、低位置解放0、成功0。本人観察ではcoin付近で振動。学習後モデルSHA-256 `29fdcfd9e6a3b919d21a2c2816f5909f4c6b41b289399a3573ddd0ff94d86a8a`。録画 http://160.211.45.204:8210/recordings/grasp_place001_evaluation.mp4 。

#### 2026-11-20：grasp_place002・段階報酬を各1点・下降報酬追加

- 本人希望により、爪閉じ進展・把持・持上進展・把持搬送進展・低位置解放をそれぞれ最大または初回1点に統一。成功は10点を維持。爪先からの距離ペナルティも維持。
- 持上履歴があり、前後ステップとも把持し、ブロック中心がコイン中心から水平2.5cm以内にある間、ブロックの最低点の下降進展を3cmで累計最大1点として加点。上げ直しは既得点の範囲で減点。停止時は0。前モデルのコイン上付近での振動に対する試行。
- grasp_place001からoptimizer込み追加100更新（2000→2100）。固定ソース `grasp_place_plan_002/source`、出力 `ppo_20261120_grasp_place002_equal1`。初期姿勢と持上だけでは終了しない環境検査を通過。評価128試行・旧モデル比較・録画を実施。
- grasp_place002完了：固定初期位置で主・録画評価とも把持128、持上128、coin中心2cm以内128、低位置解放0、安定成功0（各128試行）。前モデル同条件再評価は把持128、持上120、coin2cm以内120、低位置解放0、成功0。動画 http://160.211.45.204:8210/recordings/grasp_place002_evaluation.mp4 。モデルSHA-256 `cd4e5ce0fb6087d83fbab242f13b5b225ebe58e3e23b5eecc409f6dc2b89339a`。

#### 2026-11-20：grasp_place003・下降進展を最大3点へ

- 本人希望で、把持状態・coin中心水平2.5cm以内での下降進展を最大1点から3点に変更。3cm下降で3点、上げ直しは進展分を相殺。閉じる・把持・持上・搬送・低位置解放は各最大または初回1点、安定成功10点、距離ペナルティは維持。
- grasp_place002モデル・optimizerから100更新（2100→2200）。`grasp_place_plan_003/source`、出力 `ppo_20261120_grasp_place003_descent3`。初期環境と持上だけで終了しないことを検査。
- grasp_place003完了：下降最大3点で100更新。固定初期配置の主・録画評価は把持128、持上128、coin中心2cm以内128、低位置解放0、成功0（各128試行）。前モデルの同条件再評価も同数。下降距離の詳細は今回記録しておらず、下降行動の改善の有無はこの数値だけでは不明。動画 http://160.211.45.204:8210/recordings/grasp_place003_evaluation.mp4 。モデルSHA-256 `64409bd3d7856292bac03254263667ffec66d53d4771f149b416add04e2c7901`。

#### 2026-11-20：grasp_place004・同設定で追加100更新

- 本人指示でgrasp_place003のモデルとoptimizerを引き継ぎ、報酬・成功条件・初期配置を変更せず100更新（2200→2300）。固定ソース `grasp_place_plan_004/source`、出力 `ppo_20261120_grasp_place004_descent3`。主評価・旧モデル同条件評価・録画を実施。
- grasp_place004完了：grasp_place003から同条件で追加100更新。固定配置128試行で把持128、持上128、coin中心2cm以内128、低位置解放0、成功0。旧モデル同条件再評価も同数。本人観察では前より下ろすが把持したまま震える。記録8環境で、持上後coin中心2cm以内に入った際のブロック中心の最低高さは新モデル約28.12〜28.20mm、旧モデル約31.68〜35.63mm。これは底面ではなく中心高さで、姿勢・接触はこの値だけで分からない。動画 http://160.211.45.204:8210/recordings/grasp_place004_evaluation.mp4 。モデルSHA-256 `1f820f8ca1e8244190e6e44724d3467bf07d8e41036eadf6de81b2174d937fe7`。

#### 2026-11-20：grasp_place005 開く進展報酬

- 前回 `grasp_place004_descent3/final.pt`（累計2300更新）から100更新を追加する。
- 既存報酬を維持し、実測した爪角度の開く進展へ累計最大2点を追加。34度の開きで2点相当。持上履歴があり、ブロック中心がcoin中心から水平2.5cm以内、底面がcoin面から−2〜＋5mmのときに加点する（ステップ前後で範囲内）。閉じ直すと既得点を取り消し、累計0〜2点に制限する。
- 最終的な低位置解放・成功判定は従来の±2mmを維持する。
- 固定初期姿勢、128環境。学習後は前回モデルと今回モデルを同じ環境で評価し、評価動画も保存する。
- コード固定版：`isaac_sim/runs/isaaclab/grasp_place_plan_005/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place005_opening2`。
- 結果は未確認。開く途中の報酬により、把持したまま停滞する状態を改善できるか確認する。

- 2026-11-21確認：grasp_place005と比較評価・診断が完了。固定128試行で把持128、持上128、coin中心2cm以内128、低位置解放0、成功0。
- 完了モデルの診断再評価（報酬変更なし）：開く加点条件の成立は0/128試行、開く加点・累計creditも全て0。持上後coin中心2.5cm以内での底面高さの最低値は、coin面より11.36〜15.51mm上。現在の上限+5mmに届いていなかった。従って、このモデルの決定的評価では開く報酬を2→5点へ増やすだけでは加点されない。学習中の確率的探索で条件が成立した頻度は今回の再評価からは分からない。
- 次案：最終解放成功条件±2mmは維持しつつ、開き始める進展報酬の高さ範囲を広げ、重み増加を組み合わせる。まだ変更・追加学習はしていない。
- 診断コード：`isaac_sim/runs/isaaclab/grasp_place005_diagnostic/source/`。各物理stepの報酬計算時の底面高さ・水平距離・実測角度差・条件成立・実加点を記録。自動reset前の値を保存し、初回エピソードのみ集計。

## 2026-11-21

#### 2026-11-21：grasp_place006 開く報酬5点・高さ上限20mm

- 本人承認：前回モデル`grasp_place005_opening2/final.pt`から100更新追加（累計2400→2500）。
- 開く進展の累計上限を2→5点、加点対象となる底面高さの上限をcoin面から+5→+20mmに変更。下限−2mm、水平距離2.5cm以内、持上履歴、実測角度差による加点・閉じ直しで取り消す処理は維持。
- 最終低位置解放・配置成功条件は従来の±2mmを維持。他の報酬・初期姿勢・128環境・学習設定は変更しない。
- 開く報酬の条件成立・実加点・底面高さを今回も評価時に記録。前回モデルの同条件再評価と今回モデルの録画評価を自動実行する。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_006/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place006_opening5_height20mm`。結果は未確認。

#### 2026-11-21：grasp_place007 coin付近の保持継続ペナルティ

- 本人方針：多少高い位置から落としても、まず爪を開く行動が出ることを重視する。最終成功条件は変更しない。
- grasp_place006の学習・評価完了後、そのfinal.ptから100更新追加（2500→2600）。前回処理が失敗した場合は自動開始しない。
- 持上履歴があり、左右から把持中、ブロック中心がcoin中心から水平1.875cm以内、底面がcoin面から−2〜＋20mmの範囲で保持した時間を累計。最初の1秒は猶予、その後−0.5点/秒（20Hzでは通常−0.025点/step）。範囲外では時間も減点も停止し、再進入で猶予をリセットしない。両爪の接触がなくなれば保持タイマーをリセットする。
- 開く進展5点、加点高さ上限20mm、最終解放±2mmと他の報酬は維持。高い位置からの解放は配置成功と区別する。
- 評価ログに保持時間・保持条件・ペナルティ実額を追加。前回モデル同条件評価・今回モデル録画評価を行う。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_007/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place007_holding_penalty`（出力名の日付は系列維持）。結果未確認。
- 本人の即時切替指示により、grasp_place006の評価完了待ちは解除。006のfinal.pt保存を確認し、旧ランチャーと007待機ランチャーを停止して007を即時開始する。006の全評価完了は未確認。

#### 2026-11-21：grasp_place008 報酬を3項目へ削減

- 本人承認：開く操作へ集中するため、007を途中停止し、保存済み最新`model_2550.pt`（2551更新完了）から追加100更新、累計2651更新を目標とする。
- 報酬は①coin付近の低い位置で開く進展：累計最大5点、②同付近で保持継続：累計1秒猶予後−0.5点/秒、③従来条件で低位置解放し安定配置：10点・成功終了、のみ。
- 把持・閉じる・持上・搬送・下降・単独解放の加点、および爪先から離れるペナルティを全て除外。親クラスの報酬計算を呼ばず、3項目の和だけを返す。
- 開く進展範囲は水平2.5cm以内・底面−2〜＋20mm、保持減点は水平1.875cm以内・同高さ範囲。持上履歴を要求。最終解放±2mmと安定0.5秒、初期姿勢・学習設定は維持。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_008/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place008_three_terms`。前回モデル同条件評価と録画・診断を実施する。結果未確認。

#### 2026-11-21：grasp_place009 解放段階の角度減点

- 本人承認：008を途中停止し、保存済み最新`model_2625.pt`（2626更新完了）から追加100更新、累計2726更新を目標とする。
- 明示的制約：プログラムで爪を開く制御は入れない。グリップを含む全操作は方策出力のまま。関節指令コード・初期状態・成功条件は変更しない。
- 持上履歴があり、coin中心から水平2.5cm以内、底面高さ−2〜＋20mmに達したら解放段階フラグを保持。以後は範囲外移動や接触判定にかかわらず、左右爪の実測角度で減点する。reset時だけ段階フラグを解除する。
- 各爪の符号を閉じる方向にそろえ、`clamp((実測角度−(−10度))/34度,0,1)`の左右平均を閉じ具合とする。毎stepの減点は`閉じ具合 × 0.5点/秒 × 0.05秒`。24度以上で最大−0.025点/step、−10度以下で0。猶予なし。
- 報酬は上記角度減点と、従来条件で低位置解放し安定配置した成功10点のみ。開く進展加点・従来の接触依存保持減点・他の途中報酬は使わない。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_009/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place009_angle_penalty`。前回モデル同条件評価、録画、角度・段階・実減点の記録を行う。結果未確認。

#### 2026-11-21：grasp_place010 解放段階の入口を水平5cmだけへ緩和

- 本人承認：009のfinal.pt保存を確認し、旧処理を停止。累計2726更新から追加100更新、2826更新を目標とする。009全評価完了は未確認。
- 解放段階の入口を「ブロック中心がcoin中心から水平5cm以内」のみへ変更。持上履歴・底面高さの条件は除外。一度入れば試行終了まで段階を維持する。
- 報酬は段階成立後の実測爪角度に応じた最大−0.5点/秒、および従来の低位置解放・安定配置成功10点。成功条件は従来どおり。関節指令・方策出力の扱いは変更せず、強制的に爪を開く処理は追加しない。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_010/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place010_xy5cm_angle_penalty`。終了後に同条件で前回モデル比較と録画・段階/角度/減点の診断を行う。結果未確認。
- grasp_place010学習完了：固定128試行で把持128、持上128、coin中心2cm以内128、低位置解放0、成功0。解放段階には128/128試行で入り、角度減点は平均約4.411点/試行。閉じ具合5%未満まで開いた試行0件。解放段階での左右平均角度の最小値は約5.455〜5.466度。前回009モデル同条件評価は平均減点約4.419点、最小角度約5.483度、成功0。入口条件は成立するようになったが、この100更新で十分に開く動きへの改善は見られない。録画評価は確認時点で実行中。
- その後、比較・録画評価まで完了を確認。動画： http://160.211.45.204:8210/recordings/grasp_place010_evaluation.mp4 。
- 追加診断：grasp_place010保存モデルを報酬・操作変更なしで再評価し、モデル生出力・clamp後指令・目標角度・左右実測角度を記録。解放段階の49664step-envサンプルで開く負指令は0件。生出力は+0.880〜+3.471、clamp後+0.880〜+1。目標は全て閉じ上限24度。実測左約5.32〜5.45度、右符号補正後約5.47〜5.61度。モデル自身が閉じる指令を出し続けており、「開く指令が出ているが反映されない」という状態ではなかった。目標と実測の差は把持中の接触を含むため、この差だけで制御不具合とは判断しない。
- 現在は増分指令（最大3度/step）を目標へ累積する。閉じ上限24度から、実測約5度を下回る目標になるまで開く指令を累積する必要があり、単発の探索で開きにくい可能性がある。これは次の検討仮説であり未検証。強制的な開放処理は引き続き使用しない。

#### 2026-11-21：grasp_place011 グリップを直接目標角度指定へ変更

- 本人承認：グリップだけ増分指令から絶対目標角度へ変更。clamp後方策出力−1/0/+1を−12/6/24度に線形対応。左右爪は従来どおり符号反転で連動する。物理の速度・力の制限は維持し、瞬間移動・強制開放は行わない。
- 台座・肩・肘は従来の増分指令、手首の固定処理も維持。報酬は010と同じ角度減点と配置成功10点。解放段階の入口は水平5cm以内。
- 010 final.pt（累計2826更新）から追加100更新、2926更新を目標。モデルとoptimizerは継続し、グリップ出力の意味が変わった影響も含めて確認する。
- 旧モデルを同じ新しい操作方式で再評価する比較を含む。従来の増分方式の評価値と混同しない。
- CPU上で実際の前処理メソッドを抽出して、−1/0/+1→−12/6/24度と台座の増分指定維持を確認。指令・目標・実測角度を評価ログに記録。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_011/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place011_absolute_grip`。結果未確認。

#### 2026-11-21：grasp_place012 直接角度指定で把持からの報酬を復元

- 本人観察：直接角度指定へ変更した011では把持自体ができなくなった。一連の途中報酬を戻す方針で切替。011を停止し、最新保存`model_2875.pt`（2876更新完了）から100更新追加、2976更新を目標。
- グリップの直接目標角度指定は維持。報酬を閉じる進展最大1、把持初回1、持上最大1、搬送最大1、下降最大3、開く進展最大5、低位置解放初回1、成功10に復元。爪先間からの距離ペナルティ最大−0.5点/秒（有効な低位置解放後は終了）も復元。
- 現在の解放段階（水平5cm以内で成立し試行終了まで維持）と、実測角度による最大−0.5点/秒の減点は維持。開く進展報酬の範囲は以前と同じ持上履歴あり・水平2.5cm以内・底面−2〜＋20mm。最終成功条件は従来どおり±2mm低位置解放後の安定配置。
- 強制開放なし。操作方式・成功条件は011から変更せず、途中報酬のみ復元。診断には各報酬と指令・目標・実測角度を記録する。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_012/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place012_absolute_grip_full_rewards`。結果未確認。
- grasp_place012学習完了：固定128試行すべてで把持・3cm持上・coin中心2cm以内を達成。低位置解放0、配置成功0。旧011モデルの同条件再評価は把持0・持上0・成功0だったため、途中報酬の復元後に把持・搬送は回復した。
- 診断では解放段階128/128、十分に開く（閉じ具合5%未満）0、負の開く側出力が出た試行0。解放段階の目標角度は約17.22〜24度、左右平均実測約5.19〜5.26度。開く行動にはまだ至らない。確認時点では録画評価を実行中。
- その後、録画評価まで完了確認。動画： http://160.211.45.204:8210/recordings/grasp_place012_evaluation.mp4 。

#### 2026-11-21：grasp_place013 同条件で学習継続

- 本人観察：学習画面では成功している場面が複数あったとのこと。012の決定的評価0/128とは区別する。観察場面と判定ログの対応は未確認。
- 本人指示で012 final.pt（2976更新）から同条件で100更新追加、累計3076更新を目標。ソースは012とバイト一致で固定。報酬、直接角度指定、初期姿勢、成功条件、128環境は変更しない。
- 学習中は探索あり、終了後の評価は決定的方策。学習ログの成功指標と終了後の低位置解放・配置成功を区別して確認する。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_013/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place013_absolute_grip_full_rewards`。比較評価・録画・指令角度診断も実行。結果未確認。

#### 2026-11-21：grasp_place014 4項目報酬と簡略配置成功

- 本人承認：①把持初回1点、②把持したままの持上進展最大1点、③把持したままcoinへ搬送進展最大1点、④配置成功10点、に限定。閉じる/下降/開く進展/単独解放の加点、距離ペナルティ、解放段階の角度減点を削除。
- 成功条件：ブロック中心がcoin中心から水平1.875cm以内、両爪の接触力が閾値未満、coin接触力が閾値超、が0.5秒連続（20Hzで10step）。持上履歴、低位置で離した履歴、底面高さ±2mm、速度・角速度は成功条件に使わない。高い位置からの落下も上記を満たせば成功。
- 把持/持上/搬送の報酬計算は従来のまま。グリップ直接角度指定と実機未評価の固定配置を維持。強制開放なし。
- 013 final.pt（3076更新）から100更新追加、3176更新を目標。013の録画評価完了後に開始する。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_014/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place014_simple_four_rewards`。同じ簡略成功条件で前モデル比較・録画評価を行う。既存stage_countsのlow_release_eventは旧厳格条件の参考値であり、今回のsuccessとは異なる。
- CPUで中心距離/爪接触/coin接触の真偽ケースを検証。結果未確認。
- grasp_place014は学習・前モデル比較・録画評価まで完了。簡略成功条件で今回モデル128/128成功（録画再評価も128/128）、前回013モデルの同条件再評価は0/128。両モデルとも把持128・3cm持上128・coin中心2cm以内128。
- 旧厳格条件のlow_release_eventは両モデル0。今回の成功は中心位置・解放・coin接触の0.5秒維持によるものであり、±2mmの低位置で離した成功ではない。高所からの落下は除外していない。固定配置のシミュレーション評価であり、配置を変えた汎化や実機は未評価。
- 動画： http://160.211.45.204:8210/recordings/grasp_place014_evaluation.mp4 。今回モデル平均return約12.791、前モデル約2.631。
- 結果取得直後にBrev SSH中継（29821）の接続が切れ、成果物のローカル回収と上記URLへの動画配置は未完了。上記動画URLは配置予定先であり閲覧可能未確認。成功数は切断前にVM内result.jsonから確認済み。

#### 2026-11-21：grasp_place015 過去の低位置解放カリキュラムを再現

- 本人依頼で過去記録を調査。place011で下降進展最大1点と−3〜+10mm低位置解放初回1点・低位置解放履歴必須の成功を導入。その後place012で低位置解放直後終了へ変更、place013で上限5mm（128/128）、place014で±3mm（105/128）、place015で低位置解放3点と安定配置（128/128）。これらは手首固定前の実験。固定後に同じ結果が出たと混同しない。
- 今回はその手法の初段（+10mm）を現在の014成功モデルへ適用し、現在の手首70度・グリップ直接角度指定を維持。過去コード全体の完全同一再現ではなく、段階的な解放高さ制限と下降誘導を再現する。
- 報酬：把持初回1、把持持上進展最大1、把持搬送進展最大1を維持し、持上後に中心水平1.875cm以内で把持したまま下ろす進展最大1（3cm下降=1点、上げ直しは既得点を相殺）、同範囲で底面−3〜+10mmにて爪接触がなくなる初回1点を追加。成功10。
- 成功は014の中心位置・両爪非接触・coin接触が0.5秒連続に、低位置解放履歴を必須追加する。解放履歴には把持したまま3cm持上履歴を要求し、再接触で取り消す。姿勢/速度/着地高さの追加条件は戻さない。接触喪失には滑落を含む。強制開放なし。
- 014 final.pt（3176更新）から追加100更新、3276更新を目標。まず+10mmの結果を確認し、その後+5mm、+3mmへ狭めるか判断する。自動で高さを厳格化しない。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_015/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place015_gentle_release10mm`。旧モデルの同条件比較・録画・各step解放高さ診断を行う。結果未確認。
- 015途中で再起動後の公開IPが160.211.45.30へ変わっていたため配信を修正。本人の閲覧希望に合わせ、元ランチャー・学習を停止しmodel_3225.pt（3226更新）から残り50更新を同一ソース・同一報酬で再開。目標3276更新は維持。
- 続行固定版：`isaac_sim/runs/isaaclab/grasp_place_plan_015_resume/`、VM出力`/data/isaac-lab/ppo_20261120_grasp_place015_gentle_release10mm_resume`。元モデル・ログは保持。配信 http://160.211.45.30:8210/ 。ビューアJSと永続.envの接続先を更新、HTTP200確認。
- 本人観察：015では高めから落とした後グリップで押してcoinへ移動させ、成功判定になる。動きが悪化したとの指摘。本人指示により現行学習の終了まで見て、次学習は開始しない。
- 015_resume主評価・録画評価は現行判定128/128成功、014モデル同条件再評価61/128。把持・持上・coin中心2cm以内はいずれも128。スコア向上を望ましい動作の改善とみなさない。
- 診断：主評価の最初8試行で、最初の爪接触喪失後の再接触回数は[4,2,3,2,1,3,2,3]。低位置解放履歴が一度取り消された試行122/128。爪接触だけの記録なので各接触が押し操作だったかをこれだけで断定しないが、本人観察と整合する。
- エージェント説明訂正：既存コードも再接触で低位置解放履歴を消す。ただし再び低位置で接触喪失すると履歴が復活し、その後に成功できる。単に「再接触で履歴を消す」の追加では対策にならない。
- 次の設計案（未実装・未学習）：最初の解放後の再接触を試行内で取り消せない失格フラグにし、その配置を成功対象から除外する。必要なら解放高さの上限を先に緩め、押さずに置くことを優先。爪以外のPalm等との接触も検出が必要か検討する。本人に報酬・成功条件を提示して確認後に開始する。

#### 2026-11-21：grasp_place016 最初の解放後の再接触を永久失格・高さ20mm

- 本人承認：解放底面高さを−3〜+20mmへ緩め、最初の解放後にアームへ再接触した試行は成功資格が復活しない設計で学習する。
- 報酬は015の把持1・持上最大1・搬送最大1・下降最大1・所定高さの初回解放1・成功10を維持。他の減点追加や強制開放なし。
- 監視：Blockを単一センシング剛体とし、BasePlate/ShoulderSupport/UpperArm/Forearm/GripRotationBody/Palm/左右爪の8剛体をフィルターするContactSensorを追加。6フレーム履歴・update_period0で120Hz物理ステップの接触を保持し、20Hz制御時に古い順で判定。閾値0.001N超を接触とする。
- 把持3cm持上履歴成立後、アーム全体との接触が初めてなくなると解放済みフラグを立てる。その後にどこかへ再接触すると試行内で解除しない失格フラグを立てる。最初の解放が水平1.875cm内・底面−3〜+20mmだった場合だけ低位置解放を認め、後の解放で取り直さない。
- 成功には所定の初回解放・失格でないこと・中心水平1.875cm内・両爪/全アーム非接触・coin接触の0.5秒維持を要求。実測力が閾値以下の接触や物理衝突の取りこぼしまで保証するものではない。履歴内の解放時の高さ・位置はその制御step末尾値で評価（最大約50msの時間差）。
- CPUテスト：解放のみ、同じ制御step内の解放→再接触→再解放、次stepでも失格維持、未持上の非発火を検証。
- 015_resume final.pt（3276更新）から100更新追加、3376更新を目標。固定コード`isaac_sim/runs/isaaclab/grasp_place_plan_016/source/`、VM出力`/data/isaac-lab/ppo_20261120_grasp_place016_no_recontact20mm`。新条件で旧モデル比較・録画・失格/解放高さの診断を実施。結果未確認。
- grasp_place016主評価完了：新条件で118/128成功（92.1875%）、初回解放128、再接触失格10、所定高さ・位置で有効な初回解放118。把持・持上・coin中心2cm以内は128。
- 学習前015_resumeモデルを同じ新条件で評価すると0/128成功、再接触失格128。旧モデルの以前の成功128/128とは判定条件が異なる。今回の学習で再接触を伴わない配置へ改善が見られる。固定配置シミュレーションで実機・未知位置は未評価。確認時点では録画評価を実行中。

#### 2026-11-21：grasp_place017 解放上限15mm

- 本人承認：解放底面高さの上限を+20→+15mmへ変更。下限−3mm、最初の解放後の全アーム再接触永久失格、成功の0.5秒維持、報酬点数、初期姿勢と直接角度指定は維持。
- 016 final.pt（3376更新）から追加100更新、3476更新を目標。ソース変更は高さ上限とreward_versionのみ。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_017/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place017_no_recontact15mm`。前回モデルを同じ15mm条件で再評価し、学習後モデルの成功・再接触失格・解放高さを比較、録画する。結果未確認。次の高さ変更は確認を受けてから行う。
- grasp_place017は学習・比較評価・録画評価まで完了。15mm条件で今回モデル128/128成功、再接触失格0。有効な初回解放128、診断の解放イベントstep末尾での底面高さ14.42〜14.60mm。録画再評価も同じ128/128。
- 学習前016モデルを同じ15mm条件で再評価すると33/128成功、再接触失格95。把持・持上・coin中心2cm以内は双方128。解放高さは物理履歴で解放した瞬間そのものではなく、最大約50ms後の制御step末尾値。固定配置・シミュレーション結果であり実機/未知位置は未評価。
- 動画： http://160.211.45.30:8210/recordings/grasp_place017_evaluation.mp4 。次の高さ変更・追加学習はまだ行わない。

#### 2026-11-21：grasp_place018 解放上限10mm

- 本人承認：解放底面高さ上限+15→+10mm。下限−3mm、全アームの解放後再接触永久失格、報酬点数、初期姿勢・直接角度指定・0.5秒配置成功は維持。変更は上限とreward_versionのみ。
- 017 final.pt（3476更新）から100更新追加、3576更新を目標。旧モデルも同じ10mm条件で比較し、解放高さ・再接触失格・成功数を記録する。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_018/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place018_no_recontact10mm`。結果未確認。
- grasp_place018学習本体・主評価完了：10mm条件で成功0/128。把持・3cm持上・coin中心2cm以内は128。持上後の初回解放検出48、再接触永久失格48、有効な所定高さ・位置での初回解放0。残り80は持上後初回解放未検出。学習終盤の探索あり成功指標は約0.094だったが、決定的評価は0。確認時点では旧モデル比較・録画評価が進行中。追加学習や設定変更は開始しない。
- 旧017モデルを同じ10mm条件で比較評価した成功数も0/128。15mmで128/128だった評価と判定条件が異なるため、今回の学習で成功128→0に悪化したと単純比較しない。10mm条件への適応は今回の100更新では未達。

#### 2026-11-21：grasp_place019 解放上限12.5mm・15mm成功モデルへ戻す

- 本人承認：10mmで成功しなかった018重みは使わず、017 final.pt（15mm成功128/128、累計3476更新）へ戻り、解放上限+12.5mmで100更新追加、3576更新を目標とする。018とは別分岐で、更新数を合算しない。
- 下限−3mm、全アーム再接触永久失格、報酬点数・操作方式・初期姿勢・安定配置条件は維持。変更は解放高さ上限とreward_versionのみ。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_019/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place019_no_recontact12p5mm`。前017モデルも同じ12.5mmで再評価し比較、録画・診断を行う。018の評価完了を確認済み。結果未確認。
- grasp_place019学習・主評価完了：12.5mm条件で128/128成功、再接触失格0、有効な初回解放128。把持・持上・coin中心2cm以内も128。解放検出step末尾の底面高さは10.263〜10.447mm（解放物理瞬間とは最大約50msの時間差）。15mm成功モデルから12.5mmへの適応に成功。固定配置・シミュレーション評価。
- 確認時点では旧モデル比較と録画評価は未完了。追加学習や次の高さ変更は開始しない。
- 比較評価完了：学習前017モデルを同じ12.5mm条件で評価した成功数は0/128。今回モデルは128/128。モデルはローカル回収しSHA-256 `d5327dccb42c3b9485ed04b30416175c3372e9c45dc9581864a5a195d7793caf`一致確認。

#### 2026-11-21：grasp_place020 12.5mm成功モデルから10mmへ

- 本人承認：019 final.pt（12.5mmで128/128成功、3576更新）から、上限+10mmで追加100更新、3676更新を目標。15mmから直接10mmへ進めて失敗した018とは出発モデルが異なる。
- 変更は解放高さ上限12.5→10mmとreward_versionのみ。下限−3mm・報酬・全アーム再接触永久失格・操作方式と成功条件は維持。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_020/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place020_no_recontact10mm`。旧019モデルも同じ10mmで比較評価し、録画・診断を実行する。結果未確認。
- grasp_place020学習・主評価完了：10mm条件で128/128成功、再接触失格0、有効な初回解放128。把持・持上・coin中心2cm以内も128。解放検出制御step末尾の底面高さ6.672〜6.712mm（物理解放瞬間とは最大約50ms差）。12.5mmモデルを経由した今回の分岐では10mmへの適応に成功。15mmから直接10mmに進めた018の成功0とは出発重みが異なる。
- 確認時点では比較評価・録画評価は進行中。固定配置シミュレーションの結果。次の高さ変更・追加学習は未実施。
- 同じ10mm条件で旧019モデルを再評価した成功数は0/128、今回020は128/128。020モデルはローカル回収しSHA-256 `4667b0ab0903ccd4a70fde54d2a78e70c6ee28c2c0b3ff7259d3286be022cba2`一致を確認。

#### 2026-11-21：grasp_place021 解放上限7.5mm

- 本人承認：020 final.pt（10mm成功128/128、3676更新）から、解放上限+7.5mmで100更新追加、3776更新を目標。下限−3mmを維持。
- 変更は解放高さ上限とreward_versionのみ。報酬・全アーム再接触永久失格・直接角度指定・初期姿勢・安定配置条件は維持。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_021/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place021_no_recontact7p5mm`。旧020モデルを同じ7.5mmで比較評価し、録画・解放高さ・再接触失格を確認する。結果未確認。
- grasp_place021学習・主評価完了：7.5mm条件で128/128成功、再接触失格0、有効初回解放128。解放検出step末尾底面高さ3.618〜3.645mm。把持・持上・coin中心2cm以内も128。
- 前020モデルを同じ7.5mmで再評価しても128/128成功・失格0だったが、その解放高さは6.672〜6.712mm。今回の追加学習では成功維持のまま、記録された解放高さがさらに低下した。高さは物理瞬間と最大約50msの時間差がある。固定配置シミュレーションで実機/未知位置は未評価。確認時点で録画評価は進行中。追加学習は未開始。
- その後録画評価も128/128成功で完了。動画 http://160.211.45.30:8210/recordings/grasp_place021_evaluation.mp4 。モデル回収・SHA-256 `f0672ea69e37bd4dbe782b5ca5fc426ab1febf1468c72b04a11d604dfe0367a3`一致確認。

#### 2026-11-21：grasp_place022 解放上限5mm

- 本人承認：021 final.pt（7.5mm条件で128/128成功、3776更新）から解放上限+5mmで100更新追加、3876更新を目標。下限−3mmを維持。
- 変更は解放高さ上限とreward_versionのみ。報酬・全アーム再接触永久失格・直接角度指定・初期姿勢・安定配置成功条件は維持。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_022/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place022_no_recontact5mm`。旧021モデルを同じ5mm条件で再評価し、録画・解放高さ・再接触失格を確認する。結果未確認。
- grasp_place022は学習・比較・録画評価まで完了。5mm条件で128/128成功、再接触失格0、有効初回解放128。把持・持上・coin中心2cm以内も128。解放検出step末尾の底面高さ3.132〜3.164mm。録画再評価も同値。
- 旧021モデルを同じ5mmで再評価しても128/128成功、失格0、解放高さ3.618〜3.645mm。成功維持のまま記録された解放高さが少し低下。高さは物理解放瞬間から最大約50msの時間差あり。固定配置シミュレーションで実機/未知配置は未評価。
- 動画 http://160.211.45.30:8210/recordings/grasp_place022_evaluation.mp4 。次の高さ変更・追加学習は未開始。

#### 2026-11-21：grasp_place023 解放上限3mm

- 本人承認：022 final.pt（5mmで128/128成功、3876更新）から解放高さ−3〜+3mmで100更新追加、3976更新を目標。
- 上限5→3mmとreward_version以外の条件は維持。報酬、全アーム再接触永久失格、直接角度指定、初期姿勢と0.5秒配置成功は変えない。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_023/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place023_no_recontact3mm`。前022モデルも同じ3mm条件で比較評価し、録画・解放高さ・失格数を確認する。結果未確認。
- grasp_place023学習・主評価完了：3mm条件で128/128成功、再接触失格0、有効初回解放128。把持・持上・coin中心2cm以内128。解放検出制御step末尾の底面高さ−0.0425〜−0.0314mmで、ほぼcoin表面。ごく小さな負値は接触時の物理ソルバーの許容重なり等を含み得る。真の接触消失物理瞬間と最大約50ms差があり、この値だけで解放瞬間の厳密な高さと断定しない。
- 確認時点では旧モデル比較・録画評価は進行中。固定配置シミュレーションの結果であり未知配置/実機未評価。次の追加学習は未開始。
- その後比較・録画評価まで完了。旧022モデルの同じ3mm条件での成功は0/128、今回023の録画再評価は128/128。動画 http://160.211.45.30:8210/recordings/grasp_place023_evaluation.mp4 。モデル回収・SHA-256 `b5701e7ec40489dd2ded77be84d5dd25d430cab8faf4eb00cd9ac5d723eb2fc1`一致確認。

#### 2026-11-21：grasp_place024 解放上限2mm・中心範囲15mm

- 本人承認：解放底面高さ−3〜+2mm、ブロック/coin中心の水平距離15mm以内へ変更。解放判定・最終配置成功・下降進展報酬の3か所を同じ15mmにそろえる。coin自体は半径25mmのまま。
- 023 final.pt（3mmで128/128成功、3976更新）から100更新追加、4076更新を目標。再接触永久失格・報酬点数・直接角度指定・初期姿勢・0.5秒維持は変更しない。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_024/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place024_no_recontact2mm_xy15mm`。旧023モデルを同じ2mm/15mm条件で再評価し、比較・録画・診断を実施。CPUの中心距離境界テスト（14.99mm可、15.01mm不可）と構文検査を通過。結果未確認。
- grasp_place024学習・主評価完了：解放上限2mm・中心範囲15mm条件で128/128成功、再接触失格0、有効初回解放128。把持・持上・coin中心2cm以内も128。解放検出step末尾の底面高さ−0.100〜+0.055mm、中心水平距離8.517〜11.251mm。高さは物理瞬間ではなく最大約50ms差があり、小さな負値は接触時の許容重なり等を含み得る。
- 確認時点では旧モデル比較・録画評価は進行中。固定配置シミュレーションの結果。次の条件変更・追加学習は未開始。
- 同じ新条件で旧023モデルの成功数は0/128。今回024は128/128。モデル回収・SHA-256 `36c065e089fdfe08e6d8468f464827b2364c677d0c0b46f1a8a041294e34d5f9`一致確認。

#### 2026-11-21：grasp_place025 中心水平範囲10mm

- 本人承認：中心水平距離範囲を15→10mmへ変更。解放判定・最終配置成功・下降報酬が共通設定placement_center_radiusを使う。解放高さ−3〜+2mm、coin半径25mmは維持。
- 024 final.pt（2mm/15mmで128/128成功、4076更新）から100更新追加、4176更新を目標。報酬点数・再接触永久失格・直接角度指定・初期姿勢・0.5秒配置条件は維持。変更は中心範囲とreward_versionのみ。
- 固定コード：`isaac_sim/runs/isaaclab/grasp_place_plan_025/source/`。VM出力：`/data/isaac-lab/ppo_20261120_grasp_place025_no_recontact2mm_xy10mm`。旧024モデルを同じ新条件で比較評価し、録画・解放高さ/中心距離・再接触失格を確認。CPU境界テスト（9.99mm可、10.01mm不可）と構文検査を通過。結果未確認。
- grasp_place025学習・主評価完了：水平10mm・解放上限2mm条件で128/128成功、再接触失格0、有効初回解放128。把持・持上・coin中心2cm以内128。解放検出step末尾の底面高さ1.560〜1.566mm、中心水平距離2.173〜2.184mm。物理解放瞬間とは最大約50ms差あり。固定配置シミュレーション結果で実機/未知位置未評価。確認時点で旧モデル比較・録画は進行中、追加学習未開始。
- 同じ水平10mm/高さ2mm条件で旧024モデルを比較した成功数は51/128、今回025は128/128。モデル回収・SHA-256 `36afd753eb98d75c922a88bfe753cfc32c1fd86f8b6d88050bd02d3e6d16cead`一致確認。

#### 2026-11-21：grasp_place026 離れた固定初期姿勢から接近を学習

- 本人確認済み報酬：接近進展最大1を追加し、把持1・把持持上最大1・搬送最大1・下降最大1・低位置解放初回1・成功10を維持。
- 初期姿勢を爪先間にブロックがあるIK姿勢から、台座0・肩0・肘0・手首70・グリップ−10度の固定姿勢へ変更。ブロック/coinの位置は変えない。グリップ直接角度指定、解放高さ−3〜+2mm、中心距離10mm、全アーム再接触永久失格も維持。
- 接近はグリップ基準点からブロック中心への3D距離を用い、各試行開始距離で正規化した進展差を加点。後退は既得点を相殺、純累計0〜1点に制限する。
- 025 final.pt（4176更新）から100更新追加、4276更新を目標。固定コード`isaac_sim/runs/isaaclab/grasp_place_plan_026/source/`、VM出力`/data/isaac-lab/ppo_20261120_grasp_place026_approach_from_home`。旧025モデルも同じ初期姿勢で比較し、接近距離・把持・配置を評価する。開始前に4環境で初期距離>5cm・ブロックとの接触なしを検査。結果未確認。
- 開始前の物理検査通過：4環境の初期距離約0.146501m、5step初期姿勢保持後の全アーム→ブロック接触力0N。開始距離の記録も一致。検査ログはVM`grasp_place_plan_026/check_home.log`。
- grasp_place026学習・主評価完了：離れた固定姿勢から128試行中、把持14、3cm持上9、持上後coin中心2cm以内7、最終配置成功0。厳格な有効初回解放0、再接触失格8。初期グリップ基準点〜ブロック中心距離平均14.650cm、試行内最短距離平均1.850cm（行動前20Hzサンプリング）。接近は進んだが一連の配置には未達。確認時点では比較・録画評価は未完了。

#### 2026-11-21：grasp_place027 離れた姿勢からの学習を同条件で継続

- 本人承認：026 final.pt（4276更新）から追加100更新、4376更新を目標。固定初期姿勢・対象物位置・接近報酬を含む全報酬・2mm/水平10mmの配置条件・再接触永久失格は維持。
- ソースは026固定版とバイト一致。固定コード`isaac_sim/runs/isaaclab/grasp_place_plan_027/source/`、VM出力`/data/isaac-lab/ppo_20261120_grasp_place027_approach_from_home`。026評価完了後に開始し、学習後は旧026の同条件評価と比較・録画する。結果未確認。

## 2026-11-22

### 2026-11-22：Brev実験終了に向けた回収

- 学習結果JSONの `episodes` は、その実行中に全並列環境で完了した試行（成功または時間切れ）の合計。再開時は0から数え直し、終了時点で進行中の試行は含めない。
- 1219更新までの学習では、1012更新からの追加207更新で、16環境合計432試行が完了した。成功は0回。この432回は追加学習全体の集計。

上記追加学習は予算のため本人の指示で12:16 JSTに中止。学習プロセスの終了を確認。ログは1227更新まで進み、定期保存モデルとログ・実行ソースを`isaac_sim/runs/isaaclab/image_ppo16_close12_extra1h_20261122/`へ追加回収。モデルSHA-256は`b427e5c28994bbdaa7a357a21768e7d3ac51b268ad714a9a4b2c4ebfea78e457`。インスタンス自体の停止・削除は行っていない。

回収後、残クレジットで追加1時間の画像PPO学習を本人が承認。12:13 JSTに`image_ppo16_close12_extra1h_20261122`を起動し、1219更新から1220更新への継続をログで確認。16環境・12秒・legacy制御・報酬は直前と同じ、学習ループ実時間3600秒で終了・保存する設定。Web Viewerは http://160.211.46.4:8210/ （HTTP 200、49100待受確認、ブラウザの映像受信は本人確認）。新成果物は先ほどの回収アーカイブには含まれないため、終了後に追加回収が必要。起動記録は`isaac_sim/runs/isaaclab/image_ppo16_close12_extra1h_20261122/`、VM出力は同名の`/data/isaac-lab/`配下。

予算の都合でクラウド実験を中断。全実験のモデル・設定・実行コード・評価・動画・USD/CAD・配信設定・Isaac Labソースを`isaac_sim/runs/brev_recovery_20261122/robot-experiments.tar.gz`へ回収した。Isaac SimのGit履歴、固定ResNet18重み、依存バージョン情報も保存。主アーカイブ約1.12 GBを含むハッシュ一致、9,453パスの一覧一致、最新チェックポイント内部CRCを確認済み。

復元方法と検証結果は`isaac_sim/runs/brev_recovery_20261122/RECOVERY.md`、`VERIFICATION.json`。最新の画像PPOは1219更新、固定16環境評価で両爪反対接触9/16、3cm持上0/16、配置0/16。従来の状態入力PPOとは別実験で、画像入力版の成功は未達。ローカル保存のみでGitHub未掲載。インストール済み環境とDockerイメージ本体は除外し、再インストールでの動作確認は未実施。成果物回収は完了、インスタンス自体は削除していない。

## 当初計画との対照（複数日のまとめ）

### Isaac Sim／Isaac Lab：実績と差分

#### 実績の記録表

作業ごとに行を追加する。未達成・簡略化・別方式への変更も記録し、確認用のファイルや結果へリンクする。

| 日付 | 段階 | 実際にできたこと | 当初計画との差分・未達成部分 | 変更理由・観察 | 確認資料 |
|---|---|---|---|---|---|
| 2026-11-18 | 01・調査中 | 公式配布ZIPとメーカーのアーム関連GitHubを調査 | 利用可能なCAD・URDFの確保には至っていない | 組立資料をもとにモデル化する方法も検討が必要 | [資料調査](isaac_sim/docs/adeept_model_sources_ja.md) |
| 2026-11-18 | 01・作成中 | CADを作らず簡略形状のURDFから進める方針を採用。箱形状と関節のひな型を作成し、資料・付属コード内の寸法情報を追加調査 | 寸法・物理特性は未校正。実物のリンク機構との対応確認が必要 | CADは必須とせず、先に構造とインポート経路を確認する | [URDFと確認事項](isaac_sim/adeept_ada031/README.md) |

| 2026-11-18 | 02・形式確認 | 仮URDFを公式インポーターでUSDに変換し、結果をVMとローカルに保存 | 実寸・見た目・関節動作・物理挙動の確認は未完了。段階2完了とは扱わない | 寸法確定前に、ファイル形式と変換経路を先に検証 | [手順・保存先](isaac_sim/adeept_ada031/README.md) |

| 2026-11-18 | 01・CAD作成中 | FreeCADの編集可能な概略モデル・プレビュー・生成マクロを作成。寸法表の変更が形状へ反映することを確認 | 寸法は全て仮値。詳細形状・機械拘束・実機との寸法一致は未確認。CADからのURDF生成も未実施 | 本人が形状を確認してから配置したいため、CADで先に確認する手順へ変更。先行した箱形状URDFは保留 | [CADと確認範囲](isaac_sim/adeept_ada031/README.md) |

| 2026-11-18 | 01・5軸CAD | 本人指定の台座・肩・肘・グリップ回転・開閉に限定したCADへ再設計。5軸の角度変更と保存後の再読込を確認 | 寸法と角度の実機対応は未校正。本人の形状確認はこれから。Isaac Simへは配置していない | 余分な外装部品を省き、5操作軸とつながりを優先して確認する | [現在の5軸CAD](isaac_sim/adeept_ada031/cad/adeept_ada031_five_axis.FCStd) |

| 2026-11-18 | 02・CAD形状の変換確認 | 本人確認後の5軸CADをSTEP経由で公式HOOPSによりUSD化。8部品・単位・頂点から求めた境界を照合し、照明とカメラ付き確認用シーンも保存 | Web画面での目視確認と物理関節設定は未実施。まだロボットとして動かす段階ではない | 今回はCAD形状を取り込み、関節をIsaac Sim側で設定する方針。旧仮URDFは不使用 | [CAD取り込みの手順](isaac_sim/adeept_ada031/README.md)、[確認用USD](isaac_sim/adeept_ada031/usd/preview.usda) |

| 2026-11-18 | 02・本人確認済み | CAD→STEP（手元PC）→USD（インスタンス）の変換を簡略化し、本人がIsaac Simでアームの表示を確認。Fキーでフレーミングして表示 | 現在は形状のみ。関節・質量・衝突・駆動は未設定 | 次は変換元USDを保持して物理設定用USDへ別名保存し、台座から1軸ずつ設定・動作確認する。5操作は台座・肩・肘・グリップ回転・開閉 | [変換手順](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 03・把持状態での関節操作を本人確認 | 全回転関節をStiffness=400・Damping=40に統一し、1gの剛体ブロックを把持したまま各関節を動かすことができたとの本人報告。アーム各剛体の重力は無効、Blockは重力を有効にして把持を確認 | 実機の質量・モータートルクとの一致は未校正。スポンジの変形や自動タスクは未実装 | 現行のDrive方式を維持。キネマティック制御への変更は行っていない。机は置かない | [操作・ブロック作成](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 04・Isaac Lab接続確認 | 公式Isaac Labの独立uv環境を構築。GUIのUSDを保持し、m単位・固定台座のArticulationコピーを作成。GPU上で6関節を個別に5°動かす検査と全0への復帰に成功 | アーム単体の検査。ブロック・観測・行動・報酬・終了条件を持つ学習環境と学習は未実施 | 5操作を6関節へ対応付け、次にブロック付きの環境を実装する | [検証コード](isaac_sim/adeept_ada031/isaaclab_check.py)、[手順・結果](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 04・訓練環境の初期実装 | DirectRLEnvで床・1gブロック・5操作・28次元観測・報酬・終了条件を定義。GPU上の2環境で床上静止、台座・爪の操作、リセット、時間切れ・範囲外終了を検査し通過 | 学習、床からの把持・持ち上げ、成功判定の実動作検証は未実施。報酬は初期案 | 本人の希望により机ではなく床を使用。Blockの重力は最初から有効。アームの既存Drive・重力設定は維持 | [環境](isaac_sim/adeept_ada031/lift_env.py)、[検査](isaac_sim/adeept_ada031/check_lift_env.py)、[設定・結果](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 04・固定配置の把持確認 | USDの関節構造から姿勢を計算し、通常の5次元行動で床のブロックを把持・持ち上げ。2試行で成功終了。詳細記録では約45.1mm上昇し成功条件を満たした。ブラウザ用に経路の反復実行を追加 | 学習なし。固定配置・1g・既存の簡略物理設定での確認。ランダム配置や実機への一致は未検証 | 低速経路の確認用だけ時間切れを60秒へ延長。Drive・質量・重力は変更せず、物体を固定する処理も使用しない | [検証コード](isaac_sim/adeept_ada031/check_grasp.py)、[手順・結果](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 05・PPO短時間試行 | 公式RSL-RLで固定配置・128環境・100更新（409,600ステップ）を実行し、モデル保存・再読込評価を完了。学習ループ約6分4秒。評価成功0/128、最大上昇約14.6mm | 学習パイプラインは動作したが把持タスクは未獲得。001はNaN停止、002では仮の力/速度上限0.5Nm・1.5rad/sを使用。学習後resetのTensor更新エラーを修正して評価だけ再実行 | 元のIK経路は学習に使用せず、報酬のみ。報酬増加をタスク成功と扱わない。ログ・重み・設定は手元に回収 | [学習コード](isaac_sim/adeept_ada031/train_ppo.py)、[条件と結果](isaac_sim/adeept_ada031/README.md) |

| 2026-11-19 | 03・爪形状の比較 | 本人の指摘により、左右爪へ2mm深さの歯を各4個追加したUSDコピーを生成。接触形状へ反映し、計算済み経路で約45.5mm持ち上げて成功 | 仮寸法でCADは未変更。歯なしも同経路で成功しており、PPO精度改善・実機形状との一致は未検証。再学習は未実施 | ブラウザを歯付きモデルのスクリプト把持へ切替。摩擦値の変更は行わない | [追加処理](isaac_sim/adeept_ada031/add_grip_teeth.py)、[比較手順](isaac_sim/adeept_ada031/README.md) |

次は歯付き形状を本人が確認し、その上でPPOの形状比較や、接近・把持・持ち上げを獲得するための探索・報酬設計を検討する。追加の長時間学習は未実施。

2026-11-19追記：本人の希望で、歯付きモデルの新規PPO試行 `ppo_20261119_003_live`（128環境・100更新）を学習プロセスから直接WebRTC配信する方式で開始。画面に学習・評価・終了後推論の状態を表示する。起動と更新進行を確認。結果はまだ未確認で、002の評価結果とは分ける。

映像を本人が確認。床とアームが白く見づらいため床だけ暗いグレーへ変更し、003の76更新済みチェックポイントから004へ再開。総100更新まで進める。物理設定は変更せず、表示色と視点を調整した。

004は総100更新を完了し、評価成功0/128。その後、本人の希望で004から追加100更新（総200更新）を006として実行し、学習中の映像を録画した。2分40秒・1280×720・10fpsのMP4を手元に回収し、ブラウザ再生用コピーも用意。006の評価成功は0/128で、把持の学習は引き続き未達成。録画と学習のログ・設定・モデルは `isaac_sim/runs/isaaclab/ppo_20261119_006_video/` に保存。
