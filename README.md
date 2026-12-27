# TEAM PROJECT

学校のチーム制作プロジェクトです。

本アプリは、ユーザーが好きな趣味や作品について、
「なぜ好きなのか」という特徴をAIで分析し、
共通する魅力を持つ新しい趣味や作品を推薦するWebアプリケーションです。

単純なジャンルの一致だけでなく、魅力・価値観・体験などの
共通点を利用した異分野推薦を目指しています。

現在は開発中です。

## 技術スタック

| 分野 | 使用技術 |
| --- | --- |
| Frontend | Next.js / React / TypeScript / Tailwind CSS |
| Backend | Python 3.13 / FastAPI |
| ORM | SQLAlchemy |
| Migration | Alembic |
| Database | PostgreSQL |
| LLM | Groq / openai/gpt-oss-120b |
| AI Structured Output | JSON Schema / Pydantic |
| Embedding | Sentence Transformers / multilingual-e5-small |
| Test | pytest |
| Lint / Format | Ruff |
| Infrastructure | Docker Compose |
| Package Management | uv / npm |

## 必要なツール

- Git
- Node.js 20.9以降
- npm
- uv
- Python 3.13
- Docker Desktop
- VS Code（推奨）

好きな理由をAIで解析する推薦機能を使用する場合は、
GroqのAPIキーが必要です。

通常の自動テストにはAPIキーは必要ありません。

## ディレクトリ構成

- `frontend/`：Next.jsフロントエンド
- `backend/`：FastAPIバックエンド
  - `app/`：アプリケーション本体
  - `alembic/`：DBマイグレーション
  - `tests/`：自動テスト
  - `scripts/`：データ登録・評価・検証
  - `benchmarks/`：AIモデルの比較評価
- `docs/`：仕様・議事録・手順
- `compose.yaml`：共通DB環境

## 環境変数

リポジトリのルートで、PostgreSQL用の環境変数ファイルを作成します。

```powershell
Copy-Item .env.example .env
```

`.env` の `POSTGRES_PASSWORD` は各自のローカル開発用
パスワードへ変更してください。

フロントエンド用の環境変数ファイルも作成します。

```powershell
Copy-Item frontend/.env.local.example frontend/.env.local
```

`NEXT_PUBLIC_API_BASE_URL` はブラウザから接続できる
バックエンドのURLです。

`NEXT_PUBLIC_` で始まる値はブラウザへ公開されるため、
秘密情報を設定しないでください。


### AI関連の環境変数

バックエンドはリポジトリのルートにある
`.env` ファイルから環境変数を読み込みます。

好きな理由をAIで分析する推薦機能を利用する場合は、
以下の設定をルートの `.env` に追加してください。

```dotenv
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
EMBEDDING_MODEL=intfloat/multilingual-e5-small
```

`GROQ_MODEL` と `EMBEDDING_MODEL` は省略可能です。
省略時は上記のデフォルト値が使用されます。

GroqのAPIキーが必要なのは、好きな理由を指定した
推薦処理や、実Groq APIを使用するBenchmarkです。

好きな理由を指定しない推薦処理や、
通常の自動テストではGroqのAPIキーは不要です。

ただし、実際の推薦処理にはEmbeddingモデルと
PostgreSQLが必要です。

初回の推薦処理では、Embeddingモデルの取得・
読み込みに時間がかかる場合があります。

GeminiはAIモデルの比較評価用として設定できます。
通常の推薦APIでは使用しません。

APIキーやパスワードをGitへコミットしないでください。

## PostgreSQL

Docker Desktopを起動し、
リポジトリのルートで実行します。

### 起動

```powershell
docker compose up -d db
```

### 状態確認

```powershell
docker compose ps
```

### 停止

```powershell
docker compose down
```

データはDockerの名前付きボリューム `postgres-data`
に保存されます。

通常の `docker compose down` では削除されません。

`docker compose down -v` はDBデータを削除するため、
意図しない実行に注意してください。

## バックエンド

### セットアップ

リポジトリのルートから実行します。

```powershell
Set-Location backend
uv python install 3.13
uv sync
```

Python 3.13が既にインストールされている場合、
`uv python install 3.13` は省略できます。

### データベースの初期化

PostgreSQLを起動した状態で、
backendディレクトリから実行します。

```powershell
uv run alembic upgrade head
uv run python -m scripts.seed_candidates
```

Alembicで最新のテーブル構造を適用した後、
推薦用のCandidateデータを登録します。

### 既存環境のデータベース更新

mainブランチの更新などにより、
DB構造やCandidateデータが変更された場合は、
PostgreSQLを起動した状態で以下を実行してください。

```powershell
uv sync
uv run alembic upgrade head
uv run python -m scripts.seed_candidates
```

Negative Preference機能では、
Candidateの `interaction_modes` を使用します。

マイグレーションのみでは、
既存Candidateの活動種別が未設定のままとなる場合があります。

必ずマイグレーション後にSeedを実行してください。

Seedは定義済み候補を追加し、
既存候補については活動種別を補完・更新します。

通常の逐次実行では、同じSeedを再実行しても
同一候補が追加されない設計です。

### 起動

backendディレクトリから実行します。

```powershell
uv run uvicorn app.main:app --reload
```

APIは `http://localhost:8000` で起動します。

### ヘルスチェック

```powershell
Invoke-RestMethod http://localhost:8000/health
```

正常時は `{"status":"ok"}` が返ります。

Swagger UI：
`http://localhost:8000/docs`

OpenAPI：
`http://localhost:8000/openapi.json`

## Google OIDC認証

### 開発環境

Google認証を利用する場合は、プロジェクトルートの
`.env` に以下の環境変数を設定する。

```dotenv
GOOGLE_CLIENT_ID=<development-client-id>
GOOGLE_CLIENT_SECRET=<development-client-secret>
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
FRONTEND_ORIGIN=http://localhost:3000
AUTH_COOKIE_SECURE=false
```

実際のClient Secretやその他の秘密情報はGitにコミットしない。

Google Cloud Consoleでは、ウェブアプリケーション用の
OAuthクライアントを設定し、承認済みリダイレクトURIを
GOOGLE_REDIRECT_URIと完全に一致させる。

localhostでの開発時は、127.0.0.1とlocalhostを混在させない。

AUTH_COOKIE_SECURE=falseは、ローカルHTTP開発環境専用とする。

### 認証API

| Method | Path | 用途 |
|---|---|---|
| POST | /auth/google/start | Google認証開始 |
| GET | /auth/google/callback | Google認証結果の処理 |
| GET | /auth/me | ログイン中のユーザー情報取得 |
| POST | /auth/logout | ログアウト |

Frontendから認証APIを呼び出す場合、
Cookieの送受信を可能にするため、Fetchでは
credentials: "include" を指定する。

Google認証開始およびログアウト時には、
X-Hobbix-CSRF: 1 ヘッダーを付与する。

開発・Beta期間は新規登録に有効な招待トークンを必要とする。
登録済みユーザーの再ログインには招待トークンは不要。

### Cookieと配備構成

セッションCookieは以下の方針で管理する。

- HttpOnly
- SameSite=Lax
- ホスト限定Cookie（Domainを指定しない）
- Path=/
- 本番・Beta環境ではSecureを有効化

FrontendとBackendは同一サイト内に配備する。
異なるサイトに配備した場合、SameSite=Laxによって
CookieがクロスサイトのAPI通信に送信されない可能性がある。

推奨する配備構成は以下のいずれかとする。

1. 同一オリジンでリバースプロキシを利用する
2. 同一サイト内のサブドメインにFrontendとAPIを分離する

サブドメイン分離の場合は、CORSの許可Originと
FRONTEND_ORIGINをFrontendの公開Originに一致させる。

Beta・本番環境ではHTTPSを利用し、
AUTH_COOKIE_SECURE=trueとする。

### HTTPS配備時の設定例

以下は説明用のドメインであり、実際の配備先に合わせて変更する。

```dotenv
GOOGLE_REDIRECT_URI=https://api.hobbix.example/auth/google/callback
FRONTEND_ORIGIN=https://hobbix.example
AUTH_COOKIE_SECURE=true
```

Google Callbackの公開パスは
/auth/google/callback とする。

公開パスを変更する場合は、APIルーティング、
Cookie Path、Settingsの検証を合わせて見直す。

### 認証関連ログの取り扱い

認可コード、state、nonce、PKCE code verifier、
生のセッショントークン、招待トークン、
Googleの各種トークンおよびClient Secretはログに記録しない。

BackendではUvicornアクセスログのクエリ文字列を除外し、
SQLAlchemyのバインドパラメーターの表示を抑制する。

リバースプロキシ、PostgreSQL、DBドライバー、
監視サービス等についても、Beta配備前に
機密情報がログに残らないことを確認する。

### エラー時の取り扱い

認証用Cookieが重複した場合は、任意の値を選択せず、
認証処理またはログアウト処理を拒否する。

- Google Callback：invalid_flow
- GET /auth/me：401
- POST /auth/logout：400

ログアウト時にCookieが存在しない場合や、
対象セッションが既に失効している場合は204を返す。

### Beta配備前の確認事項

- HTTPSとSecure Cookieの確認
- Frontend・APIの同一サイト配備
- CORSおよびCSRFの実環境確認
- Google Callback URLの一致
- プロキシ・DB・監視基盤の機密ログ対策
- 期限切れOIDC Flowの削除処理
- 失効・期限切れセッションの保持期間と削除処理

## 推薦API

### POST /recommendations

入力された趣味と好きな理由から、
関連する候補を検索・推薦します。

#### リクエスト例

```json
{
  "interest_text": "ジャズ",
  "liked_aspects": "楽器の掛け合いを聴くのが好きです。自分で演奏することには興味がありません。"
}
```

| フィールド | 必須 | 内容 |
| --- | --- | --- |
| interest_text | 必須 | 好きな趣味・作品など |
| liked_aspects | 任意 | 好きな理由・避けたい条件など |

`liked_aspects` が指定された場合は、
LLMによる特徴抽出を実行します。

省略した場合は、趣味名に基づく類似度検索を行います。

EmbeddingにはE5モデルを使用します。

初回の推薦処理では、
モデルの取得や読み込みに時間がかかる場合があります。

#### レスポンス

| Status | 内容 |
| --- | --- |
| 200 | 推薦処理成功 |
| 422 | 入力内容が不正 |
| 503 | 特徴抽出サービスの初期化・解析失敗、またはEmbeddingモデルの初期化失敗 |

推薦結果は最大5件です。

制約条件やCandidateデータの状態によっては、
推薦結果が0件となる場合があります。

#### Negative Preference

ユーザーが明示した非希望を考慮して、
推薦候補の表示可否や優先順位を決定します。

- `low_interest`：該当候補の優先順位を下げる
- `avoid`：該当候補を除外する
- 強い拒否について判断できない候補は保留する

保留・除外された候補は推薦結果に表示しません。

現在の制約対象の解決は、
限定的な対応表を使用した開発段階の実装です。

### 登録済みの趣味から推薦を実行する場合

登録済みの趣味に対して推薦を行う場合は、既存の趣味管理APIと推薦APIを組み合わせて利用します。

1. `GET /interest-items/{item_id}` で本人の趣味情報を取得します。
2. 取得した `name` を `interest_text` に変換します。
3. 取得した `comment` を `liked_aspects` に変換します。
4. ユーザーによる推薦実行操作に応じて、`POST /recommendations` を呼び出します。
5. 取得した分析結果と推薦候補を表示します。

理由が `null` の場合は、趣味名を基にした推薦が実行されます。

趣味情報の取得にはセッション認証が必要です。401または404が返された場合は、推薦処理に進まず、適切なエラーを表示してください。

また、既存データの理由が1000文字を超える場合は、推薦実行前にユーザーへ編集を促してください。自動的な切り詰めは行いません。

現段階では、登録済み趣味専用の推薦APIは設けず、既存APIの組み合わせによって実現します。

## 趣味管理API（Interest Item API）

### 認証・アクセス制御

趣味管理APIを利用するには、有効なHobbixセッションが必要です。

- HttpOnly Cookieによるセッション認証を使用する。
- 趣味データの所有者は、認証済みユーザーIDから決定する。
- クライアントから指定されたユーザーIDは所有者の判定に使用しない。
- 個人データを扱うレスポンスには `Cache-Control: no-store` を設定する。

### エンドポイント

| Method | Endpoint | 処理内容 |
|---|---|---|
| POST | `/interest-items` | 本人の趣味を登録 |
| GET | `/interest-items` | 本人の趣味一覧を取得 |
| GET | `/interest-items/{item_id}` | 本人の趣味の詳細を取得 |
| PATCH | `/interest-items/{item_id}` | 本人の趣味を部分更新 |
| DELETE | `/interest-items/{item_id}` | 本人の趣味を削除 |

すべてのエンドポイントでセッション認証が必要です。

POST・PATCH・DELETEでは、追加でCSRF検証を行います。

他ユーザーが所有する趣味を指定した場合は、
存在しない趣味を指定した場合と同様に404を返します。

### リクエスト例

```json
{
  "name": "ブルーアーカイブ",
  "category": "game",
  "comment": "世界観が好き"
}
```

所有者のユーザーIDはBackend側で決定するため、
リクエストに `user_id` を含める必要はありません。
趣味名・カテゴリ・コメントにNUL文字（U+0000）が
含まれている場合は、POST・PATCHともに422を返します。

#### 趣味情報の部分更新

`PATCH /interest-items/{item_id}`

指定された項目のみを更新します。省略された項目は既存の値を維持します。

- `name`：1〜200文字。明示的な `null` は422を返します。
- `category`：1〜50文字。明示的な `null` は422を返します。
- `comment`：任意項目。文字列を指定する場合は、前後の空白を除去したうえで1〜1000文字とします。
- `comment` を省略した場合は、既存の理由を維持します。
- `comment` に明示的な `null` を指定した場合は、既存の理由を削除します。
- 空文字、空白のみの文字列、NUL文字を含む入力は受け付けません。
- 空のリクエストボディおよび未定義のフィールドは422を返します。

### 趣味データの削除

DELETEリクエストでは、認証済みユーザーが所有する
指定の趣味データを物理削除します。

削除成功時は204を返し、レスポンス本文はありません。

削除済みの趣味を再度指定した場合は404を返します。


### Frontendとの連携

趣味管理APIを呼び出す場合は、
セッションCookieを送信するために以下を指定してください。

```typescript
credentials: "include"
```

POST・PATCH・DELETEの更新系リクエストでは、
以下のCSRFヘッダーが必要です。

```typescript
"X-Hobbix-CSRF": "1"
```

JSON形式のリクエスト本文を送信する
POST・PATCHでは、以下のヘッダーも指定してください。

```typescript
headers: {
  "Content-Type": "application/json",
  "X-Hobbix-CSRF": "1",
}
```

DELETEはリクエスト本文を必要としないため、
以下の設定で呼び出すことができます。

```typescript
{
  method: "DELETE",
  credentials: "include",
  headers: {
    "X-Hobbix-CSRF": "1",
  },
}
```

ブラウザのOriginはBackend側で設定された
FrontendのOriginと一致する必要があります。

### HTTPステータスコード

| ステータス | 内容 |
|---|---|
| 200 | 一覧・詳細取得・更新成功 |
| 201 | 趣味登録成功 |
| 204 | 趣味削除成功 |
| 401 | 未認証・無効なセッション |
| 403 | CSRF検証失敗 |
| 404 | 対象データが存在しない、または他ユーザーが所有している |
| 422 | 入力検証失敗 |

趣味IDには1以上2147483647以下の整数を指定してください。

更新系操作では、CSRF検証が認証処理より先に
失敗した場合、403が返されます。

### データベースの所有者管理

各趣味データは、必ず1人のユーザーに所属します。

- `user_id`：UUID、NOT NULL
- 外部キー：`users.id`
- インデックス：`ix_interest_items_user_id`
- ユーザー物理削除時：CASCADE

ユーザーを無効化した場合、所有する趣味データは保持されます。

### Migration適用時の注意事項

対象Revision：`aa818b1bf5a5`

今回のMigrationでは、既存の趣味テーブルに
NOT NULLの所有者カラムを追加します。

適用前に以下の手順を実施してください。

1. Backendおよび趣味データへの書き込み処理を停止する。
2. `interest_items` テーブルの既存データ件数を確認する。
3. 既存データがある場合は、保存・移行・削除の方針を決定する。
4. テーブルが空であることを確認し、Migrationを適用する。
5. `uv run alembic check` でスキーマの整合性を確認する。

Migration自体には、既存データを自動的に削除する処理はありません。

Downgradeを行うと所有者情報が失われます。
個人データが登録されている環境では、データ保全方針を
決定せずにDowngradeしないでください。

また、Downgrade後に旧バージョンの未認証APIを
公開しないよう注意してください。

#### バージョン切り戻し時の注意事項

新版のBackendで理由がNULLの趣味を登録した後、旧版のBackendへ切り戻す場合は注意が必要です。

旧版の読み取りSchemaは理由のNULLを許容していないため、対象レコードの取得時にレスポンスの検証エラーが発生する可能性があります。

配備時にはMigrationを先に適用し、旧版Backendから新版Backendへの切り替えが完了してから、理由なしの趣味登録を有効にしてください。

切り戻し時は事前にNULLレコードの有無を確認し、既存データを無断で削除・変更しないようにしてください。

### PostgreSQL Smoke Test

Backendディレクトリから、以下のコマンドを実行します。

```powershell
uv run python -m scripts.smoke_interest_item_ownership
```

検証項目：

- Migrationの適用状態
- テスト用ユーザー・セッションの作成
- 認証済みユーザーによる趣味登録
- ユーザー間のデータ分離
- 趣味の詳細取得
- 他ユーザーによる取得・更新・削除の拒否
- 部分更新
- 対象の趣味のみの削除
- NOT NULL制約
- 外部キー制約
- CASCADE削除
- テストデータのRollback

開発・テスト専用のPostgreSQL環境で実行してください。

本スクリプトは実DBを利用したルーター関数の直接検証です。
HTTP全体の検証および複数接続による競合検証は対象外です。

### 趣味の好きな理由について

趣味の好きな理由（`comment`）は任意項目です。

- 新規登録時に省略、または `null` を指定した場合は、理由なしとして登録します。
- 更新時に省略した場合は、既存の理由を維持します。
- 更新時に `null` を指定した場合は、既存の理由を削除します。
- 文字列を指定する場合は、前後の空白を除去したうえで1〜1000文字とします。
- 空文字、空白のみの文字列、NUL文字を含む入力は受け付けません。
- 既存の1000文字を超える理由については、読み取り時の互換性を維持します。

これにより、理由を入力した推薦と、趣味名のみを入力した推薦の双方に対応できるデータ構造としています。

### Migrationの注意事項

Revision `f440e92146fb` では、`interest_items.comment` のNOT NULL制約を解除しています。

Upgradeによる既存データの削除・変更はありません。

ただし、Downgrade時に理由がNULLのレコードが存在する場合は、NOT NULL制約を復元できません。事前に対象データを確認し、適切に対処してください。

## 推薦履歴管理（Recommendation History）

認証済みユーザーが推薦を実行し、その推薦時点の入力内容と分析結果・推薦候補を履歴として保存できます。

### API一覧

| Method | Endpoint | 内容 |
|---|---|---|
| POST | `/recommendation-history` | 推薦実行・履歴保存 |
| GET | `/recommendation-history` | 本人の推薦履歴一覧取得 |
| GET | `/recommendation-history/{history_id}` | 推薦履歴詳細取得 |
| DELETE | `/recommendation-history/{history_id}` | 推薦履歴削除 |

すべての推薦履歴APIにセッション認証が必要です。POST・DELETEでは、既存のCSRF検証も適用されます。

Frontendから呼び出す際は `credentials: "include"` を指定してください。POST・DELETEでは `X-Hobbix-CSRF: 1` ヘッダーと、許可されたFrontend Originが必要です。

### 推薦実行・履歴保存

リクエスト形式は既存推薦APIと同様に、`interest_text` と任意の `liked_aspects` を使用します。

成功時は201を返し、既存の推薦レスポンスに履歴ID、推薦時の入力内容、保存形式のバージョン、作成日時が追加されます。

推薦結果が0件の場合も正常な結果として保存します。推薦処理や認証に失敗した場合は、履歴を保存しません。

既存の `POST /recommendations` は従来どおり利用でき、推薦履歴を保存しません。

### 履歴一覧とページネーション

推薦履歴は作成日時の降順、同一日時の場合は履歴IDの降順で取得します。

- `limit`：取得件数。初期値20、1〜100。
- `offset`：取得開始位置。初期値0、0〜2147483647。

対象履歴が存在しない場合は、空の配列を返します。

### データ管理方針

推薦履歴は推薦時点のスナップショットとして保存します。

- 元の趣味情報や推薦候補が更新・削除されても、過去の推薦履歴を維持します。
- 推薦候補の内容と順序を保持します。
- 推薦履歴は本人のみが取得・削除できます。
- 他ユーザーの履歴を指定した場合は404を返します。
- 履歴の編集APIは提供しません。
- 推薦履歴を他ユーザーへ自動的に公開することはありません。
- ユーザーの物理削除時は、所有する推薦履歴も削除されます。

### トランザクション管理

推薦処理の開始前に認証トランザクションを終了し、長時間の推薦処理中に認証セッションの行ロックを保持しないようにしています。

推薦完了後は、保存前にセッション認証を再実行します。失効・期限切れ・ユーザー無効化を検出した場合は、履歴の保存を拒否します。

### Migrationと検証

Migration Revision：`81cb6436ee18`

推薦履歴テーブル `recommendation_histories` を追加します。既存テーブルに対する変更やデータ移行はありません。

Downgradeすると推薦履歴テーブル内のデータが削除されるため、実施前に対象DBのデータを確認してください。

PostgreSQLでのSmoke Testは、開発用または専用テスト用DBを使用して以下のコマンドで実行できます。

`uv run python -m scripts.smoke_recommendation_history`

### 今後の拡張予定

- 複数趣味を利用した推薦
- Taste Profileへの活用
- Cursor Pagination
- 推薦実行の重複防止・利用回数制御

現段階では、これらの拡張機能は実装対象外とします。

## SNS投稿API

ログイン済みユーザーが趣味に関する投稿を作成・閲覧・編集・削除するためのAPIです。

現段階では匿名投稿方式を採用し、投稿者の識別情報はAPIレスポンスに含めません。

### エンドポイント

| メソッド | エンドポイント | 内容 | 認証 | CSRF | 成功時 |
|---|---|---|---|---|---|
| POST | `/posts` | 投稿作成 | 必須 | 必須 | 201 |
| GET | `/posts` | 投稿一覧取得 | 必須 | 不要 | 200 |
| GET | `/posts/feed` | フィード取得 | 必須 | 不要 | 200 |
| GET | `/posts/{post_id}` | 投稿詳細取得 | 必須 | 不要 | 200 |
| PATCH | `/posts/{post_id}` | 投稿編集 | 必須 | 必須 | 200 |
| DELETE | `/posts/{post_id}` | 投稿削除 | 必須 | 必須 | 204 |
| PUT | `/posts/{post_id}/like` | いいね登録 | 必須 | 必須 | 200 |
| DELETE | `/posts/{post_id}/like` | いいね解除 | 必須 | 必須 | 200 |
| POST | `/posts/recommendation-shares` | 推薦結果の共有投稿作成 | 201 |

### 認証・権限制御

既存のCookieベースのセッション認証を使用します。

FrontendからAPIを呼び出す際は、`credentials: "include"` を指定してください。

POST・PUT・PATCH・DELETEでは、設定済みのFrontend Originと
`X-Hobbix-CSRF: 1` ヘッダーが必要です。

- ログイン済みユーザーは他ユーザーの投稿も閲覧できます。
- 投稿の編集・削除は投稿者本人のみ実行できます。
- 投稿者IDは認証済みセッションから取得します。
- クライアントから投稿者IDを指定することはできません。
- 他ユーザーの投稿に対する編集・削除は404を返します。
- 各レスポンスの `is_mine` は閲覧者に応じてBackendが計算します。
- `is_mine` は画面表示用であり、Backendの権限制御を代替するものではありません。

正常応答および処理済みのエラー応答には、
`Cache-Control: no-store` と `Referrer-Policy: no-referrer`
を付与します。

### 投稿作成

`POST /posts`

リクエスト例：

```json
{
  "hobby_label": "音楽",
  "content": "最近、ジャズを聴くことにハマっています。"
}
```

入力仕様：

| フィールド | 型 | 必須 | 文字数 |
|---|---|---|---|
| hobby_label | string | 必須 | 1〜50文字 |
| content | string | 必須 | 1〜500文字 |

- 前後の空白を除去してから文字数を検証します。
- 空文字、空白のみ、NUL文字、nullは拒否します。
- 未定義のフィールドは拒否します。
- 投稿ID、投稿者ID、日時などはBackendが管理します。

成功時はHTTP 201と投稿データを返します。

### 投稿レスポンス

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "hobby_label": "音楽",
  "content": "最近、ジャズを聴くことにハマっています。",
  "created_at": "2026-12-10T03:00:00Z",
  "updated_at": "2026-12-10T03:00:00Z",
  "is_mine": true,
  "like_count": 0,
  "is_liked": false
  "shared_recommendation": null
}
```

| フィールド | 型 | 内容 |
|---|---|---|
| id | string (UUID) | 投稿ID |
| hobby_label | string | 趣味ラベル |
| content | string | 投稿本文 |
| created_at | string (date-time) | 作成日時 |
| updated_at | string (date-time) | 更新日時 |
| is_mine | boolean | 閲覧者自身の投稿かどうか |
| like_count | integer | 投稿のいいね総数（0以上） |
| is_liked | boolean | 閲覧者がこの投稿にいいねしているかどうか |
| shared_recommendation | string | 共有された推薦候補情報 |

投稿者のユーザーID、表示名、メールアドレス、外部認証情報は返しません。

ただし、投稿本文にユーザー自身が記載した個人情報を
自動的に匿名化する機能は現段階では実装していません。

### 投稿一覧

`GET /posts`

クエリパラメータ：

| パラメータ | デフォルト | 最小値 | 最大値 |
|---|---:|---:|---:|
| limit | 20 | 1 | 100 |
| offset | 0 | 0 | 2147483647 |

取得例：

```text
GET /posts?limit=20&offset=0
GET /posts?limit=20&offset=20
```

投稿は作成日時の降順で取得します。
同じ作成日時の場合は、投稿IDの降順で取得します。

レスポンスは投稿データの配列です。
対象の投稿が存在しない場合は空配列を返します。

現在はオフセット方式を採用しています。
閲覧中に新規投稿や削除が発生した場合、ページ間で
重複や取得漏れが発生する可能性があります。

既存の GET /posts はoffset方式を維持し、GET /posts/feed ではカーソル方式のページネーションを提供します。

### 投稿詳細

`GET /posts/{post_id}`

指定された投稿IDの投稿データを取得します。

ログイン済みユーザーであれば、他ユーザーの投稿も取得できます。

存在しない投稿IDを指定した場合は404を返します。

### 投稿編集

`PATCH /posts/{post_id}`

リクエスト例：

```json
{
  "content": "最近はクラシックも聴いています。"
}
```

`hobby_label` と `content` の部分更新に対応します。

- 省略されたフィールドは変更しません。
- 明示的なnullは拒否します。
- 空のJSONオブジェクトは拒否します。
- 入力値の制約は投稿作成時と同様です。
- 投稿ID、投稿者ID、作成日時は変更しません。
- 更新時に `updated_at` を更新します。
- 投稿の表示順は編集によって変化しません。

成功時はHTTP 200と更新後の投稿データを返します。

### 投稿削除

`DELETE /posts/{post_id}`

投稿者本人のみ実行できます。

投稿は物理削除されます。
成功時はHTTP 204を返し、レスポンス本文はありません。

削除済みの投稿は再取得できません。

### エラー応答

| HTTPステータス | 内容 |
|---|---|
| 401 | 未ログイン、無効・期限切れ・失効済みセッションなど |
| 403 | CSRF検証失敗 |
| 404 | 投稿が存在しない、または本人以外による編集・削除 |
| 422 | リクエスト形式・入力値・UUIDなどの検証失敗 |

404のレスポンス例：

```json
{
  "detail": "Post not found."
}
```

### データベース

投稿データは `posts` テーブルに保存します。

- 投稿ID：UUID
- 投稿者ID：`users.id` を参照する外部キー
- ユーザー削除時：ON DELETE CASCADE
- 作成・更新日時：タイムゾーン付き日時
- 投稿者IDのインデックス
- 作成日時と投稿IDの複合インデックス

Migration Revision：

- Revision: `84cac36d93ed`
- Parent: `81cb6436ee18`

Downgradeを実行した場合、postsテーブルと保存済み投稿が削除されます。

### PostgreSQL Smoke Test

開発用データベースにMigrationを適用した状態で実行してください。

```powershell
uv run python -m scripts.smoke_post_foundation --confirm-development-db
```

検証内容：

1. 投稿作成・永続化
2. 他ユーザーによる閲覧と匿名性
3. 投稿の所有者制御
4. 部分更新と更新日時
5. 投稿削除と再取得
6. 削除先行時の更新競合
7. 更新先行時の削除競合
8. 同一ユーザーの異なる認証セッションから並行して投稿を編集した場合に、更新日時が逆行せず、それぞれの編集内容が維持されること。
9. ユーザー削除時に、CASCADEによって関連する投稿が削除されること。

テストで作成したユーザーと関連データは終了時に削除します。

実行途中でプロセスが強制終了された場合は、
テストデータが残る可能性があるため注意してください。

### 今後の拡張予定

今回の投稿APIはSNS基盤の初期実装です。

以下の機能は後続工程で対応予定です。

- タイムラインの高度化
- 趣味ラベルによるフィルタリング
- いいね数によるサーバー側の人気順取得
- 投稿検索
- プロフィール・コメント・フォロー
- 投稿画像
- 通報・ブロック・モデレーション

### SNSフィード取得API

`GET /posts/feed`

ログイン済みユーザーが、他のユーザーを含む投稿一覧を取得するためのAPIです。

既存の `GET /posts` は維持し、フィード表示に適したカーソルページネーション方式を追加しています。

#### クエリパラメータ

| パラメータ | 必須 | 説明 |
|---|---|---|
| limit | 任意 | 取得件数。1〜100件、既定値20件 |
| hobby_label | 任意 | 趣味名による完全一致の絞り込み。前後の空白を除去した後、1〜50文字 |
| cursor | 任意 | 前回のレスポンスに含まれる next_cursor。最大1024文字 |

#### レスポンス

- items：投稿情報の配列。既存の PostRead と同じ形式。
- next_cursor：次のページを取得するためのカーソル。次のページが存在しない場合は null。

投稿は created_at の降順、同時刻の場合は id の降順で取得します。

#### 認証・エラー

- セッションCookieによる認証が必要です。
- 読み取り専用APIのため、CSRFヘッダーは不要です。
- 未認証の場合は401を返します。
- 不正な検索条件、カーソル、カーソルと絞り込み条件の不一致は422を返します。
- 投稿者の匿名性と is_mine の仕様は既存の投稿APIと同じです。

#### Frontend連携時の注意事項

1. 初回取得時は cursor を指定しません。
2. 次のページでは、前回の next_cursor をそのまま指定します。
3. next_cursor が null の場合は、追加取得を終了します。
4. 趣味の絞り込み条件を変更した場合は、カーソルをリセットします。
5. カーソルは内部構造を解析・変更せず、不透明な文字列として扱います。
6. 最新の投稿を確認する場合は、先頭ページから再取得します。

カーソル方式は投稿一覧のスナップショットを固定するものではありません。ページ取得中に投稿が追加・削除された場合も、前回の取得位置を基準に検索を続行します。

フィード取得には既存の `posts` テーブルを使用します。

### 投稿へのいいね機能

ログイン済みユーザーは、投稿に対していいねの登録・解除ができます。

#### API一覧

| Method | Endpoint | 説明 | 成功時のステータス |
| --- | --- | --- | --- |
| PUT | `/posts/{post_id}/like` | いいねを登録 | 200 |
| DELETE | `/posts/{post_id}/like` | いいねを解除 | 200 |

両APIともセッション認証とCSRF検証が必要です。リクエストボディは不要です。

レスポンス例：

```json
{
  "post_id": "00000000-0000-0000-0000-000000000001",
  "like_count": 3,
  "is_liked": true
}
```

- `like_count`：対象投稿のいいね総数
- `is_liked`：現在のログインユーザーがいいねしているかどうか
- 同じユーザーが同じ投稿に複数回いいねしても、重複登録されません。
- 登録済みのいいねの再登録、未登録のいいねの解除は正常終了します。
- 自分自身の投稿にもいいねできます。
- 未認証時は401、CSRF検証失敗時は403、不正な投稿UUIDには422を返します。
- 存在しない投稿への操作は404を返します。
- いいねしたユーザーのID・氏名などは公開しません。

#### 投稿レスポンスの変更

投稿作成・一覧・詳細・更新・フィードのレスポンスに、`like_count` と `is_liked` を追加しました。新規投稿では、それぞれ0とfalseになります。

投稿一覧およびフィードでは、投稿といいね情報をまとめて取得し、投稿ごとに個別のSQLを発行しない構成としています。

#### DB・トランザクション

`post_likes` テーブルは `post_id` と `user_id` の複合主キーを持ちます。
投稿またはユーザーが削除された場合、関連するいいねもCASCADEで削除されます。

Migrationは `92265442e34b`（親Revisionは `84cac36d93ed`）です。新しいBackendを起動する前に適用してください。Downgradeでは `post_likes` テーブルと保存済みのいいねが削除されます。

いいね登録・解除時はPostgreSQLの投稿行ロックを使用し、同じ投稿への並行操作を直列化します。処理中に例外が発生した場合はRollbackします。

#### Frontend連携

- Cookie認証のため、API通信では `credentials: "include"` を指定してください。
- PUT・DELETEには `X-Hobbix-CSRF: 1` ヘッダーが必要です。
- いいねボタンの表示状態には `is_liked` を使用します。
- 操作成功後はレスポンスの `like_count` と `is_liked` で表示を更新してください。
- `like_count` には自分のいいねも含まれます。表示時は取得した値をそのまま使ってください。
- 通信失敗時は表示状態を維持するか、投稿情報を再取得してください。

#### PostgreSQL Smoke Test

開発用DBにMigration `804f7547d186` を適用した状態で、以下を実行します。

```powershell
uv run python -m scripts.smoke_post_likes --confirm-development-db
```

検証項目：

1. 同一ユーザーの別セッションによる同時いいね
2. 異なるユーザーによる同時いいね
3. いいねと解除の競合
4. 解除といいねの競合
5. 投稿削除が先行する競合
6. いいねが先行する投稿削除との競合
7. 詳細取得中に本文編集といいね登録が確定しても、同じ取得時点の本文といいね情報を返すこと

テストで生成したユーザー・投稿・セッション・いいねは終了時に削除します。強制終了などでCleanupが実行されない場合、テストデータが残る可能性があります。必ず開発用DBで実行してください。

### AI推薦結果のSNS共有

本人の推薦履歴に保存された候補を選択し、SNS投稿として
他のログイン済みユーザーに共有できます。

#### API

| Method | Endpoint | 成功時 |
| --- | --- | --- |
| POST | `/posts/recommendation-shares` | 201 |

認証CookieおよびCSRF検証が必要です。

リクエスト例：

```json
{
  "history_id": "00000000-0000-0000-0000-000000000001",
  "candidate_id": 1,
  "content": "今度挑戦してみたいです！"
}
```

- history_id：本人の推薦履歴ID
- candidate_id：推薦履歴に含まれる候補ID
- content：投稿本文（空白除去後1〜500文字）

candidate_idは1〜2,147,483,647の整数です。
候補名・分野・投稿者IDなどをクライアントから指定することは
できません。

保存済み推薦履歴から情報を取得するため、
共有処理ではAIの再実行は行いません。

#### レスポンス

既存のPostReadにshared_recommendationを追加しました。

共有投稿の場合：

```json
{
  "shared_recommendation": {
    "candidate_id": 1,
    "name": "ボルダリング",
    "domain": "スポーツ"
  }
}
```

通常投稿の場合：

```json
{
  "shared_recommendation": null
}
```

作成・一覧・フィード・詳細・編集のレスポンスに共通で含まれます。
いいね専用APIのレスポンスに変更はありません。

#### ステータスコード

- 201：共有成功
- 401：未認証
- 403：CSRF検証失敗
- 404：推薦履歴または候補が存在しない
- 409：保存済み推薦結果が共有できない形式
- 422：リクエストの入力検証失敗

他ユーザーの推薦履歴に対する操作も404を返します。

#### 公開情報とプライバシー

共有対象は候補ID・候補名・分野、および本人が入力した投稿本文です。

元の趣味、好きな理由、分析結果、抽出特徴、推薦理由、
推薦履歴ID、投稿者IDは公開しません。

共有候補の情報は投稿作成時点のスナップショットとして保存されます。
元の推薦履歴や候補データを変更・削除しても共有投稿は残ります。

共有済み投稿を削除する場合は、投稿削除APIを使用してください。

#### 既存SNS機能との連携

共有投稿も通常の投稿と同様に、一覧・フィード・詳細・編集・削除・
いいね登録・解除を利用できます。

投稿本文と趣味ラベルは編集できますが、
共有された候補情報は編集できません。

共有時の初期趣味ラベルには推薦候補の分野を使用します。
フィードの絞り込みは投稿の趣味ラベルを基準とします。

同じ候補を複数回共有した場合は、それぞれ独立した投稿になります。

#### Database / Migration

Revision：804f7547d186
親Revision：92265442e34b

postsテーブルに以下のNULL許容カラムを追加します。

- shared_candidate_id
- shared_candidate_name
- shared_candidate_domain

CHECK制約により、3項目すべてNULL、または3項目すべてが
有効な共有情報である状態を保証します。

共有情報は独立したスナップショットであるため、
元の推薦履歴や候補テーブルへの外部キーは持ちません。

Upgrade前に既存投稿を削除する必要はありません。

Downgradeでは共有用カラムとCHECK制約を削除します。
投稿本文は残りますが、保存済みの共有候補情報は失われます。

#### DB制約の検証範囲

DBのCHECK制約では、共有情報3項目のNULL整合性、候補IDの正値、
候補名・分野の文字数を検証します。

空白のみの文字列や不正な入力形式などの詳細な検証は、
BackendのSchemaおよび共有サービスが担当します。

共有情報をDBへ直接書き込む運用は想定していません。
将来的にデータインポートや管理者による直接更新を導入する場合は、
入力検証とDB制約の整合性を追加で検討する必要があります。

#### Transaction / Concurrency

共有時は本人の推薦履歴を行ロックし、共有投稿の作成・
レスポンスモデル生成・Commitを同一トランザクションで処理します。

共有が先に確定した場合、後続の履歴削除後も投稿は残ります。
履歴削除が先に確定した場合、後続の共有処理は404になります。

#### PostgreSQL Smoke Test

開発用DBでMigration適用後に実行してください。

```powershell
uv run python -m scripts.smoke_recommendation_sharing --confirm-development-db
```

検証項目：

1. 推薦共有が先行する履歴削除との競合
2. 履歴削除が先行する推薦共有との競合
3. 共有投稿の閲覧・いいね・削除時のCASCADE
4. PostgreSQL上の共有情報CHECK制約

テスト用データは終了時に削除します。
強制終了などでCleanupに失敗するとテストデータが残る可能性があります。

#### Frontend連携

- 推薦履歴の候補単位で共有ボタンを表示する
- 共有時に公開予定の候補名・分野・投稿本文を確認できるようにする
- 共有済み投稿は元の履歴を削除しても残ることを明示する
- POSTにはCookie認証およびX-Hobbix-CSRF: 1を使用する
- shared_recommendationがNULLでなければ共有カードを表示する
- 通信中は共有ボタンの連打を防止する

## 自動テスト

backendディレクトリで実行します。

```powershell
uv run python -m pytest -q
```

通常の自動テストでは、Fake・Mock・SQLiteなどを利用して、
実Groq API・E5モデル・PostgreSQLへの依存を分離しています。

依存パッケージのセットアップ後であれば、
外部AIサービスへ接続せずに実行できます。

## Ruff

backendディレクトリで実行します。

### 静的解析

```powershell
uv run ruff check .
```

### フォーマット確認

```powershell
uv run ruff format --check .
```

### 自動修正・フォーマット

```powershell
uv run ruff check . --fix
uv run ruff format .
```

## AI Benchmark

AIモデルの比較や抽出処理の評価には、
通常テストとは別にBenchmarkを使用します。

backendディレクトリで実行します。

### Fake Provider

外部APIを使用せずに、
Benchmarkの実行基盤を確認できます。

```powershell
uv run python -m benchmarks.llm_provider.run_fake
```

### Groq

実際のGroq APIを使用する比較評価です。

```powershell
uv run python -m benchmarks.llm_provider.run_groq
```

実APIを使用するBenchmarkにはAPIキーが必要です。
APIの利用制限や費用に注意してください。

## フロントエンド

### セットアップ

リポジトリのルートから実行します。

```powershell
Set-Location frontend
npm install
```

環境変数ファイルが未作成の場合は作成してください。

```powershell
Copy-Item .env.local.example .env.local
```

### 起動

frontendディレクトリで実行します。

```powershell
npm run dev
```

ブラウザで `http://localhost:3000` を開きます。

### Lint

```powershell
npm run lint
```

### Production build

```powershell
npm run build
```

## Beta環境（Docker Compose）

### 概要

Beta公開に向けたローカル結合環境として、Frontend・Backend・PostgreSQL・CaddyをDocker Composeで管理する。

通常の開発環境とはデータベースおよび環境変数を分離し、公開環境に近い構成で動作確認を行うことを目的とする。

### 構成

| サービス | 役割 |
|---|---|
| Caddy | リバースプロキシ・公開経路の制御 |
| Frontend | Next.jsのProduction実行環境 |
| Backend | FastAPI・AI推薦処理 |
| PostgreSQL | ユーザー・趣味・推薦履歴・SNSデータの永続化 |
| migrate | 起動時のAlembic Migration適用 |

ブラウザからのアクセスはCaddyに集約し、Frontend・Backend・PostgreSQLのポートはホストへ直接公開しない。

ローカル環境のアクセス先は `http://localhost:8080` とする。

### 初回セットアップ

プロジェクトルートで以下を実行する。

```powershell
if (-not (Test-Path .env.beta.local)) {
    Copy-Item .env.beta.example .env.beta.local
}
```

`.env.beta.local` にデータベースのパスワード、Google OAuthの認証情報、利用するAIサービスのAPIキーを設定する。

実際の認証情報をGitへコミットしないこと。

Google OAuthの承認済みリダイレクトURIには以下を登録する。

```text
http://localhost:8080/auth/google/callback
```

ローカル環境ではHTTPを利用するため、`AUTH_COOKIE_SECURE=false` とする。この設定は外部公開環境では使用しない。

### ビルド・起動

PowerShellでComposeの実行条件を設定する。

```powershell
$composeArgs = @(
    "-p", "hobbix-beta-local",
    "-f", "compose.beta.yaml",
    "--env-file", ".env.beta.local"
)
```

```powershell
& {
    docker compose @composeArgs config --quiet
    if ($LASTEXITCODE -ne 0) {
        throw "Compose configuration validation failed."
    }

    docker compose @composeArgs pull db
    if ($LASTEXITCODE -ne 0) {
        throw "PostgreSQL image pull failed."
    }

    docker compose @composeArgs build backend frontend caddy
    if ($LASTEXITCODE -ne 0) {
        throw "Docker image build failed."
    }

    docker compose @composeArgs up -d --no-build
    if ($LASTEXITCODE -ne 0) {
        throw "Beta environment startup failed."
    }

    docker compose @composeArgs ps -a
}
```

PostgreSQLの起動後にMigrationが実行され、成功後にBackendが起動する。

migrateコンテナは正常終了時に `Exited (0)` となる。

### 推薦候補データの初期化

新規データベースの構築後、以下を実行する。

```powershell
docker compose @composeArgs exec -T backend `
    python -m scripts.seed_candidates
```

初期データとして8分野・24件の推薦候補を登録する。

Seedを再実行した場合、既存候補の重複登録を防止し、必要に応じてinteraction_modesを更新する。

既存候補の説明文や特徴タグの一括更新、不要な候補の削除は行わない。

### 動作確認

```powershell
curl.exe -i http://localhost:8080/api/health

docker compose @composeArgs exec -T backend alembic current
docker compose @composeArgs exec -T backend alembic heads
docker compose @composeArgs exec -T backend alembic check
```

以下を確認する。

- ヘルスチェックがHTTP 200を返すこと
- MigrationのCurrentとHeadが一致すること
- 未適用のスキーマ変更が存在しないこと
- Google認証が正常に動作すること
- AI推薦および推薦履歴の保存・取得が動作すること
- SNSの主要機能が動作すること
- 未認証状態では認証必須APIにアクセスできないこと
- 開発用画面およびAPIドキュメントにアクセスできないこと

### 停止・再開

停止する場合：

```powershell
docker compose @composeArgs stop
```

再開する場合：

```powershell
docker compose @composeArgs up -d --no-build
```

PostgreSQLのデータおよびEmbeddingモデルのキャッシュは名前付きVolumeに保存する。

通常の停止・再起動では保存済みデータを維持する。

`docker compose down -v` はVolumeを削除するため、通常の運用では使用しないこと。

### リソース管理

BackendではCPU版PyTorchを使用し、UvicornのWorker数を1に設定する。

Embeddingモデルにはmultilingual-e5-smallを使用し、ダウンロードしたモデルをVolumeへ保存する。

メモリ使用状況は以下で確認する。

```powershell
docker compose @composeArgs stats --no-stream

docker compose @composeArgs exec -T backend `
    cat /sys/fs/cgroup/memory.peak
```

ローカルでの検証ではBackendのメモリ使用量のピークは約1.20〜1.32GiBだった。

この測定結果は複数ユーザーの同時利用時に必要となる容量を保証するものではなく、クラウド配備前に追加検証を実施する。

### セキュリティ対策

- CaddyによるBackend APIの公開経路の制限
- 開発用画面およびAPIドキュメントの公開制限
- PostgreSQLの外部ポート非公開
- Backend・Frontendの非rootユーザーによる実行
- ビルドツールと実行環境の分離
- CPU版PyTorchの採用
- 依存関係のLockファイルによる管理
- Caddyの依存関係およびPostgreSQLイメージの固定
- Docker Scoutによるコンテナイメージの脆弱性検査

2026年12月24日時点の検証では、Backend・FrontendのPerl関連、PostgreSQLイメージのgosu、Caddyのgo-joseに関する脆弱性の指摘が残っている。

Perlについては対象モジュールが実行環境内で検出されないこと、gosuについては新旧イメージのバイナリが一致することを確認した。

Transformersについては5.25.0への更新を実施した。

残存する指摘については、修正版の提供状況および実際の影響範囲を外部公開前に再評価する。

### 外部公開前の確認事項

本構成はローカル結合環境であり、そのままインターネットへ公開することを想定していない。

外部公開前には以下を実施する。

- HTTPSおよびSecure Cookieの設定
- Google OAuthの公開環境向け設定
- シークレットの管理
- 残存脆弱性の評価
- データベースのバックアップ・復元手順の整備
- 複数ユーザーによる負荷検証
- ログおよび障害発生時の確認手順の整備
- 招待制によるアクセス範囲の管理