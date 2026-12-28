# Japanese terms

Which words to use in Japanese text for the owner: the translations under `ja/`, the `summary_ja` fields, the comments that scripts post, and replies in a session. The owner decided these rules and words on 2026-12-29.

## Rules

1. Write this repository's own terms in English. Do not replace one with a common Japanese noun, such as 項目 for item or 検証役 for verifier.
2. Write a technical term the way Japanese technical documents write it. If no Japanese form is established, keep the English term. Do not invent a translation.
3. Do not translate a metaphor word for word. Write what it means.
4. Use one word for one concept in every document. The table below settles the words that have varied.

## This repository's terms

Rule 1 covers these terms: item, practice, synthesis, claim, source, finding, verifier, writer, triage, auditor, and the issue kinds (candidate, drift, stale, content-fix, translation, harness, rights).

- Keep a word in English only where it has this repository's meaning. Translate the ordinary noun "translation", and write "source code" as ソースコード.
- A practice is what an item tells its reader to do. Write プラクティス for the practices of someone else's framework or page, such as those the FinOps Framework rates, and ベストプラクティス for "best practice".
- Do not call an entry of a feed an item; write エントリ.

## Words

A word in the last column is ruled out in every text, not only in the sense its row describes. A script looks for these words (`scripts/japanese_terms.py`): a translation or a `summary_ja` that has one is not published. Nothing checks replies in a session. Put only words there that are always wrong; where a word is wrong only in some contexts, say so in the other columns. The script matches the exact characters, so for a verb list each conjugated stem.

| English | Japanese | Never write |
|---|---|---|
| default | デフォルト | 既定 |
| credential | 認証情報 | 資格情報, クレデンシャル |
| user | ユーザー. Not 利用者, which is right only for the consumer of a package or an API | |
| server | サーバー | サーバ |
| secret, the noun: a password, token, or key | シークレット. Keep the English in the name of a feature or an object, such as secret scanning or a Kubernetes Secret. Not 秘密, which is right only in set phrases such as 秘密鍵, 共有秘密, and 秘密に保つ, and for a secret that a key exchange produces | |
| revoke a token, key, or session ID | 失効させる. Not 取り消す | |
| expire: end after a set time, of a token, a session, or anything else | 期限切れになる. Not 失効する, which means revoked | |
| window, of time | ウィンドウ. Not 窓, and not the English word except in a name | 短窓 |
| control, a safeguard | 対策. Not 制御, which is right only for controlling something, as in アクセス制御. Write コントロール for an entry of a standard or benchmark, such as a Security Hub control, and keep the English in a name such as service control policy | |
| posture, of security | セキュリティ体制, not 体制 alone; at first use in a document, セキュリティ体制（posture）. For posture management and its tools, CSPM; at first use in a document, CSPM（クラウドセキュリティ体制管理）. Keep the English in a product's own name | ポスチャ, ポスチャー, セキュリティ態勢 |
| scope | スコープ for permissions or settings; 範囲 in any other sense | |
| cryptographically relevant quantum computer | CRQC; at first use, CRQC（現在の公開鍵暗号を破れる性能の量子コンピュータ） | 暗号学的に関連する量子コンピュータ, 能力ある量子コンピュータ |
| classical, of a cryptographic algorithm or key | 従来の公開鍵暗号の; 従来の alone where the text already makes clear that it means public-key cryptography. Not 古典, which is right only for a computer or an attack | 古典暗号 |
| post-quantum | 耐量子 | ポスト量子 |
| hybrid, of key exchange, keys, or signatures | ハイブリッド, not the English word | |
| a check fires | check が問題を検出する | check が発火 |
| exposure | what it means in the text, such as 漏えいのおそれ or 公開状態 | 露出 |
| what does X buy? | X の利点は何か | 何を買うか |
| silence a warning | 警告を抑制する | 黙らせ |
| retire a key | 鍵の使用をやめる | 退役 |
| a companion to a document | その文書を補足する文書 | 伴侶 |
| wrap a key: encrypt it with another key | 暗号化する | 包む, 包ん, 包み, 包ま, 包め |
| key wrapping, the name of the technique | 鍵ラップ | |
| wrap an error, a component, or other code | ラップする; for code other than errors and components, also 渡す or 囲む where that is clearer | |
| wrap a hash in another hash | ハッシュ値をもう一度ハッシュ化する | |
