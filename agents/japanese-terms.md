# Japanese terms

Which words to use in Japanese text for the owner: the translations under `ja/`, the `summary_ja` fields, the comments that scripts post, and replies in a session. The owner decided these rules and words on 2026-12-29.

## Rules

1. Write this repository's own terms in English. Do not replace one with a common Japanese noun, such as 項目 for item or 検証役 for verifier.
2. Write a technical term the way Japanese technical documents write it. If no Japanese form is established, keep the English term. Do not invent a translation.
3. Do not translate a metaphor word for word. Write what it means.
4. Use one word for one concept in every document. The table below settles the words that have varied.

## This repository's terms

Rule 1 covers these terms: item, synthesis, claim, source, finding, verifier, writer, triage, auditor, and the issue kinds (candidate, drift, stale, content-fix, translation, harness, rights).

- Keep a word in English only where it has this repository's meaning. Translate the ordinary noun "translation", and write "source code" as ソースコード.
- Do not call an entry of a feed an item; write エントリ.

## Words

| English | Japanese | Do not write |
|---|---|---|
| default | デフォルト | 既定 |
| credential | 認証情報 | 資格情報, クレデンシャル |
| user | ユーザー | 利用者 |
| server | サーバー | サーバ |
| scope, as a term for permissions or settings | スコープ | 範囲 |
| scope, in any other sense | 範囲 | スコープ |
| cryptographically relevant quantum computer | CRQC; at first use, CRQC（現在の公開鍵暗号を破れる性能の量子コンピュータ） | 暗号学的に関連する量子コンピュータ, 能力ある量子コンピュータ |
| classical, of a cryptographic algorithm or key; not of a computer or an attack, where 古典 is established | 従来の公開鍵暗号の; 従来の alone where the text already makes clear that it means public-key cryptography | 古典, 古典暗号 |
| post-quantum | 耐量子 | ポスト量子 |
| hybrid, of key exchange, keys, or signatures | ハイブリッド | hybrid |
| a check fires | check が問題を検出する | check が発火する |
| exposure | what it means in the text, such as 漏えいのおそれ or 公開状態 | 露出 |
| what does X buy? | X の利点は何か | X は何を買うか |
| silence a warning | 警告を抑制する | 警告を黙らせる |
| retire a key | 鍵の使用をやめる | 鍵を退役させる |
| a companion to a document | その文書を補足する文書 | 伴侶 |
| wrap a key: encrypt it with another key | 暗号化する | 包む |
| key wrapping, the name of the technique | 鍵ラップ | 包む |
| wrap an error, a component, or other code | ラップする; for code other than errors and components, also 渡す or 囲む where that is clearer | 包む |
| wrap a hash in another hash | ハッシュ値をもう一度ハッシュ化する | 包む |
