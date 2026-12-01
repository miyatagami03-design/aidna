---
name: aidna
description: aidna（チラシのAIっぽさを測る・消す・組織らしく作る）の入口。「/aidna」「aidnaを使いたい」と言われたら使い、aidna-check・aidna-fix・aidna-profile のどれを使うかを決めて、そのスキルの手順で進める。
---

# aidna（入口）

チラシ・ポスターの「AIっぽさ」を測り、消し、その組織らしいチラシを作るスキル集の入口です。

## 流れ

1. **やりたいことが分かっているとき**は、選ばせずにすぐ進む。
   - 画像を添えて「AIっぽい？」「採点して」 → **aidna-check**
   - 画像やHTMLを添えて「直して」「AIっぽさを消して」 → **aidna-fix**
   - 「チラシを作りたい」「らしさシート」 → **aidna-profile**
2. **分からないとき**（「/aidna」だけ、など）は、次の3つを短く見せて選んでもらう。

```
aidna でできること
1. 測る：チラシの画像を貼ると、AIっぽさを1〜5点で採点します
2. 消す：AIっぽいチラシを、AIっぽさを取り除いて作り直します
3. 作る：「らしさシート」を一緒に埋めて、その団体らしいチラシを作ります
番号か、やりたいことを教えてください。
```

3. 選ばれたスキル（aidna-check / aidna-fix / aidna-profile）を読み込み、その手順どおりに進める。
4. そのスキルが入っていない場合は、そう伝え、入れ方を案内する：
   - Claude.ai：https://github.com/miyatagami03-design/aidna の `dist/` から zip をダウンロードし、設定 → 機能 → スキル からアップロード
   - Claude Code：`/plugin marketplace add miyatagami03-design/aidna` と `/plugin install aidna@aidna`

## つなぎ方のめやす

- 測った結果が3点以上なら、最後に「aidna-fix で作り直せます」と一言添える。
- 作り直したあと、組織らしさが足りなければ「aidna-profile でらしさシートを埋めると、その団体らしくなります」と一言添える。
