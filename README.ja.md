<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow、仕様のためのロックファイル：ある規則、ある機能、そしてコードが要求 FR-3 をもとに書かれた後で、その文面が書き換えられたためにチェックが失敗している"></a>

# AI PRD Workflow

**仕様のためのロックファイルです。何かがその上に作られた後で要求の文面が書き換えられると、1 つの Python スクリプトが CI を失敗させます。<br>さらに、そうした仕様をエージェントと一緒に書くためのプロンプトも付いています。**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[自分の仕様で使う](#自分で書いたドキュメントにチェックを使う)** · **[CI に追加する](#ci-で使う)** · **[プロンプトをインストールする](#プロンプトのインストール)** · **[実行の全記録](examples/cronnext/)** · **[Spec Kit などとの比較](#他のツールとの比較)** · **[実証と限界](#実証と限界)**

[English](README.md) · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · 日本語 · [한국어](README.ko.md) · [Español](README.es.md)

</div>

> [!NOTE]
> この翻訳は英語版 README より更新が遅れる場合があります。内容が異なる場合は[英語版](README.md)が正となります。

エージェントが要求をもとにコードを作りました。その後、誰かが要求の 1 文を書き換えました。リンクはすべて解決でき、テストも通ったまま、コードは今や仕様と正反対の動きをします。次のエージェントは、最初に開いたファイルを信じます。

このリポジトリは、その文の上に作られたものを誰かが読み直すまで、ビルドを失敗させます:

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

今すぐ試せます。必要なのは Python だけで、インストールもモデルも API キーも要りません。

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # 現在のプロジェクトの状態を記録する
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # 編集がどこまで届いたかを見る
```

2 件の失敗が表示されます。1 件目は誰かが仕込んだものではありません。この例のテスト計画が、ある基準を見落としていたのです。2 件目はあなたの編集で、上に示したとおりです。

まだ仕様がない場合は、[プロンプトから始めてください](#プロンプトのインストール)。チェックも一緒に付いてきます。

**含まれるもの**

- **1 つのスクリプトと 1 つの GitHub Action。** [`trace-check.py`](scripts/trace-check.py) は、計画ドキュメントが互いに整合していること、そして何かがその上に作られた後で文面が書き換えられていないことを確認します。標準ライブラリのみを使い、トークンは消費せず、毎回同じ答えを返します。
- **11 個のプレーンな markdown のプロンプト。** Claude Code、Codex、Copilot、Cursor、Gemini CLI、OpenCode、Devin 向けのスキルとしてインストールされます。アイデア、またはすでにあるコードベースをもとに、要求（`PRD.md`、プロダクト要求仕様書）、機能、ルール、RFC（作業 1 単位ごとの短い仕様）、コード、レビューへと進め、すべてにスクリプトがチェックする永続的な ID を付けます。

**これではないもの:** より賢いレビュアーではありません。[私たち自身の実行](evals/README.md)では、仕様のレビューやずれの確認を頼まれた通常のエージェントは、これらのプロンプトを使ったエージェントと同じようにこなしました。プロンプトをインストールする価値があるのは 1 点です。チェックが必要とする、安定した ID を持つドキュメントを書くことです。チェックに価値があるのは、誰も確認しようと思わないときにも実行されることです。

## チェックの仕組み

`trace-check.py --accept` は `trace-lock.json` を書き出します。このファイルはコミットします。ここには、他の何かがそれをもとに書かれた、すべての要求・ルール・機能・受け入れ基準の文面が保存されます。そのどれかが変わると、古い文面をもとに書かれたものはすべて、誰かが読み直して新しい文面を 1 項目ずつ受け入れるまで失敗します。書式の違いは変更とみなしません。また、Status、Owner、Release、Tested のように、名前から作業の追跡用とわかる表の列も同様です（[完全な一覧](CONTRIBUTING.md#what-the-check-ignores)）。Notes 列の変更は変更とみなします。

- **変更をテストまで追いかけます。** テストに、それが証明する基準のタグ（`RFC-003#7`）を付けておくと、基準が書き換えられたときに見直すべきテストファイルが示されます。（todo-cli の例はこのタグより前に作られたため、上の実行はテスト計画で止まります。）
- **編集する前に確認できます。** `--impact FR-3` は、ある要求に依存するものをすべて一覧にします。
- **基本的な項目も確認します。** 存在しない ID の引用、どの RFC もカバーしていない Must-have の機能、後の RFC に依存する RFC、テストが計画されていない基準、直近のレビューが不合格なのに Reviewed とされている RFC などです。

**チェックに見えないもの。** 比べるのは文面であって意味ではありません。変更が重要かどうかを判断するのは、あなたかエージェントです。コードも読みません。「作成済み」かどうかは `RFCS.md` の Status から判断し、テストはタグでしか認識しません。この考え方は、[Doorstop](https://doorstop.readthedocs.io/) のような、安全性が重視されるソフトウェア向けの要求管理ツールから来ています。そこでは *suspect link* と呼ばれます。

### 自分で書いたドキュメントにチェックを使う

プロンプトは必要ありません。チェックが追跡できる最小構成は 3 つのファイルです。ID を持つ要求、自分が実装する要求を明記したタスク、そしてどのタスクが実装済みかを示す一覧です。

```markdown
<!-- PRD.md -->
- **FR-1**: An invoice can be exported as CSV.

<!-- RFCs/RFC-001-export.md -->
**Requirements**: FR-1

## Acceptance criteria

1. The export has one row per line item

<!-- RFCS.md -->
| RFC | Status |
|---|---|
| RFC-001 | Implemented |
```

[`trace-check.py`](scripts/trace-check.py) をプロジェクトにコピーし、`--accept` を付けて一度実行して、`trace-lock.json` をコミットします。それ以降、CSV を XLSX に変えると、誰かが RFC-001 を読み直して `--accept RFC-001:FR-1` で受け入れるまで失敗します。

必要なもの（足りない場合はスクリプトが知らせます）は次のとおりです。`FR-`、`NFR-`、`REQ-`、`US-` で番号を付けた要求（`REQ-AUTH-001` や `FR-2.1` も使えます）。各タスクについて、実装する要求（または `none`）と `## Acceptance criteria` セクション（テストから特定の基準を指せるようにするなら番号を付けます）。そして Status です。スクリプトが知らない Status は、実装済みとして扱います。基準のセクション内にある番号のない文章も、`rest` という名前で追跡します。実装済みのタスクを追跡できない場合、チェックは失敗します。黙って通すと、承認されたように見えるからです。あなたのドキュメントがこれとまったく違う形なら、ドキュメントを無理に合わせるより、別のツールを使うほうが早道です。

### CI で使う

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # またはコミットに固定
```

要求を変更して残りを忘れた pull request は失敗します。ロックファイルやその中のエントリを削除した pull request も失敗します。エージェントは読み直さずに受け入れることができ、スクリプトにはそれを見分けられません。そのためジョブのサマリーには、その pull request が受け入れた内容が、古い文面と新しい文面を並べて、人の目に触れる形で一覧表示されます:

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **まず `trace-lock.json` をコミットしてください。** これがなくてもチェックは壊れた参照を見つけますが、文面の書き換えは検出できず、その旨を表示します。一度コミットすると、他のロックファイルと同じように、記録せずにドキュメントを追加したりタスクを完了したりする pull request も失敗します。
- **守れるのは pull request だけです。** 直接の push ではロックファイルを気づかれずに差し替えられるので、ブランチを保護してください。
- **ドキュメントがサブフォルダにある場合は？** `with:` の下に `path: docs` を指定し、タグが見つかるように `tests: tests`（リポジトリのルートからのパス）も指定します。
- **2 つのブランチがどちらも作業を追加すると、たいていロックファイルが競合します。** 通常どおりマージしてから、ID を指定せずに `--accept` を実行してください。両方の記録を統合し、新しいものは何も受け入れません。

## 他のツールとの比較

2026 年 12 月時点の、各ツール自身のドキュメントの記載内容です:

| | ドキュメント同士を突き合わせる | コードを作った後の要求の書き換えに気づく | モデルなしで CI で実行できる |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | はい: エージェントのコマンド [`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md) | エージェントのコマンド [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md) が、コードを現時点の仕様と比較する。"does **not** track changes" | 記載なし |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | チェックはない: 設計の更新を依頼し、その後タスクを同期する | 自動ではない | 記載なし |
| 仕様に CODEOWNERS ルールを設定した `git diff` | いいえ | 人は編集を目にするが、その上に何が作られたかは示されず、マージ後に未解決として残るものもない | はい |
| [Coherence](https://github.com/fireharp/coherence)、[spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | コードとドキュメントの照合: リンク、シンボル、コマンド、サンプル | 個々の要求については、いいえ | はい |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | はい、ID で、ソースコード内のタグまで | はい、作成者がリビジョン番号を手で上げれば | はい |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | はい、ID で。要求を 1 ファイルに 1 つ置く形式が対象 | はい: 同じ考え方で、認証が必要なソフトウェア向けに作られている。[Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html) は同種のより新しいツール | はい |
| **このツール** | はい、ID で | **はい、要求ごと・基準ごとに。読み直すべき実装済みタスクとタグ付きテストを示す** | **はい** |

Spec Kit と Kiro ははるかに広く使われており、Kiro はエディタに組み込まれています。うまく計画してくれるエージェントが欲しくて、実装後に仕様を編集することがないなら、それらを使ってください。このチェックは Spec Kit の `specs/` フォルダを読みません。ドキュメントは上の 3 つのファイルのような形である必要があります。監査のために要求を書く場合や、要求ごとに 1 ファイルでかまわない場合は、Doorstop を使ってください。このツールはその中間向けです。エージェントがそれをもとに実装し、変更が続く、いくつかの普通の markdown ファイルです。

## 実証と限界

- **このチェックは、2 つの大きめのサンプルプロジェクトを正しく読み取ります。** 両方を合わせて、521 行には、それをもとに書かれた別のものがあります。[`measure-drift.py`](scripts/measure-drift.py) がその行を順に書き換えると、521 件すべてが検出されます。書式を変えるだけでは 1 件も検出されません。CI は push のたびにこれを繰り返します。[`fuzz-trace-check.py`](scripts/fuzz-trace-check.py) は、さまざまな書き方で生成した小さなプロジェクトに対して同じことをします。どちらも、パーサーがこうしたドキュメントを読めることを示すもので、実際のプロジェクトがどれくらいの頻度でずれるかを示すものではありません。
- **エージェントがずれを見つける能力を高めるわけではありません。** [18 回の実行](evals/README.md#does-the-drift-check-help-an-agent)では、探すよう指示されたエージェントは、チェックがあってもなくても、変更された要求を見つけました。2 つのプロジェクトの一方では、チェックありの 3 回のうち 2 回が、8 件中 8 件に対して 8 件中 7 件と、より悪い結果でした。チェックが何も言わないことを信頼したためです。
- **レビュー用のプロンプトは、通常のエージェントを上回りません。** [私たちの評価実行](evals/README.md#results)では、PRD のレビューでも ID の維持でも差は見られず、ドキュメント間の矛盾の発見では小さな差があり、それぞれ 3 回の実行で 0.81 対 0.71 でした。この実行はバージョン 3.2.0 を使っています。ずれのチェックを対象にしたケースは[まだ実行していません](evals/#running-it)。
- **[todo-cli](examples/todo-cli/)** は、10 行のアイデアを、Claude Sonnet 5.5 がレビュー済みのコードと 91 件のテストまで進めた例です。質問に答える人はいませんでした。504 行のプログラムに 56 個のルールはプロセスが多すぎます。この例は、プロジェクトの規模に合わせて調整する機能より前に作られました。
- **[cronnext](examples/cronnext/)** は、現行のプロンプトによる小さめの実行で、275 行のコードと 37 件のテストがあり、コードを作った後で要求が実際に変わりました。チェックが何を報告し、その後どうなったかがわかります。
- **[url-shortener](examples/url-shortener/)** は、完成しているように見えた仕様、その中の問題、そしてコマンドがそこから作った計画です。RFC は 12 個で、コードはありません。
- **非公開ライブラリの[現場からの報告](docs/field-report.md)** です。これはご自身で確認することはできません。

## プロンプトのインストール

チェックはプロンプトがなくても動きます。プロンプトはドキュメントを代わりに書いてくれます。Claude Code では、プラグインをインストールします:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> ここで Claude Code を再起動してください。実行中のセッションは新しいスキルを認識しないため、最初のコマンドが `Unknown skill` で失敗します。インストールが壊れているように見えますが、セッションが古いだけです。

その後、インタビューを始め、結果をレビューします:

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex、GitHub Copilot、Cursor、Gemini CLI、OpenCode、Devin、または任意のチャットアシスタント</b></summary>

スキルをプロジェクトにインストールします:

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

同じ理由で、インストール後はツールを再起動してください。Codex では `/create-prd` の代わりに `$create-prd` と入力します。チャットアシスタント（ChatGPT、Claude.ai など）では、[コマンド表](#コマンド一覧)からプロンプトをコピーして貼り付けます。

</details>

全手順です。`install.sh` がコマンドに付ける短い名前で示しています。プラグインでは、各コマンドにプレフィックスが付きます: `/prd-workflow:extract-features`。

```
/create-prd          # インタビュー → PRD.md（既存のコードがある場合は /document-existing）
/verify-prd          # 抜けと矛盾 → 改善された PRD.md + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md（依存関係の順）
/test-strategy       # → TEST-STRATEGY.md（テストを書く前に）
/implement-rfc 001   # 計画 → あなたの承認 → コード → 動作の証明
/review-rfc 001      # 新しいコンテキストでレビュー → reviews/REVIEW-RFC-001.md
```

次に何をすべきか迷ったら `/workflow-status` を、要求が変わったら `/manage-changes` を実行してください。

**すべてのプロジェクトにすべてのステップが必要なわけではありません。** インタビューでプロジェクトの規模が記録され、後続のコマンドはそれに合わせて調整します。すでにあるコードに機能を追加するなら、`/document-existing` を一度実行し、続けて `/manage-changes`、`/generate-rfcs`、`/implement-rfc` を実行します。すでに仕様があるなら、`/verify-prd` から始めてください。

## コマンド一覧

| コマンド | 内容 | 書き出すもの | プロンプト |
|---|---|---|---|
| `/create-prd` | アイデアについて、一度に数問ずつインタビューする | `PRD.md` | [表示](interactive-prd-creation-prompt.md) |
| `/document-existing` | 既存のコードベースを読み、コードからは分からないことを質問する | `PRD.md`、`FEATURES.md`、`RULES.md` | [表示](document-existing-prompt.md) |
| `/verify-prd` | 抜け、矛盾、書かれたとおりには実装できない主張を見つける | `PRD.md`、`PRD-REVIEW.md` | [表示](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | 要求を、永続的な ID と MoSCoW の優先度を持つ機能に変換する | `FEATURES.md` | [表示](prd-to-features-prompt.md) |
| `/generate-rules` | エージェントが従うべき標準を定める。依存関係のバージョンはレジストリで確認する | `RULES.md` | [表示](prd-to-rules-prompt.md) |
| `/generate-rfcs` | 作業を依存関係順の小さな RFC に分割し、初見の読み手に 1 つずつ抜けを確認させる | `RFCs/`、`RFCS.md` | [表示](prd-to-rfcs-prompt.md) |
| `/test-strategy` | テストを書く前に、RFC ごとのテストを計画する | `TEST-STRATEGY.md` | [表示](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | 計画を立てて承認を待ち、コードを書き、ビルドとテストを実行して各基準を証明する | コード、RFC のステータス | [表示](implementation-prompt-template.md) |
| `/review-rfc <id>` | 新しいコンテキストで、RFC・ルール・テスト計画に照らしてコードをレビューする | `reviews/`、RFC のステータス | [表示](code-review-prompt.md) |
| `/manage-changes` | 変更を過去の決定やルールと照合し、影響を受けるドキュメントをまとめて更新する | `changes/`、影響を受けるドキュメント | [表示](prd-change-management-prompt.md) |
| `/workflow-status` | 完了したこと、ずれが生じたこと、次にやるべきことを報告する | — | [表示](workflow-status-prompt.md) |

`/implement-rfc` は計画を示したあと止まってあなたを待ちます。`/review-rfc` は同じ会話の中で書かれたコードをレビューしません。ファイル同士が食い違うときは、`PRD.md` が `FEATURES.md` より優先され、その次が `RULES.md`、最後が RFC です。コマンドはどのファイルに従ったかを明示し、もう一方を修正対象として指摘します。

## インストールオプション

`install.sh` は、各ツールがスキルを探す場所にスキルを配置します:

| ツール | フォルダ | コマンドの実行 |
|---|---|---|
| Claude Code | `.claude/skills/`、またはプラグイン | `/create-prd`（プラグイン: `/prd-workflow:create-prd`） |
| GitHub Copilot（VS Code、CLI） | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd`（`/` メニューから） |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd`、または `/skills` から選択 |

このリポジトリのクローンから:

```bash
./install.sh /path/to/your/project            # 両方のフォルダ（デフォルト）
./install.sh /path/to/your/project --claude   # Claude Code のみ
./install.sh /path/to/your/project --agents   # その他のツールのみ
```

- `install.sh` は、あなたが編集した `SKILL.md` を決して上書きしません。`--force` はバックアップを保存してから置き換えます。同梱の `scripts/` は常にリリースに合わせて更新されます。古い `trace-check.py` は新しいロックファイルを読めないためです。
- `--ref <tag>` で特定の[タグ付きリリース](https://github.com/nurettincoban/ai-prd-workflow/tags)をインストールできます（チェックには v3.3.0 以降が必要です）。curl の行では、`main` を同じタグに置き換えてください: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`。
- v2 からアップグレードしますか？ `--remove-legacy` を付けると、古いコマンドファイルがバックアップフォルダに移動されます。
- `bash` と、トレーサビリティチェック用の `python3` が必要です。コマンドは markdown ファイル、`RFCs/`、`reviews/`、`changes/`、`cold-reads/` の各フォルダ、そしてプロジェクトのルートに `trace-lock.json` を書き出します。コードと一緒にコミットしてください。アンインストールするには、`install.sh` が作成したスキルフォルダを削除します。
- コピー＆ペーストのほうが好みですか？ `./copy-prompt.sh --list` でプロンプトの一覧を表示し、`./copy-prompt.sh <file>` で 1 つをクリップボードにコピーできます。

## コントリビュート

[CONTRIBUTING.md](CONTRIBUTING.md) をご覧ください。ルートにあるプロンプトファイルが情報源で、それ以外はすべてそこから生成されるか、それに基づいてチェックされます。このプロジェクトをオープンソースプログラムに迎え入れてくださった [Anthropic](https://www.anthropic.com) に感謝します。

MIT、[LICENSE](LICENSE) をご覧ください。
