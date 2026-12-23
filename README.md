# duplicate_finder

指定したディレクトリ内から、内容が重複しているファイルを検出するROS 2パッケージです。

ファイルサイズで候補を絞り込んだ後、SHA-256ハッシュ値を比較することで、ファイル名や拡張子が異なっていても同じ内容のファイルを検出します。

重複ファイルの一覧と、重複ファイルを1つ残した場合に削減できる容量を表示します。ファイルの削除や変更は行いません。

## 動作環境

- Ubuntu 24.04
- ROS 2 Jazzy
- Python 3

## 機能

- 指定したディレクトリ以下のファイルを再帰的に検索
- ファイルサイズによる重複候補の絞り込み
- SHA-256によるファイル内容の比較
- 重複ファイルのグループ数とファイルパスの表示
- 削減可能な容量の計算
- 存在しないディレクトリを指定した場合のエラー通知
- ファイルの自動削除を行わない安全な設計

## ROS 2の構成

### ノード

| 項目 | 内容 |
|---|---|
| パッケージ名 | duplicate_finder |
| ノード名 | duplicate_finder |
| 実行ファイル名 | duplicate_finder |
| 機能 | 指定したディレクトリ内の重複ファイルを検出 |

### サービス

| 項目 | 内容 |
|---|---|
| サービス名 | /scan_duplicates |
| サービス型 | std_srvs/srv/Trigger |
| 機能 | 重複ファイルの検索を実行 |

### パラメータ

| パラメータ名 | 型 | 内容 |
|---|---|---|
| target_directory | string | 検索対象のディレクトリ |

## ビルド方法

ROS 2 Jazzyの環境を読み込み、ワークスペースをビルドします。

```bash
$ source /opt/ros/jazzy/setup.bash
$ cd ~/ros2_ws
$ colcon build --merge-install
$ source install/setup.bash
```

## 実行方法

検索対象のディレクトリを指定してノードを起動します。

```bash
$ ros2 run duplicate_finder duplicate_finder --ros-args -p target_directory:=$HOME/duplicate_test
```

上記の例では、ホームディレクトリ内の `duplicate_test` を検索対象にします。

## 重複ファイルの検索

別のターミナルを開き、ROS 2の環境とワークスペースを読み込みます。

```bash
$ source /opt/ros/jazzy/setup.bash
$ cd ~/ros2_ws
$ source install/setup.bash
```

次のコマンドで検索を実行します。

```bash
$ ros2 service call /scan_duplicates std_srvs/srv/Trigger "{}"
```

## 検索対象の変更

ノードの実行中に、パラメータを変更することで検索対象のディレクトリを変更できます。

```bash
$ ros2 param set /duplicate_finder target_directory $HOME/duplicate_empty
```

## 出力内容

検索結果には次の情報が含まれます。

- 検索対象のディレクトリ
- 重複ファイルのグループ数
- 削減可能な容量（bytes）
- 重複しているファイルのパス
- エラーが発生した場合の情報

重複ファイルが見つからない場合は、その旨を表示します。

## 安全性

このパッケージは重複ファイルの検出と情報表示のみを行います。ファイルの削除や変更は行いません。

## 作者

Tsubasa Tashiro

## ライセンス

このパッケージは BSD-3-Clause ライセンスの下で公開されています。詳細は LICENSE ファイルを参照してください。
