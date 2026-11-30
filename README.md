# my-claude-plugins

自分の日本語学習を効率化するために作った、Claude 用のプラグイン集です。

## 背景
日本語の勉強は、スマホではなく電子書籍リーダー（Readmoo mooInk）でしたいと考えました。
しかし、日本語と中国語訳を並べた教材を毎回手で作るのは大変です。
そこで、日本語の字幕・記事・小説から「日中対照」の電子書籍を自動で作る仕組みを、Claude のスキル（プラグイン）として作りました。

## プラグイン一覧

### 📄 japanese-study（jp-epaper-pdf）v2.0.0
日本語の字幕・記事を、電子書籍リーダー用の日中対照PDFにします。
- 奇数ページ：日本語の文（番号付き）
- 偶数ページ：同じ番号の中国語訳 ＋ 難しい語の読み方と意味
- 難しい語は JLPT N3 以上を基準に選定
- 字幕が元の場合は、各文にタイムスタンプを表示（動画と照らし合わせて復習できる）

### 📚 jp-epaper-epub v0.2.1
日本語の EPUB（小説など）を、日中対照の EPUB にします。
- 日本語の段落 → 中国語訳 → 難しい語の読み方と意味、の順に表示
- 章ごとに抽出・翻訳し、Readmoo / mooInk にそのままアップロード可能
- Python スクリプトで EPUB の抽出・生成・チェックを自動化

### 👋 hello-plugin
プラグインの仕組みを確認するためのテスト用プラグインです。

## インストール（Claude Code）
```
/plugin marketplace add zx1004156/my-claude-plugins
/plugin install japanese-study@roy-plugins
/plugin install jp-epaper-epub@roy-plugins
```

## 構成
```
.claude-plugin/marketplace.json   … プラグイン一覧
plugins/
├── japanese-study/               … PDF 作成
├── jp-epaper-epub/               … EPUB 作成（scripts/ に Python）
└── hello-plugin/                 … テスト用
```

## 改善の履歴
実際に毎日使いながら、改善を続けています。
- v1.0 → v1.1：難しい語に中国語の意味を追加
- v2.0：難しい語の基準を N2 → N3 に変更、字幕のタイムスタンプ表示を追加
- EPUB 版を新規作成
